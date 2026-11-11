"""Leitura dos exports de questões (extensão do usuário sobre o TEC Concursos).

Lê o export e devolve um dicionário padronizado, igual para qualquer formato de
entrada. Contrato com a extensão (`extensao-chrome/src/`): `render/html.js` e
`render/markdown.js` (os dois formatos), `lib/resposta-aluno.js` (etiquetas do aluno),
`lib/como-ler.js` (marcas de gabarito), `lib/questao-status.js` (frase de escopo),
`lib/plano-gravacao.js` (nomes dos arquivos e das partes do Markdown), `lib/images.js`
(imagens embutidas no HTML), `lib/imagens-md.js` (imagens salvas ao lado do Markdown),
`lib/ficha-questao.js` (a ficha de dados do schema 2) e `lib/comentario-completo.js` (aviso do
comentário); formatos descritos no design, seções 4.1 a 4.2.

Uso:  python extrair_tec.py <saida.json> <export> [--tipo erradas|duvidas]
Saída: 0 ok; 2 tipo indefinido (imprime "TIPO INDEFINIDO: <arquivo>"); 1 o arquivo
não é um export ou tem versão desconhecida.

Para aceitar outro formato de arquivo, escreva um leitor `(Path) -> dict` que
devolva `titulo`, `escopo`, `formato_export` e `questoes`, e registre-o em
`_LEITORES` pela extensão do arquivo. `extrair_arquivo` cuida do resto (tipo do
arquivo e resposta inferida).
"""
import argparse
import base64
import binascii
import json
import re
import shutil
import sys
import unicodedata
import urllib.parse
from collections import Counter
from pathlib import Path

from bs4 import BeautifulSoup
from bs4.element import NavigableString, Tag

# --- texto limpo ----------------------------------------------------------

# Sentinelas internas (área de uso privado do Unicode) para marcar quebras e
# riscados enquanto o texto é montado; viram "\n", "\n\n" e "~~" no fim.
_LINHA = "\ue000"
_BLOCO = "\ue001"
_RISCA_ABRE = "\ue002"
_RISCA_FECHA = "\ue003"
# Dentro de <pre> as quebras e os espaços valem: ficam protegidos da compactação de espaços.
_PRE_QUEBRA = "\ue004"
_PRE_ESPACO = "\ue005"

_TAGS_BLOCO = frozenset({
    "p", "div", "blockquote", "ul", "ol", "table", "pre", "hr", "section",
    "article", "h1", "h2", "h3", "h4", "h5", "h6",
})
_TAGS_LINHA = frozenset({"li", "tr"})
_TAGS_CELULA = frozenset({"td", "th"})
_TAGS_RISCADO = frozenset({"s", "del", "strike"})
_TAGS_IGNORADAS = frozenset({"style", "script"})


def _texto_pre(no: Tag) -> str:
    """Texto do <pre> com quebras de linha e recuo (tabulação vira 4 colunas) protegidos."""
    codigo = no.get_text().replace("\r", "").replace("\xa0", " ").expandtabs(4).strip("\n")
    return codigo.replace(" ", _PRE_ESPACO).replace("\n", _PRE_QUEBRA)


def _coletar(no, partes: list[str], ignorar_classes: frozenset[str]) -> None:
    """Percorre o nó acrescentando em `partes` o texto e as sentinelas de quebra."""
    if isinstance(no, Tag):
        nome = no.name
        if nome in _TAGS_IGNORADAS or ignorar_classes.intersection(no.get("class", [])):
            return
        if nome == "br":
            partes.append(_LINHA)
            return
        marca = _BLOCO if nome in _TAGS_BLOCO else _LINHA if nome in _TAGS_LINHA else ""
        if nome in ("ul", "ol") and no.find_parent("li"):
            marca = _LINHA  # lista dentro de item: sem linha em branco
        partes.append(marca)
        if nome == "pre":
            partes.extend([_texto_pre(no), marca])
            return
        if nome in _TAGS_RISCADO:
            partes.append(_RISCA_ABRE)
        for filho in no.children:
            _coletar(filho, partes, ignorar_classes)
        if nome in _TAGS_RISCADO:
            partes.append(_RISCA_FECHA)
        if nome in _TAGS_CELULA:
            partes.append(" ")
        partes.append(marca)
    elif type(no) is NavigableString:  # exclui comentários, doctype etc.
        partes.append(str(no))


def _juntar(partes: list[str]) -> str:
    """Transforma as partes coletadas no texto final."""
    texto = re.sub("[\u200b\ufeff]", "", "".join(partes))
    texto = re.sub(r"\s+", " ", texto)  # inclui \n do HTML e &nbsp;
    # O espaço que sobra dentro de um riscado vai para fora das marcas.
    texto = re.sub(f"{_RISCA_ABRE}( +)", rf"\1{_RISCA_ABRE}", texto)
    texto = re.sub(f"( +){_RISCA_FECHA}", rf"{_RISCA_FECHA}\1", texto)
    texto = texto.replace(_RISCA_ABRE + _RISCA_FECHA, "")
    # Uma sequência de quebras vira uma só; vence a maior (bloco > linha).
    quebras = f"{_LINHA}{_BLOCO}"
    texto = re.sub(
        f"[ {quebras}]*[{quebras}][ {quebras}]*",
        lambda m: "\n\n" if _BLOCO in m.group() else "\n",
        texto,
    )
    texto = texto.replace(_RISCA_ABRE, "~~").replace(_RISCA_FECHA, "~~").strip()
    return texto.replace(_PRE_ESPACO, " ").replace(_PRE_QUEBRA, "\n")


def _texto(no, ignorar_classes: frozenset[str] = frozenset()) -> str:
    partes: list[str] = []
    _coletar(no, partes, ignorar_classes)
    return _juntar(partes)


def texto_limpo(fragmento_html: str) -> str:
    """Texto do fragmento sem tags, com entidades resolvidas e espaços colapsados.

    Parágrafos, itens de lista e `<br>` viram quebra de linha; blocos ficam
    separados por linha em branco; `<s>`/`<del>` viram `~~…~~`. O conteúdo de
    `<pre>` (código) mantém as quebras de linha e o recuo.
    """
    return _texto(BeautifulSoup(fragmento_html, "html.parser"))


# --- apoio ----------------------------------------------------------------

def _sem_acento(texto: str) -> str:
    """Minúsculas e sem acentos, para comparar nomes e frases."""
    decomposto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c)).lower()


def _espacos(texto: str) -> str:
    return " ".join(texto.split())


# --- campos comuns a todos os formatos ----------------------------------------

# Textos da etiqueta do aluno (src/lib/resposta-aluno.js da extensão): `span.ec-tag-aluno`
# no HTML e o que vem depois de "(gabarito … ✓|✗) — " no Markdown. As quatro primeiras vão
# numa alternativa incorreta ("você também já marcou" só nos exports anteriores a 2026-10-25);
# a de acerto com dúvida vai na correta quando a última resolução foi acerto: antes de
# 2026-10-25, só nos exports de dúvidas; desde então, em qualquer export.
_ETIQUETAS_ALUNO = {
    "sua resposta — errou": "errou",
    "você já errou esta (depois acertou)": "errou_depois_acertou",
    "você também já marcou": "tambem_marcou",
    "sua resposta neste caderno — errou": "errou_neste_caderno",
    "sua resposta — acertou, mas ficou em dúvida entre as outras": "acertou_duvida",
}
# Etiquetas de uma alternativa incorreta que o aluno marcou.
_ETIQUETAS_ERRO = frozenset({"errou", "errou_depois_acertou", "errou_neste_caderno", "tambem_marcou"})
# Qual etiqueta diz a resposta do aluno, em ordem: o acerto com dúvida é a última resolução
# (vence um erro antigo); depois o erro que ele marcou; por último a segunda marcação.
_PRIORIDADE_DA_RESPOSTA = (("acertou_duvida",), ("errou", "errou_depois_acertou", "errou_neste_caderno"),
                           ("tambem_marcou",))
# Nas erradas o resumo parte do erro: o acerto com dúvida só diz que a última resolução foi acerto.
_PRIORIDADE_NAS_ERRADAS = _PRIORIDADE_DA_RESPOSTA[1:]

_ESCOPOS = frozenset({"erros", "duvidas", "filtrado"})


def _etiqueta_do_aluno(texto: str) -> str:
    """Código da etiqueta do aluno ("errou", …); falha se o texto não for um dos conhecidos."""
    if texto not in _ETIQUETAS_ALUNO:
        raise ValueError(
            f"etiqueta do aluno desconhecida: {texto!r}. O formato do export mudou; "
            "atualize _ETIQUETAS_ALUNO em extrair_tec.py."
        )
    return _ETIQUETAS_ALUNO[texto]


def _formato_da_questao(alternativas: list[dict]) -> str:
    """CE quando as alternativas são só "Certo"/"Errado"; senão ME."""
    textos = {_sem_acento(a["texto"]) for a in alternativas}
    return "CE" if textos and textos <= {"certo", "errado"} else "ME"


def _resposta_pela_etiqueta(alternativas: list[dict], prioridade: tuple = _PRIORIDADE_DA_RESPOSTA) -> str | None:
    for grupo in prioridade:
        for alt in alternativas:
            if alt["aluno"] in grupo:
                return alt["letra"]
    return None


# --- ficha de dados do schema 2 (src/lib/ficha-questao.js da extensão) -------------------

_NAO_DISPONIVEL = "não disponível"
_SEM_RESOLUCAO = "nunca resolvida"
# "3 erros, 1 acerto; última resolução em 23/10/2026[ — ⚠ errou 2 vezes ou mais]" (a data pode faltar)
_HISTORICO = re.compile(r"(\d+) erros?, (\d+) acertos?(?:; última resolução em (\d{2}/\d{2}/\d{4}))?")
_ERROS_DA_REINCIDENCIA = 2   # a extensão avisa "errou 2 vezes ou mais" a partir daqui


def _valor_da_ficha(ficha: dict, campo: str) -> str | None:
    """O valor do campo, ou None quando falta ou a extensão escreveu "não disponível"."""
    valor = _espacos(ficha.get(campo, ""))
    return None if valor in ("", _NAO_DISPONIVEL) else valor


def _historico_da_ficha(valor: str | None) -> dict | None:
    """O campo `historico` da ficha como `{erros, acertos, ultima_resolucao, reincidente}`; None se não há dado."""
    if valor is None:
        return None
    if valor == _SEM_RESOLUCAO:
        erros, acertos, data = 0, 0, None
    else:
        achado = _HISTORICO.match(valor)
        if achado is None:
            raise ValueError(
                f"historico desconhecido na ficha: {valor!r}. O formato do export mudou; "
                "atualize _HISTORICO em extrair_tec.py."
            )
        erros, acertos, data = int(achado[1]), int(achado[2]), achado[3]
    return {"erros": erros, "acertos": acertos, "ultima_resolucao": data, "reincidente": erros >= _ERROS_DA_REINCIDENCIA}


def _dados_da_ficha(ficha: dict | None) -> dict:
    """Os quatro campos que a ficha acrescenta à questão; todos None num export sem ficha."""
    ficha = ficha or {}
    return {
        "resposta_ultima": _valor_da_ficha(ficha, "sua_resposta"),   # a ÚLTIMA resolução, ex. "Certo (errou)"
        "historico": _historico_da_ficha(_valor_da_ficha(ficha, "historico")),
        "assunto_caminho": _valor_da_ficha(ficha, "assunto"),
        "comentario_situacao": _valor_da_ficha(ficha, "comentario"),
    }


def _montar_questao(
    *, tec_id: str, numero: str, disciplina: str, assunto_tec: str, enunciado: str,
    alternativas: list[dict], comentario: str, imagens: list[str], embutidas: list[str] = (),
    ficha: dict | None = None, imagens_arquivo: list[str] = (),
) -> dict:
    """A questão no formato padronizado, igual para qualquer formato de entrada. `imagens`:
    endereços remotos; `embutidas`: os `data:image/…` do HTML e `imagens_arquivo`: os arquivos salvos
    ao lado do Markdown (o `preparar` copia os dois para `entrada/imagens`); `ficha`: os campos
    `chave → valor` da ficha do schema 2, quando o export a tem."""
    resposta = _resposta_pela_etiqueta(alternativas)
    return {
        "tec_id": tec_id,
        "numero": numero,
        "disciplina": disciplina,
        "assunto_tec": assunto_tec,
        "formato": _formato_da_questao(alternativas),
        "enunciado": enunciado,
        "alternativas": alternativas,
        "gabarito": next((a["letra"] for a in alternativas if a["correta"]), None),
        "resposta_aluno": resposta,
        "resposta_origem": "etiqueta" if resposta else None,
        "comentario": comentario,
        "imagens_remotas": bool(imagens),
        "imagens": imagens,
        "imagens_embutidas": list(dict.fromkeys(embutidas)),  # a mesma imagem duas vezes: uma só
        "imagens_arquivo": list(dict.fromkeys(imagens_arquivo)),
        **_dados_da_ficha(ficha),
    }


# --- leitura do HTML (legado e atual) -----------------------------------------

_CLASSES_ETIQUETA = frozenset({"ec-tag-gabarito", "ec-tag-incorreta", "ec-tag-aluno"})
# Imagem que a extensão conseguiu baixar vai embutida no HTML (src/lib/images.js); a que falhou fica remota.
_DATA_IMAGEM = re.compile(r"^data:image/", re.IGNORECASE)


def _ler_alternativa(li: Tag) -> dict | None:
    """Alternativa do HTML; None para o `<li>` do aviso "gabarito não disponível"."""
    opcao = li.select_one(".questao-enunciado-alternativa-opcao")
    corpo = li.select_one(".questao-enunciado-alternativa-texto")
    if opcao is None or corpo is None:
        return None
    etiquetas = [_etiqueta_do_aluno(_espacos(marca.get_text())) for marca in corpo.select(".ec-tag-aluno")]
    return {
        "letra": _espacos(opcao.get_text()),
        "texto": _texto(corpo, _CLASSES_ETIQUETA),
        "correta": "correcao" in li.get("class", []),
        "aluno": etiquetas[0] if etiquetas else None,
    }


def _ler_cabecalho(bloco: Tag) -> tuple[str, str, str, str]:
    """(número, id do TEC, disciplina, assunto) do `.ec-questao-cabecalho`."""
    cabecalho = bloco.select_one(".ec-questao-cabecalho")
    if cabecalho is None:
        raise ValueError("questão sem cabeçalho (.ec-questao-cabecalho): o formato do export mudou")
    partes = [_espacos(p) for p in cabecalho.get_text().split("•")]
    numero, resto = partes[0], partes[1:]
    tec_id = ""
    if resto and resto[0].startswith("#"):
        tec_id, resto = resto[0][1:], resto[1:]
    disciplina = resto[0] if resto else ""
    return numero, tec_id, disciplina, " • ".join(resto[1:])


def _ler_ficha_html(bloco: Tag) -> dict:
    """`chave → texto` de `dl.ec-ficha dd[data-campo]` (render/html.js); o `dt` não serve de chave."""
    return {dd["data-campo"]: _espacos(dd.get_text()) for dd in bloco.select("dl.ec-ficha dd[data-campo]")}


def _ler_questao(bloco: Tag, com_ficha: bool = False) -> dict:
    numero, tec_id, disciplina, assunto = _ler_cabecalho(bloco)
    enunciado = next(
        (e for e in bloco.select(".questao-enunciado-texto") if e.find_parent(class_="ec-comentario") is None),
        None,
    )
    comentario = bloco.select_one(".ec-comentario > .questao-enunciado-texto")
    alternativas = [
        alt
        for alt in (_ler_alternativa(li) for li in bloco.select("ul.questao-enunciado-alternativas > li"))
        if alt is not None
    ]
    return _montar_questao(
        tec_id=tec_id,
        numero=numero,
        disciplina=disciplina,
        assunto_tec=assunto,
        enunciado=_texto(enunciado) if enunciado is not None else "",
        alternativas=alternativas,
        comentario=_texto(comentario) if comentario is not None else "",
        imagens=[img["src"] for img in bloco.find_all("img", src=re.compile(r"^https?://"))],
        embutidas=[img["src"] for img in bloco.find_all("img", src=_DATA_IMAGEM)],
        ficha=_ler_ficha_html(bloco) if com_ficha else None,
    )


def _escopo_do_html(soup: BeautifulSoup) -> str | None:
    """"erros", "duvidas", "filtrado" ou None: frase de escopo primeiro, depois "escopo: …"."""
    frase = soup.select_one("p.ec-doc-escopo")
    if frase is not None:
        texto = _sem_acento(frase.get_text())
        if "aluno errou" in texto:
            return "erros"
        if "ficou em duvida" in texto:
            return "duvidas"
    info = soup.select_one(".ec-doc-info")
    if info is not None:
        achado = re.search(r"escopo:\s*([^•]+)", info.get_text())
        if achado and _sem_acento(achado.group(1)).strip() in _ESCOPOS:
            return _sem_acento(achado.group(1)).strip()
    return None


def _titulo_do_html(soup: BeautifulSoup, caminho: Path) -> str:
    for seletor in ("header.ec-doc-cabecalho h1", "title"):
        achado = soup.select_one(seletor)
        if achado is not None and _espacos(achado.get_text()):
            return _espacos(achado.get_text())
    return caminho.stem


_PARCIAL_NO_TITULO = re.compile(r" - parcial \d+ de \d+$")


def _completude_do_html(soup: BeautifulSoup, titulo: str) -> dict:
    """O que o cabeçalho do HTML diz da completude: "… exportada(s) de N" e "N questão(ões) falharam".
    Interrompida só se sabe pelo título ("… - parcial N de M", src/lib/plano-gravacao.js)."""
    info = soup.select_one(".ec-doc-info")
    aviso = soup.select_one(".ec-doc-aviso")
    no_caderno = re.search(r"exportada\(s\) de (\d+)", info.get_text()) if info is not None else None
    falhas = re.search(r"(\d+) questão\(ões\) falharam", aviso.get_text()) if aviso is not None else None
    return {
        "questoes_no_caderno": int(no_caderno[1]) if no_caderno else None,
        "questoes_com_falha": int(falhas[1]) if falhas else 0,
        "exportacao_interrompida": True if _PARCIAL_NO_TITULO.search(titulo) else None,
    }


_SCHEMA_HTML_COM_FICHA = "2"


def _html_tem_ficha(soup: BeautifulSoup, nome: str) -> bool:
    """O `<meta name="tec-export-schema">` do HTML com ficha (render/html.js); sem ele, o HTML é o de antes."""
    meta = soup.find("meta", attrs={"name": "tec-export-schema"})
    if meta is None:
        return False
    versao = str(meta.get("content", "")).strip()
    if versao != _SCHEMA_HTML_COM_FICHA:
        raise ValueError(
            f"tec-export-schema {versao} não suportado em {nome} (esperado {_SCHEMA_HTML_COM_FICHA}): "
            "o formato do export mudou; atualize extrair_tec.py."
        )
    return True


def _ler_html(caminho: Path) -> dict:
    soup = BeautifulSoup(caminho.read_text(encoding="utf-8"), "html.parser")
    atual = soup.select_one("main.ec-folha") is not None or soup.select_one("nav#ec-sumario") is not None
    com_ficha = _html_tem_ficha(soup, caminho.name)
    for tag in soup(["style", "script", "nav"]):
        tag.decompose()
    blocos = soup.select("div.questao")
    if not blocos:
        raise ValueError(f"nenhuma questão encontrada em {caminho.name}")
    titulo = _titulo_do_html(soup, caminho)
    return {
        "titulo": titulo,
        "escopo": _escopo_do_html(soup),
        "formato_export": "html-atual" if atual else "html-legado",
        "caderno_id": None,  # o HTML não traz o caderno nem partes: a extensão nunca o divide
        "parte": None,
        "partes": None,
        **_completude_do_html(soup, titulo),
        "questoes": [_ler_questao(bloco, com_ficha) for bloco in blocos],
    }


# --- leitura do Markdown (schema_version 1 e 2, design §4.1.2) -----------------------

_SCHEMAS_MARKDOWN = (1, 2)

_FRONTMATTER = re.compile(r"\A---\n(.*?)\n---[ \t]*(?:\n|\Z)", re.DOTALL)
_CABECA_QUESTAO = re.compile(r"^## Questão (\S+)(?: — (.*))?$", re.MULTILINE)
_CABECA_SECAO = re.compile(r"^### (Enunciado|Alternativas|Comentário do professor)\b.*$", re.MULTILINE)
_ITEM_ALTERNATIVA = re.compile(r"^- \*\*(\w+)\)\*\* ?", re.MULTILINE)
# Marca de gabarito no fim do item; o que vem depois de " — " é a etiqueta do aluno
# (que também tem " — " dentro, como em "sua resposta — errou").
_MARCA_GABARITO = re.compile(r"\s*\((gabarito correto ✓|gabarito incorreto ✗)\)(?: — (.+))?\s*\Z")
# `[imagem omitida: descrição](url)`, solto ou dentro de outro link (aí a descrição vem com `\]`).
_IMAGEM_OMITIDA = re.compile(r"imagem omitida:(?:\\.|[^\\\]\n])*?\\?\]\((https?://[^)\s]+)\)")
# Imagem que a extensão salvou ao lado do .md (schema 2): `![descrição](imagens/Q6-comentario-1.png)`. Só
# `imagens/{arquivo}`, sem outro nível de pasta: nada de sair de `imagens/`. O rótulo pode ter `\]`.
_IMAGEM_LOCAL = re.compile(r"!\[(?:\\.|[^\\\]\n])*\]\(imagens/([^/\\)\s]+)\)")
# Linha da ficha de dados do schema 2, logo abaixo do título da questão: `- chave: valor`.
_ITEM_FICHA = re.compile(r"^- ([a-z_]+): (.*)$", re.MULTILINE)
# Avisos que a extensão acrescenta no fim das seções; não são conteúdo da questão.
_AVISO_EXPORTADOR = re.compile(
    r"^> ⚠ (?:(?:O enunciado contém|Uma ou mais alternativas contêm|O comentário do professor contém) "
    r"|Comentário possivelmente incompleto: ).*$",
    re.MULTILINE,
)
_SECAO_VAZIA = frozenset({"_(sem enunciado)_", "_(comentário vazio)_"})


def _valor_yaml(bruto: str):
    """Valor de uma linha `chave: valor`: texto entre aspas (com escapes), booleano, inteiro ou texto."""
    bruto = bruto.strip()
    if len(bruto) >= 2 and bruto[0] == bruto[-1] == '"':
        return re.sub(r'\\(["\\])', r"\1", bruto[1:-1])
    if bruto in ("true", "false"):
        return bruto == "true"
    return int(bruto) if re.fullmatch(r"-?\d+", bruto) else bruto


def _ler_frontmatter(texto: str) -> tuple[dict, str]:
    """(campos, corpo): o YAML simples do início do arquivo, só pares `chave: valor` e listas."""
    achado = _FRONTMATTER.match(texto)
    if achado is None:
        return {}, texto
    campos: dict = {}
    chave = None
    for linha in achado.group(1).split("\n"):
        item = re.match(r"\s+-\s+(.*)$", linha)
        par = re.match(r"([A-Za-z_][\w-]*):\s*(.*)$", linha)
        if item and isinstance(campos.get(chave), list):
            campos[chave].append(_valor_yaml(item.group(1)))
        elif par:
            chave = par.group(1)
            campos[chave] = _valor_yaml(par.group(2)) if par.group(2).strip() else []
    return campos, texto[achado.end():]


def _corpo_secao(secao: str) -> str:
    """Texto da seção sem os avisos da extensão e sem os marcadores de seção vazia."""
    texto = _AVISO_EXPORTADOR.sub("", secao).strip()
    return "" if texto in _SECAO_VAZIA else texto


def _ler_alternativas_markdown(secao: str) -> list[dict]:
    """Itens `- **L)** texto (gabarito …)[ — etiqueta]`; a continuação de um item tem 2 espaços de recuo."""
    partes = _ITEM_ALTERNATIVA.split(_corpo_secao(secao))  # [abertura, letra, texto, letra, texto, …]
    alternativas = []
    for letra, bruto in zip(partes[1::2], partes[2::2]):
        marca = _MARCA_GABARITO.search(bruto)
        texto = bruto[:marca.start()] if marca else bruto
        etiqueta = marca.group(2) if marca else None
        alternativas.append({
            "letra": letra,
            "texto": re.sub(r"(?m)^  ", "", texto).strip(),
            "correta": bool(marca) and marca.group(1) == "gabarito correto ✓",
            "aluno": _etiqueta_do_aluno(_espacos(etiqueta)) if etiqueta else None,
        })
    return alternativas


def _imagens_do_arquivo(texto: str, numero: str, caminho: Path) -> list[str]:
    """Os arquivos de `imagens/` citados no texto da questão, como caminhos absolutos. Arquivo que não está
    ao lado do .md: `AVISO:` no stderr, e a imagem fica de fora (sem URL, não há o que baixar)."""
    achadas = []
    for nome in dict.fromkeys(_IMAGEM_LOCAL.findall(texto)):
        arquivo = (caminho.parent / "imagens" / nome).resolve()
        if arquivo.is_file():
            achadas.append(str(arquivo))
        else:
            print(f"AVISO: a imagem imagens/{nome} da Q{numero} não está ao lado de {caminho.name}; "
                  "o resumo segue sem ela.", file=sys.stderr)
    return achadas


def _dados_de_identificacao(ficha: dict, tema: str, abertura: str) -> tuple[str, str, str]:
    """(id do TEC, disciplina, assunto folha). Com ficha (schema 2) vêm dela: matéria, e a folha é o último
    trecho do caminho do assunto, como no cabeçalho do HTML; sem ela, da frase de abertura e do título."""
    if ficha:
        caminho = _valor_da_ficha(ficha, "assunto") or ""
        return (_valor_da_ficha(ficha, "id_questao") or "", _valor_da_ficha(ficha, "materia") or "",
                caminho.rpartition(" › ")[2])
    disciplina, _, assunto = tema.partition(" › ")
    tec_id = re.search(r"\[#([^\]]+)\]\(", abertura)
    return (tec_id.group(1) if tec_id else "", disciplina.strip(), assunto.strip())


def _ler_questao_markdown(numero: str, tema: str, texto: str, caminho: Path) -> dict:
    """Uma questão: `numero` e `tema` vêm do título `## Questão …`; `texto` é o que vem depois dele;
    `caminho` é o .md (as imagens salvas ficam em `imagens/`, ao lado dele)."""
    achados = list(_CABECA_SECAO.finditer(texto))
    abertura = texto[:achados[0].start()] if achados else texto
    secoes = {
        a.group(1): texto[a.end():(achados[i + 1].start() if i + 1 < len(achados) else len(texto))]
        for i, a in enumerate(achados)
    }
    ficha = dict(_ITEM_FICHA.findall(abertura))
    if "id_questao" not in ficha:   # schema 1 e discursivas: sem ficha
        ficha = {}
    tec_id, disciplina, assunto_tec = _dados_de_identificacao(ficha, tema, abertura)
    return _montar_questao(
        tec_id=tec_id,
        numero=f"Q{numero}",
        disciplina=disciplina,
        assunto_tec=assunto_tec,
        enunciado=_corpo_secao(secoes.get("Enunciado", "")),
        alternativas=_ler_alternativas_markdown(secoes.get("Alternativas", "")),
        comentario=_corpo_secao(secoes.get("Comentário do professor", "")),
        imagens=_IMAGEM_OMITIDA.findall(texto),
        ficha=ficha,
        imagens_arquivo=_imagens_do_arquivo(texto, numero, caminho),
    )


def _eh_indice(campos: dict) -> bool:
    """O arquivo de índice de um export em partes (`renderMarkdownIndex` da extensão)."""
    tags = campos.get("tags")
    return (isinstance(tags, list) and "indice" in tags) or str(campos.get("titulo", "")).endswith(" — índice")


def _inteiro(valor) -> int | None:
    return valor if isinstance(valor, int) and not isinstance(valor, bool) else None


def _ler_markdown(caminho: Path) -> dict:
    campos, corpo = _ler_frontmatter(caminho.read_text(encoding="utf-8").lstrip("\ufeff"))
    versao = campos.get("schema_version")
    if versao is None:
        raise ValueError(
            f"schema_version ausente em {caminho.name}: não parece um export Markdown da extensão"
        )
    if versao not in _SCHEMAS_MARKDOWN:
        raise ValueError(
            f"schema_version {versao} não suportado em {caminho.name} (esperado 1 ou 2): "
            "o formato do export mudou; atualize extrair_tec.py."
        )
    if _eh_indice(campos):
        raise ValueError(
            f"{caminho.name} é o índice de um export em partes: passe as partes "
            "(os arquivos '… - parte N.md' da mesma pasta), todas juntas, sem o índice"
        )
    cabecas = list(_CABECA_QUESTAO.finditer(corpo))
    if not cabecas:
        raise ValueError(f"nenhuma questão encontrada em {caminho.name}")
    fins = [c.start() for c in cabecas[1:]] + [len(corpo)]
    escopo = _sem_acento(str(campos.get("escopo", ""))).strip()
    interrompida = campos.get("exportacao_interrompida")
    return {
        "titulo": str(campos.get("titulo") or caminho.stem),
        "escopo": escopo if escopo in _ESCOPOS else None,
        "formato_export": "markdown",
        "caderno_id": campos.get("caderno_id"),
        "parte": _inteiro(campos.get("parte")),
        "partes": _inteiro(campos.get("partes")),
        "questoes_no_caderno": _inteiro(campos.get("questoes_no_caderno")),
        "questoes_com_falha": _inteiro(campos.get("questoes_com_falha")),
        "exportacao_interrompida": interrompida if isinstance(interrompida, bool) else None,
        "questoes": [
            _ler_questao_markdown(c.group(1), c.group(2) or "", corpo[c.end():fim], caminho)
            for c, fim in zip(cabecas, fins)
        ],
    }


# --- tipo do arquivo e resposta inferida (design §4.2) ----------------------

_TIPO_POR_ESCOPO = {"erros": "erradas", "duvidas": "duvidas"}


def _tipo_pelo_texto(texto: str) -> str | None:
    """"errad"/"erro" => erradas; "duvid" => duvidas. Os dois juntos não decidem."""
    t = _sem_acento(texto)
    erradas = re.search(r"(?<![a-z])(errad|erro)", t) is not None
    duvidas = re.search(r"(?<![a-z])duvid", t) is not None
    if erradas != duvidas:
        return "erradas" if erradas else "duvidas"
    return None


def _errou_pela_etiqueta(questao: dict) -> bool:
    """Alguma incorreta marcada pelo aluno e nenhum acerto com dúvida (que é a última resolução)."""
    etiquetas = {a["aluno"] for a in questao["alternativas"]}
    return bool(etiquetas & _ETIQUETAS_ERRO) and "acertou_duvida" not in etiquetas


def _decidir_tipo(nome_arquivo: str, titulo: str, escopo: str | None, questoes: list[dict]) -> str | None:
    """Na ordem do design: escopo, nome do arquivo, título, etiquetas de erro do aluno, sem pista (None)."""
    if escopo in _TIPO_POR_ESCOPO:
        return _TIPO_POR_ESCOPO[escopo]
    for texto in (nome_arquivo, titulo):
        tipo = _tipo_pelo_texto(texto)
        if tipo:
            return tipo
    if questoes and all(_errou_pela_etiqueta(q) for q in questoes):
        return "erradas"
    return None


def _resposta_nas_erradas(questao: dict) -> dict:
    """Nas erradas, a resposta do aluno é o erro que ele marcou, e não o acerto com dúvida."""
    resposta = _resposta_pela_etiqueta(questao["alternativas"], _PRIORIDADE_NAS_ERRADAS)
    return {**questao, "resposta_aluno": resposta, "resposta_origem": "etiqueta" if resposta else None}


def _inferir_resposta(questao: dict) -> dict:
    """Em C/E de erradas sem etiqueta, a resposta do aluno é o oposto do gabarito."""
    if questao["formato"] != "CE" or questao["resposta_aluno"] or questao["gabarito"] not in ("C", "E"):
        return questao
    oposta = "E" if questao["gabarito"] == "C" else "C"
    return {**questao, "resposta_aluno": oposta, "resposta_origem": "inferida"}


# --- entrada principal ----------------------------------------------------

_LEITORES = {".html": _ler_html, ".htm": _ler_html, ".md": _ler_markdown}

_TIPOS = ("erradas", "duvidas")


class TipoIndefinido(ValueError):
    """Nada no export diz se ele é de erradas ou de dúvidas (design §4.2): a skill pergunta ao usuário."""


def _conferir_tipo(tipo_forcado: str | None) -> None:
    if tipo_forcado is not None and tipo_forcado not in _TIPOS:
        raise ValueError(f"tipo inválido: {tipo_forcado!r} (use 'erradas' ou 'duvidas')")


def _ler_arquivo(caminho: Path) -> dict:
    """O que o leitor do formato devolve, mais o nome do arquivo (`arquivo`)."""
    caminho = Path(caminho)
    leitor = _LEITORES.get(caminho.suffix.lower())
    if leitor is None:
        raise ValueError(f"formato de arquivo não suportado: {caminho.suffix!r} ({caminho.name})")
    return {"arquivo": caminho.name, **leitor(caminho)}


def _com_tipo(lido: dict, tipo_forcado: str | None) -> dict:
    """`lido` com o tipo (forçado ou detectado) e, no HTML legado de erradas, a resposta inferida."""
    tipo = tipo_forcado or _decidir_tipo(lido["arquivo"], lido["titulo"], lido["escopo"], lido["questoes"])
    questoes = lido["questoes"]
    if tipo == "erradas":
        questoes = [_resposta_nas_erradas(q) for q in questoes]
    if lido["formato_export"] == "html-legado" and tipo == "erradas":
        questoes = [_inferir_resposta(q) for q in questoes]
    return {**lido, "tipo": tipo, "questoes": questoes}


def extrair_arquivo(caminho: Path, tipo_forcado: str | None = None) -> dict:
    """Lê um export e devolve o dicionário padronizado (arquivo, titulo, escopo,
    formato_export, caderno_id, parte, partes, tipo, questoes). Falha com ValueError se o
    formato não for suportado, se não houver nenhuma questão ou, no Markdown, se
    `schema_version` não for 1 ou 2 (no HTML, se o `tec-export-schema` não for 2) ou o arquivo for o
    índice de um export em partes. Cada questão leva `resposta_ultima`, `historico`, `assunto_caminho`
    e `comentario_situacao` (lidos da ficha do schema 2; None num export sem ela) e `imagens_arquivo`
    (as imagens salvas ao lado do .md, como caminhos absolutos). `tipo_forcado` ("erradas" ou "duvidas")
    vale mais que o tipo detectado.
    """
    _conferir_tipo(tipo_forcado)
    return _com_tipo(_ler_arquivo(caminho), tipo_forcado)


# --- export Markdown em partes (src/lib/plano-gravacao.js da extensão) ---------------

_SUFIXO_PARTE = re.compile(r" - parte \d+$")
_PROIBIDOS_NO_NOME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def _nome_de_arquivo(titulo: str) -> str:
    """O título como a extensão o põe no nome do arquivo (`sanitizeFilename` de src/lib/filename.js)."""
    return re.sub(r"^[\s.]+|[\s.]+$", "", _PROIBIDOS_NO_NOME.sub("_", titulo)) or "caderno"


def _base_das_partes(nomes: list[str], titulo: str) -> str:
    """O nome comum das partes (`{base} - parte N.md`, na subpasta `{base}`, ao lado de
    `{base} - índice.md`). Arquivos renomeados, sem base comum: o título sanitizado."""
    stems = [Path(nome).stem for nome in nomes]
    bases = {_SUFIXO_PARTE.sub("", stem) for stem in stems}
    if len(bases) == 1 and all(_SUFIXO_PARTE.search(stem) for stem in stems):
        return bases.pop()
    return _nome_de_arquivo(titulo)


def _juntar_partes(lidos: list[dict]) -> dict:
    """Um export só: o arquivo único, ou as partes de um mesmo export Markdown, na ordem das partes
    (a do frontmatter, não a dos argumentos). Arquivos de exports diferentes e parte repetida: ValueError."""
    if len(lidos) == 1 and not lidos[0]["partes"]:
        return lidos[0]
    nomes = ", ".join(lido["arquivo"] for lido in lidos)
    if any(not lido["partes"] for lido in lidos):
        raise ValueError(
            f"um export por resumo: {nomes} não são partes de um mesmo export Markdown. Rode um export "
            "de cada vez (o mesmo caderno em .html e em .md é um export só: use um dos dois)")
    if len({(lido["caderno_id"], lido["titulo"], lido["escopo"], lido["partes"]) for lido in lidos}) > 1:
        raise ValueError(
            f"um export por resumo: {nomes} são partes de exports diferentes "
            "(caderno, título, escopo ou número de partes)")
    contagem = Counter(lido["parte"] for lido in lidos)
    repetidas = sorted(parte for parte, n in contagem.items() if n > 1)
    if repetidas:
        raise ValueError(f"a parte {repetidas[0]} veio mais de uma vez: {nomes}")
    ordenados = sorted(lidos, key=lambda lido: lido["parte"] or 0)
    primeiro, total = ordenados[0], ordenados[0]["partes"]
    nomes_das_partes = [lido["arquivo"] for lido in ordenados]
    return {
        **primeiro,
        "arquivo": f"{_base_das_partes(nomes_das_partes, primeiro['titulo'])}.md",
        "arquivos_das_partes": nomes_das_partes,
        "partes_faltando": [n for n in range(1, total + 1) if n not in contagem],
        "questoes": [q for lido in ordenados for q in lido["questoes"]],
    }


# --- imagens embutidas no HTML -----------------------------------------------------

_URI_DE_IMAGEM = re.compile(r"data:image/([\w.+-]+)((?:;[^,;]*)*),(.*)", re.IGNORECASE | re.DOTALL)
_EXTENSOES_DE_IMAGEM = {"jpeg": ".jpg", "pjpeg": ".jpg", "svg+xml": ".svg"}
PASTA_IMAGENS = "entrada/imagens"


def _gravar_imagem(uri: str, dir_trabalho: Path, nome: str) -> str:
    """Decodifica `data:image/…` em `{dir_trabalho}/entrada/imagens/{nome}.{ext}` e devolve o caminho relativo."""
    achado = _URI_DE_IMAGEM.fullmatch(uri.strip())
    if achado is None:
        raise ValueError(f"imagem embutida ilegível em {nome}: {uri[:40]}…")
    subtipo, parametros, dados = achado[1].lower(), achado[2].lower(), achado[3]
    try:
        conteudo = (base64.b64decode(re.sub(r"\s+", "", dados)) if ";base64" in parametros
                    else urllib.parse.unquote_to_bytes(dados))
    except binascii.Error as erro:
        raise ValueError(f"imagem embutida ilegível em {nome}: {erro}") from erro
    relativo = f"{PASTA_IMAGENS}/{nome}{_EXTENSOES_DE_IMAGEM.get(subtipo, '.' + subtipo)}"
    destino = Path(dir_trabalho, relativo)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(conteudo)
    return relativo


def _copiar_imagem(origem: str, dir_trabalho: Path, nome: str) -> str:
    """Copia a imagem salva ao lado do .md para `{dir_trabalho}/entrada/imagens/{nome}{ext}`; devolve o caminho relativo."""
    origem = Path(origem)
    relativo = f"{PASTA_IMAGENS}/{nome}{origem.suffix.lower()}"
    destino = Path(dir_trabalho, relativo)
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(origem, destino)
    return relativo


def _trocar_embutidas(questao: dict, dir_trabalho: Path | None) -> dict:
    """A questão com `imagens_locais` (os arquivos gravados) no lugar dos `data:` de `imagens_embutidas` e dos
    caminhos de `imagens_arquivo`: as embutidas primeiro, e a numeração `{id}-{k}` segue nas do arquivo."""
    embutidas, arquivos = questao["imagens_embutidas"], questao["imagens_arquivo"]
    locais = [] if dir_trabalho is None else [
        *(_gravar_imagem(uri, dir_trabalho, f"{questao['id']}-{k}") for k, uri in enumerate(embutidas, 1)),
        *(_copiar_imagem(origem, dir_trabalho, f"{questao['id']}-{k}")
          for k, origem in enumerate(arquivos, len(embutidas) + 1)),
    ]
    consumidas = ("imagens_embutidas", "imagens_arquivo")
    return {**{c: v for c, v in questao.items() if c not in consumidas}, "imagens_locais": locais}


def preparar(caminhos: Path | list[Path], tipo_forcado: str | None = None,
             dir_trabalho: Path | None = None) -> dict:
    """O que as próximas etapas consomem: `export` (arquivo, titulo, escopo,
    formato_export, tipo, n, questoes_no_caderno, questoes_com_falha,
    exportacao_interrompida) e `questoes`, cada uma com o `id` interno (E1..En nas
    erradas, D1..Dn nas dúvidas, na ordem do arquivo).

    `caminhos` é um export ou as partes de um export Markdown, em qualquer ordem. As partes
    viram um export só: `arquivo` passa a ser `{base}.md` e o `export` ganha `partes` (os
    nomes, na ordem) e `partes_faltando` (os números que não vieram).
    As imagens embutidas no HTML (`data:`) são gravadas em `{dir_trabalho}/entrada/imagens/{id}-{k}.{ext}`
    e as salvas ao lado do Markdown (`imagens/…`) são copiadas para lá, continuando o `k`; todas ficam
    listadas em `imagens_locais` (caminhos relativos a `dir_trabalho`). Sem `dir_trabalho`
    (só em testes: a linha de comando sempre o passa), não são gravadas e a lista fica vazia.
    Levanta TipoIndefinido quando não há tipo detectado nem `tipo_forcado`, e ValueError
    para arquivos de exports diferentes, parte repetida ou o índice das partes.
    """
    _conferir_tipo(tipo_forcado)
    lista = [caminhos] if isinstance(caminhos, (str, Path)) else list(caminhos)
    lido = _com_tipo(_juntar_partes([_ler_arquivo(c) for c in lista]), tipo_forcado)
    tipo = lido["tipo"]
    if tipo is None:
        raise TipoIndefinido(f"nada em {lido['arquivo']} diz se é de erradas ou de dúvidas")
    prefixo = "E" if tipo == "erradas" else "D"
    questoes = [_trocar_embutidas({"id": f"{prefixo}{n}", **q}, dir_trabalho)
                for n, q in enumerate(lido["questoes"], 1)]
    export = {
        "arquivo": lido["arquivo"],
        "titulo": lido["titulo"],
        "escopo": lido["escopo"],
        "formato_export": lido["formato_export"],
        "tipo": tipo,
        "n": len(questoes),
        # completude dita pela extensão (None quando o formato não diz)
        "questoes_no_caderno": lido["questoes_no_caderno"],
        "questoes_com_falha": lido["questoes_com_falha"],
        "exportacao_interrompida": lido["exportacao_interrompida"],
    }
    if lido["partes"]:
        export.update(partes=lido["arquivos_das_partes"], partes_faltando=lido["partes_faltando"])
    return {"export": export, "questoes": questoes}


# --- linha de comando -----------------------------------------------------------

class _Argumentos(argparse.ArgumentParser):
    def error(self, message: str):
        # O código 2 é só de "tipo indefinido" (o padrão do argparse para erro de uso).
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: erro: {message}\n")


def _enumerar(numeros: list[int]) -> str:
    """[1, 3] → "1 e 3"; [1, 2, 3] → "1, 2 e 3"."""
    textos = [str(n) for n in numeros]
    return textos[0] if len(textos) == 1 else f"{', '.join(textos[:-1])} e {textos[-1]}"


def _relatar_partes(export: dict) -> None:
    faltando = export["partes_faltando"]
    total = len(export["partes"]) + len(faltando)
    print(f"export em partes: {len(export['partes'])} de {total} parte(s), na ordem das partes; "
          f"nome-base: {Path(export['arquivo']).stem}")
    if faltando:
        quais = f"falta a parte {faltando[0]}" if len(faltando) == 1 else f"faltam as partes {_enumerar(faltando)}"
        print(f"AVISO: {quais} de {total} deste export: o resumo sairia sem as questões delas. "
              "Pergunte ao usuário se segue assim ou se passa as que faltam.")


def _so_acertos_com_duvida(questoes: list[dict]) -> bool:
    """Nenhuma questão com erro marcado e ao menos uma com a etiqueta de acerto com dúvida."""
    etiquetas = {a["aluno"] for q in questoes for a in q["alternativas"]}
    return "acertou_duvida" in etiquetas and not etiquetas & _ETIQUETAS_ERRO


def main(argv: list[str] | None = None) -> int:
    """Grava o resultado de `preparar`. Saída: 0 ok (com `AVISO:` se faltar parte ou se o tipo
    declarado contradisser as etiquetas); 2 tipo
    indefinido; 1 não é um export, versão desconhecida, índice, exports diferentes ou arquivo ilegível.
    """
    ap = _Argumentos(description="Lê um export de questões (.html ou .md) e grava o JSON padronizado.")
    ap.add_argument("saida", type=Path, help="arquivo JSON de saída")
    ap.add_argument("export", type=Path, nargs="+",
                    help="export a ler; num export Markdown em partes, todas as partes (sem o índice)")
    ap.add_argument("--tipo", choices=_TIPOS, help="tipo do export, quando o arquivo não o indica")
    args = ap.parse_args(argv)
    try:
        resultado = preparar(args.export, args.tipo, dir_trabalho=args.saida.parent)
        args.saida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except TipoIndefinido:
        print(f"TIPO INDEFINIDO: {', '.join(p.name for p in args.export)}")
        return 2
    except (ValueError, OSError) as erro:
        print(f"ERRO: {erro}", file=sys.stderr)
        return 1
    info = resultado["export"]
    print(f"{info['n']} questões ({info['tipo']}, {info['formato_export']}) gravadas em {args.saida}")
    if "partes" in info:
        _relatar_partes(info)
    if info["tipo"] == "erradas" and args.tipo is None and _so_acertos_com_duvida(resultado["questoes"]):
        print("AVISO: o arquivo se declara de erradas, mas nenhuma questão traz erro marcado: só a etiqueta de "
              "acerto com dúvida. Pergunte ao usuário se é um caderno de dúvidas; se for, rode de novo com "
              "--tipo duvidas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
