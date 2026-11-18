"""Monta o resumo final: fragmentos dos redatores + plano + template fixo.

Uso: python montar.py <dir_trabalho> <dir_skill>

Lê `config.json`, `plano.json`, `questoes.json`, `fragmentos/*.html` e, se houver,
`divergencias.json` de <dir_trabalho>, confere cobertura e blocos, gera capa, mapa, sumário,
títulos de parte e de tema, a Véspera da prova e o anexo de divergências, reescreve o contador
e o título do cartão de cada bloco a partir do plano e do tipo, aplica a marca de negação e
grava `resumo.html` na mesma pasta.
O contrato do HTML gerado está no anexo de `referencia/guia-componentes.md`.
"""
import json
import re
import sys
from html import escape
from pathlib import Path
from typing import NamedTuple

from bs4 import BeautifulSoup
from bs4.element import Comment, NavigableString, Tag


class MontagemError(ValueError):
    """Entrada que impede a montagem (cobertura, blocos fora do plano, placeholder...)."""


class Resultado(NamedTuple):
    caminho: Path
    n_assuntos: int
    n_matadores: int
    n_divergencias: int = 0


class _Textos(NamedTuple):
    """O que muda entre o resumo de erradas e o de dúvidas."""
    singular: str
    plural: str
    classe_arm: str
    nome_parte: str
    verbo: str
    cartao: str
    titulo_cartao: str


_TEXTOS = {
    "erradas": _Textos("armadilha", "armadilhas", "e", "Do erro à regra", "errou",
                       "Do erro à regra: armadilhas, tabelas, “Não confunda”, conexos e matadores.",
                       "Onde você errou"),
    "duvidas": _Textos("dúvida", "dúvidas", "d", "Da dúvida à regra", "hesitou",
                       "Da dúvida à regra: dúvidas, tabelas, “Não confunda”, conexos e matadores.",
                       "Onde você hesitou"),
}
_CHAVES_CONFIG = ("tipo", "titulo", "subtitulo", "disciplina", "marca_sub", "doc_id")

_NEGACAO = re.compile(r"\b(não|nunca|jamais|nem|nenhuma|nenhum)\b", re.IGNORECASE)
# a marca de negação fica fora destes elementos (guia-componentes.md, seção 5)
_SEM_NEGACAO = "h2, h3, h4, caption, thead, .chip, .box-t, .tema-titulo, .vgrupo, s.trocado, .certo, .neg, code"
_PLACEHOLDER = re.compile(r"\{\{[A-Z][A-Z_]*\}\}")


def _sopa(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


# --- blocos dos fragmentos ---------------------------------------------------------------

def _serializar(no) -> str:
    return str(no) if isinstance(no, Tag) else no.output_ready()


def separar_blocos(fragmento: str) -> dict[str, str]:
    """Mapeia o id de cada `h2` para o HTML do bloco: do `h2` até antes do próximo `h2`."""
    sopa = _sopa(fragmento)
    if len(sopa.find_all("h2")) != len(sopa.find_all("h2", recursive=False)):
        raise MontagemError("há h2 dentro de outro elemento: os blocos devem ser irmãos diretos do h2")
    blocos: dict[str, list[str]] = {}
    atual = None
    for no in sopa.contents:
        if isinstance(no, Tag) and no.name == "h2":
            id_ = no.get("id")
            if not id_:
                raise MontagemError(f"h2 sem id: {no.get_text(strip=True)!r}")
            if id_ in blocos:
                raise MontagemError(f"h2 repetido: {id_}")
            atual = blocos[id_] = []
        if atual is None:
            if isinstance(no, Tag) or (not isinstance(no, Comment) and no.strip()):
                raise MontagemError("há conteúdo antes do primeiro h2")
            continue
        atual.append(_serializar(no))
    return {id_: "".join(partes).strip() for id_, partes in blocos.items()}


def checar_cobertura(questoes: list[dict], blocos: dict[str, str]) -> list[str]:
    """Ids de questões que não aparecem em nenhum `data-q` (um item pode levar vários ids)."""
    citados: set[str] = set()
    for html in blocos.values():
        for tag in _sopa(html).find_all(attrs={"data-q": True}):
            citados.update(tag["data-q"].split())
    return [q["id"] for q in questoes if q["id"] not in citados]


def remover_data_q(html: str) -> str:
    sopa = _sopa(html)
    marcados = sopa.find_all(attrs={"data-q": True})
    for tag in marcados:
        del tag["data-q"]
    return str(sopa) if marcados else html


def aplicar_negacao(html: str) -> str:
    """Envolve não/nunca/jamais/nem/nenhum/nenhuma em `span.neg`, só em nós de texto e fora
    dos elementos de `_SEM_NEGACAO`. Idempotente: o que já é `.neg` fica como está."""
    sopa = _sopa(html)
    excluidos = {id(tag) for tag in sopa.select(_SEM_NEGACAO)}
    alterado = False
    for no in list(sopa.find_all(string=_NEGACAO)):
        if type(no) is not NavigableString or any(id(p) in excluidos for p in no.parents):
            continue
        partes = _NEGACAO.split(str(no))  # com grupo de captura: as palavras ficam nas posições ímpares
        novos = []
        for i, parte in enumerate(partes):
            if i % 2:
                marca = sopa.new_tag("span", attrs={"class": "neg"})
                marca.string = parte
                novos.append(marca)
            elif parte:
                novos.append(NavigableString(parte))
        no.replace_with(*novos)
        alterado = True
    return str(sopa) if alterado else html


def _reescrever_rotulos(html: str, itens: int, textos: _Textos) -> str:
    """O contador (`div.tag`) e o título do cartão (`.erro-card > .t`) vêm do plano e do tipo do
    resumo: nunca divergem de `itens` nem do tipo, escreva o redator o que escrever."""
    sopa = _sopa(html)
    tag = sopa.find("div", class_="tag")
    titulos = sopa.select("div.erro-card > div.t")
    if tag is None and not titulos:
        return html
    if tag is not None:
        tag.string = f"{_contar(itens, textos.singular, textos.plural)} neste assunto"
    for titulo in titulos:
        titulo.string = textos.titulo_cartao
    return str(sopa)


def coletar_matadores(blocos: dict[str, str]) -> dict[str, list[str]]:
    """Id do assunto → HTML interno de cada `li` de `.matadores`."""
    return {id_: [li.decode_contents().strip() for li in _sopa(html).select(".matadores > ul > li")]
            for id_, html in blocos.items()}


# --- render --------------------------------------------------------------------------------

def _contar(n: int, singular: str, plural: str) -> str:
    return f"{n} {singular if n == 1 else plural}"


def _peso(itens: int) -> str:
    if itens >= 3:
        return '<span class="peso p3">●●●</span>'
    return '<span class="peso p2">●●</span>' if itens == 2 else '<span class="peso">●</span>'


def _assuntos(plano: dict):
    for disciplina in plano["disciplinas"]:
        for tema in disciplina["temas"]:
            yield from tema["assuntos"]


def _n_blocos(disciplina: dict) -> int:
    return sum(len(tema["assuntos"]) for tema in disciplina["temas"])


def _cor(disciplina: dict) -> str:
    return f"cor-{escape(str(disciplina['cor']))}"


def _rotulo_da_parte(plano: dict, disciplina: dict) -> str:
    """"Assuntos" com uma disciplina só; o nome dela quando há várias."""
    return escape(disciplina["nome"]) if len(plano["disciplinas"]) > 1 else "Assuntos"


def render_capa_cartoes(plano: dict, config: dict, n_matadores: int) -> str:
    textos = _TEXTOS[config["tipo"]]
    cartoes = [
        f'<a class="{_cor(d)}" href="#parte-d{i}"><b>{_rotulo_da_parte(plano, d)} · '
        f'{_contar(_n_blocos(d), "bloco", "blocos")}</b><span>{textos.cartao}</span></a>'
        for i, d in enumerate(plano["disciplinas"], 1)]
    cartoes.append(
        f'<a class="vespera" href="#parte-vespera"><b>Véspera da prova · {_contar(n_matadores, "matador", "matadores")}</b>'
        '<span>Todos os bulletpoints matadores num checklist marcável.</span></a>')
    return "\n".join(cartoes)


def _cartao_do_mapa(assunto: dict, textos: _Textos) -> str:
    n = assunto["itens"]
    return (f'<a href="#{escape(assunto["id"])}"><span class="n">{escape(assunto["num"])}</span><span>'
            f'<b>{escape(assunto["titulo"])} {_peso(n)}</b><small>{escape(assunto["resumo"])}</small><br>'
            f'<span class="arm {textos.classe_arm}">{_contar(n, textos.singular, textos.plural)}</span></span></a>')


def render_mapa(plano: dict, config: dict) -> str:
    textos = _TEXTOS[config["tipo"]]
    varias = len(plano["disciplinas"]) > 1
    saida = []
    for disciplina in plano["disciplinas"]:
        if varias:
            saida.append(f'<div class="mapa-disciplina {_cor(disciplina)}">{escape(disciplina["nome"])}</div>')
        for tema in disciplina["temas"]:
            cartoes = "\n".join(_cartao_do_mapa(a, textos) for a in tema["assuntos"])
            saida.append(f'<div class="mapa-tema">{escape(tema["nome"])}</div>\n'
                         f'<div class="mapa {_cor(disciplina)}">\n{cartoes}\n</div>')
    return "\n".join(saida)


def render_toc(plano: dict, com_anexo: bool = False) -> str:
    """`com_anexo`: acrescenta o link do anexo de divergências, quando há alguma."""
    grupos = []
    for disciplina in plano["disciplinas"]:
        linhas = [f'<div class="toc-grupo {_cor(disciplina)}">',
                  f'  <div class="parte">{_rotulo_da_parte(plano, disciplina)}</div>']
        for tema in disciplina["temas"]:
            links = "".join(f'<li><a href="#{escape(a["id"])}">{escape(a["num"])} {escape(a["titulo"])}</a></li>'
                            for a in tema["assuntos"])
            linhas += [f'  <div class="toc-tema">{escape(str(tema["num"]))} · {escape(tema["nome"])}</div>',
                       f'  <ul>{links}</ul>']
        grupos.append("\n".join(linhas + ["</div>"]))
    grupos.append('<div class="toc-grupo vespera">\n  <div class="parte">Véspera da prova</div>\n'
                  '  <ul><li><a href="#parte-vespera">Todos os matadores</a></li></ul>\n</div>')
    if com_anexo:
        grupos.append('<div class="toc-grupo anexo">\n  <div class="parte">Anexo</div>\n'
                      '  <ul><li><a href="#parte-divergencias">Divergências apontadas</a></li></ul>\n</div>')
    return "\n".join(grupos)


def _titulo_de_parte(classes: str, id_: str, escopo: str, num: str, nome: str, desc: str) -> str:
    return (f'<div class="parte-titulo {classes}" id="{id_}" data-escopo="{escopo}"><span class="num">{num}</span>'
            f'<span class="nome">{nome}</span><span class="desc">{desc}</span></div>')


def render_assuntos(plano: dict, blocos: dict[str, str], tipo: str = "erradas") -> str:
    """Por disciplina, o título de parte; por tema, o título de tema e os blocos na ordem do plano.
    `tipo` ("erradas" | "duvidas", do config.json) escolhe o nome e a descrição da parte."""
    textos = _TEXTOS[tipo]
    saida = []
    for i, disciplina in enumerate(plano["disciplinas"], 1):
        n = _n_blocos(disciplina)
        abertura = "O único bloco" if n == 1 else f"Os {n} blocos, cada um"
        saida.append(_titulo_de_parte(
            _cor(disciplina), f"parte-d{i}", "assuntos", _rotulo_da_parte(plano, disciplina), textos.nome_parte,
            f"{abertura} do ponto em que você {textos.verbo} até a regra que decide a questão."))
        for tema in disciplina["temas"]:
            num = escape(str(tema["num"]))
            saida.append(f'<div class="tema-titulo" id="tema-{num}"><span class="num">{num}</span> {escape(tema["nome"])}</div>')
            saida.extend(blocos[a["id"]] for a in tema["assuntos"])
    return "\n".join(saida)


def render_vespera(plano: dict, matadores: dict[str, list[str]]) -> str:
    """Um grupo por assunto (na ordem do plano) com os matadores já marcados; assunto sem matador não gera grupo."""
    saida = [_titulo_de_parte(
        "vespera", "parte-vespera", "vespera", "Fechamento", "Véspera da prova",
        "Todos os matadores, agrupados por assunto. Clique para marcar o que você já domina; o progresso fica salvo.")]
    for assunto in _assuntos(plano):
        itens = matadores.get(assunto["id"], [])
        if not itens:
            continue
        lis = "\n".join(f"  <li>{item}</li>" for item in itens)
        saida.append(f'<div class="vgrupo">{escape(assunto["num"])} · {escape(assunto["titulo"])}</div>\n'
                     f'<ul class="checklist">\n{lis}\n</ul>')
    return "\n".join(saida)


def _linha_de_divergencia(d: dict) -> str:
    return (f'    <tr><th scope="row">{escape(d["onde"])}</th><td>{escape(d["diz"])}</td>'
            f'<td>{escape(d["vale"])}</td><td class="fonte">{escape(d["fonte"])}</td></tr>')


def render_divergencias(plano: dict, divergencias: list[dict]) -> str:
    """Anexo depois da véspera (pedido do aluno): por assunto, na ordem do plano, onde o material ou a explicação
    de uma questão diverge da fonte. Única parte do documento que nomeia a origem; sem divergência, não existe."""
    if not divergencias:
        return ""
    saida = [_titulo_de_parte(
        "anexo", "parte-divergencias", "anexo", "Anexo", "Divergências apontadas",
        "Onde o seu material ou a explicação de uma questão diz algo diferente da fonte. "
        "Vale sempre o que os blocos ensinam; corrija o material por esta lista.")]
    for assunto in _assuntos(plano):
        linhas = [_linha_de_divergencia(d) for d in divergencias if d["assunto"] == assunto["id"]]
        if not linhas:
            continue
        saida.append(f'<div class="vgrupo">{escape(assunto["num"])} · {escape(assunto["titulo"])}</div>\n'
                     '<div class="tabela-scroll">\n<table class="tab tab-div">\n'
                     '  <thead><tr><th>Onde</th><th>O que diz</th><th>O que vale</th><th>Fonte</th></tr></thead>\n'
                     '  <tbody>\n' + "\n".join(linhas) + '\n  </tbody>\n</table>\n</div>')
    return "\n".join(saida)


def nome_arquivo_final(export: dict) -> str:
    return f"Resumo {Path(export['arquivo']).stem} (Claude).html"


# --- leitura das entradas e montagem -----------------------------------------------------------

def _ler_json(caminho: Path):
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except json.JSONDecodeError as erro:
        raise MontagemError(f"{caminho.name} não é um JSON válido: {erro}") from erro


def _ler_config(caminho: Path) -> dict:
    config = _ler_json(caminho)
    faltam = [chave for chave in _CHAVES_CONFIG if chave not in config]
    if faltam:
        raise MontagemError(f"config.json sem o(s) campo(s): {', '.join(faltam)}")
    if config["tipo"] not in _TEXTOS:
        raise MontagemError(f'config.json: tipo deve ser "erradas" ou "duvidas", veio {config["tipo"]!r}')
    return config


_CAMPOS_DIVERGENCIA = ("assunto", "onde", "diz", "vale", "fonte")


def _ler_divergencias(caminho: Path, plano: dict) -> list[dict]:
    """`divergencias.json` é opcional: lista de {assunto, onde, diz, vale, fonte}, todos texto não vazio."""
    if not caminho.exists():
        return []
    dados = _ler_json(caminho)
    if not isinstance(dados, list):
        raise MontagemError("divergencias.json deve ser uma lista")
    ids = {a["id"] for a in _assuntos(plano)}
    problemas = []
    for i, d in enumerate(dados, 1):
        vazios = [c for c in _CAMPOS_DIVERGENCIA
                  if not isinstance(d, dict) or not isinstance(d.get(c), str) or not d[c].strip()]
        if vazios:
            problemas.append(f"item {i} sem {', '.join(vazios)}")
        elif d["assunto"] not in ids:
            problemas.append(f"item {i}: assunto {d['assunto']} fora do plano")
    if problemas:
        raise MontagemError("divergencias.json: " + "; ".join(problemas))
    return dados


def _ler_fragmentos(pasta: Path) -> dict[str, str]:
    arquivos = sorted(pasta.glob("*.html"))
    if not arquivos:
        raise MontagemError(f"nenhum fragmento .html em {pasta}")
    blocos: dict[str, str] = {}
    for arquivo in arquivos:
        try:
            novos = separar_blocos(arquivo.read_text(encoding="utf-8"))
        except MontagemError as erro:
            raise MontagemError(f"{arquivo.name}: {erro}") from erro
        repetidos = sorted(set(novos) & set(blocos))
        if repetidos:
            raise MontagemError(f"{arquivo.name}: bloco repetido em outro fragmento: {', '.join(repetidos)}")
        blocos.update(novos)
    return blocos


def _conferir_blocos(plano: dict, blocos: dict[str, str]) -> None:
    previstos = [a["id"] for a in _assuntos(plano)]
    faltam = [id_ for id_ in previstos if id_ not in blocos]
    sobram = [id_ for id_ in blocos if id_ not in set(previstos)]
    problemas = []
    if faltam:
        problemas.append("falta nos fragmentos o bloco de: " + ", ".join(faltam))
    if sobram:
        problemas.append("bloco fora do plano nos fragmentos: " + ", ".join(sobram))
    if problemas:
        raise MontagemError("; ".join(problemas))


def _preencher(template: str, campos: dict[str, str]) -> str:
    """Troca cada {{CAMPO}} numa única passada: o conteúdo inserido nunca é reinterpretado."""
    html = re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: campos.get(m.group(1), m.group(0)), template)
    sobras = sorted(set(_PLACEHOLDER.findall(html)))
    if sobras:
        raise MontagemError("sobrou placeholder no resumo: " + ", ".join(sobras))
    return html


def _montar(dir_trabalho: Path, dir_skill: Path) -> Resultado:
    config = _ler_config(dir_trabalho / "config.json")
    plano = _ler_json(dir_trabalho / "plano.json")
    questoes = _ler_json(dir_trabalho / "questoes.json")["questoes"]
    divergencias = _ler_divergencias(dir_trabalho / "divergencias.json", plano)
    blocos = _ler_fragmentos(dir_trabalho / "fragmentos")
    _conferir_blocos(plano, blocos)
    sem_cobertura = checar_cobertura(questoes, blocos)
    if sem_cobertura:
        raise MontagemError("questões sem cobertura em nenhum data-q: " + ", ".join(sem_cobertura))

    tipo, textos = config["tipo"], _TEXTOS[config["tipo"]]
    itens_por_id = {a["id"]: a["itens"] for a in _assuntos(plano)}
    blocos = {id_: aplicar_negacao(_reescrever_rotulos(remover_data_q(html), itens_por_id[id_], textos))
              for id_, html in blocos.items()}
    matadores = coletar_matadores(blocos)
    n_matadores = sum(len(itens) for itens in matadores.values())

    disciplinas = " · ".join(d["nome"] for d in plano["disciplinas"])
    campos = {
        "TITULO": escape(config["titulo"]),
        "SUBTITULO": escape(config["subtitulo"]),
        "DISCIPLINA": escape(config["disciplina"]),
        "MARCA_SUB": escape(f"{disciplinas} · {config['marca_sub']}"),
        "DOC_ID": escape(config["doc_id"]),
        "CAPA_CARTOES": render_capa_cartoes(plano, config, n_matadores),
        "N_MATADORES": str(n_matadores),
        "MAPA": render_mapa(plano, config),
        "TOC": render_toc(plano, com_anexo=bool(divergencias)),
        "ASSUNTOS": render_assuntos(plano, blocos, tipo),
        "VESPERA": render_vespera(plano, matadores),
        "DIVERGENCIAS": render_divergencias(plano, divergencias),
    }
    template = (dir_skill / "referencia" / "template.html").read_text(encoding="utf-8")
    saida = dir_trabalho / "resumo.html"
    saida.write_text(_preencher(template, campos), encoding="utf-8")
    return Resultado(saida, len(itens_por_id), n_matadores, len(divergencias))


def montar(dir_trabalho: Path, dir_skill: Path) -> Path:
    """Grava `dir_trabalho/resumo.html` e devolve o caminho. Levanta MontagemError quando
    uma questão fica sem cobertura, falta ou sobra bloco em relação ao plano, ou sobra placeholder."""
    return _montar(dir_trabalho, dir_skill).caminho


# --- linha de comando ----------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    """Saída: 0 ok; 1 erro (mensagem `ERRO: …` em stderr)."""
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print("ERRO: uso: python montar.py <dir_trabalho> <dir_skill>", file=sys.stderr)
        return 1
    try:
        resultado = _montar(Path(argv[0]), Path(argv[1]))
    except (ValueError, OSError) as erro:  # MontagemError e JSON ilegível são ValueError
        print(f"ERRO: {erro}", file=sys.stderr)
        return 1
    except KeyError as erro:
        print(f"ERRO: campo ausente em plano.json ou questoes.json: {erro}", file=sys.stderr)
        return 1
    kb = round(resultado.caminho.stat().st_size / 1024)
    anexo = f" | {_contar(resultado.n_divergencias, 'divergência', 'divergências')}" if resultado.n_divergencias else ""
    print(f"ok {kb} KB | {resultado.n_assuntos} assuntos | {resultado.n_matadores} matadores{anexo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
