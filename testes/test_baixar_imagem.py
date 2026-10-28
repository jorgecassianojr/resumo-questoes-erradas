"""baixar_imagem.py: a imagem de uma questão pronta para a ferramenta Read (SVG vira PNG).

Tudo offline: as imagens são arquivos locais, lidos pelo caminho ou por `file://`.
"""
import struct
import subprocess
import sys
from pathlib import Path

import pytest

from baixar_imagem import main

SCRIPT = Path(__file__).resolve().parent.parent / "skill" / "scripts" / "baixar_imagem.py"

# PNG mínimo de 1×1 px
PNG_1PX = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082"
)
SVG_COM_TAMANHO = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="700" height="200" viewBox="0 0 700 200">
<rect width="700" height="200" fill="white"/><text x="20" y="100" font-size="40">moda = mediana</text></svg>"""
SVG_SO_COM_VIEWBOX = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 10">
<text x="0" y="8" font-size="8">x̄</text></svg>"""


def _dimensoes_png(caminho: Path) -> tuple[int, int]:
    dados = caminho.read_bytes()
    assert dados.startswith(b"\x89PNG"), caminho
    return struct.unpack(">II", dados[16:24])


def test_png_por_file_url_grava_com_a_extensao_certa(tmp_path, capsys):
    origem = tmp_path / "origem.bin"
    origem.write_bytes(PNG_1PX)
    assert main([origem.as_uri(), str(tmp_path / "saida" / "D1-1")]) == 0
    assert (tmp_path / "saida" / "D1-1.png").read_bytes() == PNG_1PX
    assert "D1-1.png" in capsys.readouterr().out


def test_jpeg_local_e_copiado(tmp_path):
    origem = tmp_path / "foto"
    origem.write_bytes(b"\xff\xd8\xff\xe0" + b"0" * 20)
    assert main([str(origem), str(tmp_path / "D2-1")]) == 0
    assert (tmp_path / "D2-1.jpg").exists()


def test_arquivo_que_nao_e_imagem_da_erro(tmp_path, capsys):
    origem = tmp_path / "pagina.html"
    origem.write_text("<html><body>404</body></html>", encoding="utf-8")
    assert main([str(origem), str(tmp_path / "D3-1")]) == 1
    assert capsys.readouterr().err.startswith("ERRO: não é imagem")
    assert not list(tmp_path.glob("D3-1*"))


def test_link_quebrado_da_erro(tmp_path, capsys):
    assert main([(tmp_path / "nao-existe.png").as_uri(), str(tmp_path / "D4-1")]) == 1
    assert capsys.readouterr().err.startswith("ERRO: ")


@pytest.mark.lento
def test_svg_remoto_vira_png(tmp_path):
    origem = tmp_path / "figura"
    origem.write_text(SVG_COM_TAMANHO, encoding="utf-8")
    assert main([origem.as_uri(), str(tmp_path / "D6-2")]) == 0
    largura, altura = _dimensoes_png(tmp_path / "D6-2.png")
    assert (largura, altura) == (1400, 400)  # 700×200 com escala 2
    assert not (tmp_path / "D6-2.svg").exists()


@pytest.mark.lento
def test_svg_embutido_vira_png_ao_lado_e_formula_pequena_e_ampliada(tmp_path):
    origem = tmp_path / "E4-1.svg"
    origem.write_text(SVG_SO_COM_VIEWBOX, encoding="utf-8")
    assert main([str(origem), str(tmp_path / "E4-1")]) == 0
    largura, altura = _dimensoes_png(tmp_path / "E4-1.png")
    assert largura >= 1200 and altura > 0  # sem largura própria: no mínimo 600 px, com escala 2
    assert origem.exists()


@pytest.mark.lento
def test_svg_malformado_da_erro(tmp_path, capsys):
    origem = tmp_path / "quebrado.svg"
    origem.write_text("<svg xmlns='http://www.w3.org/2000/svg'><rect", encoding="utf-8")
    assert main([str(origem), str(tmp_path / "D7-1")]) == 1
    assert capsys.readouterr().err.startswith("ERRO: o navegador não conseguiu desenhar o SVG")
    assert not (tmp_path / "D7-1.png").exists()


def test_linha_de_comando_sem_argumentos_mostra_o_uso():
    r = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 1 and "usage" in r.stderr.lower()  # como nos outros scripts: erro de uso sai com 1
