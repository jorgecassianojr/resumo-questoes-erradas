"""ler_pdf.py: texto de PDF das pastas consultadas, sem poppler (pypdf puro)."""
import subprocess
import sys
from pathlib import Path

import pytest
from pypdf import PdfWriter
from pypdf.errors import DependencyError
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

import ler_pdf as ler_pdf_modulo
from ler_pdf import ler_pdf


def fabricar_pdf(caminho: Path, paginas: list[str], senha: str | None = None) -> Path:
    """PDF com uma linha de texto (Helvetica, acentos em WinAnsi) por página; "" = página sem texto."""
    escritor = PdfWriter()
    fonte = escritor._add_object(DictionaryObject({
        NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"), NameObject("/Encoding"): NameObject("/WinAnsiEncoding")}))
    for texto in paginas:
        pagina = escritor.add_blank_page(612, 792)
        if not texto:
            continue
        pagina[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): fonte})})
        conteudo = DecodedStreamObject()
        conteudo.set_data(f"BT /F1 12 Tf 72 720 Td ({texto}) Tj ET".encode("cp1252"))
        pagina[NameObject("/Contents")] = escritor._add_object(conteudo)
    if senha:
        escritor.encrypt(senha)
    escritor.write(caminho)
    return caminho


@pytest.fixture
def pdf_tres(tmp_path) -> Path:
    return fabricar_pdf(tmp_path / "Notas de revisão (TI).pdf",
                        ["Ato enunciativo não se revoga", "Prazo de cinco anos", "Exceção: má-fé"])


def test_le_todas_as_paginas_com_marcador(pdf_tres):
    texto = ler_pdf(pdf_tres)
    assert texto.splitlines() == [
        "--- página 1 ---", "Ato enunciativo não se revoga",
        "--- página 2 ---", "Prazo de cinco anos",
        "--- página 3 ---", "Exceção: má-fé",
    ]


@pytest.mark.parametrize("paginas, esperadas", [
    ("2", [2]), ("1-2", [1, 2]), ("2-3", [2, 3]), ("1,3", [1, 3]), ("2-10", [2, 3]),
])
def test_intervalos_de_paginas(pdf_tres, paginas, esperadas):
    texto = ler_pdf(pdf_tres, paginas)
    assert [int(linha.split()[2]) for linha in texto.splitlines() if linha.startswith("--- página")] == esperadas


@pytest.mark.parametrize("paginas", ["0", "4", "3-1", "a-b", ""])
def test_intervalo_invalido(pdf_tres, paginas):
    with pytest.raises(ValueError):
        ler_pdf(pdf_tres, paginas)


def test_pdf_sem_camada_de_texto(tmp_path):
    escaneado = fabricar_pdf(tmp_path / "escaneado.pdf", ["", ""])
    with pytest.raises(ValueError, match="sem texto"):
        ler_pdf(escaneado)


def test_pagina_sem_texto_no_meio_e_avisada(tmp_path):
    misto = fabricar_pdf(tmp_path / "misto.pdf", ["Texto", ""])
    assert ler_pdf(misto).splitlines() == ["--- página 1 ---", "Texto", "--- página 2 ---", "(página sem texto)"]


def test_pdf_com_senha(tmp_path):
    protegido = fabricar_pdf(tmp_path / "protegido.pdf", ["Segredo"], senha="1234")
    with pytest.raises(ValueError, match="senha"):
        ler_pdf(protegido)


class _LeitorAes:
    """PdfReader de um PDF AES aberto só com senha de dono: o pypdf exige o pacote cryptography."""
    is_encrypted = True

    def __init__(self, caminho):
        pass

    def decrypt(self, senha):
        raise DependencyError("cryptography>=3.1 is required for AES algorithm")


def test_pdf_aes_sem_cryptography_da_erro_claro(tmp_path, monkeypatch, capsys):
    pdf = fabricar_pdf(tmp_path / "aes.pdf", ["Texto"])
    monkeypatch.setattr(ler_pdf_modulo, "PdfReader", _LeitorAes)
    with pytest.raises(ValueError, match="cryptography"):
        ler_pdf(pdf)
    assert ler_pdf_modulo.main([str(pdf)]) == 1
    erro = capsys.readouterr().err
    assert erro.startswith("ERRO: ") and "python -m pip install cryptography" in erro


def test_cli_avisa_as_paginas_sem_texto(tmp_path, capsys):
    misto = fabricar_pdf(tmp_path / "misto.pdf", ["Texto", "", "Mais", "", ""])
    assert ler_pdf_modulo.main([str(misto)]) == 0
    assert "AVISO: páginas sem texto (escaneadas?): 2, 4-5" in capsys.readouterr().err
    assert ler_pdf_modulo.main([str(misto), "--paginas", "1-3"]) == 0
    assert "AVISO: páginas sem texto (escaneadas?): 2" in capsys.readouterr().err


def test_arquivo_que_nao_e_pdf(tmp_path):
    falso = tmp_path / "falso.pdf"
    falso.write_text("não sou um PDF", encoding="utf-8")
    with pytest.raises(ValueError):
        ler_pdf(falso)


def _cli(dir_skill: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(dir_skill / "scripts" / "ler_pdf.py"), *args],
                          capture_output=True, text=True, encoding="utf-8")


def test_cli_imprime_texto_em_utf8(dir_skill, pdf_tres):
    saida = _cli(dir_skill, str(pdf_tres), "--paginas", "3")
    assert saida.returncode == 0
    assert saida.stdout.splitlines() == ["--- página 3 ---", "Exceção: má-fé"]
    assert "3 páginas" in saida.stderr


def test_cli_erro_sai_com_1(dir_skill, tmp_path):
    escaneado = fabricar_pdf(tmp_path / "escaneado.pdf", [""])
    saida = _cli(dir_skill, str(escaneado))
    assert saida.returncode == 1
    assert saida.stderr.startswith("ERRO: ") and "sem texto" in saida.stderr
    assert not (dir_skill / "scripts" / "__pycache__").exists()


def test_cli_arquivo_que_nao_e_pdf_so_mostra_o_erro(dir_skill, tmp_path):
    falso = tmp_path / "falso.pdf"
    falso.write_text("não sou um PDF", encoding="utf-8")
    saida = _cli(dir_skill, str(falso))
    assert saida.returncode == 1
    assert saida.stderr.startswith("ERRO: ")
