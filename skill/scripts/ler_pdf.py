"""Extrai o texto de um PDF das pastas consultadas, com pypdf (sem poppler).

Uso: python ler_pdf.py <arquivo.pdf> [--paginas 1-10]
Imprime o texto em UTF-8, cada página precedida da linha "--- página N ---"; em stderr, quantas
páginas o arquivo tem (para escolher os próximos intervalos) e, se houver, a linha
"AVISO: páginas sem texto (escaneadas?): …" com as páginas pedidas que vieram vazias. Intervalos:
"1-10", "3" ou "1-3,7"; o fim além da última página para na última. Saída 1 com "ERRO: …" quando
não dá para ler: não é PDF, está protegido por senha, é AES e falta o pacote cryptography, as
páginas pedidas não têm texto (PDF escaneado) ou o intervalo é inválido. O arquivo só é lido.
"""
import argparse
import logging
import re
import sys
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import DependencyError, PyPdfError

_INTERVALO = re.compile(r"(\d+)(?:-(\d+))?")
_SEM_TEXTO = "(página sem texto)"


def _numeros(paginas: str | None, total: int) -> list[int]:
    """Os números das páginas pedidas (1 = primeira); todas quando `paginas` é None."""
    if paginas is None:
        return list(range(1, total + 1))
    numeros: list[int] = []
    for parte in paginas.split(","):
        achado = _INTERVALO.fullmatch(parte.strip())
        if achado is None:
            raise ValueError(f"intervalo de páginas inválido: {paginas!r} (use 1-10, 3 ou 1-3,7)")
        inicio, fim = int(achado[1]), int(achado[2] or achado[1])
        if inicio < 1 or fim < inicio or inicio > total:
            raise ValueError(f"páginas {parte.strip()} fora do PDF, que tem {total} página(s)")
        numeros += range(inicio, min(fim, total) + 1)
    return numeros


def _abrir(caminho: Path) -> PdfReader:
    leitor = PdfReader(caminho)
    if leitor.is_encrypted and not leitor.decrypt(""):
        raise ValueError(f"{caminho.name} está protegido por senha")
    return leitor


def _ler(caminho: Path, paginas: str | None) -> tuple[dict[int, str], int]:
    """({número da página: texto} das páginas pedidas, total de páginas do arquivo)."""
    try:
        leitor = _abrir(Path(caminho))
        total = len(leitor.pages)
        textos = {n: (leitor.pages[n - 1].extract_text() or "").strip() for n in _numeros(paginas, total)}
    except DependencyError as erro:  # PDF AES (só com senha de dono): o pypdf precisa do cryptography
        raise ValueError(f"{Path(caminho).name} é criptografado (AES) e o pypdf precisa do pacote cryptography "
                         f"para abri-lo: instale com python -m pip install cryptography ({erro})") from erro
    except PyPdfError as erro:
        raise ValueError(f"não foi possível ler {Path(caminho).name} como PDF: {erro}") from erro
    if not any(textos.values()):
        raise ValueError(f"{Path(caminho).name}: sem texto nas páginas pedidas (PDF escaneado ou só com imagens)")
    return textos, total


def _formatar(textos: dict[int, str]) -> str:
    return "\n".join(f"--- página {n} ---\n{texto or _SEM_TEXTO}" for n, texto in textos.items())


def _faixas(numeros: list[int]) -> str:
    """[2, 4, 5] → "2, 4-5"."""
    faixas: list[list[int]] = []
    for n in numeros:
        if faixas and n == faixas[-1][-1] + 1:
            faixas[-1].append(n)
        else:
            faixas.append([n])
    return ", ".join(str(f[0]) if len(f) == 1 else f"{f[0]}-{f[-1]}" for f in faixas)


def ler_pdf(caminho: Path, paginas: str | None = None) -> str:
    """Texto das páginas pedidas (todas, por padrão), cada uma precedida de "--- página N ---".
    Levanta ValueError quando o arquivo não é PDF, tem senha, é AES sem o cryptography, não tem
    texto ou o intervalo é inválido."""
    return _formatar(_ler(caminho, paginas)[0])


class _Argumentos(argparse.ArgumentParser):
    def error(self, message: str):
        # Como nos outros scripts da skill: erro de uso também sai com 1.
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: erro: {message}\n")


def main(argv: list[str] | None = None) -> int:
    """Saída: 0 ok; 1 PDF ilegível ou intervalo inválido (mensagem `ERRO: …` em stderr)."""
    ap = _Argumentos(description="Extrai o texto de um PDF (só leitura).")
    ap.add_argument("pdf", type=Path, help="arquivo PDF")
    ap.add_argument("--paginas", help="intervalo: 1-10, 3 ou 1-3,7 (padrão: todas)")
    args = ap.parse_args(argv)
    logging.getLogger("pypdf").setLevel(logging.ERROR)  # quem chama vê só o texto ou a linha ERRO
    try:
        textos, total = _ler(args.pdf, args.paginas)
    except (ValueError, OSError) as erro:
        print(f"ERRO: {erro}", file=sys.stderr)
        return 1
    print(f"{args.pdf.name}: {total} páginas no arquivo", file=sys.stderr)
    vazias = [n for n, texto in textos.items() if not texto]
    if vazias:
        print(f"AVISO: páginas sem texto (escaneadas?): {_faixas(vazias)}", file=sys.stderr)
    print(_formatar(textos))
    return 0


if __name__ == "__main__":
    for fluxo in (sys.stdout, sys.stderr):  # o console do Windows não é UTF-8 por padrão
        fluxo.reconfigure(encoding="utf-8")
    sys.exit(main())
