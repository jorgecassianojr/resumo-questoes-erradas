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
    # o .md com imagem salva fica numa subpasta ao lado de imagens/ (como a extensão grava)
    arquivos = sorted(p for p in (regeneradas / "sinteticas").rglob("*") if p.suffix in (".md", ".html"))
    assert len(arquivos) == 5
    for arquivo in arquivos:
        assert extrair_arquivo(arquivo)["questoes"], arquivo.name


@pytest.mark.parametrize("ext", ["md", "html"])
def test_regenerados_tipo_e_resposta_do_aluno(regeneradas, sintetica, ext):
    pasta = regeneradas / "sinteticas"
    erradas = preparar(sintetica("Revisão Erradas Sintética (Erros)", ext, pasta))
    duvidas = preparar(sintetica("Revisão Dúvidas Sintética (Dúvidas)", ext, pasta))
    assert (erradas["export"]["tipo"], duvidas["export"]["tipo"]) == ("erradas", "duvidas")
    assert [q["resposta_aluno"] for q in erradas["questoes"]] == ["E", "A", "C"]
    assert [q["resposta_aluno"] for q in duvidas["questoes"]] == ["C", None]


@pytest.mark.parametrize("ext", ["md", "html"])
def test_regenerados_ficha_da_questao_e_imagem_salva(regeneradas, sintetica, ext, tmp_path):
    """A ficha do schema 2 (histórico, caminho do assunto, comentário) e a figura do comentário, nos dois formatos."""
    pasta = regeneradas / "sinteticas"
    erradas = preparar(sintetica("Revisão Erradas Sintética (Erros)", ext, pasta), dir_trabalho=tmp_path)["questoes"]
    me1 = erradas[0]
    assert me1["historico"] == {"erros": 2, "acertos": 1, "ultima_resolucao": "23/10/2026", "reincidente": True}
    assert me1["assunto_caminho"] == "Direito Administrativo › Licitações e Contratos › Licitações: Modalidades"
    assert (me1["resposta_ultima"], me1["comentario_situacao"]) == ("E (errou)", "possivelmente incompleto")
    assert (me1["disciplina"], me1["assunto_tec"]) == ("Direito Administrativo", "Licitações: Modalidades")
    assert "possivelmente incompleto" not in me1["comentario"]
    assert [q["comentario_situacao"] for q in erradas] == ["possivelmente incompleto", "sim", "sim"]
    assert me1["imagens_locais"] == ["entrada/imagens/E1-1.png"] and me1["imagens"] == []   # embutida no HTML, salva no .md
    assert (tmp_path / "entrada" / "imagens" / "E1-1.png").read_bytes()[:4] == b"\x89PNG"
    duvidas = preparar(sintetica("Revisão Dúvidas Sintética (Dúvidas)", ext, pasta))["questoes"]
    assert [q["historico"]["erros"] for q in duvidas] == [0, 0] and duvidas[1]["historico"]["ultima_resolucao"] is None
    assert [q["comentario_situacao"] for q in duvidas] == ["não tem", "sim"]


def test_regenerado_em_partes_vira_um_export(regeneradas):
    pasta = next((regeneradas / "partes").iterdir())
    partes = sorted(pasta.glob("* - parte *.md"))
    assert len(partes) == 3
    r = preparar(list(reversed(partes)))
    assert r["export"]["arquivo"] == f"{pasta.name}.md" and r["export"]["partes_faltando"] == []
    assert [q["tec_id"] for q in r["questoes"]] == [str(9000101 + i) for i in range(6)]
    assert [q["historico"] for q in r["questoes"]] == [None] * 6   # sem desempenho: "não disponível" na ficha
    with pytest.raises(ValueError, match="índice"):
        preparar(next(pasta.glob("* - índice.md")))


def test_amostras_do_projeto_iguais_as_regeneradas(regeneradas):
    """As amostras de `amostras/` são as que a extensão atual escreve; senão, regenere-as."""
    for sub in ("sinteticas", "partes"):
        novos = {p.relative_to(regeneradas): p.read_bytes() for p in (regeneradas / sub).rglob("*") if p.is_file()}
        atuais = {p.relative_to(RAIZ / "amostras"): p.read_bytes() for p in (RAIZ / "amostras" / sub).rglob("*") if p.is_file()}
        diferentes = sorted(str(k) for k in novos.keys() | atuais.keys() if novos.get(k) != atuais.get(k))
        assert not diferentes, f"amostras desatualizadas (rode node ferramentas/gerar_amostras.mjs): {diferentes}"
