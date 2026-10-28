"""baixar_texto.py: o texto cru de uma página oficial, para a pesquisa copiar a lei literal (ruling I5).

Tudo offline: a página é um HTML fixo no estilo do Planalto (windows-1252, redação revogada riscada),
lido por `file://`.
"""
import http.client
import subprocess
import sys
from pathlib import Path

import pytest

from baixar_texto import main, texto_de_html

SCRIPT = Path(__file__).resolve().parent.parent / "skill" / "scripts" / "baixar_texto.py"

PAGINA = """<html><head>
<meta http-equiv="Content-Type" content="text/html; charset=windows-1252">
<title>L9784</title><style>p { color: black }</style><script>var nao = "copiar";</script></head>
<body>
<p>Art. 53. A Administração deve anular seus próprios atos, quando eivados de vício de legalidade.</p>
<p><strike>Art. 54. O prazo antigo e revogado não vale mais.</strike></p>
<p>Art. 54. O direito da Administração de anular os atos administrativos de que decorram efeitos
favoráveis para os destinatários decai em cinco anos, contados da data em que foram praticados,
salvo comprovada má-fé.</p>
<p>§ 1º No caso de efeitos patrimoniais <s>sucessivos</s> contínuos, o prazo de decadência contar-se-á
da percepção do primeiro pagamento. <del>(apagado)</del></p>
<p><span style="text-decoration: line-through">Parágrafo riscado por estilo.</span> (Revogado pela Lei nº 1, de 2000)</p>
</body></html>"""

# O Planalto tem um `</body></html>` solto no meio da página: o texto depois dele tem de sair também.
PAGINA_COM_FECHAMENTO_NO_MEIO = """<html><head>
<meta http-equiv="Content-Type" content="text/html; charset=windows-1252">
<title>Constituição</title></head>
<body>
<p>Art. 24. Compete à União, aos Estados e ao Distrito Federal legislar concorrentemente sobre:</p>
<p>§ 4º A superveniência de lei federal sobre normas gerais suspende a eficácia da lei estadual.</p>
</body></html>
<p>Art. 37. A administração pública direta e indireta de qualquer dos Poderes obedecerá aos princípios
de legalidade, impessoalidade, moralidade, publicidade e eficiência.</p>
<p>XVI - é vedada a acumulação remunerada de cargos públicos, exceto, quando houver compatibilidade de horários:
a) a de dois cargos de professor;</p>
<p><strike>Art. 38. Redação antiga e revogada.</strike></p>
</body></html>"""


@pytest.fixture
def pagina(tmp_path) -> Path:
    arquivo = tmp_path / "L9784.htm"
    arquivo.write_bytes(PAGINA.encode("cp1252"))
    return arquivo


def test_texto_sem_a_redacao_revogada(pagina):
    texto = texto_de_html(pagina.read_bytes())
    assert "Art. 53. A Administração deve anular seus próprios atos" in texto
    assert ("decai em cinco anos, contados da data em que foram praticados, salvo comprovada má-fé." in texto)
    assert "§ 1º No caso de efeitos patrimoniais contínuos, o prazo de decadência contar-se-á" in texto
    for revogado in ("prazo antigo", "sucessivos", "apagado", "riscado por estilo", "copiar", "color"):
        assert revogado not in texto, revogado
    assert "(Revogado pela Lei nº 1, de 2000)" in texto  # a nota de revogação é texto vigente da página


def test_paragrafos_viram_linhas_separadas(pagina):
    linhas = [linha for linha in texto_de_html(pagina.read_bytes()).splitlines() if linha]
    assert linhas[0] == "L9784" or linhas[0].startswith("Art. 53.")
    assert any(linha.startswith("Art. 54. O direito") for linha in linhas)


@pytest.mark.parametrize("declarado", ["iso-8859-1", "ISO-8859-1", "latin-1", "windows-1252"])
def test_charset_latino_declarado_decodifica_como_windows_1252(declarado):
    # o Planalto declara iso-8859-1 e usa caracteres do windows-1252 (aspas curvas, travessão)
    html = f'<meta charset="{declarado}"><p>“Art. 1º” – não</p>'.encode("cp1252")
    assert texto_de_html(html) == "“Art. 1º” – não"


def test_charset_do_cabecalho_http_vale_mais_que_o_da_pagina():
    html = '<meta charset="windows-1252"><p>ação</p>'.encode("utf-8")
    assert texto_de_html(html, "utf-8") == "ação"


def test_sem_charset_declarado_tenta_utf8_e_depois_windows_1252():
    assert texto_de_html("<p>ação</p>".encode("utf-8")) == "ação"
    assert texto_de_html("<p>ação</p>".encode("cp1252")) == "ação"


def _cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, encoding="utf-8")


def test_cli_grava_o_texto_em_utf8(pagina, tmp_path):
    saida = tmp_path / "fontes" / "lei-9784.txt"
    p = _cli(pagina.as_uri(), "--saida", saida)
    assert p.returncode == 0, p.stderr
    texto = saida.read_text(encoding="utf-8")
    assert "salvo comprovada má-fé." in texto and "prazo antigo" not in texto
    assert str(saida) in p.stdout


def test_cli_sem_saida_imprime_o_texto(pagina):
    p = _cli(pagina.as_uri())
    assert p.returncode == 0 and "Art. 53." in p.stdout and "sucessivos" not in p.stdout


def test_cli_pagina_que_nao_abre_sai_com_1(tmp_path):
    p = _cli((tmp_path / "nao-existe.htm").as_uri())
    assert p.returncode == 1 and p.stderr.startswith("ERRO: ")
    assert not (Path(SCRIPT).parent / "__pycache__").exists()


def test_fechamento_solto_no_meio_da_pagina_nao_trunca_o_texto():
    texto = texto_de_html(PAGINA_COM_FECHAMENTO_NO_MEIO.encode("cp1252"))
    assert "§ 4º A superveniência de lei federal sobre normas gerais" in texto  # antes do fechamento solto
    assert "Art. 37. A administração pública direta e indireta" in texto  # depois dele
    assert "a) a de dois cargos de professor;" in texto
    assert "Redação antiga" not in texto  # o riscado continua fora
    assert "Constituição" not in texto  # o <title> do <head> continua fora


def test_cli_pagina_normal_nao_emite_aviso(tmp_path):
    arquivo = tmp_path / "CF.htm"
    arquivo.write_bytes(PAGINA_COM_FECHAMENTO_NO_MEIO.encode("cp1252"))
    p = _cli(arquivo.as_uri())
    assert p.returncode == 0, p.stderr
    assert "dois cargos de professor" in p.stdout
    assert "AVISO" not in p.stderr


def test_cli_avisa_quando_o_texto_extraido_e_muito_menor_que_o_da_pagina(tmp_path):
    revogado = "Art. 99. Redação antiga e revogada que ocupa quase toda a página. " * 40
    arquivo = tmp_path / "revogada.htm"
    arquivo.write_text(f"<html><body><p>Art. 1º Vigente.</p><p><strike>{revogado}</strike></p></body></html>", encoding="utf-8")
    p = _cli(arquivo.as_uri())
    assert p.returncode == 0, p.stderr  # é só um aviso
    assert "Art. 1º Vigente." in p.stdout
    assert p.stderr.startswith("AVISO: ")


class _RespostaCortada:
    """Resposta HTTP cujo corpo vem incompleto (a conexão cai no meio da leitura)."""
    headers = http.client.HTTPMessage()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self):
        raise http.client.IncompleteRead(b"<html>", 1000)


def test_leitura_incompleta_da_resposta_sai_com_erro_1(monkeypatch, capsys):
    monkeypatch.setattr("urllib.request.urlopen", lambda *_, **__: _RespostaCortada())
    assert main(["https://www.planalto.gov.br/ccivil_03/constituicao/constituicao.htm"]) == 1
    saida = capsys.readouterr()
    assert saida.err.startswith("ERRO: ") and "IncompleteRead" in saida.err
    assert saida.out == ""
