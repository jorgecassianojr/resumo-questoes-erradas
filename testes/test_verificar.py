"""Testes do `verificar.py`: checagens estáticas + navegador. Os que abrem o Chromium levam `lento`."""
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from montar import montar
from verificar import (TIMEOUT_MS, Falha, bloco_para_olhar, chrome_mais_novo, conferir_console, conferir_rede,
                       contar_paginas, main, tempo_da_captura)

SCRIPT = Path(__file__).resolve().parent.parent / "skill" / "scripts" / "verificar.py"
TESTES_INTERATIVOS = ["busca", "marcador", "retomada", "checklist", "impressao", "sem rede", "sem erro de console"]


def rodar_verificar(html, plano):
    """Roda a CLI como o agente da skill a roda; caminhos como texto, sem `-I` (o Playwright mora no site do usuário)."""
    return subprocess.run([sys.executable, str(SCRIPT), str(html), str(plano)],
                          capture_output=True, text=True, encoding="utf-8", timeout=240)


@pytest.fixture
def trabalho_montado(tmp_path, dir_skill):
    """Pasta de trabalho dos exemplos da skill, já montada: `resumo.html` e `plano.json` prontos para verificar."""
    exemplos = dir_skill / "referencia" / "exemplos"
    for origem, destino in [("config-exemplo.json", "config.json"),
                            ("plano-exemplo.json", "plano.json"),
                            ("questoes-exemplo.json", "questoes.json")]:
        shutil.copyfile(exemplos / origem, tmp_path / destino)
    (tmp_path / "fragmentos").mkdir()
    referencia = (exemplos / "bloco-referencia.html").read_text(encoding="utf-8")
    simples = (exemplos / "bloco-simples.html").read_text(encoding="utf-8")
    (tmp_path / "fragmentos" / "grupo-1.html").write_text(referencia + "\n" + simples, encoding="utf-8")
    montar(tmp_path, dir_skill)
    return tmp_path


# --- a CLI no Chromium -------------------------------------------------------------------

@pytest.mark.lento
def test_verificar_exemplo_passa(trabalho_montado):
    p = rodar_verificar(trabalho_montado / "resumo.html", trabalho_montado / "plano.json")
    assert p.returncode == 0, p.stdout + p.stderr
    assert "RESULTADO: 0 falha(s)" in p.stdout
    for f in ["tela-375.png", "tela-820.png", "tela-1440.png", "resumo.pdf",
              "perto-capa.png", "perto-bloco.png", "perto-vespera.png", "perto-bloco-375.png"]:
        assert (trabalho_montado / "_verif" / f).stat().st_size > 0


@pytest.mark.lento
def test_verificar_detecta_falha_estatica(trabalho_montado):
    h = trabalho_montado / "resumo.html"
    h.write_text(h.read_text(encoding="utf-8").replace('<p class="definicao">', '<p class="definicao">o gabarito ', 1), encoding="utf-8")
    assert rodar_verificar(h, trabalho_montado / "plano.json").returncode == 1


@pytest.mark.lento
def test_verificar_interativo_relata_cada_teste(trabalho_montado):
    out = rodar_verificar(trabalho_montado / "resumo.html", trabalho_montado / "plano.json").stdout
    for nome in TESTES_INTERATIVOS:
        assert f"OK: {nome}" in out
    ultima = out.strip().splitlines()[-1]
    assert ultima.startswith("RESULTADO: 0 falha(s), ") and ultima.endswith(" página(s) A4")
    assert int(ultima.rsplit(", ", 1)[1].split()[0]) >= 1


@pytest.mark.lento
def test_verificar_reprova_o_teste_interativo_que_quebra(trabalho_montado):
    """O teste não é decorativo: sem a tecla `/` a busca não abre, e só a busca é reprovada."""
    h = trabalho_montado / "resumo.html"
    html = h.read_text(encoding="utf-8")
    assert html.count("e.key === '/'") == 1
    h.write_text(html.replace("e.key === '/'", "e.key === '@'"), encoding="utf-8")
    p = rodar_verificar(h, trabalho_montado / "plano.json")
    assert p.returncode == 1
    assert "FALHA: busca — " in p.stdout and "OK: busca" not in p.stdout
    assert "OK: marcador" in p.stdout and "OK: checklist" in p.stdout
    assert "RESULTADO: 1 falha(s)" in p.stdout


@pytest.mark.lento
def test_verificar_aceita_caminho_com_acento_espaco_e_parenteses(trabalho_montado):
    pasta = trabalho_montado / "Revisão Erradas (Caderno + comentários) 01_ 07"
    pasta.mkdir()
    h = pasta / "Resumo Revisão Erradas (Caderno + comentários) (Claude).html"
    shutil.copyfile(trabalho_montado / "resumo.html", h)
    p = rodar_verificar(h, trabalho_montado / "plano.json")
    assert p.returncode == 0, p.stdout + p.stderr
    assert (pasta / "_verif" / "tela-1440.png").stat().st_size > 0
    assert not (trabalho_montado / "_verif").exists()


# --- peças sem navegador -----------------------------------------------------------------------

def test_chrome_mais_novo_compara_a_versao_como_numero(tmp_path):
    for pasta in ["chromium-999/chrome-win", "chromium-1248/chrome-win64", "chromium_headless_shell-2000/chrome-win"]:
        (tmp_path / pasta).mkdir(parents=True)
        (tmp_path / pasta / "chrome.exe").write_bytes(b"")
    assert chrome_mais_novo(tmp_path) == tmp_path / "chromium-1248" / "chrome-win64" / "chrome.exe"


def test_chrome_mais_novo_sem_instalacao(tmp_path):
    assert chrome_mais_novo(tmp_path) is None
    assert chrome_mais_novo(tmp_path / "nao-existe") is None


def test_contar_paginas_conta_page_e_nao_pages():
    pdf = b"<< /Type /Pages /Kids [3 0 R 5 0 R] >> << /Type /Page /Parent 2 0 R >> << /Type /Page /Parent 2 0 R >> << /Type/Catalog >>"
    assert contar_paginas(pdf) == 2
    assert contar_paginas(b"nada") == 0


def test_rede_e_console_citam_cada_endereco_e_erro_uma_vez():
    sessao = SimpleNamespace(rede=["https://cdn.x/a.js"] * 7 + ["https://cdn.x/b.css"],
                             erros=["console: x is not defined"] * 4)
    with pytest.raises(Falha) as rede:
        conferir_rede(sessao)
    assert str(rede.value).count("https://cdn.x/a.js") == 1 and "https://cdn.x/b.css" in str(rede.value)
    assert str(rede.value).startswith("8 requisição(ões)") and "2 endereço(s)" in str(rede.value)
    with pytest.raises(Falha) as console:
        conferir_console(sessao)
    assert str(console.value).count("x is not defined") == 1 and str(console.value).startswith("4 erro(s)")


def test_cli_sem_argumentos_e_arquivo_inexistente(tmp_path, capsys):
    assert main([]) == 1 and capsys.readouterr().err.startswith("ERRO: ")
    assert main([str(tmp_path / "nao-existe.html"), str(tmp_path / "plano.json")]) == 1
    assert capsys.readouterr().err.startswith("ERRO: ")


def test_tempo_da_captura_cresce_com_as_paginas():
    assert tempo_da_captura(0) == TIMEOUT_MS
    assert tempo_da_captura(128) > 10 * TIMEOUT_MS  # 128 páginas estouravam os 10 s fixos
    assert tempo_da_captura(-1) == TIMEOUT_MS


def _plano_de(*assuntos):
    return {"disciplinas": [{"temas": [{"assuntos": [{"id": i, "peso": p, "itens": n} for i, p, n in assuntos]}]}]}


def test_bloco_para_olhar_e_o_primeiro_de_peso_3_ou_o_de_mais_itens():
    assert bloco_para_olhar(_plano_de(("a1-1", 2, 2), ("a1-2", 3, 3), ("a2-1", 3, 5))) == "a1-2"
    assert bloco_para_olhar(_plano_de(("a1-1", 1, 1), ("a1-2", 2, 2))) == "a1-2"
    assert bloco_para_olhar({"disciplinas": []}) is None
