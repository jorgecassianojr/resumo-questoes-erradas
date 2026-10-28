"""Baixa uma página oficial (Planalto, STF, STJ, TCU…) e grava o texto cru dela, sem a redação revogada.

Uso: python baixar_texto.py <url> [--saida arquivo.txt]
Sem `--saida`, imprime o texto. É daqui que sai o texto legal LITERAL do dossiê: a ferramenta de
leitura da web devolve texto processado por modelo (pode resumir ou parafrasear), e a redação
revogada só se distingue no HTML cru. O que este script faz:
- decodifica pelo charset do cabeçalho HTTP ou, na falta dele, pelo da página (iso-8859-1 e
  latin-1 lidos como windows-1252, como fazem os navegadores; sem declaração: UTF-8, senão
  windows-1252);
- tira o texto riscado (`<strike>`, `<s>`, `<del>` e `text-decoration: line-through`), que no
  Planalto é redação revogada, além de `<head>`, `<script>` e `<style>`;
- lê o documento inteiro, não só o `<body>`: as páginas do Planalto têm `</body></html>` soltos no meio,
  e o `<body>` do parser acabaria ali, cortando o resto da lei sem erro;
- devolve o texto com os parágrafos em linhas separadas.
Saída 0 ok (com "AVISO: …" em stderr se o texto sair bem menor que o texto visível da página); 1 com
"ERRO: …" quando a página não abre ou a leitura vem incompleta. Também aceita `file://`.
"""
import argparse
import re
import sys
import urllib.request
from http.client import HTTPException
from pathlib import Path

from bs4 import BeautifulSoup

sys.dont_write_bytecode = True  # a skill é uma junção: importar extrair_tec não pode deixar __pycache__ nela
from extrair_tec import texto_limpo  # noqa: E402

TIMEOUT_S = 30
_CHARSET_DA_PAGINA = re.compile(rb"""<meta[^>]+charset\s*=\s*["']?([\w-]+)""", re.IGNORECASE)
# O Planalto declara iso-8859-1 e usa aspas curvas e travessão, que só existem no windows-1252.
_COMO_WINDOWS_1252 = frozenset({"iso-8859-1", "latin-1", "latin1", "l1", "us-ascii", "windows-1252", "cp1252"})
_RISCADO = ("strike", "s", "del")
_LINE_THROUGH = re.compile(r"line-through", re.IGNORECASE)
_SCRIPT_E_STYLE = re.compile(r"<(script|style)\b.*?</\1\s*>", re.IGNORECASE | re.DOTALL)
_TAG = re.compile(r"<[^>]*>")
FRACAO_MINIMA = 0.2  # abaixo disso, o texto extraído é pequeno demais para a página que o originou


def _decodificar(dados: bytes, charset: str | None) -> str:
    """O HTML como texto: o charset do cabeçalho HTTP, senão o da página, senão UTF-8, senão windows-1252."""
    achado = _CHARSET_DA_PAGINA.search(dados[:4096])
    declarado = charset or (achado[1].decode("ascii") if achado else None)
    if declarado:
        nome = "cp1252" if declarado.lower() in _COMO_WINDOWS_1252 else declarado
        try:
            return dados.decode(nome)
        except (LookupError, UnicodeDecodeError):
            pass  # declaração errada: as tentativas abaixo decidem
    try:
        return dados.decode("utf-8")
    except UnicodeDecodeError:
        return dados.decode("cp1252", errors="replace")


def texto_de_html(dados: bytes, charset: str | None = None) -> str:
    """O texto do documento inteiro, sem o texto riscado, o `<head>` nem código."""
    sopa = BeautifulSoup(_decodificar(dados, charset), "html.parser")
    for el in [*sopa.find_all([*_RISCADO, "head", "script", "style"]), *sopa.find_all(style=_LINE_THROUGH)]:
        if not el.decomposed:
            el.decompose()
    return texto_limpo(str(sopa))


def aviso_de_texto_curto(dados: bytes, charset: str | None, texto: str) -> str | None:
    """"AVISO: …" se `texto` for menos de `FRACAO_MINIMA` do texto visível do HTML (sem tags, script e style).

    Pega o que o parser faz sem avisar (corte no meio da página); a página quase toda riscada cai aqui também.
    """
    visivel = len(" ".join(_TAG.sub(" ", _SCRIPT_E_STYLE.sub(" ", _decodificar(dados, charset))).split()))
    extraido = len(" ".join(texto.split()))
    if extraido >= FRACAO_MINIMA * visivel:
        return None
    return (
        f"AVISO: o texto extraído ({extraido} caracteres) é menos de {FRACAO_MINIMA:.0%} do texto visível da "
        f"página ({visivel}); ela pode ter sido cortada ou estar quase toda riscada. Confira antes de citar."
    )


def baixar(url: str) -> tuple[bytes, str | None]:
    """(conteúdo, charset do cabeçalho HTTP ou None)."""
    pedido = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(pedido, timeout=TIMEOUT_S) as resposta:
        return resposta.read(), resposta.headers.get_content_charset()


class _Argumentos(argparse.ArgumentParser):
    def error(self, message: str):
        # Como nos outros scripts da skill: erro de uso também sai com 1.
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: erro: {message}\n")


def main(argv: list[str] | None = None) -> int:
    """Saída: 0 ok; 1 página que não abre ou leitura incompleta (mensagem `ERRO: …` em stderr)."""
    ap = _Argumentos(description="Grava o texto cru de uma página oficial, sem a redação revogada.")
    ap.add_argument("url", help="endereço da página (http, https ou file)")
    ap.add_argument("--saida", type=Path, help="arquivo .txt a gravar (UTF-8); sem ele, imprime o texto")
    args = ap.parse_args(argv)
    try:
        dados, charset = baixar(args.url)
        texto = texto_de_html(dados, charset)
        aviso = aviso_de_texto_curto(dados, charset, texto)
        if args.saida is not None:
            args.saida.parent.mkdir(parents=True, exist_ok=True)
            args.saida.write_text(texto + "\n", encoding="utf-8")
    except (OSError, ValueError, HTTPException) as erro:  # URLError e HTTPError são OSError; IncompleteRead, não
        print(f"ERRO: não foi possível ler {args.url}: {erro}", file=sys.stderr)
        return 1
    if aviso:
        print(aviso, file=sys.stderr)
    if args.saida is None:
        print(texto)
    else:
        print(f"{len(texto)} caracteres gravados em {args.saida}")
    return 0


if __name__ == "__main__":
    for fluxo in (sys.stdout, sys.stderr):  # o console do Windows não é UTF-8 por padrão
        fluxo.reconfigure(encoding="utf-8")
    sys.exit(main())
