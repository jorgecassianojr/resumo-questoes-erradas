"""Testes do `limpar.py`: a limpeza depois da entrega só apaga o que a skill criou na pasta temporária."""
import json
import os
from pathlib import Path

import pytest

from limpar import Recusa, alvos, limpar, main


def _execucao(base: Path, nome: str) -> Path:
    trab = base / "resumo-questoes-erradas" / nome
    for sub in ("entrada/imagens", "diagnostico", "dossies/fontes", "fragmentos", "revisao", "_verif", "prompts"):
        (trab / sub).mkdir(parents=True)
    for arquivo in ("questoes.json", "config.json", "plano.json", "plano.md", "divergencias.json", "resumo.html",
                    "_plano.py", "entrada/lote-1.json", "entrada/imagens/E1-1.png", "diagnostico/lote-1.json",
                    "dossies/a1-1.md", "dossies/fontes/lei.txt", "dossies/copia.html", "fragmentos/grupo-1.html",
                    "revisao/lote-1.md", "_verif/tela-1440.png", "prompts/redacao-1.txt"):
        (trab / arquivo).write_text("x" * 100, encoding="utf-8")
    return trab


@pytest.fixture
def cenario(tmp_path):
    anterior = _execucao(tmp_path, "20261101-0900-antigo")
    os.utime(anterior, (1_000_000, 1_000_000))
    atual = _execucao(tmp_path, "20261118-1014-atual")
    entregue = tmp_path / "export" / "Resumo X (Claude).html"
    entregue.parent.mkdir()
    entregue.write_text("<html>", encoding="utf-8")
    return anterior, atual, entregue


def test_limpar_apaga_as_execucoes_anteriores_e_o_que_sobra_desta(cenario):
    anterior, atual, entregue = cenario
    quantos, bytes_ = limpar(atual, entregue)
    assert not anterior.exists() and quantos == 7 and bytes_ > 0
    restou = sorted(p.relative_to(atual).as_posix() for p in atual.rglob("*") if p.is_file())
    assert restou == ["config.json", "diagnostico/lote-1.json", "divergencias.json", "dossies/a1-1.md",
                      "fragmentos/grupo-1.html", "plano.json", "plano.md", "questoes.json", "resumo.html",
                      "revisao/lote-1.md"]
    assert entregue.read_text(encoding="utf-8") == "<html>"  # o resumo entregue não é tocado


def test_limpar_apaga_a_pasta_do_aluno(cenario):
    _, atual, entregue = cenario
    (atual / "aluno").mkdir()
    (atual / "aluno" / "resumo.md").write_text("x" * 100, encoding="utf-8")
    limpar(atual, entregue)
    assert not (atual / "aluno").exists()


def test_limpar_duas_vezes_nao_apaga_mais_nada(cenario):
    _, atual, entregue = cenario
    limpar(atual, entregue)
    assert limpar(atual, entregue) == (0, 0)


def test_alvos_ficam_todos_dentro_da_pasta_da_skill(cenario):
    _, atual, _ = cenario
    assert all(atual.parent in p.parents for p in alvos(atual))


def test_limpar_recusa_sem_o_resumo_entregue(cenario):
    anterior, atual, entregue = cenario
    entregue.unlink()
    with pytest.raises(Recusa, match="não existe"):
        limpar(atual, entregue)
    assert anterior.exists() and (atual / "_verif" / "tela-1440.png").exists()


def test_limpar_recusa_o_resumo_de_dentro_do_diretorio_de_trabalho(cenario):
    _, atual, _ = cenario
    with pytest.raises(Recusa, match="dentro do diretório de trabalho"):
        limpar(atual, atual / "resumo.html")


def test_limpar_recusa_pasta_que_nao_e_de_trabalho(tmp_path, cenario):
    _, _, entregue = cenario
    outra = tmp_path / "projeto" / "docs"
    outra.mkdir(parents=True)
    (outra / "questoes.json").write_text("{}", encoding="utf-8")
    with pytest.raises(Recusa, match="não é um diretório de trabalho"):
        limpar(outra, entregue)
    assert (outra / "questoes.json").exists()


def test_cli_informa_o_que_liberou_e_o_erro(cenario, capsys):
    _, atual, entregue = cenario
    assert main([str(atual), str(entregue)]) == 0
    assert "7 item(ns) apagado(s)" in capsys.readouterr().out
    assert main([str(atual)]) == 1 and "uso:" in capsys.readouterr().out
    assert main([str(atual), str(entregue.with_name("nao-existe.html"))]) == 1
    assert "ERRO:" in capsys.readouterr().out


def test_atualizacao_nao_publicada_e_a_pasta_do_estudante_dela_ficam(cenario, capsys):
    anterior, atual, entregue = cenario
    aberta = _execucao(anterior.parents[1], "20261110-0900-aberta")
    for trab, publicada in ((anterior, "2026-11-01"), (atual, "2026-11-18"), (aberta, None)):
        (trab / "atualizacao.json").write_text(json.dumps({"publicada": publicada}), encoding="utf-8")
        pasta = trab.parent / f"estudante-{trab.name}"
        pasta.mkdir()
        (trab / "aluno").mkdir()
        (trab / "aluno" / "pasta.txt").write_text(str(pasta), encoding="utf-8")
    assert main([str(atual), str(entregue)]) == 0
    assert sorted(p.name for p in atual.parent.iterdir()) == sorted([atual.name, aberta.name, f"estudante-{aberta.name}"])
    assert f"MANTIDA: {aberta}" in capsys.readouterr().out
    assert main([str(aberta), str(entregue)]) == 1                       # a desta execução ainda não foi publicada


def test_execucao_de_outra_conversa_que_acabou_de_comecar_fica(cenario):
    _, atual, entregue = cenario
    nova = atual.parent / "20261118-1100-nova"
    nova.mkdir()
    limpar(atual, entregue)
    assert nova.is_dir()
