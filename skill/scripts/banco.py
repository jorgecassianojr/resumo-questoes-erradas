"""O banco de resumos: abre uma atualização, confere o plano, desfaz um assunto e publica.

    python banco.py listar
    python banco.py abrir <DIR_TRABALHO> "<Disciplina>" erros|duvidas <arquivo do caderno> [mais partes…] [--nova]
    python banco.py plano <DIR_TRABALHO>
    python banco.py notas <DIR_TRABALHO>
    python banco.py reverter <DIR_TRABALHO> <id> [<id>…] --motivo "<por quê>"
    python banco.py publicar <DIR_TRABALHO> [--retocado <id>…]

`--config <arquivo>` troca o `banco.json` da skill (testes e ensaios).

O banco tem, por disciplina, um resumo de Erros e um de Dúvidas. Cada um guarda em `_base\\{resumo}\\` as questões,
os diagnósticos, o plano, os dossiês e o bloco de cada assunto. Uma atualização acontece inteira no diretório de
trabalho; o banco só muda no `publicar`, de uma vez, e a versão anterior fica em `_base\\_versoes\\`.

Assunto intacto (que o caderno não atingiu) tem `grupo: 0` no plano, e o bloco dele vem da base, em
`fragmentos\\intacto-{id}.html`. Desenho: docs/superpowers/specs/2026-12-22-banco-de-resumos-design.md.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import unicodedata
from datetime import datetime
from difflib import SequenceMatcher, get_close_matches
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import montar  # noqa: E402

DIR_SKILL = Path(__file__).resolve().parent.parent
TIPOS = {"erros": ("erradas", "Erros", "E"), "duvidas": ("duvidas", "Dúvidas", "D")}
TITULOS = {"erradas": "Revisão dos Erros", "duvidas": "Revisão das Dúvidas"}
SUBTITULOS = {
    "erradas": "Cada assunto começa pelo ponto exato em que você errou e vai até a regra que decide a questão.",
    "duvidas": "Cada assunto começa pelo ponto exato em que você hesitou e vai até a regra que decide a questão."}
QUESTOES_POR_LOTE = 15
MAX_ITENS_POR_BLOCO = 8
MAX_ASSUNTOS_POR_GRUPO = 5
MAX_ITENS_POR_GRUPO = 15
VERSOES_GUARDADAS = 5
SEMELHANCA_DO_RETOQUE = 0.9
IMAGENS = "entrada/imagens"
ARVORE = DIR_SKILL / "referencia" / "arvore-tec"
FORA_DA_ARVORE = "fora da árvore:"


class BancoError(Exception):
    """A operação não pode seguir; a mensagem vai na linha `ERRO: …`."""


class NadaNovo(Exception):
    """O caderno não traz questão inédita nem motivo para reabrir assunto."""


# --- utilidades --------------------------------------------------------------------------------

def _ler(caminho: Path):
    return json.loads(caminho.read_text(encoding="utf-8"))


def _gravar(caminho: Path, dados) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    provisorio = caminho.with_name(caminho.name + ".tmp")  # uma queda no meio não deixa JSON pela metade
    provisorio.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(provisorio, caminho)


def _agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c)).lower()


def _palavras(texto: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", _sem_acento(texto))


def ler_config(caminho: Path | None = None) -> dict[str, Path]:
    """As pastas do `banco.json`. A dos cadernos o usuário pode renomear: sem ela, vale a única vizinha `01-…`."""
    config = {chave: Path(valor) for chave, valor in _ler(caminho or DIR_SKILL / "banco.json").items()}
    if not config["cadernos"].is_dir():
        vizinhas = [p for p in config["cadernos"].parent.glob("01-*") if p.is_dir()]
        if len(vizinhas) == 1:
            config["cadernos"] = vizinhas[0]
    return config


def assuntos_do(plano: dict) -> list[dict]:
    return [a for d in plano["disciplinas"] for t in d["temas"] for a in t["assuntos"]]


def _copiar_pasta(origem: Path, destino: Path) -> None:
    if origem.is_dir():
        shutil.copytree(origem, destino, dirs_exist_ok=True)


# --- nomes ---------------------------------------------------------------------------------------

def nome_de_disciplina(texto: str) -> str:
    """O nome como pasta do Windows: sem caractere proibido, sem espaço sobrando, sem ponto no fim."""
    nome = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", texto)
    nome = re.sub(r"\s+", " ", nome).strip(" .")
    if not _palavras(nome) or nome.startswith("_"):
        raise BancoError(f"nome de disciplina inválido: {texto!r}")
    return nome


def disciplinas_sem_pasta(banco: Path) -> list[str]:
    """As que têm resumo na `_base`, mas cuja pasta sumiu (o usuário a renomeou ou moveu)."""
    com_base = {_ler(r)["disciplina"] for r in (banco / "_base").glob("[!_]*/banco.json")}
    return sorted(com_base - set(disciplinas_do_banco(banco)))


def disciplinas_do_banco(banco: Path) -> list[str]:
    return sorted(p.name for p in banco.iterdir() if p.is_dir() and not p.name.startswith("_")) if banco.is_dir() else []


def escolher_disciplina(banco: Path, pedida: str, nova: bool) -> str:
    """O nome já usado no banco, se for o mesmo; parecido com outro, erro (a skill pergunta), salvo com `nova`."""
    nome, existentes = nome_de_disciplina(pedida), disciplinas_do_banco(banco)
    sem_base = disciplinas_sem_pasta(banco) and not any((banco / "_base").glob(f"{nome} - *"))
    for existente in existentes:
        if _palavras(existente) == _palavras(nome) and (nova or not sem_base):
            return existente
    sumidas = disciplinas_sem_pasta(banco)
    for sumida in sumidas:
        if _palavras(sumida) == _palavras(nome):
            return sumida
    if sumidas and not nova:
        raise BancoError(f"PASTA RENOMEADA: há resumo de {', '.join(sumidas)}, mas a pasta dessa disciplina sumiu do banco. "
                         f'Pergunte ao usuário: se "{nome}" é ela, a pasta precisa voltar ao nome antigo; se é outra, rode com --nova')
    alvo = set(_palavras(nome))
    parecidas = [e for e in existentes if alvo <= set(_palavras(e)) or set(_palavras(e)) <= alvo
                 or SequenceMatcher(None, _sem_acento(e), _sem_acento(nome)).ratio() > 0.85]
    if parecidas and not nova:
        raise BancoError(f'DISCIPLINA PARECIDA: "{nome}" não existe no banco, mas há {", ".join(parecidas)}. '
                         "Pergunte ao usuário: é a existente (use o nome dela) ou é outra (rode com --nova)?")
    return nome


# --- cadernos ----------------------------------------------------------------------------------------

_PARTE = re.compile(r"^(.*) - parte \d+$")


def hash_do_caderno(arquivos: list[Path]) -> str:
    """Identifica o conteúdo do caderno, em qualquer ordem de partes e com qualquer nome."""
    return hashlib.sha256("".join(sorted(hashlib.sha256(a.read_bytes()).hexdigest() for a in arquivos)).encode()).hexdigest()


def cadernos_da_pasta(pasta: Path) -> list[list[Path]]:
    """Os exports da pasta e das subpastas, do mais novo ao mais antigo; as partes de um `.md` juntas, sem o índice."""
    grupos: dict[tuple[Path, str], list[Path]] = {}
    for arquivo in sorted(pasta.rglob("*")) if pasta.is_dir() else []:
        if arquivo.suffix.lower() not in (".md", ".html", ".htm") or arquivo.stem.endswith(" - índice"):
            continue
        parte = _PARTE.match(arquivo.stem)
        grupos.setdefault((arquivo.parent, parte[1] + " - partes" if parte else arquivo.name), []).append(arquivo)
    return sorted(grupos.values(), key=lambda g: max(a.stat().st_mtime for a in g), reverse=True)


def usos_dos_cadernos(banco: Path) -> dict[str, list[str]]:
    usos: dict[str, list[str]] = {}
    for registro in sorted((banco / "_base").glob("*/banco.json")):
        if not registro.parent.name.startswith("_"):
            for caderno in _ler(registro)["cadernos"]:
                usos.setdefault(caderno["hash"], []).append(registro.parent.name)
    return usos


# --- comparação de questões ----------------------------------------------------------------------------

def identidade(questao: dict) -> str:
    """O número do TEC; sem ele, o texto do enunciado e das alternativas, normalizado."""
    if questao.get("tec_id"):
        return f"tec:{questao['tec_id']}"
    texto = [questao.get("enunciado", ""), *sorted(a.get("texto", "") for a in questao.get("alternativas", []))]
    return "texto:" + hashlib.sha256(" ".join(_palavras(" ".join(texto))).encode()).hexdigest()


def _data(historico: dict | None) -> datetime | None:
    valor = (historico or {}).get("ultima_resolucao")
    return datetime.strptime(valor, "%d/%m/%Y") if valor else None


def motivo_de_reabrir(antiga: dict, nova: dict, tipo: str) -> str | None:
    """Por que uma questão que já está no resumo reabre o assunto; `None` se não reabre. Sem ficha dos dois lados,
    só a mudança de gabarito conta (a primeira ficha vira o ponto de partida)."""
    if nova.get("gabarito") and nova["gabarito"] != antiga.get("gabarito"):
        return "o gabarito mudou"
    antes, agora = antiga.get("historico"), nova.get("historico")
    if not antes or not agora:
        return None
    if tipo == "erradas" and agora["erros"] > antes["erros"]:
        return "ele errou de novo depois do último resumo"
    if tipo == "duvidas" and _data(antes) and _data(agora) and _data(agora) > _data(antes):
        return "ele resolveu de novo e continua em dúvida"
    return None


# --- abrir ------------------------------------------------------------------------------------------------

def _trazer_imagens(questao: dict, origem: Path, trab: Path) -> dict:
    """Copia as imagens da questão com o id permanente dela e devolve a questão com os caminhos novos."""
    pasta = trab / IMAGENS
    pasta.mkdir(parents=True, exist_ok=True)
    for velha in pasta.glob(f"{questao['id']}-*"):
        velha.unlink()
    locais = []
    for k, relativo in enumerate(questao.get("imagens_locais", []), 1):
        destino = f"{IMAGENS}/{questao['id']}-{k}{Path(relativo).suffix}"
        shutil.copyfile(origem / relativo, trab / destino)
        locais.append(destino)
    return {**questao, "imagens_locais": locais}


def _registro_novo(disciplina: str, tipo: str, sufixo: str) -> dict:
    slug = "-".join(_palavras(disciplina))
    return {"disciplina": disciplina, "tipo": tipo, "doc_id": f"{slug}-{sufixo}-{int.from_bytes(os.urandom(2), 'big') % 9000 + 1000}",
            "versao": 0, "proximo": 1, "ids_de_assunto": [], "cadernos": [], "conferido_em": {}, "pendentes": [],
            "atualizacoes": []}


def _gravar_lotes(trab: Path, dados: dict, ids: list[str], reabertas: list[dict], diagnosticos: dict) -> list[list[str]]:
    """`entrada\\lote-N.json` com as questões a diagnosticar, as do mesmo assunto do site juntas. A reaberta leva o
    motivo e o diagnóstico de antes."""
    motivos = {r["id"]: r["motivo"] for r in reabertas}
    extra = lambda q: ({"reaberta": motivos[q["id"]], "diagnostico_anterior": diagnosticos.get(q["id"])}
                       if q["id"] in motivos else {})
    questoes = sorted(({**q, **extra(q)} for q in dados["questoes"] if q["id"] in set(ids)),
                      key=lambda q: (q["disciplina"], q["assunto_tec"]))
    n, lotes = -(-len(questoes) // QUESTOES_POR_LOTE), []
    for i in range(n):
        lote = questoes[i * len(questoes) // n:(i + 1) * len(questoes) // n]
        _gravar(trab / "entrada" / f"lote-{i + 1}.json", {"export": dados["export"], "questoes": lote})
        lotes.append([q["id"] for q in lote])
    return lotes


def abrir(trab: Path, disciplina: str, qual: str, arquivos: list[Path], config: dict, nova: bool = False) -> dict:
    """Junta a base do resumo e o caderno extraído em `<trab>\\caderno\\questoes.json`. Devolve a atualização."""
    tipo, sufixo, prefixo = TIPOS[qual]
    banco, caderno = config["banco"], _ler(trab / "caderno" / "questoes.json")
    if (trab / "atualizacao.json").exists():
        raise BancoError(f"{trab} já tem uma atualização aberta; continue por ela ou crie outro diretório de trabalho")
    if caderno["export"]["tipo"] != tipo:
        raise BancoError(f"CONFLITO DE TIPO: o arquivo se declara de {caderno['export']['tipo']}, e o resumo pedido é o de "
                         f"{sufixo}. Pergunte ao usuário; se for mesmo o de {sufixo}, extraia de novo com --tipo {tipo}")
    desfazer_troca_interrompida(banco)
    disciplina = escolher_disciplina(banco, disciplina, nova)
    nome = f"{disciplina} - {sufixo}"
    base, copia = banco / "_base" / nome, trab / "base"
    if base.is_dir():
        shutil.rmtree(copia, ignore_errors=True)
        shutil.copytree(base, copia)
        registro, questoes = _ler(copia / "banco.json"), _ler(copia / "questoes.json")["questoes"]
        diagnosticos = {r["id"]: r for r in _ler(copia / "diagnostico.json")}
    else:
        registro, questoes, diagnosticos = _registro_novo(disciplina, tipo, qual), [], {}
    _copiar_pasta(copia / "imagens", trab / IMAGENS)
    _copiar_pasta(copia / "dossies", trab / "dossies")

    por_id = {q["id"]: q for q in questoes}
    onde = {identidade(q): q["id"] for q in questoes}
    pendentes = {p["questao"]["id"]: p for p in registro["pendentes"]}
    onde |= {identidade(p["questao"]): id_ for id_, p in pendentes.items()}
    novas, reabertas, repetidas, diagnosticar, vistas = [], [], [], [], set()
    for id_, p in pendentes.items():
        por_id[id_] = _trazer_imagens(p["questao"], copia / "pendentes", trab)
        for figura in (copia / "pendentes" / IMAGENS).glob(f"{id_}-*"):   # inclusive a que o diagnóstico baixou por link
            shutil.copyfile(figura, trab / IMAGENS / figura.name)
        diagnosticos[id_] = p["diagnostico"]
        if p["reaberta"]:
            reabertas.append({"id": id_, "motivo": p["reaberta"]})
    for bruta in caderno["questoes"]:
        chave = identidade(bruta)
        if chave in vistas:
            continue
        vistas.add(chave)
        id_ = onde.get(chave)
        extra = {"formato_export": caderno["export"]["formato_export"], "caderno": caderno["export"]["titulo"]}
        if id_ is None:
            id_ = f"{prefixo}{registro['proximo']}"
            registro["proximo"] += 1
            novas.append(id_)
            diagnosticar.append(id_)
        else:
            antiga = por_id[id_]
            motivo = motivo_de_reabrir(antiga, bruta, tipo)
            if id_ in pendentes:
                if (bruta["gabarito"], bruta["resposta_aluno"]) == (antiga["gabarito"], antiga["resposta_aluno"]):
                    por_id[id_] = {**antiga, "historico": bruta.get("historico") or antiga.get("historico")}
                    continue
                diagnosticar.append(id_)
            elif motivo is None:
                repetidas.append(id_)
                por_id[id_] = {**antiga, "historico": bruta.get("historico") or antiga.get("historico")}
                continue
            else:
                reabertas.append({"id": id_, "motivo": motivo})
                diagnosticar.append(id_)
        por_id[id_] = _trazer_imagens({**bruta, "id": id_, **extra}, trab / "caderno", trab)

    marca = {"arquivo": caderno["export"]["arquivo"], "titulo": caderno["export"]["titulo"],
             "hash": hash_do_caderno(arquivos), "data": _agora()}
    if not (novas or reabertas or pendentes):
        # as fichas de agora viram o ponto de partida da próxima comparação
        guardadas = _ler(base / "questoes.json")
        guardadas["questoes"] = [por_id[q["id"]] for q in guardadas["questoes"]]
        _gravar(base / "questoes.json", guardadas)
        atual = _ler(base / "banco.json")
        if marca["hash"] not in {c["hash"] for c in atual["cadernos"]}:
            atual["cadernos"].append(marca)
            _gravar(base / "banco.json", atual)
        raise NadaNovo(f"NADA NOVO: as {len(repetidas)} questões deste caderno já estão em {nome}")

    dados = {"export": {"arquivo": f"{nome}.html", "titulo": nome, "tipo": tipo, "formato_export": "banco", "n": len(por_id)},
             "questoes": list(por_id.values())}
    _gravar(trab / "questoes.json", dados)
    _gravar(trab / "diagnostico" / "base.json", list(diagnosticos.values()))
    _gravar(trab / "plano.json", _ler(copia / "plano.json") if copia.is_dir() else {"doc_id": registro["doc_id"], "disciplinas": []})
    _gravar(trab / "config.json", _ler(copia / "config.json") if copia.is_dir() else {
        "tipo": tipo, "titulo": TITULOS[tipo], "subtitulo": SUBTITULOS[tipo], "disciplina": disciplina,
        "marca_sub": "", "doc_id": registro["doc_id"]})
    _gravar(trab / "divergencias.json", _ler(copia / "divergencias.json") if copia.is_dir() else [])
    atualizacao = {"resumo": nome, "disciplina": disciplina, "tipo": tipo, "versao_base": registro["versao"],
                   "registro": registro, "caderno": marca, "novas": novas, "reabertas": reabertas, "repetidas": repetidas,
                   "retomadas": list(pendentes), "diagnosticar": diagnosticar, "pendentes": [], "atingidos": [],
                   "notas_vistas": [], "publicada": None}
    atualizacao["lotes"] = _gravar_lotes(trab, dados, diagnosticar, reabertas, diagnosticos)
    _gravar(trab / "atualizacao.json", atualizacao)
    return atualizacao


# --- plano ----------------------------------------------------------------------------------------------------

def _diagnosticos(trab: Path) -> dict[str, dict]:
    """Os da base e, por cima, os desta atualização."""
    arquivos = [trab / "diagnostico" / "base.json", *sorted((trab / "diagnostico").glob("lote-*.json"))]
    return {r["id"]: r for f in arquivos if f.is_file() for r in _ler(f)}


def _plano_da_base(trab: Path) -> dict:
    arquivo = trab / "base" / "plano.json"
    return _ler(arquivo) if arquivo.is_file() else {"disciplinas": []}


def caminhos_do_tec() -> set[str]:
    """Todos os caminhos "Matéria › … › assunto" da árvore do TEC (`referencia/arvore-tec/`)."""
    caminhos = set()
    for arquivo in ARVORE.glob("*.md"):
        pilha = []
        for linha in arquivo.read_text(encoding="utf-8").splitlines() if arquivo.name != "README.md" else ():
            if linha.startswith("# "):
                pilha = [linha[2:]]
            elif no := re.match(r"( *)- (.+) \(\d+\)$", linha):
                pilha = [*pilha[:len(no[1]) // 2 + 1], no[2]]
                caminhos.add(" › ".join(pilha))
    return caminhos


def _parecidos(caminho: str, caminhos: set[str]) -> str:
    """Até três caminhos da mesma matéria (se ela existe) com nome de assunto parecido, para a mensagem de erro."""
    folha = lambda c: c.rpartition(" › ")[2]
    candidatos = sorted(c for c in caminhos if c.startswith(caminho.split(" › ")[0] + " › ")) or sorted(caminhos)
    achados = [c for c in candidatos if folha(caminho).lower() in folha(c).lower()]
    nomes = [] if achados else get_close_matches(folha(caminho), {folha(c) for c in candidatos}, 3)
    return "; ".join((achados or [c for c in candidatos if folha(c) in nomes])[:3])


def _problemas_de_nome(plano: dict, da_base: dict) -> list[str]:
    """Tema e título com os nomes do TEC. O assunto que já está no resumo com o mesmo título não é cobrado de novo:
    o site pode ter mudado o nome depois."""
    antes = {a["id"]: (a.get("tec"), a["titulo"]) for a in assuntos_do(da_base)}
    caminhos, problemas = caminhos_do_tec(), []
    for tema, a in ((t, a) for d in plano["disciplinas"] for t in d["temas"] for a in t["assuntos"]):
        rotulo, tec, titulo = a.get("id") or a.get("titulo", "?"), str(a.get("tec") or "").strip(), str(a.get("titulo") or "").strip()
        if a.get("id") in antes and antes[a["id"]] == (a.get("tec"), a.get("titulo")):
            continue
        if not tec:
            problemas.append(f"{rotulo}: sem tec (o caminho do assunto na árvore do TEC)")
        elif tec.startswith(FORA_DA_ARVORE):
            problemas += [] if tec.removeprefix(FORA_DA_ARVORE).strip() else [f'{rotulo}: "{FORA_DA_ARVORE}": diga qual é o assunto']
        elif tec not in caminhos:
            problemas.append(f'{rotulo}: "{tec}" não está na árvore do TEC; parecidos: {_parecidos(tec, caminhos) or "nenhum"}')
        else:
            _, *niveis = tec.split(" › ")
            nome = niveis[-1]
            aceitos = {nome, re.sub(r"\s*\([^()]*\)", "", nome), nome.split(" - ")[0]}
            if re.match(r"sem classificação|(tópicos|questões|temas|assuntos) mesclad", nome, re.IGNORECASE):
                problemas.append(f'{rotulo}: "{nome}" é nó genérico; use o assunto que o conteúdo indica ou o nível de cima')
            if tema["nome"] not in niveis:
                problemas.append(f'{rotulo}: o tema "{tema["nome"]}" não é um nível do caminho do TEC: {" › ".join(niveis)}')
            if titulo and not any(titulo == n or titulo.startswith(f"{n}: ") for n in aceitos):
                problemas.append(f'{rotulo}: o título começa pelo nome do assunto no TEC ("{min(aceitos, key=len)}"), '
                                 'com ": " antes do recorte, se houver')
    return problemas


def _numerar(plano: dict, usados: set[str]) -> None:
    """Números visíveis pela ordem do documento; id só para o assunto que ainda não tem, sem reaproveitar nenhum."""
    num_tema = 0
    for i, disciplina in enumerate(plano["disciplinas"], 1):
        disciplina["cor"] = (i - 1) % 6 + 1
        for tema in disciplina["temas"]:
            num_tema += 1
            tema["num"] = num_tema
            for n, assunto in enumerate(tema["assuntos"], 1):
                assunto["num"] = f"{num_tema}.{n}"
    usados |= {a["id"] for a in assuntos_do(plano) if a.get("id")}
    for disciplina in plano["disciplinas"]:
        for tema in disciplina["temas"]:
            for assunto in tema["assuntos"]:
                if not assunto.get("id"):
                    n = 1
                    while f"a{tema['num']}-{n}" in usados:
                        n += 1
                    assunto["id"] = f"a{tema['num']}-{n}"
                    usados.add(assunto["id"])


def _agrupar(atingidos: list[dict]) -> None:
    """Dá grupo só a quem não tem, para não trocar o fragmento de quem já foi escrito."""
    proximo = max((a.get("grupo") or 0 for a in atingidos), default=0) + 1
    atual, itens = [], 0
    for assunto in (a for a in atingidos if not a.get("grupo")):
        if atual and (len(atual) == MAX_ASSUNTOS_POR_GRUPO or itens + assunto["itens"] > MAX_ITENS_POR_GRUPO):
            proximo, atual, itens = proximo + 1, [], 0
        assunto["grupo"] = proximo
        atual.append(assunto)
        itens += assunto["itens"]


def _problemas_do_plano(plano: dict, questoes: dict, diagnosticos: dict, config: dict) -> list[str]:
    problemas, ids = [], [a.get("id") for a in assuntos_do(plano) if a.get("id")]
    problemas += [f"{i}: id repetido no plano" for i in sorted({i for i in ids if ids.count(i) > 1})]
    citadas = set()
    for a in assuntos_do(plano):
        rotulo = a.get("id") or a.get("titulo", "?")
        for campo in ("titulo", "resumo"):
            problemas += [] if str(a.get(campo) or "").strip() else [f"{rotulo}: sem {campo}"]
        lista = a.get("itens_lista") or []
        if not lista:
            problemas.append(f"{rotulo}: sem itens_lista")
        if len(lista) > MAX_ITENS_POR_BLOCO:
            problemas.append(f"{rotulo}: {len(lista)} itens (máximo {MAX_ITENS_POR_BLOCO}): una os que pegam o mesmo ponto "
                             "ou divida em dois assuntos")
        for item in lista:
            if not item.get("q") or not str(item.get("texto") or "").strip():
                problemas.append(f"{rotulo}: item sem q ou sem texto: {item}")
            citadas |= set(item.get("q") or [])
    problemas += [f"{q}: questão fora do plano" for q in questoes if q not in citadas]
    problemas += [f"{q}: id que não existe" for q in sorted(citadas - set(questoes))]
    problemas += [f"{q}: sem diagnóstico" for q in questoes if q not in diagnosticos]
    if not str(config.get("marca_sub") or "").strip():
        problemas.append("config.json: marca_sub vazio (três palavras-chave separadas por ' · ')")
    return problemas


def _mudancas_proibidas(plano: dict, da_base: dict) -> list[str]:
    """O que uma atualização não pode fazer com os assuntos que já estão no resumo."""
    temas = lambda p: {a["id"]: t["nome"] for d in p["disciplinas"] for t in d["temas"] for a in t["assuntos"] if a.get("id")}
    antes, agora = temas(da_base), temas(plano)
    problemas = [f"{i}: o assunto está no resumo e sumiu do plano (juntar assuntos ainda não existe)" for i in antes if i not in agora]
    problemas += [f'{i}: o tema era "{antes[i]}" e virou "{agora[i]}"; mantenha o antigo' for i in antes if agora.get(i, antes[i]) != antes[i]]
    titulos = [" ".join(_palavras(str(a.get("titulo") or ""))) for a in assuntos_do(plano)]
    problemas += [f'dois assuntos com o título "{t}": junte as questões num só' for t in sorted({t for t in titulos if t and titulos.count(t) > 1})]
    return problemas


def _plano_md(plano: dict, config: dict, reabertas: dict[str, str], na_base: set[str]) -> str:
    assuntos = assuntos_do(plano)
    linhas = [f"# Plano · {config['titulo']} · {config['disciplina']}",
              f"{len(assuntos)} assuntos; {sum(1 for a in assuntos if a['grupo'])} nesta atualização", "", "## Temas e assuntos"]
    for disciplina in plano["disciplinas"]:
        for tema in disciplina["temas"]:
            linhas += [f"### {tema['num']} · {tema['nome']}", "| Assunto | Itens | Situação |", "|---|---|---|"]
            linhas += [f"| {a['num']} {a['titulo']} ({a['id']}) | {a['itens']} | "
                       f"{'intacto' if not a['grupo'] else 'melhorar' if a['id'] in na_base else 'novo'} |" for a in tema["assuntos"]]
    linhas += ["", "## Grupos"]
    for grupo in sorted({a["grupo"] for a in assuntos if a["grupo"]}):
        linhas.append(f"### Grupo {grupo}")
        for a in (a for a in assuntos if a["grupo"] == grupo):
            n = a["itens"]
            situacao = f"MELHORAR: o bloco atual está em anterior\\{a['id']}.html" if a["id"] in na_base else "NOVO"
            linhas.append(f"- {a['id']} · {a['num']} {a['titulo']} · {n} {'item' if n == 1 else 'itens'} · {situacao}")
            for k, item in enumerate(a["itens_lista"], 1):
                motivos = "; ".join(f"{q}: {reabertas[q]}" for q in item["q"] if q in reabertas)
                linhas.append(f"  {k}. data-q=\"{' '.join(item['q'])}\" — {item['texto']}"
                              + (f" — REFORÇAR ({motivos})" if motivos else ""))
    return "\n".join(linhas) + "\n"


def conferir_plano(trab: Path) -> dict:
    """Completa e confere o `plano.json`, descobre os assuntos atingidos e prepara os arquivos dos agentes."""
    atualizacao, plano, config = _ler(trab / "atualizacao.json"), _ler(trab / "plano.json"), _ler(trab / "config.json")
    questoes = {q["id"]: q for q in _ler(trab / "questoes.json")["questoes"]}
    diagnosticos, anterior = _diagnosticos(trab), {a["id"]: a for a in assuntos_do(_plano_da_base(trab))}
    problemas = _problemas_do_plano(plano, questoes, diagnosticos, config)
    problemas += _mudancas_proibidas(plano, _plano_da_base(trab))
    problemas += _problemas_de_nome(plano, _plano_da_base(trab))
    if problemas:
        raise BancoError("\n".join(problemas))
    _numerar(plano, set(atualizacao["registro"]["ids_de_assunto"]))
    pendentes = {p["questao"]["id"] for p in atualizacao["pendentes"]}
    reabertas = {r["id"]: r["motivo"] for r in atualizacao["reabertas"] if r["id"] not in pendentes}
    mexidas = ({*atualizacao["novas"], *atualizacao["diagnosticar"], *atualizacao["retomadas"]} - pendentes) | set(reabertas)
    atingidos = []
    for a in assuntos_do(plano):
        a["itens"] = len(a["itens_lista"])
        a["peso"] = min(a["itens"], 3)
        a["questoes"] = list(dict.fromkeys(q for item in a["itens_lista"] for q in item["q"]))
        velho = anterior.get(a["id"])
        if (velho is None or velho["itens_lista"] != a["itens_lista"] or velho["titulo"] != a["titulo"]
                or velho["resumo"] != a["resumo"]
                or mexidas & set(a["questoes"])):
            atingidos.append(a)
        else:
            a["grupo"] = 0
    _agrupar(atingidos)

    fragmentos, base = trab / "fragmentos", trab / "base"
    fragmentos.mkdir(exist_ok=True)
    intactos = {a["id"] for a in assuntos_do(plano) if not a["grupo"]}
    for velho in fragmentos.glob("intacto-*.html"):
        if velho.stem.removeprefix("intacto-") not in intactos:
            velho.unlink()
    for id_ in intactos:  # o que já está lá fica: pode ter sido retocado
        if not (fragmentos / f"intacto-{id_}.html").exists():
            shutil.copyfile(base / "blocos" / f"{id_}.html", fragmentos / f"intacto-{id_}.html")
    for pasta, padrao in (("diagnostico", "grupo-*.json"), ("entrada", "grupo-*.json"), ("anterior", "*.html")):
        for velho in (trab / pasta).glob(padrao):
            velho.unlink()
    (trab / "anterior").mkdir(exist_ok=True)
    antigos = {r["id"]: r for r in _ler(base / "diagnostico.json")} if base.is_dir() else {}
    temas = {a["id"]: t["nome"] for d in plano["disciplinas"] for t in d["temas"] for a in t["assuntos"]}
    for a in atingidos:
        if a["id"] in anterior:
            shutil.copyfile(base / "blocos" / f"{a['id']}.html", trab / "anterior" / f"{a['id']}.html")
    for grupo in sorted({a["grupo"] for a in atingidos}):
        registros = []
        for a in (a for a in atingidos if a["grupo"] == grupo):
            for q in a["questoes"]:
                registro = {**diagnosticos[q], "tema": temas[a["id"]], "assunto": a["titulo"], "assunto_id": a["id"]}
                if q in reabertas:
                    registro |= {"reaberta": reabertas[q], "diagnostico_anterior": antigos.get(q)}
                registros.append(registro)
        _gravar(trab / "diagnostico" / f"grupo-{grupo}.json", registros)
        do_grupo = {r["id"] for r in registros}
        _gravar(trab / "entrada" / f"grupo-{grupo}.json", [q for q in questoes.values() if q["id"] in do_grupo])
    _gravar(trab / "plano.json", plano)
    (trab / "plano.md").write_text(_plano_md(plano, config, reabertas, set(anterior)), encoding="utf-8")
    atualizacao["atingidos"] = [a["id"] for a in atingidos]
    _gravar(trab / "atualizacao.json", atualizacao)
    return plano


# --- notas corrigidas (anexo de divergências) -----------------------------------------------------------------------

def _arquivo_da_nota(onde: str, dir_skill: Path) -> Path | None:
    """O arquivo citado em "apelido · caminho dentro da pasta"; `None` se não é de pasta fixa."""
    for pasta in _ler(dir_skill / "pastas-fixas.json"):
        if onde.startswith(pasta["apelido"] + " · "):
            return Path(pasta["caminho"], onde.removeprefix(pasta["apelido"] + " · "))
    return None


def notas_mudadas(trab: Path, dir_skill: Path = DIR_SKILL) -> list[tuple[dict, str]]:
    """Divergências de assuntos intactos cujo arquivo mudou ou sumiu depois do registro."""
    atualizacao, saida = _ler(trab / "atualizacao.json"), []
    for d in _ler(trab / "divergencias.json"):
        arquivo = _arquivo_da_nota(d["onde"], dir_skill)
        if d["assunto"] in atualizacao["atingidos"] or arquivo is None or not d.get("visto_em"):
            continue
        if arquivo.is_file():
            if datetime.fromtimestamp(arquivo.stat().st_mtime) > datetime.fromisoformat(d["visto_em"]):
                saida.append((d, "MUDOU"))
        elif d.get("tinha_arquivo"):
            saida.append((d, "SUMIU"))
    atualizacao["notas_vistas"] = [[d["onde"], d["diz"]] for d, _ in saida]
    _gravar(trab / "atualizacao.json", atualizacao)
    return saida


# --- reverter -------------------------------------------------------------------------------------------------------

def _tirar_bloco(trab: Path, id_: str) -> None:
    for arquivo in (trab / "fragmentos").glob("*.html"):
        blocos = montar.separar_blocos(arquivo.read_text(encoding="utf-8"))
        if id_ in blocos:
            del blocos[id_]
            if blocos:
                arquivo.write_text("\n\n".join(blocos.values()) + "\n", encoding="utf-8")
            else:
                arquivo.unlink()


def reverter(trab: Path, ids: list[str], motivo: str) -> list[str]:
    """Volta os assuntos à versão da base (ou os tira, se são novos) e deixa pendentes as questões que os mexeram.
    Devolve os ids das questões pendentes."""
    atualizacao, plano = _ler(trab / "atualizacao.json"), _ler(trab / "plano.json")
    base, alvo = trab / "base", set(ids)
    atuais, antes = {a["id"]: a for a in assuntos_do(plano)}, {a["id"]: a for a in assuntos_do(_plano_da_base(trab))}
    estranhos = sorted(alvo - set(atualizacao["atingidos"]))
    if estranhos:
        raise BancoError(f"não são assuntos atingidos nesta atualização: {', '.join(estranhos)}")
    # uma questão antiga não pode sumir do documento nem ficar em dois assuntos por causa da volta
    ficam = {q: i for i, a in atuais.items() if i not in alvo for q in a["questoes"]}
    voltam = {q for i in alvo & set(antes) for q in antes[i]["questoes"]}
    antigas = {q: i for i, a in antes.items() for q in a["questoes"]}
    junto = {ficam[q] for q in voltam & set(ficam) if ficam[q] not in antes or q not in antes[ficam[q]]["questoes"]}
    junto |= {antigas[q] for i in alvo for q in atuais[i]["questoes"] if q in antigas and q not in voltam and q not in ficam}
    # a reaberta volta à versão antiga: todo assunto que a usa tem de voltar com ela
    reabertas = {r["id"]: r["motivo"] for r in atualizacao["reabertas"]}
    mexidas = {q for i in alvo for q in atuais[i]["questoes"] if q in reabertas and q in antigas}
    junto |= {i for i, a in atuais.items() if i not in alvo and mexidas & set(a["questoes"])}
    if junto:
        raise BancoError(f"as questões mudaram de assunto; reverta junto: {', '.join(sorted(alvo | junto))}")

    questoes = {q["id"]: q for q in _ler(trab / "questoes.json")["questoes"]}
    diagnosticos = _diagnosticos(trab)
    antigas_q = {q["id"]: q for q in _ler(base / "questoes.json")["questoes"]} if base.is_dir() else {}
    antigos_d = {r["id"]: r for r in _ler(base / "diagnostico.json")} if base.is_dir() else {}
    saem = [q for q in dict.fromkeys(q for i in ids for q in atuais[i]["questoes"])
            if q not in ficam and (q not in antigas_q or q in reabertas)]
    for q in saem:
        guardadas = trab / "pendentes" / IMAGENS
        guardadas.mkdir(parents=True, exist_ok=True)
        for imagem in (trab / IMAGENS).glob(f"{q}-*"):
            shutil.move(imagem, guardadas / imagem.name)
        for imagem in (base / "imagens").glob(f"{q}-*"):
            shutil.copyfile(imagem, trab / IMAGENS / imagem.name)
        atualizacao["pendentes"].append({"questao": questoes.pop(q), "diagnostico": diagnosticos[q],
                                         "assunto": next(atuais[i]["titulo"] for i in ids if q in atuais[i]["questoes"]),
                                         "motivo": motivo, "reaberta": reabertas.get(q), "data": _agora()})
        if q in antigas_q:
            questoes[q] = antigas_q[q]
    for arquivo in (trab / "diagnostico").glob("lote-*.json"):
        _gravar(arquivo, [r for r in _ler(arquivo) if r["id"] not in saem])
    da_base = {r["id"]: r for r in _ler(trab / "diagnostico" / "base.json") if r["id"] not in saem}
    _gravar(trab / "diagnostico" / "base.json", [*da_base.values(), *(antigos_d[q] for q in saem if q in antigos_d)])

    for disciplina in plano["disciplinas"]:
        for tema in disciplina["temas"]:
            tema["assuntos"] = [{**antes[a["id"]]} if a["id"] in alvo else a
                                for a in tema["assuntos"] if a["id"] not in alvo or a["id"] in antes]
        disciplina["temas"] = [t for t in disciplina["temas"] if t["assuntos"]]
    plano["disciplinas"] = [d for d in plano["disciplinas"] if d["temas"]]
    velhas = _ler(base / "divergencias.json") if base.is_dir() else []
    _gravar(trab / "divergencias.json", [d for d in _ler(trab / "divergencias.json") if d["assunto"] not in alvo]
            + [d for d in velhas if d["assunto"] in alvo])
    for id_ in ids:
        _tirar_bloco(trab, id_)
        (trab / "dossies" / f"{id_}.md").unlink(missing_ok=True)
        if (base / "dossies" / f"{id_}.md").is_file():
            shutil.copyfile(base / "dossies" / f"{id_}.md", trab / "dossies" / f"{id_}.md")
    dados = _ler(trab / "questoes.json")
    dados["questoes"], dados["export"]["n"] = list(questoes.values()), len(questoes)
    _gravar(trab / "questoes.json", dados)
    _gravar(trab / "plano.json", plano)
    _gravar(trab / "atualizacao.json", atualizacao)
    conferir_plano(trab)
    return saem


# --- publicar -------------------------------------------------------------------------------------------------------

def _conferir_publicacao(trab: Path, retocados: list[str]) -> tuple[dict, dict[str, str]]:
    """Tudo o que precisa valer antes de tocar no banco. Devolve o plano e os blocos."""
    atualizacao, resumo = _ler(trab / "atualizacao.json"), trab / "resumo.html"
    if atualizacao["publicada"]:
        raise BancoError(f"esta atualização já foi publicada em {atualizacao['publicada']}")
    plano = conferir_plano(trab)
    if not plano["disciplinas"]:
        raise BancoError("nenhum assunto para publicar")
    antes = resumo.read_bytes() if resumo.is_file() else b""
    montar.montar(trab, DIR_SKILL)
    if resumo.read_bytes() != antes:
        raise BancoError("o resumo.html não era o dos fragmentos atuais; foi remontado: rode o verificar.py de novo")
    laudo = trab / "_verif" / "resultado.json"
    laudo = _ler(laudo) if laudo.is_file() else {}
    if laudo.get("sha256") != hashlib.sha256(antes).hexdigest():
        raise BancoError("este resumo.html não passou pelo verificar.py")
    if laudo["falhas"]:
        raise BancoError(f"o verificar.py apontou {laudo['falhas']} falha(s)")
    blocos = {}
    for arquivo in sorted((trab / "fragmentos").glob("*.html")):
        blocos |= montar.separar_blocos(arquivo.read_text(encoding="utf-8"))
    intactos = [a["id"] for a in assuntos_do(plano) if not a["grupo"]]
    problemas = [f"{i}: não é assunto intacto; retoque é só neles" for i in retocados if i not in intactos]
    for id_ in intactos:
        velho = montar.separar_blocos((trab / "base" / "blocos" / f"{id_}.html").read_text(encoding="utf-8"))[id_]
        if blocos[id_] == velho:
            continue
        if id_ not in retocados:
            problemas.append(f"{id_}: assunto não atingido com o bloco alterado (retoque: --retocado {id_})")
        elif SequenceMatcher(None, velho, blocos[id_], autojunk=False).ratio() < SEMELHANCA_DO_RETOQUE:
            problemas.append(f"{id_}: a mudança é grande demais para um retoque")
    if problemas:
        raise BancoError("\n".join(problemas))
    return plano, blocos


def _montar_base(trab: Path, destino: Path, registro: dict, plano: dict, blocos: dict[str, str], atualizacao: dict) -> None:
    """A base nova do resumo, completa, em `destino`."""
    agora = _agora()
    ids = {a["id"] for a in assuntos_do(plano)}
    pendentes = {p["questao"]["id"] for p in atualizacao["pendentes"]}
    novas = [q for q in atualizacao["novas"] if q not in pendentes]
    registro |= {"versao": registro["versao"] + 1, "proximo": atualizacao["registro"]["proximo"],
                 "ids_de_assunto": sorted(set(registro["ids_de_assunto"]) | ids),
                 "pendentes": atualizacao["pendentes"],
                 "conferido_em": {i: agora if i in atualizacao["atingidos"] else registro["conferido_em"].get(i, agora) for i in sorted(ids)}}
    registro["cadernos"].append(atualizacao["caderno"])
    registro["atualizacoes"].append({"data": agora, "caderno": atualizacao["caderno"]["titulo"], "novas": novas,
                                     "reabertas": [r["id"] for r in atualizacao["reabertas"] if r["id"] not in pendentes],
                                     "atingidos": atualizacao["atingidos"], "execucao": trab.resolve().name})
    questoes = _ler(trab / "questoes.json")
    existentes = {q["id"] for q in questoes["questoes"]}
    vistas = {tuple(n) for n in atualizacao["notas_vistas"]}
    divergencias = []
    for d in _ler(trab / "divergencias.json"):
        if not d.get("visto_em") or (d["onde"], d["diz"]) in vistas or d["assunto"] in atualizacao["atingidos"]:
            arquivo = _arquivo_da_nota(d["onde"], DIR_SKILL)
            d = {**d, "visto_em": agora, "tinha_arquivo": bool(arquivo and arquivo.is_file())}
        divergencias.append(d)
    _gravar(destino / "banco.json", registro)
    _gravar(destino / "questoes.json", questoes)
    _gravar(destino / "diagnostico.json", [r for i, r in _diagnosticos(trab).items() if i in existentes])
    for assunto in assuntos_do(plano):
        assunto["grupo"] = 0
    _gravar(destino / "plano.json", plano)
    _gravar(destino / "config.json", _ler(trab / "config.json"))
    _gravar(destino / "divergencias.json", divergencias)
    (destino / "blocos").mkdir()
    for id_, html in blocos.items():
        (destino / "blocos" / f"{id_}.html").write_text(html + "\n", encoding="utf-8")
    (destino / "dossies").mkdir()
    for id_ in ids:
        if (trab / "dossies" / f"{id_}.md").is_file():
            shutil.copyfile(trab / "dossies" / f"{id_}.md", destino / "dossies" / f"{id_}.md")
    (destino / "imagens").mkdir()
    for imagem in (trab / IMAGENS).glob("*"):
        if imagem.is_file() and imagem.name.split("-")[0] in existentes:
            shutil.copyfile(imagem, destino / "imagens" / imagem.name)
    _copiar_pasta(trab / "pendentes", destino / "pendentes")


def _trocar(banco: Path, nome: str, novo: Path, html_novo: Path, html: Path) -> None:
    """Guarda a versão atual e põe a nova no lugar. O diário `_troca.json` permite desfazer uma queda no meio."""
    raiz = banco / "_base"
    base = raiz / nome
    carimbo = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    versao = raiz / "_versoes" / nome / carimbo
    versao.mkdir(parents=True)
    if base.is_dir() and html.is_file():
        shutil.copyfile(html, versao / html.name)
    diario = raiz / "_troca.json"
    _gravar(diario, {"nome": nome, "versao": str(versao.relative_to(raiz)), "html": str(html.relative_to(banco)),
                     "tinha_base": base.is_dir()})
    try:
        if base.is_dir():
            os.rename(base, versao / "base")
        os.rename(novo, base)
        html.parent.mkdir(parents=True, exist_ok=True)
        provisorio = html.with_name(html.name + ".novo")
        shutil.copyfile(html_novo, provisorio)
        os.replace(provisorio, html)
    except BaseException:
        desfazer_troca_interrompida(banco)
        raise
    diario.unlink()
    if not any(versao.iterdir()):
        versao.rmdir()  # primeira publicação: não havia versão anterior


def desfazer_troca_interrompida(banco: Path) -> str | None:
    """Se uma publicação parou no meio, volta à versão anterior. Devolve o nome do resumo restaurado."""
    raiz = banco / "_base"
    diario = raiz / "_troca.json"
    if not diario.is_file():
        return None
    troca = _ler(diario)
    base, versao, html = raiz / troca["nome"], raiz / troca["versao"], banco / troca["html"]
    if troca["tinha_base"]:
        if (versao / "base").is_dir():
            if base.is_dir():
                shutil.rmtree(base)
            os.rename(versao / "base", base)
        if (versao / html.name).is_file():
            shutil.copyfile(versao / html.name, html)
    else:
        shutil.rmtree(base, ignore_errors=True)
        html.unlink(missing_ok=True)
    html.with_name(html.name + ".novo").unlink(missing_ok=True)
    shutil.rmtree(versao, ignore_errors=True)
    diario.unlink()
    print(f"AVISO: a última publicação de {troca['nome']} parou no meio; a versão anterior foi restaurada")
    return troca["nome"]


def _podar_versoes(pasta: Path) -> None:
    versoes = sorted(p for p in pasta.glob("*") if p.is_dir() and re.fullmatch(r"\d{8}-\d{6}-\d{6}", p.name))
    for velha in versoes[:-VERSOES_GUARDADAS]:
        shutil.rmtree(velha, ignore_errors=True)    # arquivo em uso: sai na próxima


def copiar_para_o_drive(banco: Path, copia: Path, nome: str, html: Path) -> str | None:
    """Espelha o HTML e a base deste resumo na cópia de segurança. Devolve o aviso, se não deu."""
    if not copia.parent.is_dir():
        return f"a cópia de segurança não foi feita: {copia.parent} não está acessível"
    destino = copia / "_base" / nome
    provisorio = destino.with_name(nome + ".novo")
    try:
        shutil.rmtree(provisorio, ignore_errors=True)
        shutil.copytree(banco / "_base" / nome, provisorio)
        if destino.is_dir():
            shutil.rmtree(destino)
        os.rename(provisorio, destino)
        alvo = copia / html.relative_to(banco)
        alvo.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(html, alvo)
    except OSError as erro:
        return f"a cópia de segurança não terminou: {erro}"
    return None


def publicar(trab: Path, config: dict, retocados: list[str] | None = None) -> dict:
    """Confere e troca a versão do resumo no banco. Devolve `html`, `aviso` e a atualização."""
    banco = config["banco"]
    desfazer_troca_interrompida(banco)
    atualizacao = _ler(trab / "atualizacao.json")
    nome = atualizacao["resumo"]
    base, html = banco / "_base" / nome, banco / atualizacao["disciplina"] / f"{nome}.html"
    registro = _ler(base / "banco.json") if base.is_dir() else {**atualizacao["registro"], "versao": 0, "cadernos": []}
    feitas = registro["atualizacoes"]
    if not atualizacao["publicada"] and base.is_dir() and feitas and feitas[-1].get("execucao") == trab.resolve().name:
        # a troca terminou, mas a execução parou antes de anotar: só falta a cópia
        atualizacao["publicada"] = feitas[-1]["data"]
        _gravar(trab / "atualizacao.json", atualizacao)
        return {"html": html, "aviso": copiar_para_o_drive(banco, config["copia"], nome, html), "atualizacao": atualizacao}
    if registro["versao"] != atualizacao["versao_base"]:
        raise BancoError(f"o banco mudou desde que esta atualização foi aberta (versão {atualizacao['versao_base']} → "
                         f"{registro['versao']}): abra uma atualização nova com o mesmo caderno")
    if not base.is_dir() and html.exists():
        raise BancoError(f"já existe um arquivo que não é do banco em {html}; mova-o antes")
    plano, blocos = _conferir_publicacao(trab, retocados or [])
    atualizacao = _ler(trab / "atualizacao.json")
    novo = banco / "_base" / f"_novo-{nome}"
    shutil.rmtree(novo, ignore_errors=True)
    novo.mkdir(parents=True)
    _montar_base(trab, novo, registro, plano, blocos, atualizacao)
    _trocar(banco, nome, novo, trab / "resumo.html", html)
    atualizacao["publicada"] = _agora()
    _gravar(trab / "atualizacao.json", atualizacao)
    _podar_versoes(banco / "_base" / "_versoes" / nome)
    return {"html": html, "aviso": copiar_para_o_drive(banco, config["copia"], nome, html), "atualizacao": atualizacao}


# --- linha de comando ----------------------------------------------------------------------------------------------------

def atualizacoes_abertas() -> list[Path]:
    """Os `atualizacao.json` de execuções começadas e não publicadas, na pasta temporária da skill."""
    return [a for a in sorted(Path(tempfile.gettempdir(), "resumo-questoes-erradas").glob("*/atualizacao.json"))
            if not _ler(a)["publicada"]]


def _cmd_listar(args, config: dict) -> None:
    usos = usos_dos_cadernos(config["banco"])
    grupos = cadernos_da_pasta(config["cadernos"])
    for grupo in grupos:
        usado = usos.get(hash_do_caderno(grupo))
        partes = f" (+ {len(grupo) - 1} parte(s))" if len(grupo) > 1 else ""
        print(f"{'já usado em ' + ', '.join(usado) if usado else 'NOVO'} | {grupo[0]}{partes}")
    print(f"{len(grupos)} caderno(s) em {config['cadernos']}")
    for aberta in atualizacoes_abertas():
        print(f"EM ABERTO: {_ler(aberta)['resumo']} | {aberta.parent}")
    print("disciplinas no banco:", ", ".join(disciplinas_do_banco(config["banco"])) or "nenhuma")


def _cmd_abrir(args, config: dict) -> None:
    a = abrir(args.trab, args.disciplina, args.tipo, args.arquivos, config, args.nova)
    print(f"{a['resumo']}: {'resumo novo' if a['versao_base'] == 0 else 'versão ' + str(a['versao_base'])}")
    print("novas:", ", ".join(a["novas"]) or "nenhuma")
    for r in a["reabertas"]:
        print(f"reaberta: {r['id']} — {r['motivo']}")
    print("já no resumo:", ", ".join(a["repetidas"]) or "nenhuma")
    print("pendentes retomadas:", ", ".join(a["retomadas"]) or "nenhuma")
    for i, lote in enumerate(a["lotes"], 1):
        print(f"lote {i}: {', '.join(lote)}")


def _cmd_plano(args, config: dict) -> None:
    plano = conferir_plano(args.trab)
    grupos: dict[int, list[str]] = {}
    for a in assuntos_do(plano):
        grupos.setdefault(a["grupo"], []).append(a["id"])
    for grupo in sorted(g for g in grupos if g):
        print(f"grupo {grupo}: {', '.join(grupos[grupo])}")
    print(f"intactos: {len(grupos.get(0, []))}")


def _cmd_notas(args, config: dict) -> None:
    mudadas = notas_mudadas(args.trab)
    for d, situacao in mudadas:
        print(f"{situacao}: {d['assunto']} | {d['onde']} | {d['diz']} → {d['vale']}")
    print(f"{len(mudadas)} nota(s) a conferir")


def _cmd_reverter(args, config: dict) -> None:
    saem = reverter(args.trab, args.ids, args.motivo)
    print(f"revertidos: {', '.join(args.ids)}; questões pendentes: {', '.join(saem) or 'nenhuma'}. Remonte e verifique.")


def _cmd_publicar(args, config: dict) -> None:
    r = publicar(args.trab, config, args.retocado)
    print(f"publicado: {r['html']}")
    pendentes = [p["questao"]["id"] for p in r["atualizacao"]["pendentes"]]
    print("pendentes para a próxima atualização:", ", ".join(pendentes) or "nenhuma")
    print(f"AVISO: {r['aviso']}" if r["aviso"] else f"cópia de segurança em {config['copia']}")


def main(argv: list[str] | None = None) -> int:
    """Saída: 0 ok; 1 erro (`ERRO: …`); 3 nada novo no caderno."""
    ap = argparse.ArgumentParser(description="Banco de resumos por disciplina.")
    ap.add_argument("--config", type=Path)
    sub = ap.add_subparsers(dest="comando", required=True)
    sub.add_parser("listar").set_defaults(rodar=_cmd_listar)
    p = sub.add_parser("abrir")
    p.add_argument("trab", type=Path)
    p.add_argument("disciplina")
    p.add_argument("tipo", choices=TIPOS)
    p.add_argument("arquivos", type=Path, nargs="+")
    p.add_argument("--nova", action="store_true", help="a disciplina é outra, apesar do nome parecido")
    p.set_defaults(rodar=_cmd_abrir)
    for nome, funcao in (("plano", _cmd_plano), ("notas", _cmd_notas)):
        p = sub.add_parser(nome)
        p.add_argument("trab", type=Path)
        p.set_defaults(rodar=funcao)
    p = sub.add_parser("reverter")
    p.add_argument("trab", type=Path)
    p.add_argument("ids", nargs="+")
    p.add_argument("--motivo", required=True)
    p.set_defaults(rodar=_cmd_reverter)
    p = sub.add_parser("publicar")
    p.add_argument("trab", type=Path)
    p.add_argument("--retocado", nargs="+", default=[])
    p.set_defaults(rodar=_cmd_publicar)
    args = ap.parse_args(argv)
    try:
        args.rodar(args, ler_config(args.config))
    except NadaNovo as aviso:
        print(aviso)
        return 3
    except (BancoError, ValueError, OSError) as erro:  # MontagemError e JSON ilegível são ValueError
        print(f"ERRO: {erro}")
        return 1
    except KeyError as erro:
        print(f"ERRO: campo ausente: {erro}")
        return 1
    return 0


if __name__ == "__main__":
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8")
    sys.exit(main())
