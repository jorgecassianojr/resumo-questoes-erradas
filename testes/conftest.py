"""Configuração comum dos testes: caminhos do projeto, amostras reais e marcador `lento`."""
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent

# A skill é instalada por junção; os scripts não devem deixar __pycache__ nela.
sys.dont_write_bytecode = True
sys.path.insert(0, str(RAIZ / "skill" / "scripts"))

SUFIXO_TI = " TI - DES 01_ 01_07_2026 a 23_10_2026(Caderno filtrado + comentários)"


def pytest_configure(config):
    config.addinivalue_line("markers", "lento: testes lentos (navegador, Playwright)")


@pytest.fixture(scope="session")
def raiz() -> Path:
    return RAIZ


@pytest.fixture(scope="session")
def dir_skill(raiz) -> Path:
    return raiz / "skill"


@pytest.fixture(scope="session")
def amostra_legado(raiz) -> Path:
    """Export no formato HTML legado: Direito Administrativo, 14 questões C/E."""
    return (
        raiz / "amostras" / "legado"
        / "Revisão Erradas Direito Administrativo 01_ 01_07_2026 a 23_10_2026(Caderno filtrado + comentários).html"
    )


@pytest.fixture(scope="session")
def sinteticas(raiz) -> Path:
    """Amostras sintéticas (ME e C/E, com todas as etiquetas), geradas por `ferramentas/gerar_amostras.mjs`."""
    return raiz / "amostras" / "sinteticas"


@pytest.fixture(scope="session")
def sintetica(sinteticas):
    """Caminho de um export sintético por nome e extensão. Com imagem salva, a extensão grava o `.md`
    numa subpasta `{nome}\\` ao lado de `imagens\\`; sem ela, o `.md` fica solto. `pasta` troca
    `amostras/sinteticas` por outra (as amostras regeneradas do teste da extensão)."""
    def caminho(nome: str, ext: str, pasta: Path | None = None) -> Path:
        base = pasta or sinteticas
        em_subpasta = base / nome / f"{nome}.md"
        return em_subpasta if ext == "md" and em_subpasta.is_file() else base / f"{nome}.{ext}"
    return caminho


BASE_PARTES = "Caderno Sintético Grande - Erradas - Filtro automático"


@pytest.fixture(scope="session")
def partes(raiz) -> dict:
    """Export Markdown em 3 partes (2 questões cada) + índice, na subpasta `{base}` como a extensão grava
    (`renderMarkdownDocuments` + `planejarGravacao`), gerado por `ferramentas/gerar_amostras.mjs`."""
    pasta = raiz / "amostras" / "partes" / BASE_PARTES
    return {
        "base": BASE_PARTES,
        "partes": [pasta / f"{BASE_PARTES} - parte {n}.md" for n in (1, 2, 3)],
        "indice": pasta / f"{BASE_PARTES} - índice.md",
    }


@pytest.fixture(scope="session")
def ti(raiz) -> dict:
    """Exports de TI no formato atual, nos dois formatos de arquivo (.md e .html)."""
    pasta = raiz / "amostras" / "ti"
    return {
        "erradas_md": pasta / f"Revisão Erradas{SUFIXO_TI}.md",
        "erradas_html": pasta / f"Revisão Erradas{SUFIXO_TI}.html",
        "duvidas_md": pasta / f"Revisão Dúvidas{SUFIXO_TI}.md",
        "duvidas_html": pasta / f"Revisão Dúvidas{SUFIXO_TI}.html",
    }
