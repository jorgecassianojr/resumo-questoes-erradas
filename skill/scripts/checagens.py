"""Checagens estáticas do resumo montado: o portão de qualidade que o `verificar.py` roda primeiro.

`checar(html, plano)` olha só o HTML montado e o `plano.json` (sem navegador) e devolve um
`Relatorio`: `falhas` bloqueiam a entrega, `avisos` só informam. As regras vêm do design
(§6.3 mínimos por peso, §6.4 marcas, §6.6 escrita, §9 falhas e avisos); o contrato dos
componentes está em `referencia/guia-componentes.md`.

O texto é procurado só onde o aluno lê o que os agentes escreveram: `main.conteudo` (mapa,
blocos e véspera) e a capa. Nunca em `<script>` nem `<style>`.
"""
import re
from collections import Counter
from dataclasses import dataclass, field
from urllib.parse import unquote

from bs4 import BeautifulSoup
from bs4.element import NavigableString, Tag

# --- constantes ----------------------------------------------------------------------------------

# Cada item é um padrão sem diferenciar maiúsculas; os que não começam por \b valem como texto literal.
# A lista é a das Global Constraints, com o ruling I6 da revisão final: "comentário" sozinho é aviso
# (TERMOS_DE_AVISO) e "comentário do professor" é falha.
TERMOS_PROIBIDOS = (
    "professor", "comentário do professor", "gabarito", "enunciado", r"\bbanca\b", "julgue o item",
    "Cebraspe", "CESPE", "FCC", "FGV", "VUNESP", "FADESP",
    "TEC Concursos", "tecconcursos", "Estratégia Concursos", "Gran Cursos",
    "Di Pietro", "Hely Lopes", "Carvalho Filho", "Rafael Oliveira", "Rezende Oliveira",
    "Ricardo Alexandre", "Odete Medauar", "Sommerville", "Thomas Erl",
)
# Palavras de origem que a lei pode conter ("dois cargos de professor"): dentro de texto entre aspas na
# "Regra que decide" (.box-regra, a transcrição literal) viram aviso; fora dela continuam falha.
TERMOS_DE_ORIGEM = ("professor", "gabarito", "enunciado")
# Aviso em todo o documento: em TI "comentário" de código é conteúdo; o revisor julga se é origem.
TERMOS_DE_AVISO = ("comentário",)
PREAMBULOS = ("como vimos", "é importante ressaltar", "vale destacar", "cabe lembrar", "vale lembrar")

MINIMOS_POR_PESO = {
    1: {"definicao": 1, "erro_card": 1, "box_regra": 1, "tabelas": 1, "matadores": 2},
    2: {"definicao": 1, "erro_card": 1, "box_regra": 1, "tabelas": 1, "box_nc": 1, "fechar": 1, "matadores": 3},
    3: {"definicao": 1, "erro_card": 1, "box_regra": 1, "tab_exp": 1, "tab_comp": 1, "box_nc": 1, "fechar": 1, "matadores": 4},
}
LIMIAR_DENSIDADE = 0.75
MAX_CHARS_PARAGRAFO = 330
MIN_BLOCOS_DENSIDADE = 6
MIN_LINHAS_COMPARATIVA = 3

_SELETORES_DO_BLOCO = {
    "definicao": "p.definicao",
    "erro_card": "div.erro-card",
    "box_regra": "div.box.box-regra",
    "box_nc": "div.box.box-nc",
    "tab_exp": "table.tab.tab-exp",
    "tab_comp": "table.tab.tab-comp",
    "tabelas": "table.tab-exp, table.tab-comp",
    "fechar": "h4.fechar",
    "matadores": ".matadores > ul > li",
}
# elementos que o JS do marcador e a busca esperam como filhos diretos de main.conteudo
_SELETOR_CONTEUDO = ("h2, h4, .tag, .definicao, .erro-card, .box, .tabela-scroll, .matadores, .bullets, "
                     ".parte-titulo, .tema-titulo, .vgrupo, .checklist, .mapa, .mapa-tema")
# aninhados por natureza (ul.bullets dentro de box, por exemplo): ficam fora dessa conferência
_CONTEINERES = {"box", "matadores", "erro-card", "tabela-scroll", "mapa"}

_PADROES_TERMOS = [(t.replace(r"\b", ""), re.compile(t if t.startswith(r"\b") else re.escape(t), re.IGNORECASE))
                   for t in TERMOS_PROIBIDOS]
_PADROES_AVISO = [(t, re.compile(re.escape(t) + "(?! do professor)", re.IGNORECASE)) for t in TERMOS_DE_AVISO]
_ASPAS = re.compile(r'“[^”]*”|"[^"]*"')
_PADROES_PESSOAIS = [("CPF", re.compile(r"\d{3}\.\d{3}\.\d{3}-\d{2}")),
                     ("e-mail", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"))]
_PADROES_PREAMBULOS = [(p, re.compile(re.escape(p), re.IGNORECASE)) for p in PREAMBULOS]
# mesma definição de placeholder do montar.py: "{{ valor }}" escrito como conteúdo não é sobra de template
_PLACEHOLDER = re.compile(r"\{\{[A-Z][A-Z_]*\}\}")
_SCRIPT_OU_STYLE = re.compile(r"<(script|style)\b[^>]*>.*?</\1\s*>", re.IGNORECASE | re.DOTALL)
_ESPACO_ANTES_DE_PONTUACAO = re.compile(r" ([,.;:!?)\]”])")
_PERGUNTA_NO_FIM = re.compile(r"\?[\s”\"')\].]*$")  # "…?" e também "…?." ou "…?)."


@dataclass(frozen=True)
class _Texto:
    """Texto visível de um filho de main.conteudo (ou da capa); `na_regra`: é a "Regra que decide";
    `no_anexo`: é do anexo de divergências, que nomeia a origem de propósito (só os dados pessoais são checados)."""
    rotulo: str | None
    texto: str
    na_regra: bool = False
    no_anexo: bool = False
    sem_codigo: str | None = None  # o texto sem o que está em <code>; None = igual a `texto`

    @property
    def para_termos(self) -> str:
        """Onde se procuram os termos proibidos: nome de tabela, coluna ou função em <code> é conteúdo da
        questão (`cod_professor`), não origem."""
        return self.texto if self.sem_codigo is None else self.sem_codigo


@dataclass
class Relatorio:
    falhas: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


# --- texto e mensagens -----------------------------------------------------------------------------

def _normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip()


def _texto(no: Tag, sem_codigo: bool = False) -> str:
    """Texto visível de `no` para procurar termos: sem o que está em <script>/<style>, com um espaço entre
    os pedaços de texto (células e itens vizinhos não se grudam) e espaços normalizados. Com `sem_codigo`,
    também sem o que está dentro de <code>."""
    if no.name in ("script", "style"):
        return ""
    pedacos = (s.strip() for s in no.find_all(string=True)
               if type(s) is NavigableString and not (sem_codigo and s.find_parent("code")))
    return _ESPACO_ANTES_DE_PONTUACAO.sub(r"\1", _normalizar(" ".join(p for p in pedacos if p)))


def _comprimento(no: Tag) -> int:
    """Caracteres de texto visível de `no`, como o aluno os lê (sem o espaço que `_texto` põe entre pedaços)."""
    return 0 if no.name in ("script", "style") else len(_normalizar(no.get_text()))


def _inicio(texto: str, tamanho: int = 60) -> str:
    texto = _normalizar(texto)
    return texto if len(texto) <= tamanho else texto[:tamanho].rstrip() + "…"


def _trecho(texto: str, inicio: int, fim: int, margem: int = 30) -> str:
    de, ate = max(0, inicio - margem), min(len(texto), fim + margem)
    return ("…" if de else "") + texto[de:ate] + ("…" if ate < len(texto) else "")


def _com_rotulo(rotulo: str | None, mensagem: str) -> str:
    return f"{rotulo}: {mensagem}" if rotulo else mensagem


def _nome(el: Tag) -> str:
    return el.name + "".join(f".{c}" for c in el.get("class", []))


# --- o documento por regiões -----------------------------------------------------------------------

def _assuntos(plano: dict) -> dict[str, dict]:
    """Id → assunto, na ordem do plano."""
    return {a["id"]: a for d in plano["disciplinas"] for t in d["temas"] for a in t["assuntos"]}


def _rotular(filho: Tag, atual: str | None) -> str | None:
    """A que parte do documento o filho de main.conteudo pertence: o id do `h2` mais recente, "véspera"
    depois do título da véspera, "anexo" depois do título do anexo de divergências (só o que vem depois da
    véspera, onde o `montar` o põe), nenhuma depois de um título de parte ou de tema."""
    classes = filho.get("class", [])
    if filho.name == "h2":
        return filho.get("id") or "h2 sem id"
    if "parte-titulo" in classes:
        if "vespera" in classes:
            return "véspera"
        return "anexo" if "anexo" in classes and atual == "véspera" else None
    if "tema-titulo" in classes:
        return None
    return atual


def _filhos_rotulados(conteudo: Tag):
    """(rótulo, nó) de cada filho direto de main.conteudo, elementos e texto solto, na ordem do documento."""
    rotulo = None
    for no in conteudo.children:
        if isinstance(no, Tag):
            rotulo = _rotular(no, rotulo)
        yield rotulo, no


def _regioes(conteudo: Tag) -> list[tuple[str | None, Tag]]:
    """(rótulo, filho direto de main.conteudo) só dos elementos, na ordem do documento."""
    return [(rotulo, no) for rotulo, no in _filhos_rotulados(conteudo) if isinstance(no, Tag)]


def _textos_do_conteudo(conteudo: Tag) -> list[_Texto]:
    """O texto visível de cada filho de main.conteudo. Inclui o texto solto entre os elementos (o `montar`
    o mantém), não os comentários nem os espaços. O texto do anexo de divergências vai marcado `no_anexo`:
    ele nomeia nota, comentário e gabarito de propósito, para o aluno corrigir o material (design §6.7)."""
    textos = []
    for rotulo, no in _filhos_rotulados(conteudo):
        no_anexo = rotulo == "anexo"
        if isinstance(no, Tag):
            textos.append(_Texto(rotulo, _texto(no), "box-regra" in no.get("class", []), no_anexo,
                                 _texto(no, sem_codigo=True) if no.find("code") else None))
        elif type(no) is NavigableString and no.strip():
            textos.append(_Texto(rotulo, _normalizar(no), no_anexo=no_anexo))
    return textos


def _rotulo_do(el: Tag, rotulos: dict[int, str | None]) -> str | None:
    for no in (el, *el.parents):
        if id(no) in rotulos:
            return rotulos[id(no)]
    return None


def _blocos(regioes: list[tuple[str | None, Tag]], assuntos: dict[str, dict]) -> dict[str, BeautifulSoup]:
    """Id do assunto → fragmento só com os elementos do bloco (do `h2` até antes do próximo título)."""
    tags: dict[str, list[Tag]] = {}
    for rotulo, tag in regioes:
        if rotulo in assuntos:
            tags.setdefault(rotulo, []).append(tag)
    return {id_: BeautifulSoup("".join(str(t) for t in lista), "html.parser") for id_, lista in tags.items()}


# --- falhas do documento -------------------------------------------------------------------------------

def _termos_do_texto(t: _Texto) -> tuple[list[str], list[str]]:
    """(falhas, avisos) de termos de um texto. Um achado dentro de outro maior ("professor" em "comentário
    do professor") conta uma vez só. O anexo de divergências fica fora: cita a origem de propósito; o que está em <code> também (é nome
    que vem do código da questão)."""
    if t.no_anexo:
        return [], []
    texto = t.para_termos
    literal =[m.span() for m in _ASPAS.finditer(texto)] if t.na_regra else []
    achados = [(m.start(), m.end(), nome) for nome, padrao in _PADROES_TERMOS for m in padrao.finditer(texto)]
    achados = [a for a in achados if not any(b != a and b[0] <= a[0] and a[1] <= b[1] for b in achados)]
    falhas, avisos = [], []
    for inicio, fim, nome in achados:
        trecho = _trecho(texto, inicio, fim)
        if nome in TERMOS_DE_ORIGEM and any(a <= inicio and fim <= b for a, b in literal):
            avisos.append(_com_rotulo(t.rotulo, f'termo de origem "{nome}" em texto literal da regra '
                                                f'(confira se é o texto da lei): {trecho}'))
        else:
            falhas.append(_com_rotulo(t.rotulo, f'termo proibido "{nome}": {trecho}'))
    avisos += [_com_rotulo(t.rotulo, f'termo "{nome}" (só como conteúdo, ex.: comentário de código; '
                                     f'nunca como origem): {_trecho(texto, m.start(), m.end())}')
               for nome, padrao in _PADROES_AVISO for m in padrao.finditer(texto)]
    return falhas, avisos


def _falhas_de_texto(textos: list[_Texto]) -> list[str]:
    falhas = []
    for t in textos:
        falhas += _termos_do_texto(t)[0]
        for nome, padrao in _PADROES_PESSOAIS:
            falhas += [_com_rotulo(t.rotulo, f"{nome} no texto: {_trecho(t.texto, m.start(), m.end())}")
                       for m in padrao.finditer(t.texto)]
    return falhas


def _avisos_de_termos(textos: list[_Texto]) -> list[str]:
    return [aviso for t in textos for aviso in _termos_do_texto(t)[1]]


def _falhas_de_sobras(sopa: BeautifulSoup, html: str, rotulos: dict[int, str | None]) -> list[str]:
    falhas = [_com_rotulo(_rotulo_do(el, rotulos), f'data-q="{el["data-q"]}" sobrou no HTML')
              for el in sopa.find_all(attrs={"data-q": True})]
    sobras = sorted(set(_PLACEHOLDER.findall(_SCRIPT_OU_STYLE.sub("", html))))
    return falhas + [f"placeholder {p} sobrou no HTML" for p in sobras]


def _falhas_de_tabelas(sopa: BeautifulSoup, rotulos: dict[int, str | None]) -> list[str]:
    falhas = []
    for tabela in sopa.find_all("table"):
        pai = tabela.parent
        if pai.name == "div" and "tabela-scroll" in pai.get("class", []):
            continue
        legenda = tabela.find("caption")
        falhas.append(_com_rotulo(_rotulo_do(tabela, rotulos),
                                  f"tabela fora de div.tabela-scroll: {_inicio(_texto(legenda)) if legenda else '(sem legenda)'}"))
    return falhas


def _falhas_de_h2_duplicado(sopa: BeautifulSoup) -> list[str]:
    contagem = Counter(h2["id"] for h2 in sopa.find_all("h2", id=True))
    return [f"{id_}: h2 duplicado ({n} vezes)" for id_, n in contagem.items() if n > 1]


def _falhas_de_links(sopa: BeautifulSoup) -> list[str]:
    ids = {el["id"] for el in sopa.find_all(id=True)}
    return [f'link interno quebrado: href="{a["href"]}" ({_inicio(_texto(a), 40)})'
            for a in sopa.find_all("a", href=True)
            if len(a["href"]) > 1 and a["href"].startswith("#") and unquote(a["href"][1:]) not in ids]


def _dentro_de_conteiner(el: Tag, raiz: Tag) -> bool:
    for pai in el.parents:
        if _CONTEINERES & set(pai.get("class", [])):
            return True
        if pai is raiz:
            break
    return False


def _falhas_de_aninhamento(regioes: list[tuple[str | None, Tag]]) -> list[str]:
    """Elemento de conteúdo (e todo `h2`) que não é filho direto de main.conteudo."""
    falhas = []
    for rotulo, raiz in regioes:
        for el in raiz.select(_SELETOR_CONTEUDO):
            if el.name != "h2" and _dentro_de_conteiner(el, raiz):
                continue
            falhas.append(_com_rotulo(rotulo, f"{_nome(el)} não é filho direto de main.conteudo "
                                              f"(está dentro de <{el.parent.name}>): {_inicio(_texto(el), 40)}"))
    return falhas


def _falhas_do_plano(regioes: list[tuple[str | None, Tag]], assuntos: dict[str, dict]) -> list[str]:
    falhas = []
    for rotulo, tag in regioes:
        if tag.name == "h2" and rotulo != "mapa" and rotulo not in assuntos:
            falhas.append(f"h2 fora do plano: {rotulo} ({_inicio(_texto(tag), 40)})")
    presentes = {rotulo for rotulo, _ in regioes}
    return falhas + [f"{id_}: bloco do plano ausente no HTML" for id_ in assuntos if id_ not in presentes]


# --- falhas e avisos de cada bloco ------------------------------------------------------------------------

def _peso(itens: int) -> int:
    return 3 if itens >= 3 else max(itens, 1)


def _falhas_de_minimos(bid: str, frag: BeautifulSoup, itens: int) -> list[str]:
    peso = _peso(itens)
    faltas = []
    for chave, minimo in MINIMOS_POR_PESO[peso].items():
        achados = len(frag.select(_SELETORES_DO_BLOCO[chave]))
        if achados < minimo:
            faltas.append(f"{chave} {achados} de {minimo}")
    return [f"{bid}: abaixo do mínimo do peso {peso}: {', '.join(faltas)}"] if faltas else []


def _falhas_do_cartao(bid: str, frag: BeautifulSoup, itens: int) -> list[str]:
    cartao = frag.select("div.erro-card > ol > li")
    if not frag.select("div.erro-card"):
        return []  # a falta do cartão já aparece nos mínimos
    falhas = []
    if len(cartao) != itens:
        falhas.append(f"{bid}: cartão com {len(cartao)} itens; o plano prevê {itens}")
    falhas += [f'{bid}: item sem "Por quê" (p.porque): {_inicio(li.get_text(" "))}'
               for li in cartao if li.select_one("p.porque") is None]
    return falhas


def _falhas_de_trocado(bid: str, frag: BeautifulSoup) -> list[str]:
    """Todo `s.trocado` é seguido, só com espaço no meio, de `span.certo`."""
    falhas = []
    for trocado in frag.select("s.trocado"):
        prox = trocado.next_sibling
        if isinstance(prox, str) and not prox.strip():
            prox = prox.next_sibling
        if not (isinstance(prox, Tag) and prox.name == "span" and "certo" in prox.get("class", [])):
            falhas.append(f"{bid}: s.trocado sem span.certo logo depois: {_inicio(_texto(trocado))}")
    return falhas


def _falhas_de_matadores(bid: str, frag: BeautifulSoup) -> list[str]:
    return [f"{bid}: matador termina em pergunta: {_inicio(_texto(li))}"
            for li in frag.select(".matadores > ul > li") if _PERGUNTA_NO_FIM.search(_texto(li))]


# chip que não pode aparecer no cartão de cada tipo de resumo (guia-componentes.md, seção 2)
_CHIP_DO_OUTRO_TIPO = {"erradas": "duvida", "duvidas": "erro"}
_NOME_DO_TIPO = {"erradas": "erradas", "duvidas": "dúvidas"}
_TIPO_PELA_ETIQUETA_DO_MAPA = {"e": "erradas", "d": "duvidas"}


def _tipo_do_documento(sopa: BeautifulSoup) -> str | None:
    """O tipo do resumo montado, pelas etiquetas do mapa (`span.arm.e` / `span.arm.d`, do config.json)."""
    achados = {_TIPO_PELA_ETIQUETA_DO_MAPA[c] for arm in sopa.select(".mapa span.arm")
               for c in arm.get("class", []) if c in _TIPO_PELA_ETIQUETA_DO_MAPA}
    return achados.pop() if len(achados) == 1 else None


def _falhas_de_chips(bid: str, frag: BeautifulSoup, tipo: str | None) -> list[str]:
    """Item do cartão com o chip do outro tipo: `chip duvida` em erradas, `chip erro` em dúvidas."""
    if tipo is None:
        return []
    proibido = _CHIP_DO_OUTRO_TIPO[tipo]
    return [f"{bid}: chip {proibido} no cartão de um resumo de {_NOME_DO_TIPO[tipo]}: {_inicio(_texto(li))}"
            for li in frag.select("div.erro-card > ol > li") if li.select(f".chip.{proibido}")]


# o guia proíbe nos fragmentos: código, estilo próprio, imagens, formulários e conteúdo embutido
_TAGS_PROIBIDAS_NO_BLOCO = ("script", "style", "iframe", "object", "form", "img")


def _falhas_de_marcacao(bid: str, frag: BeautifulSoup) -> list[str]:
    """Tags proibidas, atributos de evento (`on…=`), `style=` e endereços `javascript:` dentro do bloco."""
    falhas = [f"{bid}: <{el.name}> dentro do bloco: {_inicio(el.get_text())}"
              for el in frag.find_all(_TAGS_PROIBIDAS_NO_BLOCO)]
    for el in frag.find_all(True):
        for nome, valor in el.attrs.items():
            if nome.lower().startswith("on") or nome.lower() == "style":
                falhas.append(f"{bid}: atributo {nome}= em <{el.name}> (o visual e o comportamento são do template)")
            elif nome.lower() in ("href", "src") and str(valor).strip().lower().startswith("javascript:"):
                falhas.append(f"{bid}: endereço javascript: em <{el.name}>")
    return falhas


def _avisos_do_bloco(bid: str, frag: BeautifulSoup) -> list[str]:
    avisos = []
    for p in frag.find_all("p"):
        if p.find_parent(class_="box-regra"):
            continue  # a transcrição literal de lei mora em "Regra que decide": não é texto corrido
        tamanho = _comprimento(p)
        if tamanho > MAX_CHARS_PARAGRAFO:
            avisos.append(f"{bid}: parágrafo com {tamanho} caracteres (máximo {MAX_CHARS_PARAGRAFO}): {_inicio(_texto(p))}")
    for tabela in frag.select("table.tab.tab-comp"):
        linhas = [tr for tr in tabela.find_all("tr") if tr.find_parent("thead") is None]
        if len(linhas) < MIN_LINHAS_COMPARATIVA:
            avisos.append(f"{bid}: tabela comparativa com {len(linhas)} linha(s) no tbody; o mínimo é {MIN_LINHAS_COMPARATIVA}")
    return avisos


def _avisos_de_preambulo(textos: list[_Texto]) -> list[str]:
    return [_com_rotulo(t.rotulo, f'preâmbulo "{nome}": {_trecho(t.texto, m.start(), m.end())}')
            for t in textos if not t.no_anexo
            for nome, padrao in _PADROES_PREAMBULOS for m in padrao.finditer(t.texto)]


def _avisos_de_regra_mudou(bid: str, frag: BeautifulSoup) -> list[str]:
    """Item "Regra mudou" no cartão sem o box "Ponto de atenção" no bloco (regra do produto: ensina a atual
    e avisa). É aviso: quando o item já diz tudo, o box pode não fazer falta, e o revisor julga."""
    if frag.select("div.erro-card .chip.regra") and not frag.select("div.box.box-atencao"):
        return [f'{bid}: item "Regra mudou" sem o box "Ponto de atenção" no bloco']
    return []


def _avisos_de_densidade(medidas: list[tuple[str, int, int]]) -> list[str]:
    """Caracteres por bloco no último terço contra o que os blocos de mesmo peso têm no primeiro terço.
    `medidas`: (id, caracteres, itens). Peso que só existe num dos terços fica fora da conta; sem peso em
    comum, não há comparação. (Por item, a medida acusava bloco fundo com muitos itens: design §14.)"""
    if len(medidas) < MIN_BLOCOS_DENSIDADE:
        return []
    terco = len(medidas) // 3
    primeiro, ultimo = medidas[:terco], medidas[-terco:]
    por_peso: dict[int, list[int]] = {}
    for _, caracteres, itens in primeiro:
        por_peso.setdefault(_peso(itens), []).append(caracteres)
    comparaveis = [(caracteres, por_peso[_peso(itens)]) for _, caracteres, itens in ultimo if _peso(itens) in por_peso]
    base = sum(sum(ref) / len(ref) for _, ref in comparaveis)
    atual = sum(caracteres for caracteres, _ in comparaveis)
    if base <= 0 or atual >= LIMIAR_DENSIDADE * base:
        return []
    n = len(comparaveis)
    return [f"queda de densidade: {atual / n:.0f} caracteres por bloco nos blocos {ultimo[0][0]} a {ultimo[-1][0]} "
            f"contra {base / n:.0f} nos de mesmo peso em {primeiro[0][0]} a {primeiro[-1][0]} "
            f"({atual / base:.0%}; limiar {LIMIAR_DENSIDADE:.0%})"]


# --- ponto de entrada -----------------------------------------------------------------------------------------

def checar(html: str, plano: dict, tipo: str | None = None) -> Relatorio:
    """`tipo` ("erradas" | "duvidas") vem do config.json; sem ele, sai do mapa do resumo montado (num
    fragmento solto, sem mapa nem tipo, os chips do cartão não são conferidos)."""
    if tipo is not None and tipo not in _CHIP_DO_OUTRO_TIPO:
        raise ValueError(f'tipo deve ser "erradas" ou "duvidas", veio {tipo!r}')
    sopa = BeautifulSoup(html, "html.parser")
    conteudo = sopa.select_one("main.conteudo")
    if conteudo is None:
        return Relatorio(falhas=["main.conteudo ausente: o HTML não segue o template"])
    tipo = tipo or _tipo_do_documento(sopa)
    assuntos = _assuntos(plano)
    regioes = _regioes(conteudo)
    capa = sopa.select_one(".capa")
    rotulos = {id(tag): rotulo for rotulo, tag in regioes}
    textos = _textos_do_conteudo(conteudo)
    if capa is not None:
        rotulos[id(capa)] = "capa"
        textos.insert(0, _Texto("capa", _texto(capa)))

    relatorio = Relatorio(
        falhas=[*_falhas_de_sobras(sopa, html, rotulos), *_falhas_de_h2_duplicado(sopa),
                *_falhas_do_plano(regioes, assuntos), *_falhas_de_aninhamento(regioes),
                *_falhas_de_tabelas(sopa, rotulos), *_falhas_de_links(sopa), *_falhas_de_texto(textos)],
        avisos=[*_avisos_de_termos(textos), *_avisos_de_preambulo(textos)])
    medidas = []
    for bid, frag in _blocos(regioes, assuntos).items():
        itens = assuntos[bid]["itens"]
        relatorio.falhas += [*_falhas_de_minimos(bid, frag, itens), *_falhas_do_cartao(bid, frag, itens),
                             *_falhas_de_trocado(bid, frag), *_falhas_de_matadores(bid, frag),
                             *_falhas_de_chips(bid, frag, tipo), *_falhas_de_marcacao(bid, frag)]
        relatorio.avisos += [*_avisos_do_bloco(bid, frag), *_avisos_de_regra_mudou(bid, frag)]
        medidas.append((bid, _comprimento(frag), itens))
    relatorio.avisos += _avisos_de_densidade(medidas)
    return relatorio
