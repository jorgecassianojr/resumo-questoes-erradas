"""Export Markdown em partes (a extensão parte o .md em 80.000 caracteres): as partes de um caderno são UM export.

A amostra `amostras/partes/` foi gerada com `renderMarkdownDocuments` + `planejarGravacao` da extensão:
3 partes de 2 questões e o índice, na subpasta `{base}`.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from extrair_tec import preparar
from montar import nome_arquivo_final

SCRIPT = Path(__file__).resolve().parent.parent / "skill" / "scripts" / "extrair_tec.py"
TEC_IDS = [str(9000101 + i) for i in range(6)]


def _cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, encoding="utf-8")


def _copia(origem: Path, destino: Path, trocas: dict[str, str] | None = None) -> Path:
    texto = origem.read_text(encoding="utf-8")
    for antigo, novo in (trocas or {}).items():
        assert texto.count(antigo) >= 1, antigo
        texto = texto.replace(antigo, novo)
    destino.write_text(texto, encoding="utf-8")
    return destino


# --- as partes juntas -------------------------------------------------------------

def test_partes_juntas_viram_um_export_na_ordem_das_partes(partes):
    r = preparar([partes["partes"][2], partes["partes"][0], partes["partes"][1]])  # fora de ordem de propósito
    export = r["export"]
    assert export["n"] == 6 and export["tipo"] == "erradas" and export["formato_export"] == "markdown"
    assert [q["tec_id"] for q in r["questoes"]] == TEC_IDS
    assert [q["id"] for q in r["questoes"]] == [f"E{i}" for i in range(1, 7)]
    assert export["arquivo"] == f"{partes['base']}.md"
    assert export["partes"] == [p.name for p in partes["partes"]] and export["partes_faltando"] == []
    assert export["titulo"] == partes["base"]  # o título do frontmatter é o título base, sem " — parte i de n"


def test_nome_do_resumo_de_um_export_em_partes(partes):
    export = preparar(partes["partes"])["export"]
    assert nome_arquivo_final(export) == f"Resumo {partes['base']} (Claude).html"


def test_cli_junta_as_partes(partes, tmp_path):
    saida = tmp_path / "questoes.json"
    p = _cli(saida, *reversed(partes["partes"]))
    assert p.returncode == 0, p.stderr
    assert "6 questões" in p.stdout and "AVISO" not in p.stdout
    gravado = json.loads(saida.read_text(encoding="utf-8"))
    assert [q["tec_id"] for q in gravado["questoes"]] == TEC_IDS and gravado["export"]["arquivo"] == f"{partes['base']}.md"


# --- partes faltando, índice e exports diferentes ---------------------------------------

def test_parte_sozinha_avisa_que_faltam_as_outras_e_sai_com_0(partes, tmp_path):
    saida = tmp_path / "questoes.json"
    p = _cli(saida, partes["partes"][1])
    assert p.returncode == 0, p.stderr
    assert "AVISO: faltam as partes 1 e 3 de 3" in p.stdout
    export = json.loads(saida.read_text(encoding="utf-8"))["export"]
    assert export["n"] == 2 and export["partes_faltando"] == [1, 3] and export["arquivo"] == f"{partes['base']}.md"


def test_duas_de_tres_partes_avisa_a_que_falta(partes):
    export = preparar(partes["partes"][:2])["export"]
    assert export["partes_faltando"] == [3] and export["n"] == 4


def test_indice_da_erro_especifico(partes, tmp_path):
    p = _cli(tmp_path / "q.json", partes["indice"])
    assert p.returncode == 1 and "índice" in p.stderr and "passe as partes" in p.stderr
    junto = _cli(tmp_path / "q.json", partes["indice"], *partes["partes"])
    assert junto.returncode == 1 and "índice" in junto.stderr and not (tmp_path / "q.json").exists()


def test_partes_de_cadernos_diferentes_falham(partes, tmp_path):
    outra = _copia(partes["partes"][1], tmp_path / "Outro caderno - parte 2.md",
                   {'caderno_id: "9990004"': 'caderno_id: "9990099"'})
    p = _cli(tmp_path / "q.json", partes["partes"][0], outra)
    assert p.returncode == 1 and "ERRO: um export por resumo" in p.stderr


def test_partes_com_titulo_diferente_falham(partes, tmp_path):
    outra = _copia(partes["partes"][1], tmp_path / "x - parte 2.md",
                   {'titulo: "Caderno Sintético Grande': 'titulo: "Outro Caderno'})
    with pytest.raises(ValueError, match="um export por resumo"):
        preparar([partes["partes"][0], outra])


def test_parte_repetida_falha(partes, tmp_path):
    copia = shutil.copyfile(partes["partes"][0], tmp_path / "copia - parte 1.md")
    with pytest.raises(ValueError, match="parte 1"):
        preparar([partes["partes"][0], copia])


@pytest.mark.parametrize("exports", [
    (("Revisão Erradas Sintética (Erros)", "md"), ("Revisão Dúvidas Sintética (Dúvidas)", "md")),  # dois exports
    (("Revisão Erradas Sintética (Erros)", "md"), ("Revisão Erradas Sintética (Erros)", "html")),  # o mesmo, em dois formatos
])
def test_dois_exports_inteiros_falham(sintetica, tmp_path, exports):
    p = _cli(tmp_path / "q.json", *(sintetica(nome, ext) for nome, ext in exports))
    assert p.returncode == 1 and "ERRO: um export por resumo" in p.stderr


def test_parte_misturada_com_export_inteiro_falha(partes, sintetica):
    with pytest.raises(ValueError, match="um export por resumo"):
        preparar([partes["partes"][0], sintetica("Revisão Erradas Sintética (Erros)", "md")])


# --- nome-base quando os arquivos foram renomeados ------------------------------------------

def test_partes_renomeadas_usam_o_titulo_sanitizado(partes, tmp_path):
    trocas = {'titulo: "Caderno Sintético Grande - Erradas - Filtro automático"':
              'titulo: "Caderno: Atos/Poderes? - Erradas. "'}
    copias = [_copia(p, tmp_path / f"{nome}.md", trocas) for p, nome in zip(partes["partes"], ("um", "dois", "tres"))]
    export = preparar(copias)["export"]
    assert export["arquivo"] == "Caderno_ Atos_Poderes_ - Erradas.md"
    assert export["partes"] == ["um.md", "dois.md", "tres.md"]
