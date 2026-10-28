"""Prepara a imagem de uma questão para a ferramenta Read: baixa (ou lê do disco) e, se for SVG, converte em PNG.

Uso: python baixar_imagem.py <url-ou-arquivo> <destino sem extensão>
A origem é um endereço (http, https ou file) ou um arquivo local (as imagens embutidas que o
extrair_tec.py gravou). PNG, JPEG, GIF e WebP são gravados como vieram, com a extensão certa.
SVG (fórmulas e esquemas do comentário costumam vir assim) a ferramenta Read não mostra: o script o
desenha no Chromium do Playwright, dentro de um `<img>` (sem rodar script nem buscar nada na rede),
e grava `<destino>.png`; sem largura própria ou estreito demais, o desenho é ampliado para LARGURA_MINIMA_PX.
Saída 0 imprime "<arquivo> <n> bytes"; 1 com "ERRO: …" (link quebrado, arquivo que não é imagem, SVG ilegível).
"""
import argparse
import base64
import re
import sys
import urllib.request
from http.client import HTTPException
from pathlib import Path

sys.dont_write_bytecode = True  # a skill é uma junção: importar verificar não pode deixar __pycache__ nela

TIMEOUT_S = 30
LARGURA_MINIMA_PX = 600
ESCALA = 2  # pixels por px de CSS no PNG: texto miúdo de fórmula continua legível
_MARCAS = {b"\x89PNG": ".png", b"\xff\xd8": ".jpg", b"GIF8": ".gif", b"RIFF": ".webp"}
_ENDERECO = re.compile(r"(https?|file)://", re.IGNORECASE)
_INICIO_SVG = re.compile(rb"\s*(<\?xml[^>]*>\s*)?(<!--.*?-->\s*|<!DOCTYPE[^>]*>\s*)*<svg\b", re.IGNORECASE | re.DOTALL)
_PAGINA = """<!doctype html><meta charset="utf-8">
<body style="margin:0;background:#fff"><img id="figura" src="data:image/svg+xml;base64,{svg}"></body>"""
_AJUSTAR = """async (minima) => {
  const img = document.getElementById("figura");
  await img.decode();
  if (!img.naturalWidth) return 0;
  if (img.width < minima) img.style.width = minima + "px";
  return img.width;
}"""


def ler(origem: str) -> bytes:
    """O conteúdo de um endereço (http, https, file) ou de um arquivo local."""
    if not _ENDERECO.match(origem):
        return Path(origem).read_bytes()
    pedido = urllib.request.Request(origem, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(pedido, timeout=TIMEOUT_S) as resposta:
        return resposta.read()


def eh_svg(dados: bytes) -> bool:
    return _INICIO_SVG.match(dados.removeprefix(b"\xef\xbb\xbf")[:65536]) is not None


def svg_para_png(svg: bytes, destino: Path) -> None:
    """Desenha o SVG num `<img>` do Chromium e grava o PNG em `destino`."""
    from playwright.sync_api import Error as ErroDoNavegador
    from playwright.sync_api import sync_playwright
    from verificar import lancar_chromium

    with sync_playwright() as playwright:
        navegador = lancar_chromium(playwright)
        try:
            pagina = navegador.new_page(device_scale_factor=ESCALA)
            pagina.set_content(_PAGINA.format(svg=base64.b64encode(svg).decode("ascii")))
            largura = pagina.evaluate(_AJUSTAR, LARGURA_MINIMA_PX)
            if largura:
                pagina.locator("#figura").screenshot(path=str(destino))
        except ErroDoNavegador as erro:  # inclui o decode() recusado de um SVG malformado
            raise ValueError(f"o navegador não conseguiu desenhar o SVG: {erro}") from erro
        finally:
            navegador.close()
    if not largura:
        raise ValueError("o navegador não conseguiu desenhar o SVG")


def preparar(origem: str, base: Path) -> Path:
    """Grava a imagem em `base` + extensão (SVG vira `.png`) e devolve o caminho gravado."""
    dados = ler(origem)
    base.parent.mkdir(parents=True, exist_ok=True)
    extensao = next((e for marca, e in _MARCAS.items() if dados.startswith(marca)), None)
    if extensao is not None:
        destino = base.with_suffix(extensao)
        destino.write_bytes(dados)
        return destino
    if eh_svg(dados):
        destino = base.with_suffix(".png")
        svg_para_png(dados, destino)
        return destino
    raise ValueError(f"não é imagem (PNG, JPEG, GIF, WebP ou SVG): {origem}")


class _Argumentos(argparse.ArgumentParser):
    def error(self, message: str):
        # Como nos outros scripts da skill: erro de uso também sai com 1.
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: erro: {message}\n")


def main(argv: list[str] | None = None) -> int:
    """Saída: 0 ok; 1 link quebrado, arquivo que não é imagem ou SVG ilegível (`ERRO: …` em stderr)."""
    ap = _Argumentos(description="Grava a imagem de uma questão num formato que a ferramenta Read mostra.")
    ap.add_argument("origem", help="endereço (http, https ou file) ou arquivo local")
    ap.add_argument("destino", type=Path, help="caminho sem extensão (ex.: entrada\\imagens\\E4-1)")
    args = ap.parse_args(argv)
    try:
        destino = preparar(args.origem, args.destino)
    except ValueError as erro:
        print(f"ERRO: {erro}", file=sys.stderr)
        return 1
    except (OSError, HTTPException) as erro:  # URLError e HTTPError são OSError
        print(f"ERRO: não foi possível ler {args.origem}: {erro}", file=sys.stderr)
        return 1
    print(destino, destino.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    for fluxo in (sys.stdout, sys.stderr):  # o console do Windows não é UTF-8 por padrão
        fluxo.reconfigure(encoding="utf-8")
    sys.exit(main())
