"""gerar_prompt.py: o prompt de cada agente sai de prompts-agentes.md, literal, com os campos preenchidos."""
import json
import re
import shutil
import subprocess
import sys

import pytest

from banco import _plano_md
from gerar_prompt import ORDEM, assuntos_do_grupo, bloco_do_agente, gerar, preencher

AGENTES = ("Diagnóstico", "Pesquisa", "Redação", "Revisor", "Estudante")

DADOS_REVISOR = {"BLOCOS_DO_LOTE": "a2-1, a2-2 (grupo 1)", "BLOCO_REFERENCIA": "a2-1, em fragmentos\\grupo-1.html"}


@pytest.fixture
def trabalho(tmp_path, dir_skill):
    """Pasta de trabalho com as questões de exemplo, um lote e o plano.md do plano de exemplo."""
    exemplos = dir_skill / "referencia" / "exemplos"
    shutil.copyfile(exemplos / "questoes-exemplo.json", tmp_path / "questoes.json")
    (tmp_path / "entrada").mkdir()
    shutil.copyfile(exemplos / "questoes-exemplo.json", tmp_path / "entrada" / "lote-1.json")
    plano = json.loads((exemplos / "plano-exemplo.json").read_text(encoding="utf-8"))
    (tmp_path / "plano.md").write_text(_plano_md(plano, {"titulo": "Revisão dos Erros", "disciplina": "Direito Administrativo"},
                                                 {}, {"a2-1"}), encoding="utf-8")
    return tmp_path


def _prompts(dir_skill) -> str:
    return (dir_skill / "referencia" / "prompts-agentes.md").read_text(encoding="utf-8")


def test_bloco_do_agente_e_o_conteudo_entre_as_quatro_crases(dir_skill):
    texto = _prompts(dir_skill)
    for agente in AGENTES:
        bloco = bloco_do_agente(texto, agente)
        assert "````" not in bloco and bloco in texto
    assert bloco_do_agente(texto, "Diagnóstico").startswith("Você é o AGENTE DE DIAGNÓSTICO")
    with pytest.raises(ValueError, match="Agente: Tradutor"):
        bloco_do_agente(texto, "Tradutor")


def test_preencher_troca_os_campos_e_acusa_o_que_sobra():
    assert preencher("lote {N} em {DIR_TRABALHO}; {assunto} fica", {"N": "2", "DIR_TRABALHO": "C:\\t"}) == \
        "lote 2 em C:\\t; {assunto} fica"
    with pytest.raises(ValueError, match="RODADA"):
        preencher("rodada {RODADA}", {"N": "1"})


def test_preencher_nao_reinterpreta_o_valor_inserido():
    valor = "usa ${HOME} e {{NOME}} e {RODADA}"
    assert preencher("trecho: {FALHAS_DO_ALUNO}; rodada {RODADA}", {"FALHAS_DO_ALUNO": valor, "RODADA": "1"}) == \
        "trecho: usa ${HOME} e {{NOME}} e {RODADA}; rodada 1"
    with pytest.raises(ValueError, match="RODADA"):
        preencher("{FALHAS_DO_ALUNO} {RODADA}", {"FALHAS_DO_ALUNO": "{ABC}"})


def test_revisor_com_chaves_e_quebras_no_texto_do_aluno(trabalho, dir_skill):
    (trabalho / "aluno").mkdir()
    falha = {"id": "E3", "formato": "CE", "resposta": "E", "gabarito": "C", "defeito": "resposta errada", "bloco": "a2-1",
             "trecho": "${HOME}\n{{NOME}}", "como": "", "falta": "{ABC}\nlinha 2", "blocos": ["a2-1"]}
    (trabalho / "aluno" / "falhas.json").write_text(json.dumps([falha]), encoding="utf-8")
    prompt = gerar("Revisor", trabalho, dir_skill, "1", DADOS_REVISOR).read_text(encoding="utf-8")
    assert "trecho citado: ${HOME} {{NOME}} (bloco a2-1) · como decide: — · faltou: {ABC} linha 2\n" in prompt


def test_assuntos_do_grupo_copia_as_linhas_do_plano(trabalho):
    linhas = assuntos_do_grupo((trabalho / "plano.md").read_text(encoding="utf-8"), "1")
    assert linhas.startswith("- a2-1 · 2.1") and linhas.endswith("termo inicial com efeitos patrimoniais contínuos")
    assert "MELHORAR" in linhas.splitlines()[0] and "NOVO" in linhas
    assert '  2. data-q="E3"' in linhas
    with pytest.raises(ValueError, match="Grupo 9"):
        assuntos_do_grupo((trabalho / "plano.md").read_text(encoding="utf-8"), "9")


def test_gerar_diagnostico_tira_o_tipo_e_os_ids_do_diretorio_de_trabalho(trabalho, dir_skill):
    destino = gerar("Diagnóstico", trabalho, dir_skill, "1")
    assert destino == trabalho / "prompts" / "diagnostico-1.txt"
    prompt = destino.read_text(encoding="utf-8")
    ids = [q["id"] for q in json.loads((trabalho / "questoes.json").read_text(encoding="utf-8"))["questoes"]]
    assert f"Lote 1: questões {', '.join(ids)}." in prompt and "Tipo deste resumo: erradas" in prompt
    assert str(trabalho / "entrada" / "lote-1.json") in prompt
    assert not re.search(r"\{[A-Z_]{3,}\}", prompt)


def test_gerar_pesquisa_e_redacao_levam_os_assuntos_do_grupo(trabalho, dir_skill):
    pesquisa = gerar("Pesquisa", trabalho, dir_skill, "1").read_text(encoding="utf-8")
    assert "- a2-1 · 2.1 Atos Administrativos" in pesquisa and "{PASTAS}" not in pesquisa and "{LEIS}" not in pesquisa
    redacao = gerar("Redação", trabalho, dir_skill, "1").read_text(encoding="utf-8")
    assert "Reprovação a corrigir: nenhuma (primeira redação)" in redacao
    reescrita = gerar("Redação", trabalho, dir_skill, "1", {"REPROVACAO": "a2-2: critério 2", "ASSUNTOS_DO_GRUPO": "- a2-2 · x"})
    assert "Reprovação a corrigir: a2-2: critério 2" in reescrita.read_text(encoding="utf-8")
    assert "- a2-1 · 2.1" not in reescrita.read_text(encoding="utf-8")


def test_gerar_revisor_exige_os_campos_sem_padrao(trabalho, dir_skill):
    with pytest.raises(ValueError, match="BLOCOS_DO_LOTE"):
        gerar("Revisor", trabalho, dir_skill, "1")
    dados = {"BLOCOS_DO_LOTE": "a2-1, a2-2 (grupo 1)", "BLOCO_REFERENCIA": "a2-1, em fragmentos\\grupo-1.html"}
    prompt = gerar("Revisor", trabalho, dir_skill, "1-r2", {**dados, "RODADA": "2"}).read_text(encoding="utf-8")
    assert "rodada 2" in prompt and "revisao\\lote-1-r2.md" in prompt


def test_prompt_do_estudante_fica_na_pasta_dele_e_nao_cita_o_diretorio_de_trabalho(trabalho, dir_skill):
    # Pedido do usuário (2026-12-22): o estudante não pode trapacear; nada lhe diz onde estão os gabaritos.
    (trabalho / "aluno" / "reteste").mkdir(parents=True)
    pastas = {"1": trabalho.parent / "estudante-aa", "r1": trabalho.parent / "estudante-bb"}
    for n, pasta in pastas.items():
        pasta.mkdir()
        registro = trabalho / "aluno" / ("reteste" if n == "r1" else "") / "pasta.txt"
        registro.write_text(str(pasta), encoding="utf-8")
        caminho = gerar("Estudante", trabalho, dir_skill, n)
        prompt = caminho.read_text(encoding="utf-8")
        assert caminho == pasta / "instrucoes-1.txt"
        for arquivo in ("resumo.md", "prova-1.md", "respostas-1.json"):
            assert str(pasta / arquivo) in prompt
        assert str(trabalho) not in prompt and str(dir_skill) not in prompt
        assert not re.search(r"\{[A-Z_]{3,}\}", prompt)


def _grava_falhas(trabalho):
    (trabalho / "aluno").mkdir()
    falha = {"id": "E3", "formato": "CE", "resposta": "E", "gabarito": "C", "defeito": "resposta errada", "bloco": "a2-1",
             "trecho": "trecho", "como": "assim", "falta": "", "blocos": ["a2-1"]}
    (trabalho / "aluno" / "falhas.json").write_text(json.dumps([falha], ensure_ascii=False), encoding="utf-8")


def test_revisor_recebe_as_falhas_do_aluno_do_lote(trabalho, dir_skill):
    _grava_falhas(trabalho)
    prompt = gerar("Revisor", trabalho, dir_skill, "1", DADOS_REVISOR).read_text(encoding="utf-8")
    assert "- E3 (C/E)" in prompt
    outro = {**DADOS_REVISOR, "BLOCOS_DO_LOTE": "a2-5 (grupo 2)"}
    prompt = gerar("Revisor", trabalho, dir_skill, "2", outro).read_text(encoding="utf-8")
    assert "não resolveu pelo resumo (ele leu o resumo sem os cartões): nenhuma\n" in prompt


def test_revisor_sem_aluno_e_campo_na_linha_de_comando_vale_mais(trabalho, dir_skill):
    prompt = gerar("Revisor", trabalho, dir_skill, "1", DADOS_REVISOR).read_text(encoding="utf-8")
    assert "nenhuma (o estudante não rodou)" in prompt
    _grava_falhas(trabalho)
    manual = gerar("Revisor", trabalho, dir_skill, "1", {**DADOS_REVISOR, "FALHAS_DO_ALUNO": "- E9 (ME) · à mão"})
    assert "- E9 (ME) · à mão" in manual.read_text(encoding="utf-8")
    assert "- E3 (C/E)" not in manual.read_text(encoding="utf-8")


def test_o_prompt_gerado_e_o_bloco_literal_com_os_campos_trocados(trabalho, dir_skill):
    """Fora dos campos, nada muda: desfazendo as trocas volta-se ao bloco de prompts-agentes.md."""
    bloco = bloco_do_agente(_prompts(dir_skill), "Diagnóstico")
    gerado = gerar("Diagnóstico", trabalho, dir_skill, "1").read_text(encoding="utf-8")
    partes = re.split(r"\{[A-Z_]+\}", bloco)
    posicao = 0
    for parte in partes:
        posicao = gerado.index(parte, posicao) + len(parte)
    assert gerado.startswith(partes[0]) and gerado.endswith(partes[-1])


def test_cli_imprime_a_ordem_para_o_agente_e_le_campo_de_arquivo(trabalho, dir_skill):
    script = dir_skill / "scripts" / "gerar_prompt.py"
    reprovacao = trabalho / "reprovacao.txt"
    reprovacao.write_text("a2-1: critério 4\n", encoding="utf-8")
    p = subprocess.run([sys.executable, str(script), "Redação", str(trabalho), str(dir_skill), "1",
                        f"REPROVACAO=@{reprovacao}"], capture_output=True, text=True, encoding="utf-8")
    destino = trabalho / "prompts" / "redacao-1.txt"
    assert p.returncode == 0 and p.stdout.strip() == ORDEM.format(arquivo=destino)
    assert "Reprovação a corrigir: a2-1: critério 4\n" in destino.read_text(encoding="utf-8")
    p = subprocess.run([sys.executable, str(script), "Revisor", str(trabalho), str(dir_skill), "1"],
                       capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 1 and "BLOCOS_DO_LOTE, BLOCO_REFERENCIA" in p.stdout
