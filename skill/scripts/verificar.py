"""Verifica o resumo montado: checagens estáticas e testes no Chromium.

Uso: python verificar.py <resumo.html> <plano.json>

Roda `checar` (checagens.py) e depois abre o arquivo por `file://` no Chromium (Playwright síncrono):
busca, marcador, retomada, checklist, impressão, rede e console. Grava em `<pasta do html>/_verif/` as
telas de 375, 820 e 1440 px, as telas de perto (`perto-*.png`) e o `resumo.pdf` (A4); a contagem de páginas só informa.
Saída: linhas `FALHA: …`, `AVISO: …` e `OK: …`, e por fim `RESULTADO: …`. Código 1 se houver falha.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from contextlib import contextmanager
from pathlib import Path

sys.dont_write_bytecode = True  # a skill é uma junção: importar checagens não pode deixar __pycache__ nela
from checagens import checar  # noqa: E402

# (largura, altura) de cada tela; a página inteira é capturada, a altura só define a janela
TELAS = ((375, 812), (820, 1180), (1440, 900))
LARGURA_PADRAO, ALTURA_PADRAO = 1440, 900
TIMEOUT_MS = 10_000
MS_POR_PAGINA = 1_000  # a captura da página inteira demora com o tamanho do documento
JANELA_DE_PERTO = (1280, 1400)  # telas de perto: um trecho em tamanho de leitura, para conferir o visual
MAX_CITADOS = 5  # quantos endereços ou erros aparecem numa linha de FALHA
FRACAO_RETOMADA = 0.6

_PAGINA_PDF = re.compile(rb"/Type\s*/Page(?![A-Za-z])")  # "/Type /Pages" (com s) é o índice, não uma página
_VERSAO_CHROMIUM = re.compile(r"chromium-(\d+)")


class Falha(Exception):
    """O que o teste esperava e não aconteceu; a mensagem vai na linha `FALHA: <nome> — <motivo>`."""


def exigir(condicao: bool, motivo: str) -> None:
    if not condicao:
        raise Falha(motivo)


def aguardar(motivo: str, esperar, *args, **kwargs) -> None:
    """`esperar(*args)` é uma espera do Playwright; se estourar o tempo, a falha é `motivo` (e não o timeout cru)."""
    try:
        esperar(*args, **kwargs)
    except Exception:
        raise Falha(motivo) from None


# --- relato ---------------------------------------------------------------------------------

class Relato:
    """Imprime as linhas do relatório e conta o que o `RESULTADO` resume."""

    def __init__(self) -> None:
        self.falhas = 0
        self.avisos = 0

    def falha(self, texto: str) -> None:
        self.falhas += 1
        print(f"FALHA: {texto}")

    def aviso(self, texto: str) -> None:
        self.avisos += 1
        print(f"AVISO: {texto}")

    def ok(self, nome: str) -> None:
        print(f"OK: {nome}")

    def executar(self, nome: str, teste, *args, silencioso: bool = False):
        """Roda `teste(*args)`: sem exceção é OK (calado se `silencioso`) e devolve o que o teste devolveu;
        `Falha` e erro do navegador viram FALHA e devolvem None."""
        try:
            resultado = teste(*args)
        except Falha as erro:
            self.falha(f"{nome} — {erro}")
        except Exception as erro:  # timeout e erro do Playwright também reprovam o teste, sem derrubar os outros
            self.falha(f"{nome} — {type(erro).__name__}: {_primeira_linha(erro)}")
        else:
            if not silencioso:
                self.ok(nome)
            return resultado
        return None


def _primeira_linha(erro: Exception) -> str:
    return (str(erro).strip().splitlines() or [""])[0]


def _citar(itens: list[str]) -> str:
    """Até MAX_CITADOS itens, cada um uma vez só (a mesma URL ou o mesmo erro se repete a cada página aberta)."""
    itens = list(dict.fromkeys(itens))
    resto = len(itens) - MAX_CITADOS
    return "; ".join(itens[:MAX_CITADOS]) + (f"; … (+{resto})" if resto > 0 else "")


# --- Chromium -------------------------------------------------------------------------------------

def chrome_mais_novo(base: Path | None = None) -> Path | None:
    """O `chrome.exe` da instalação mais recente do Playwright (`chromium-<versão>\\chrome-win*\\`), ou None."""
    if base is None:
        local = os.environ.get("LOCALAPPDATA")
        if not local:
            return None
        base = Path(local) / "ms-playwright"
    achados = []
    for exe in base.glob("chromium-*/chrome-win*/chrome.exe"):
        versao = _VERSAO_CHROMIUM.fullmatch(exe.parent.parent.name)
        if versao:
            achados.append((int(versao.group(1)), exe))
    return max(achados)[1] if achados else None


def lancar_chromium(playwright):
    """`chromium.launch()`; se falhar, o chrome.exe mais novo já instalado; se não houver, instala e tenta de novo."""
    try:
        return playwright.chromium.launch()
    except Exception:  # o Playwright levanta Error genérico quando o navegador gerenciado não existe
        pass
    exe = chrome_mais_novo()
    if exe is None:
        print("Chromium não encontrado: instalando (python -m playwright install chromium)…", file=sys.stderr)
        subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True, stdout=sys.stderr)
        try:
            return playwright.chromium.launch()
        except Exception:
            exe = chrome_mais_novo()
            if exe is None:
                raise
    return playwright.chromium.launch(executable_path=str(exe))


class Sessao:
    """O navegador aberto, o endereço do resumo e o que as páginas fizeram de errado (rede e console)."""

    def __init__(self, navegador, url: str) -> None:
        self.navegador = navegador
        self.url = url
        self.rede: list[str] = []
        self.erros: list[str] = []

    def _barrar_rede(self, rota) -> None:
        url = rota.request.url
        if url.startswith("file:"):
            rota.continue_()
        else:
            self.rede.append(url)
            rota.abort()

    def _vigiar(self, pagina) -> None:
        pagina.on("pageerror", lambda erro: self.erros.append(f"pageerror: {erro}"))
        pagina.on("console", lambda msg: self.erros.append(f"console: {msg.text}") if msg.type == "error" else None)

    @contextmanager
    def pagina(self, largura: int = LARGURA_PADRAO, altura: int = ALTURA_PADRAO):
        """Página nova num contexto novo (sem localStorage de teste anterior), com o resumo carregado."""
        contexto = self.navegador.new_context(viewport={"width": largura, "height": altura})
        try:
            contexto.route("**/*", self._barrar_rede)
            pagina = contexto.new_page()
            pagina.set_default_timeout(TIMEOUT_MS)
            self._vigiar(pagina)
            pagina.goto(self.url, wait_until="load")
            yield pagina
        finally:
            contexto.close()


# --- testes interativos (um por função; levantam Falha) ----------------------------------------------------

def termo_de_busca(plano: dict) -> str:
    """A 1ª palavra de 5 letras ou mais do título do 1º assunto, sem acento (a mais longa se nenhuma tiver 5)."""
    titulo = plano["disciplinas"][0]["temas"][0]["assuntos"][0]["titulo"]
    palavras = re.findall(r"[^\W\d_]+", titulo)
    palavra = next((p for p in palavras if len(p) >= 5), None) or max(palavras, key=len)
    return "".join(c for c in unicodedata.normalize("NFD", palavra) if not unicodedata.combining(c))


def teste_busca(sessao: Sessao, plano: dict) -> None:
    termo = termo_de_busca(plano)
    with sessao.pagina() as pagina:
        pagina.keyboard.press("/")
        aguardar("a tecla / não abriu o painel de busca", pagina.wait_for_selector, "#buscaPainel:not([hidden])")
        pagina.keyboard.type(termo)
        aguardar(f'"{termo}" não gerou nenhum mark.busca', pagina.wait_for_selector, "mark.busca", state="attached")
        pagina.keyboard.press("Escape")
        aguardar("Escape não fechou o painel de busca", pagina.wait_for_selector, "#buscaPainel", state="hidden")
        restam = pagina.locator("mark.busca").count()
        exigir(restam == 0, f"Escape fechou o painel mas deixou {restam} mark.busca")


def teste_marcador(sessao: Sessao, plano: dict) -> None:
    with sessao.pagina() as pagina:
        pagina.evaluate("document.querySelector('main.conteudo h2').scrollIntoView()")
        pagina.keyboard.press("M")
        aguardar("a tecla M não criou .marcado", pagina.wait_for_selector, ".conteudo > .marcado", state="attached")
        texto = pagina.locator(".conteudo > .marcado").text_content()
        pagina.reload(wait_until="load")
        depois = pagina.locator(".conteudo > .marcado")
        exigir(depois.count() == 1, "o marcador sumiu depois de recarregar")
        exigir(depois.text_content() == texto, "depois de recarregar, o marcador caiu em outro trecho")


def teste_retomada(sessao: Sessao, plano: dict) -> None:
    with sessao.pagina() as pagina:
        pagina.evaluate(f"window.scrollTo(0, (document.documentElement.scrollHeight - innerHeight) * {FRACAO_RETOMADA})")
        aguardar("a rolagem não foi salva em localStorage", pagina.wait_for_function,  # o script salva com atraso
                 "Object.keys(localStorage).some(k => k.endsWith(':posicao'))")
        pagina.reload(wait_until="load")
        aguardar("depois de recarregar, #aviso não ganhou a classe on", pagina.wait_for_selector, "#aviso.on", state="attached")
        y = pagina.evaluate("window.scrollY")
        exigir(y > 0, f"depois de recarregar, scrollY = {y}")


def teste_checklist(sessao: Sessao, plano: dict) -> None:
    with sessao.pagina() as pagina:
        itens = pagina.locator(".checklist li")
        total = itens.count()
        exigir(total > 0, "não há .checklist li")
        itens.first.click()
        aguardar("o clique no 1º item não deu .feito", pagina.wait_for_selector, ".checklist li.feito", state="attached")
        esperado = f"1 de {total} dominados"
        status = pagina.locator("#clStatus").text_content()
        exigir(status == esperado, f'rodapé diz "{status}" em vez de "{esperado}"')
        pagina.reload(wait_until="load")
        feitos = pagina.locator(".checklist li.feito").count()
        exigir(feitos == 1, f"depois de recarregar há {feitos} itens .feito em vez de 1")
        status = pagina.locator("#clStatus").text_content()
        exigir(status == esperado, f'depois de recarregar o rodapé diz "{status}"')


def teste_impressao(sessao: Sessao, plano: dict) -> None:
    with sessao.pagina() as pagina:
        pagina.emulate_media(media="print")
        visiveis = pagina.evaluate(
            "['#topo', '.sidebar'].filter(s => getComputedStyle(document.querySelector(s)).display !== 'none')")
        exigir(not visiveis, f"na impressão continuam visíveis: {', '.join(visiveis)}")


_VISIVEIS = ("(sel) => Array.from(document.querySelectorAll(sel))"
             ".filter(e => e.getClientRects().length > 0).length")


def teste_essencial(sessao: Sessao, plano: dict) -> None:
    """O botão "Só o essencial" esconde tabelas, "Não confunda" e conexos dos blocos e deixa o cartão, a regra,
    os matadores, a véspera e o anexo; outro clique mostra tudo de novo; a escolha fica salva."""
    ocultos = ".conteudo > .tabela-scroll:has(.tab-exp, .tab-comp), .conteudo > .box-nc, .conteudo > h4.fechar"
    ficam = (".conteudo > .erro-card", ".conteudo > .box-regra", ".conteudo > .matadores", ".checklist li")
    with sessao.pagina() as pagina:
        antes = pagina.evaluate(_VISIVEIS, ocultos)
        exigir(antes > 0, "o resumo não tem tabela, Não confunda nem conexos para esconder")
        anexo = pagina.evaluate(_VISIVEIS, ".tab-div")
        pagina.locator("#btnEssencial").click()
        aguardar('o botão "Só o essencial" não ligou o modo', pagina.wait_for_selector, "body.essencial", state="attached")
        restam = pagina.evaluate(_VISIVEIS, ocultos)
        exigir(restam == 0, f"no modo essencial continuam visíveis {restam} tabelas, Não confunda ou conexos")
        sumiram = [s for s in ficam if pagina.evaluate(_VISIVEIS, s) == 0]
        exigir(not sumiram, f"o modo essencial escondeu o que devia ficar: {', '.join(sumiram)}")
        exigir(pagina.evaluate(_VISIVEIS, ".tab-div") == anexo, "o modo essencial escondeu a tabela do anexo")
        pagina.reload(wait_until="load")
        exigir(pagina.locator("body.essencial").count() == 1, "o modo essencial não ficou salvo ao recarregar")
        pagina.keyboard.press("E")
        aguardar("a tecla E não desligou o modo essencial", pagina.wait_for_selector, "body:not(.essencial)", state="attached")
        depois = pagina.evaluate(_VISIVEIS, ocultos)
        exigir(depois == antes, f"ao voltar ao completo, {depois} de {antes} elementos reapareceram")


TESTES_INTERATIVOS = (("busca", teste_busca), ("marcador", teste_marcador), ("retomada", teste_retomada),
                      ("checklist", teste_checklist), ("essencial", teste_essencial), ("impressao", teste_impressao))


# --- telas, PDF e o que as páginas aprontaram ----------------------------------------------------------------

def tempo_da_captura(paginas: int) -> int:
    """Milissegundos para capturar a página inteira: o padrão mais um tanto por página A4 do documento."""
    return TIMEOUT_MS + MS_POR_PAGINA * max(paginas, 0)


def gravar_tela(sessao: Sessao, pasta: Path, largura: int, altura: int, paginas: int = 0) -> None:
    with sessao.pagina(largura, altura) as pagina:
        pagina.screenshot(path=str(pasta / f"tela-{largura}.png"), full_page=True, timeout=tempo_da_captura(paginas))


def bloco_para_olhar(plano: dict) -> str | None:
    """Id do bloco das telas de perto, entre os escritos nesta atualização (grupo diferente de 0), se houver: o
    primeiro de peso 3; sem nenhum, o de mais itens."""
    assuntos = [a for d in plano["disciplinas"] for t in d["temas"] for a in t["assuntos"]]
    assuntos = [a for a in assuntos if a.get("grupo") != 0] or assuntos
    if not assuntos:
        return None
    return next((a["id"] for a in assuntos if a["peso"] == 3), max(assuntos, key=lambda a: a["itens"])["id"])


_ROLAR_ATE = "id => { const el = document.getElementById(id); if (el) el.scrollIntoView(); return !!el }"


def gravar_telas_de_perto(sessao: Sessao, plano: dict, pasta: Path) -> None:
    """Grava `perto-*.png`: capa, um bloco, a véspera e o anexo (se houver) em tamanho de leitura, e o mesmo
    bloco em 375 px. A tela da página inteira sai reduzida demais para conferir as marcas de leitura."""
    bloco = bloco_para_olhar(plano)
    alvos = (("capa", None), ("bloco", bloco), ("vespera", "parte-vespera"), ("anexo", "parte-divergencias"))
    with sessao.pagina(*JANELA_DE_PERTO) as pagina:
        for nome, id_ in alvos:
            if nome == "capa" or (id_ and pagina.evaluate(_ROLAR_ATE, id_)):
                pagina.screenshot(path=str(pasta / f"perto-{nome}.png"))
    if bloco:
        with sessao.pagina(*TELAS[0]) as pagina:
            if pagina.evaluate(_ROLAR_ATE, bloco):
                pagina.screenshot(path=str(pasta / f"perto-bloco-{TELAS[0][0]}.png"))


def contar_paginas(pdf: bytes) -> int:
    return len(_PAGINA_PDF.findall(pdf))


def gravar_pdf(sessao: Sessao, pasta: Path) -> int:
    """Grava `resumo.pdf` (A4) e devolve o número de páginas."""
    destino = pasta / "resumo.pdf"
    with sessao.pagina() as pagina:
        pagina.pdf(path=str(destino), format="A4", print_background=True)
    return contar_paginas(destino.read_bytes())


def conferir_rede(sessao: Sessao) -> None:
    distintos = len(set(sessao.rede))
    exigir(not sessao.rede, f"{len(sessao.rede)} requisição(ões) fora de file: bloqueada(s), "
                            f"{distintos} endereço(s): {_citar(sessao.rede)}")


def conferir_console(sessao: Sessao) -> None:
    exigir(not sessao.erros, f"{len(sessao.erros)} erro(s), {len(set(sessao.erros))} distinto(s): {_citar(sessao.erros)}")


def rodar_no_navegador(sessao: Sessao, plano: dict, pasta: Path, relato: Relato) -> int:
    """Testes, telas e PDF; por último o que as páginas fizeram sem querer. Devolve as páginas A4 (0 se o PDF falhar)."""
    for nome, teste in TESTES_INTERATIVOS:
        relato.executar(nome, teste, sessao, plano)
    paginas = relato.executar("pdf", gravar_pdf, sessao, pasta, silencioso=True) or 0
    for largura, altura in TELAS:  # depois do PDF: o tempo da captura cresce com o número de páginas
        relato.executar(f"tela {largura}", gravar_tela, sessao, pasta, largura, altura, paginas, silencioso=True)
    relato.executar("telas de perto", gravar_telas_de_perto, sessao, plano, pasta, silencioso=True)
    relato.executar("sem rede", conferir_rede, sessao)
    relato.executar("sem erro de console", conferir_console, sessao)
    return paginas


def verificar_no_navegador(html: Path, plano: dict, pasta: Path, relato: Relato) -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        relato.falha("navegador — o pacote playwright não está instalado (python -m pip install playwright)")
        return 0
    with sync_playwright() as playwright:
        navegador = lancar_chromium(playwright)
        try:
            return rodar_no_navegador(Sessao(navegador, html.resolve().as_uri()), plano, pasta, relato)
        finally:
            navegador.close()


# --- linha de comando ----------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    """Saída: 0 sem falhas; 1 com falha ou entrada ilegível (mensagem `ERRO: …` em stderr)."""
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        print("ERRO: uso: python verificar.py <resumo.html> <plano.json>", file=sys.stderr)
        return 1
    html, caminho_plano = Path(argv[0]), Path(argv[1])
    try:
        texto = html.read_text(encoding="utf-8")
        plano = json.loads(caminho_plano.read_text(encoding="utf-8"))
        config = caminho_plano.with_name("config.json")
        tipo = json.loads(config.read_text(encoding="utf-8"))["tipo"] if config.is_file() else None
        relatorio = checar(texto, plano, tipo)
        pasta = html.parent / "_verif"
        pasta.mkdir(exist_ok=True)
    except (ValueError, OSError) as erro:  # JSON ilegível é ValueError
        print(f"ERRO: {erro}", file=sys.stderr)
        return 1
    except KeyError as erro:
        print(f"ERRO: campo ausente em plano.json ou config.json: {erro}", file=sys.stderr)
        return 1

    relato = Relato()
    for falha in relatorio.falhas:
        relato.falha(falha)
    for aviso in relatorio.avisos:
        relato.aviso(aviso)
    try:
        paginas = verificar_no_navegador(html, plano, pasta, relato)
    except Exception as erro:  # navegador que não abre: reprova com o motivo em vez de sumir com o relatório
        relato.falha(f"navegador — {type(erro).__name__}: {_primeira_linha(erro)}")
        paginas = 0
    # o banco.py só publica o resumo.html que passou por aqui
    (pasta / "resultado.json").write_text(json.dumps(
        {"sha256": hashlib.sha256(html.read_bytes()).hexdigest(), "falhas": relato.falhas}), encoding="utf-8")
    print(f"RESULTADO: {relato.falhas} falha(s), {relato.avisos} aviso(s), {paginas} página(s) A4")
    return 1 if relato.falhas else 0


if __name__ == "__main__":
    for fluxo in (sys.stdout, sys.stderr):  # os nomes têm acento; o console do Windows não é UTF-8 por padrão
        fluxo.reconfigure(encoding="utf-8")
    sys.exit(main())
