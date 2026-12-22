"""Estudante: prepara o que um agente lê e resolve só pelo resumo, antes do revisor (Etapa 5.5 do SKILL.md).

    python aluno.py preparar <DIR_TRABALHO> [--reteste <id>…]
    python aluno.py corrigir <DIR_TRABALHO> [--reteste]

Quem está em teste é o resumo. Por isso o estudante trabalha numa pasta à parte (`estudante-<aleatório>`, ao lado do
diretório de trabalho), que só tem o que ele pode ver; o endereço dela fica em `aluno\\pasta.txt`.

`preparar` grava na pasta do estudante:
- `resumo.md`: os blocos dos temas atingidos nesta atualização (assunto com `grupo` diferente de 0 no plano), sem os
  cartões "Onde você errou" e sem os riscados, que entregam a resposta;
- `prova-1.md`, `prova-2.md`…: todas as questões, antigas e novas, dos assuntos atingidos, só com enunciado e
  alternativas (nunca gabarito, comentário ou resposta do aluno), em até `QUESTOES_POR_PROVA` por prova, equilibradas;
- `imagens\\`: as imagens que os enunciados citam.
E em `<DIR_TRABALHO>\\aluno\\`:
- `provas.json`: `{"1": ["E2", "E3"], "2": […]}`, os ids de cada prova (o `corrigir` lê daqui, nunca do `.md`);
- `fora.json`: `[{"id": "E7", "motivo": "…"}]`, as questões que ficam fora da prova e da nota.
Preparar de novo começa outra pasta e apaga a anterior, com as respostas e o resultado dela.

`corrigir` lê `respostas-K.json` de cada prova do `provas.json` cujo `prova-K.md` ainda existe (a prova desistida,
apagada, não conta), confere cada resposta (certa, com o trecho citado existindo mesmo no `resumo.md`) e grava
`aluno\\falhas.json` e `aluno\\acertos.json`; `falhas_do_lote` e `acertos_do_lote` devolvem o texto do prompt do revisor.

O reteste repete só as questões dadas, com o resumo corrigido, e guarda tudo em `aluno\\reteste\\`.

Imagens. No Markdown, a referência `![…](imagens/NOME)` fica no texto do campo (enunciado, alternativa ou
comentário) e `imagens_locais` lista os arquivos na ordem da primeira aparição de cada NOME no texto da questão,
que é a ordem do arquivo: enunciado, alternativas, comentário (conferido com a amostra sintética, onde a
imagem do comentário da E1 é a única da questão). Por isso o NOME do k-ésimo lugar da ordem é o k-ésimo arquivo de
`imagens_locais`; se as contagens não casam (o `extrair_tec.py` pulou um arquivo ausente), a ordem não é confiável
e a questão fica fora quando o enunciado ou uma alternativa cita imagem local (se só o comentário cita, ela fica,
sem imagem). Só entra na prova a imagem que o enunciado ou uma alternativa cita: a do comentário costuma
trazer a resolução. `[imagem omitida: …](url)` entra pelo arquivo que o diagnóstico baixou para aquela URL.
"""
from __future__ import annotations

import json
import math
import re
import secrets
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from bs4 import BeautifulSoup, NavigableString, Tag  # noqa: E402
from bs4.element import PreformattedString  # noqa: E402
from extrair_tec import _IMAGEM_LOCAL, _IMAGEM_OMITIDA  # noqa: E402

QUESTOES_POR_PROVA = 40

MOTIVO_REGRA_MUDOU = "regra mudou: o resumo ensina a regra atual"
MOTIVO_SEM_GABARITO = "gabarito nulo ou anulada"
MOTIVO_IMAGEM_SEM_ORIGEM = "imagem sem origem conhecida"
MOTIVO_IMAGEM_INDISPONIVEL = "imagem do enunciado indisponível"
MOTIVO_ME_SEM_ALTERNATIVAS = "múltipla escolha sem alternativas para escolher"

SUPORTES = ("sim", "nao")
SEM_FALHAS = "nenhuma"
SEM_ALUNO = "nenhuma (o estudante não rodou)"

NAO_DECIDE = "o resumo não decide"
ERRADA = "resposta errada"
SEM_TRECHO = "resposta sem trecho do resumo"
TRECHO_INEXISTENTE = "o trecho citado não existe no resumo ou é curto demais"

# Referência de imagem no texto: grupo 1 = nome do arquivo salvo; grupo 2 = URL da imagem omitida.
_REFERENCIA = re.compile(f"{_IMAGEM_LOCAL.pattern}|\\[?{_IMAGEM_OMITIDA.pattern}")
_PECAS_DE_BLOCO = {"p", "ul", "ol", "table", "div", "h2", "h3", "h4", "details"}
_PECAS_DA_CELULA = {"p", "ul", "ol", "li", "div"}
# O que entregaria o item, tirado da sopa inteira antes de percorrer (esteja onde estiver: li, td, article…).
_FORA_DO_RESUMO = ".erro-card, s.trocado"


# --- resumo.html → resumo.md -------------------------------------------------------------------

def _inline(no: Tag | NavigableString) -> str:
    """O texto de um elemento, com o `.certo` sem os parênteses de fora (o riscado já saiu da sopa)."""
    if isinstance(no, PreformattedString):    # comentário HTML, CDATA…: nunca vai para o aluno
        return ""
    if isinstance(no, NavigableString):
        return str(no)
    if no.name == "br":
        return " "
    classes = set(no.get("class", []))
    texto = "".join(_inline(f) for f in no.children)
    if "certo" in classes:
        texto = re.sub(r"^\s*\((.*)\)\s*$", r"\1", texto, flags=re.DOTALL)
    if no.name in ("strong", "b") and texto.strip():
        return f"**{texto.strip()}**"
    if no.name == "code" and texto.strip():
        return f"`{texto.strip()}`"
    if no.name in ("sup", "sub") and texto.strip():
        marca, miolo = ("^" if no.name == "sup" else "_"), texto.strip()
        return f"{marca}{miolo}" if len(miolo) == 1 else f"{marca}({miolo})"
    return texto


def _limpo(no: Tag | NavigableString) -> str:
    return " ".join(_inline(no).split())


def _lista(lista: Tag, nivel: int = 0) -> list[str]:
    linhas = []
    for item in lista.find_all("li", recursive=False):
        texto = " ".join("".join(_inline(f) for f in item.children if f.name not in ("ul", "ol")).split())
        linhas.append(f"{'  ' * nivel}- {texto}")
        for aninhada in item.find_all(["ul", "ol"], recursive=False):
            linhas.extend(_lista(aninhada, nivel + 1))
    return linhas


def _tabela(tabela: Tag) -> str:
    linhas = []
    legenda = tabela.find("caption")
    if legenda:
        linhas.append(f"Tabela: {_limpo(legenda)}")
    for tr in tabela.find_all("tr"):
        linhas.append(" | ".join(_celula(c) for c in tr.find_all(["th", "td"], recursive=False)))
    return "\n".join(linhas)


def _pedacos(no: Tag) -> list[str]:
    """Os textos de um elemento, um pedaço por parágrafo, lista ou item (o texto solto entre eles é outro pedaço)."""
    pedacos, corrente = [], ""
    for filho in no.children:
        if isinstance(filho, Tag) and filho.name in _PECAS_DA_CELULA:
            pedacos += [corrente, *_pedacos(filho)]
            corrente = ""
        else:
            corrente += _inline(filho)
    return [*pedacos, corrente]


def _celula(celula: Tag) -> str:
    """A célula numa linha: parágrafos e itens de lista separados por "; ", sem colar o texto."""
    return "; ".join(t for t in (" ".join(p.split()) for p in _pedacos(celula)) if t)


def _blocos(nos, saida: list[str]) -> None:
    for no in nos:
        if isinstance(no, PreformattedString):
            continue
        if isinstance(no, NavigableString):
            if no.strip():
                saida.append(" ".join(no.split()))
            continue
        classes = set(no.get("class", []))
        if no.name == "h2":
            saida.append(f"## [{no.get('id', '')}] {_limpo(no)}")
        elif "tema-titulo" in classes:
            saida.append(f"# {_limpo(no)}")
        elif no.name in ("h3", "h4"):
            saida.append(f"### {_limpo(no)}")
        elif no.name in ("ul", "ol"):
            saida.append("\n".join(_lista(no)))
        elif no.name == "table":
            saida.append(_tabela(no))
        elif classes & {"t", "box-t"} and not no.find(_PECAS_DE_BLOCO):
            saida.append(f"**{_limpo(no)}**")
        elif no.name in ("div", "details", "section"):
            _blocos(no.children, saida)
        elif _limpo(no):
            saida.append(_limpo(no))


def _so_os_assuntos(principal: Tag, ids: set[str]) -> None:
    """Tira de `main` os blocos dos outros assuntos e os títulos de tema que ficam sem nenhum."""
    fica, titulo_de_tema = True, None
    for no in list(principal.children):
        if not isinstance(no, Tag):
            continue
        classes = no.get("class", [])
        if "parte-titulo" in classes:
            fica = True
        elif "tema-titulo" in classes:
            fica, titulo_de_tema = True, no
        elif no.name == "h2" and no.get("id") != "mapa":
            fica = no.get("id") in ids
            if titulo_de_tema is not None:
                if not fica:
                    titulo_de_tema.decompose()
                titulo_de_tema = None
        if not fica:
            no.decompose()


def resumo_sem_cartoes(html: str, ids: set[str] | None = None) -> str:
    """O Markdown dos blocos de assunto do `resumo.html` (só os de `ids`, se vier), cada um aberto por
    `## [id] título`, com os títulos de tema (`# …`), sem cartões, riscados, Véspera da prova e anexo."""
    principal = BeautifulSoup(html, "html.parser").select_one("main.conteudo")
    if principal is None:
        raise ValueError("o resumo.html não tem main.conteudo")
    for no in principal.select(_FORA_DO_RESUMO):
        no.decompose()
    if ids is not None:
        _so_os_assuntos(principal, ids)
    dentro, saida = False, []
    for no in principal.children:
        if not isinstance(no, Tag):
            continue
        escopo = no.get("data-escopo") if "parte-titulo" in no.get("class", []) else None
        if escopo in ("vespera", "anexo"):
            break
        if escopo == "assuntos":
            dentro = True
        elif dentro:
            _blocos([no], saida)
    if not any(linha.startswith("## [") for linha in saida):
        raise ValueError("o resumo.html não tem blocos de assunto")
    return "\n\n".join(saida) + "\n"


# --- questões ------------------------------------------------------------------------------------

def _textos_do_enunciado(questao: dict) -> str:
    """Enunciado e alternativas: o que o aluno vê."""
    alternativas = "\n".join(a.get("texto", "") for a in questao.get("alternativas", []) if questao.get("formato") != "CE")
    return f"{questao.get('enunciado', '')}\n{alternativas}"


def _citadas(questao: dict, diagnostico: dict | None) -> tuple[list[str], bool]:
    """(arquivos das imagens citadas no enunciado e nas alternativas, na ordem do texto; todas achadas?)."""
    todos = f"{_textos_do_enunciado(questao)}\n{questao.get('comentario', '')}"
    nomes = list(dict.fromkeys(_IMAGEM_LOCAL.findall(todos)))
    locais = questao.get("imagens_locais", [])
    ordem_confiavel = len(nomes) == len(locais)
    baixadas = {i["url"]: i["arquivo"] for i in (diagnostico or {}).get("imagens", [])
                if i.get("situacao") == "examinada" and i.get("arquivo")}
    arquivos, completo = [], True
    for achado in _REFERENCIA.finditer(_textos_do_enunciado(questao)):
        nome, url = achado.group(1), achado.group(2)
        arquivo = (locais[nomes.index(nome)] if ordem_confiavel else None) if nome else baixadas.get(url)
        if arquivo is None:
            completo = False
        elif arquivo not in arquivos:
            arquivos.append(arquivo)
    return arquivos, completo


def imagens_do_enunciado(questao: dict, diagnostico: dict | None) -> list[str]:
    """Caminhos (relativos ao diretório de trabalho) das imagens que o enunciado ou uma alternativa cita."""
    return _citadas(questao, diagnostico)[0]


def motivo_fora(questao: dict, formato_export: str, diagnostico: dict | None) -> str | None:
    """Por que a questão fica fora da prova e da nota; `None` se entra."""
    if any(i.get("tipo") == "regra_mudou" for i in (diagnostico or {}).get("itens", [])):
        return MOTIVO_REGRA_MUDOU
    if not questao.get("gabarito"):
        return MOTIVO_SEM_GABARITO
    if questao.get("formato") == "ME" and len(questao.get("alternativas", [])) < 2:
        return MOTIVO_ME_SEM_ALTERNATIVAS    # a única alternativa seria a resposta
    if formato_export.startswith("html"):
        # HTML: o texto não diz onde a imagem estava; fora se ela é embutida ou se o diagnóstico precisou examiná-la
        examinada = any(i.get("situacao") == "examinada" for i in (diagnostico or {}).get("imagens", []))
        depende = questao.get("imagens_locais") or (questao.get("imagens") and examinada)
        return MOTIVO_IMAGEM_SEM_ORIGEM if depende else None
    if not _citadas(questao, diagnostico)[1]:
        return MOTIVO_IMAGEM_INDISPONIVEL
    return None


# --- provas --------------------------------------------------------------------------------------

def _com_caminhos(texto: str, questao: dict, diagnostico: dict | None, trab: Path, pasta: Path) -> str:
    """O texto com cada referência de imagem trocada pelo caminho da cópia dela em `<pasta>\\imagens`."""
    nomes = list(dict.fromkeys(_IMAGEM_LOCAL.findall(f"{_textos_do_enunciado(questao)}\n{questao.get('comentario', '')}")))
    locais = questao.get("imagens_locais", [])
    baixadas = {i["url"]: i["arquivo"] for i in (diagnostico or {}).get("imagens", []) if i.get("arquivo")}

    def trocar(achado: re.Match) -> str:
        nome, url = achado.group(1), achado.group(2)
        relativo = locais[nomes.index(nome)] if nome else baixadas[url]
        copia = pasta / "imagens" / Path(relativo).name
        copia.parent.mkdir(exist_ok=True)
        shutil.copyfile(trab / relativo, copia)
        return f"[imagem: {copia}]"
    return _REFERENCIA.sub(trocar, texto)


def _questao_da_prova(questao: dict, diagnostico: dict | None, trab: Path, pasta: Path) -> str:
    ce = questao.get("formato") == "CE"
    linhas = [f"## {questao['id']} · {'C/E' if ce else 'ME'}", "",
              _com_caminhos(questao.get("enunciado", ""), questao, diagnostico, trab, pasta)]
    if not ce:
        linhas.append("")
        linhas.extend(f"- {a['letra']}) {_com_caminhos(a.get('texto', ''), questao, diagnostico, trab, pasta)}"
                      for a in questao.get("alternativas", []))
    return "\n".join(linhas)


def _repartir(itens: list, por_prova: int) -> list[list]:
    """`ceil(n / por_prova)` fatias de tamanho igual (as primeiras levam o que sobra), na ordem."""
    if not itens:
        return []
    k = math.ceil(len(itens) / por_prova)
    base, resto = divmod(len(itens), k)
    fatias, inicio = [], 0
    for i in range(k):
        fim = inicio + base + (1 if i < resto else 0)
        fatias.append(itens[inicio:fim])
        inicio = fim
    return fatias


def _diagnosticos(trab: Path) -> dict[str, dict]:
    """Os da base do banco e, por cima, os dos lotes desta atualização."""
    registros = {}
    for arquivo in [trab / "diagnostico" / "base.json", *sorted((trab / "diagnostico").glob("lote-*.json"))]:
        if arquivo.is_file():
            for registro in json.loads(arquivo.read_text(encoding="utf-8")):
                registros[registro["id"]] = registro
    return registros


def _gravar(caminho: Path, dados) -> None:
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _registro(trab: Path, reteste: bool) -> Path:
    return trab / "aluno" / "reteste" if reteste else trab / "aluno"


def pasta_do_estudante(trab: Path, reteste: bool = False) -> Path:
    """A pasta à parte da prova (ou do reteste) preparada para este diretório de trabalho."""
    return Path((_registro(trab, reteste) / "pasta.txt").read_text(encoding="utf-8").strip())


def _pasta_nova(trab: Path, registro: Path) -> Path:
    if (registro / "pasta.txt").is_file():
        shutil.rmtree(Path((registro / "pasta.txt").read_text(encoding="utf-8").strip()), ignore_errors=True)
    for velho in ("provas.json", "fora.json", "falhas.json", "acertos.json"):
        (registro / velho).unlink(missing_ok=True)
    pasta = trab.resolve().parent / f"estudante-{secrets.token_hex(4)}"
    pasta.mkdir()
    registro.mkdir(parents=True, exist_ok=True)
    (registro / "pasta.txt").write_text(str(pasta), encoding="utf-8")
    return pasta


def preparar(trab: Path, reteste: list[str] | None = None) -> dict:
    """Prepara a pasta do estudante e o registro em `aluno\\`; devolve o que imprimir."""
    dados = json.loads((trab / "questoes.json").read_text(encoding="utf-8"))
    plano = json.loads((trab / "plano.json").read_text(encoding="utf-8"))
    temas = [t for d in plano["disciplinas"] for t in d["temas"] if any(a["grupo"] for a in t["assuntos"])]
    da_prova = {q for t in temas for a in t["assuntos"] if a["grupo"] for q in a["questoes"]}
    if reteste is not None:
        if estranhas := sorted(set(reteste) - da_prova):
            raise ValueError(f"não são questões dos assuntos atingidos: {', '.join(estranhas)}")
        da_prova = set(reteste)
    resumo = resumo_sem_cartoes((trab / "resumo.html").read_text(encoding="utf-8"),
                                {a["id"] for t in temas for a in t["assuntos"]})
    diagnosticos = _diagnosticos(trab)

    na_prova, fora = [], []
    for questao in (q for q in dados["questoes"] if q["id"] in da_prova):
        formato = questao.get("formato_export") or dados["export"]["formato_export"]
        motivo = motivo_fora(questao, formato, diagnosticos.get(questao["id"]))
        if motivo:
            fora.append({"id": questao["id"], "motivo": motivo})
        else:
            na_prova.append(questao)

    registro = _registro(trab, reteste is not None)
    pasta = _pasta_nova(trab, registro)
    (pasta / "resumo.md").write_text(resumo, encoding="utf-8")
    provas = _repartir(na_prova, QUESTOES_POR_PROVA)
    for k, fatia in enumerate(provas, 1):
        corpo = "\n\n".join(_questao_da_prova(q, diagnosticos.get(q["id"]), trab, pasta) for q in fatia)
        (pasta / f"prova-{k}.md").write_text(f"# Prova {k}\n\n{corpo}\n", encoding="utf-8")
    _gravar(registro / "provas.json", {str(k): [q["id"] for q in fatia] for k, fatia in enumerate(provas, 1)})
    _gravar(registro / "fora.json", fora)
    return {"provas": len(provas), "na_prova": len(na_prova), "fora": fora, "pasta": pasta,
            "linhas": resumo.count("\n"), "caracteres": len(resumo)}


# --- correção ------------------------------------------------------------------------------------

class CorrecaoError(Exception):
    """A prova K não pode ser corrigida (respostas ausentes ou fora do formato): o aluno daquela prova roda de novo."""


_POR_EXTENSO = {"certo": "C", "certa": "C", "correto": "C", "correta": "C",
                "errado": "E", "errada": "E", "incorreto": "E", "incorreta": "E"}


def normalizar_resposta(valor: str, formato: str) -> str:
    """`C`/`E` nas de certo/errado (aceita "Certo", "errada", "Correto", "Incorreta"…); a letra maiúscula na ME;
    pontuação final ("C.", "B)") fora; vazio fica vazio."""
    limpo = str(valor or "").strip().rstrip(".,;:!?)").strip()
    if formato == "CE" and limpo.lower() in _POR_EXTENSO:
        return _POR_EXTENSO[limpo.lower()]
    return limpo.upper()


def _opcoes(questao: dict) -> set[str]:
    if questao["formato"] == "CE":
        return {"C", "E"}
    return {str(a.get("letra", "")).upper() for a in questao.get("alternativas", [])}


def _respostas_da_prova(pasta: Path, k: int, ids: list[str]) -> dict[str, dict]:
    """As respostas da prova K por id; `CorrecaoError` se o arquivo falta, não lê, ou não casa com a prova."""
    rotulo = f"prova {k}: respostas-{k}.json"
    arquivo = pasta / f"respostas-{k}.json"
    if not arquivo.is_file():
        raise CorrecaoError(f"{rotulo} não existe")
    try:
        lista = json.loads(arquivo.read_text(encoding="utf-8")).get("respostas")
    except (ValueError, AttributeError):
        raise CorrecaoError(f"{rotulo} JSON inválido") from None
    if not isinstance(lista, list) or not all(isinstance(r, dict) and "id" in r for r in lista):
        raise CorrecaoError(f"{rotulo} sem a lista \"respostas\" de objetos com id")
    vistos = set()
    for r in lista:
        if r["id"] in vistos:
            raise CorrecaoError(f"prova {k}: {r['id']} repetida")
        vistos.add(r["id"])
    por_id = {r["id"]: r for r in lista}
    sobrando = [i for i in por_id if i not in ids]
    if sobrando:
        raise CorrecaoError(f"{rotulo} {sobrando[0]} não está na prova")
    faltando = [i for i in ids if i not in por_id]
    if faltando:
        raise CorrecaoError(f"{rotulo} falta {', '.join(faltando)}")
    for i in ids:
        if por_id[i].get("suporte") not in SUPORTES:
            raise CorrecaoError(f"{rotulo} {i}: suporte \"{por_id[i].get('suporte')}\" (use sim ou nao)")
    return por_id


def _blocos_do_plano(trab: Path) -> dict[str, list[str]]:
    """Id da questão → ids dos assuntos do plano que a contêm, na ordem do plano."""
    plano = json.loads((trab / "plano.json").read_text(encoding="utf-8"))
    blocos: dict[str, list[str]] = {}
    for disciplina in plano["disciplinas"]:
        for tema in disciplina["temas"]:
            for assunto in tema["assuntos"]:
                for q in assunto["questoes"]:
                    blocos.setdefault(q, []).append(assunto["id"])
    return blocos


def _palavras(texto: str) -> str:
    """O texto só com letras e números, para comparar sem depender de marcação, pontuação ou caixa."""
    return " " + " ".join(re.findall(r"\w+", texto.lower().replace("_", " "))) + " "


def trecho_existe(trecho: str, resumo: str) -> bool:
    """Os pedaços do trecho (separados por reticências) estão num mesmo bloco do resumo, na ordem e com as mesmas
    palavras. Trecho curto demais não decide nada: são pelo menos 4 palavras, e 2 em cada pedaço."""
    pedacos = [p for p in map(_palavras, re.split(r"\[?(?:…|\.\.\.)\]?", trecho)) if p.strip()]
    if sum(len(p.split()) for p in pedacos) < 4 or any(len(p.split()) < 2 for p in pedacos):
        return False
    for bloco in map(_palavras, re.split(r"^(?=## \[)", resumo, flags=re.MULTILINE)):
        posicao = 0
        for pedaco in pedacos:
            achado = bloco.find(pedaco, posicao)
            if achado < 0:
                break
            posicao = achado + len(pedaco) - 1
        else:
            return True
    return False


def _defeito(resposta: str, r: dict, questao: dict, resumo: str) -> str | None:
    """Por que a resposta não prova que o resumo decide a questão; `None` se prova."""
    if r["suporte"] == "nao" or not resposta:
        return NAO_DECIDE
    if resposta != questao["gabarito"]:
        return ERRADA
    if not _uma_linha(r.get("trecho")):
        return SEM_TRECHO
    return None if trecho_existe(str(r["trecho"]), resumo) else TRECHO_INEXISTENTE


def corrigir(trab: Path, reteste: bool = False) -> dict:
    """Corrige as respostas e grava `falhas.json` e `acertos.json`. Só é acerto a resposta certa, com um trecho que
    existe mesmo no resumo. Devolve `na_prova`, `certas_com_suporte`, `falhas` e `fora`."""
    registro, pasta = _registro(trab, reteste), pasta_do_estudante(trab, reteste)
    gabaritos = {q["id"]: q for q in json.loads((trab / "questoes.json").read_text(encoding="utf-8"))["questoes"]}
    blocos = _blocos_do_plano(trab)
    fora = json.loads((registro / "fora.json").read_text(encoding="utf-8"))
    provas = json.loads((registro / "provas.json").read_text(encoding="utf-8"))
    resumo = (pasta / "resumo.md").read_text(encoding="utf-8")

    acertos, falhas = [], []
    for k in sorted(provas, key=int):
        if not (pasta / f"prova-{k}.md").is_file():    # prova desistida, apagada pelo orquestrador
            continue
        ids = provas[k]
        respostas = _respostas_da_prova(pasta, int(k), ids)
        for id_ in ids:
            questao, r = gabaritos[id_], respostas[id_]
            resposta = normalizar_resposta(r.get("resposta", ""), questao["formato"])
            if resposta and resposta not in _opcoes(questao):
                raise CorrecaoError(f"prova {k}: {id_}: resposta \"{str(r.get('resposta')).strip()}\" fora das opções")
            defeito = _defeito(resposta, r, questao, resumo)
            dados = {"id": id_, "formato": questao["formato"], "resposta": resposta, "gabarito": questao["gabarito"],
                     "bloco": r.get("bloco", ""), "trecho": r.get("trecho", ""), "como": r.get("como", ""),
                     "blocos": blocos.get(id_, [])}
            if defeito:
                falhas.append({**dados, "defeito": defeito, "falta": r.get("falta", "")})
            else:
                acertos.append(dados)
    _gravar(registro / "falhas.json", falhas)
    _gravar(registro / "acertos.json", acertos)
    return {"na_prova": len(acertos) + len(falhas), "certas_com_suporte": len(acertos), "falhas": falhas, "fora": fora}


def _uma_linha(valor) -> str:
    """O texto do aluno numa linha só: espaços e quebras de linha viram um espaço."""
    return " ".join(str(valor or "").split())


def _citacao(f: dict) -> str:
    trecho, bloco, como = (_uma_linha(f[c]) or "—" for c in ("trecho", "bloco", "como"))
    return f"trecho citado: {trecho} (bloco {bloco}) · como decide: {como}"


def _linha_da_falha(f: dict) -> str:
    return (f"- {f['id']} ({'C/E' if f['formato'] == 'CE' else 'ME'}) · {f['defeito']} · respondeu "
            f"{f['resposta'] or 'nada'}, gabarito {f['gabarito']} · {_citacao(f)} · faltou: {_uma_linha(f['falta']) or '—'}")


def _linha_do_acerto(f: dict) -> str:
    return f"- {f['id']} · respondeu {f['resposta']} (certo) · {_citacao(f)}"


def _do_lote(trab: Path, arquivo: str, blocos_do_lote: str, linha) -> str:
    caminho = trab / "aluno" / arquivo
    if not caminho.is_file():
        return SEM_ALUNO
    do_lote = [f for f in json.loads(caminho.read_text(encoding="utf-8"))
               if any(re.search(rf"(?<![\w-]){re.escape(b)}(?![\w-])", blocos_do_lote) for b in f["blocos"])]
    return "\n".join(linha(f) for f in do_lote) or SEM_FALHAS


def falhas_do_lote(trab: Path, blocos_do_lote: str) -> str:
    """As falhas cujos blocos aparecem (palavra inteira) em `blocos_do_lote`, uma por linha."""
    return _do_lote(trab, "falhas.json", blocos_do_lote, _linha_da_falha)


def acertos_do_lote(trab: Path, blocos_do_lote: str) -> str:
    """Os acertos dos blocos do lote, com o trecho e a explicação que o revisor confere."""
    return _do_lote(trab, "acertos.json", blocos_do_lote, _linha_do_acerto)


# --- linha de comando ----------------------------------------------------------------------------

def _cmd_preparar(args: list[str]) -> int:
    if not args or (len(args) > 1 and (args[1] != "--reteste" or len(args) == 2)):
        print("uso: python aluno.py preparar <DIR_TRABALHO> [--reteste <id>…]")
        return 1
    resultado = preparar(Path(args[0]), args[2:] or None)
    print(f"{resultado['na_prova']} questões em {resultado['provas']} prova(s); "
          f"{len(resultado['fora'])} fora da prova")
    for f in resultado["fora"]:
        print(f"FORA: {f['id']} — {f['motivo']}")
    print(f"resumo.md: {resultado['linhas']} linhas, {resultado['caracteres']} caracteres")
    print(f"pasta do estudante: {resultado['pasta']}")
    return 0


def _cmd_corrigir(args: list[str]) -> int:
    if len(args) not in (1, 2) or args[1:] not in ([], ["--reteste"]):
        print("uso: python aluno.py corrigir <DIR_TRABALHO> [--reteste]")
        return 1
    resultado = corrigir(Path(args[0]), len(args) == 2)
    print(f"{resultado['na_prova']} questões na prova: o resumo decide {resultado['certas_com_suporte']} e não decide "
          f"{len(resultado['falhas'])}; {len(resultado['fora'])} fora da prova")
    for f in resultado["falhas"]:
        print(_linha_da_falha(f))
    for f in resultado["fora"]:
        print(f"FORA: {f['id']} — {f['motivo']}")
    return 0


COMANDOS = {"preparar": _cmd_preparar, "corrigir": _cmd_corrigir}


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args or args[0] not in COMANDOS:
        print(f"uso: python aluno.py {{{'|'.join(COMANDOS)}}} <DIR_TRABALHO>")
        return 1
    try:
        return COMANDOS[args[0]](args[1:])
    except (OSError, ValueError, KeyError, CorrecaoError) as erro:
        print(f"ERRO: {erro}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
