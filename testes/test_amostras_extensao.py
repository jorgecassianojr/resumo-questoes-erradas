"""O contrato vivo com a extensão: regenera as amostras com os renderizadores ATUAIS dela e as lê.

Roda `node ferramentas/gerar_amostras.mjs <pasta temporária>` e passa tudo pelo `extrair_tec`. Uma
mudança na extensão que o leitor não acompanha (etiqueta nova, partes, nomes) falha aqui, mesmo
antes de alguém regenerar `amostras/`. Pulado sem `node` ou sem a extensão (EXTENSAO_TEC, padrão
C:/Claude-Code/extensao-tec).
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from extrair_tec import extrair_arquivo, preparar

RAIZ = Path(__file__).resolve().parent.parent
GERADOR = RAIZ / "ferramentas" / "gerar_amostras.mjs"
EXTENSAO = Path(os.environ.get("EXTENSAO_TEC", "C:/Claude-Code/extensao-tec"))
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(
    NODE is None or not (EXTENSAO / "extensao-chrome" / "src" / "render" / "markdown.js").is_file(),
    reason="sem node ou sem a extensão do usuário",
)


@pytest.fixture(scope="module")
def regeneradas(tmp_path_factory) -> Path:
    saida = tmp_path_factory.mktemp("amostras")
    p = subprocess.run([NODE, str(GERADOR), str(saida)], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert p.returncode == 0, p.stderr
    return saida


def test_todo_export_regenerado_e_lido(regeneradas):
    arquivos = sorted((regeneradas / "sinteticas").iterdir())
    assert len(arquivos) == 5
    for arquivo in arquivos:
        assert extrair_arquivo(arquivo)["questoes"], arquivo.name


@pytest.mark.parametrize("ext", ["md", "html"])
def test_regenerados_tipo_e_resposta_do_aluno(regeneradas, ext):
    pasta = regeneradas / "sinteticas"
    erradas = preparar(pasta / f"Revisão Erradas Sintética (Erros).{ext}")
    duvidas = preparar(pasta / f"Revisão Dúvidas Sintética (Dúvidas).{ext}")
    assert (erradas["export"]["tipo"], duvidas["export"]["tipo"]) == ("erradas", "duvidas")
    assert [q["resposta_aluno"] for q in erradas["questoes"]] == ["E", "A", "C"]
    assert [q["resposta_aluno"] for q in duvidas["questoes"]] == ["C", None]


def test_regenerado_em_partes_vira_um_export(regeneradas):
    pasta = next((regeneradas / "partes").iterdir())
    partes = sorted(pasta.glob("* - parte *.md"))
    assert len(partes) == 3
    r = preparar(list(reversed(partes)))
    assert r["export"]["arquivo"] == f"{pasta.name}.md" and r["export"]["partes_faltando"] == []
    assert [q["tec_id"] for q in r["questoes"]] == [str(9000101 + i) for i in range(6)]
    with pytest.raises(ValueError, match="índice"):
        preparar(next(pasta.glob("* - índice.md")))


def test_amostras_do_projeto_iguais_as_regeneradas(regeneradas):
    """As amostras de `amostras/` são as que a extensão atual escreve; senão, regenere-as."""
    for sub in ("sinteticas", "partes"):
        novos = {p.relative_to(regeneradas): p.read_bytes() for p in (regeneradas / sub).rglob("*") if p.is_file()}
        atuais = {p.relative_to(RAIZ / "amostras"): p.read_bytes() for p in (RAIZ / "amostras" / sub).rglob("*") if p.is_file()}
        diferentes = sorted(str(k) for k in novos.keys() | atuais.keys() if novos.get(k) != atuais.get(k))
        assert not diferentes, f"amostras desatualizadas (rode node ferramentas/gerar_amostras.mjs): {diferentes}"
