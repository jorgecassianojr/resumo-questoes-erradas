"""Conteúdo da skill: SKILL.md, prompts dos agentes, exemplo de diagnóstico e modelo_esforco.py."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import banco
from gerar_prompt import bloco_do_agente
from modelo_esforco import descobrir
from test_montar import trabalho_exemplo  # noqa: F401  (fixture reaproveitada)


def test_frontmatter(dir_skill):
    fm = (dir_skill / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
    assert "name: resumo-questoes-erradas" in fm and "TEC" in fm and "NÃO use" in fm
    assert "um caderno por execução; erros e dúvidas nunca juntos" in fm


def test_referencias_do_skill_md_existem(dir_skill):
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    for rel in set(re.findall(r"(?:referencia|scripts)/[\w./-]+\.(?:md|html|json|py)", s)):
        assert (dir_skill / rel).exists(), rel


def test_campos_dos_prompts_documentados(dir_skill):
    p = (dir_skill / "referencia/prompts-agentes.md").read_text(encoding="utf-8")
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    for sec in ["Diagnóstico", "Pesquisa", "Redação", "Revisor", "Estudante"]:
        assert f"## Agente: {sec}" in p
    for campo in set(re.findall(r"\{([A-Z_]{3,})\}", p)):
        assert "{" + campo + "}" in s, campo


def test_diagnostico_exemplo_tem_campos(dir_skill):
    reg = json.loads((dir_skill / "referencia/exemplos/diagnostico-exemplo.json").read_text(encoding="utf-8"))[0]
    for k in ["id","disciplina","tema","assunto","ponto_cobrado","itens","regra_que_decide","base_legal","conexos","alerta_gabarito"]:
        assert k in reg
    for k in ["tipo","antes","trocado","correto","depois","por_que"]:
        assert k in reg["itens"][0]


def test_diagnostico_exemplo_bate_com_questoes_e_bloco(dir_skill):
    """Os registros de exemplo são das questões de exemplo e os itens montam o cartão do bloco de referência."""
    exemplos = dir_skill / "referencia/exemplos"
    registros = json.loads((exemplos / "diagnostico-exemplo.json").read_text(encoding="utf-8"))
    questoes = json.loads((exemplos / "questoes-exemplo.json").read_text(encoding="utf-8"))["questoes"]
    assert [r["id"] for r in registros] == [q["id"] for q in questoes]
    blocos = (exemplos / "bloco-referencia.html").read_text(encoding="utf-8") + (
        exemplos / "bloco-simples.html").read_text(encoding="utf-8")
    for r in registros:
        for item in r["itens"]:
            assert item["tipo"] in ("armadilha", "duvida", "regra_mudou")
            assert f'<s class="trocado">{item["trocado"]}</s> <span class="certo">({item["correto"]})</span>' in blocos


# --- os scripts escritos nos documentos, executados como o agente os executa ---------------------

def _heredoc(texto: str, depois_de: str) -> str:
    """O código Python do primeiro heredoc (`<<'EOF'` … `EOF`) que aparece depois de `depois_de`."""
    return re.search(r"<<'EOF'\n(.*?)\nEOF\n", texto[texto.index(depois_de):], re.S).group(1)


def _rodar(codigo: str, *args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-", *map(str, args)], input=codigo, capture_output=True,
                          text=True, encoding="utf-8", timeout=60)


def _prompts(dir_skill) -> str:
    return (dir_skill / "referencia/prompts-agentes.md").read_text(encoding="utf-8")


def _registro(dir_skill, id_, tipo_item):
    modelo = json.loads((dir_skill / "referencia/exemplos/diagnostico-exemplo.json").read_text(encoding="utf-8"))[0]
    return {**modelo, "id": id_, "itens": [{**modelo["itens"][0], "tipo": tipo_item}]}


def test_conferencia_do_diagnostico_cobra_tipo_do_item_e_ids_do_lote(dir_skill, tmp_path):
    codigo = _heredoc(_prompts(dir_skill), "ANTES DE RESPONDER")
    exemplo = dir_skill / "referencia/exemplos/diagnostico-exemplo.json"
    lote = tmp_path / "lote-1.json"
    lote.write_text(json.dumps([_registro(dir_skill, "E1", "armadilha"), _registro(dir_skill, "E2", "regra_mudou")]),
                    encoding="utf-8")
    assert _rodar(codigo, lote, exemplo, "E1, E2", "erradas").stdout.strip() == "OK"
    lote.write_text(json.dumps([_registro(dir_skill, "E1", "duvida"), _registro(dir_skill, "E2", "armadilha"),
                                _registro(dir_skill, "E9", "armadilha")]), encoding="utf-8")
    saida = _rodar(codigo, lote, exemplo, "E1, E2", "erradas").stdout
    assert "E1: item com tipo duvida" in saida and "E9: id fora do lote" in saida and "E2" not in saida
    saida = _rodar(codigo, lote, exemplo, "E1, E2, E9", "duvidas").stdout
    assert "E2: item com tipo armadilha" in saida and "E1" not in saida


def test_conferencia_da_redacao_e_da_etapa_4_2_rodam_o_conferir_py(dir_skill):
    """O comportamento está em `test_conferir.py`; aqui, que os documentos mandam rodar o script."""
    prompts = _prompts(dir_skill)
    bloco = prompts[prompts.index("CONFERÊNCIA (obrigatória"):]
    bloco = bloco[:bloco.index("Responda só com")]
    assert r'scripts\conferir.py" "{DIR_TRABALHO}" "{DIR_SKILL}" {N}' in bloco and "<<'EOF'" not in bloco
    skill_md = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    etapa = skill_md[skill_md.index("**4.2 Conferência"):]
    etapa = etapa[:etapa.index("\n")]
    assert "conferir.py" in etapa and "--todos" in etapa


def test_etapa_do_plano_e_do_banco(dir_skill):
    """O comportamento está em `test_banco.py`; aqui, que o SKILL.md manda rodar cada comando na etapa certa."""
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    for titulo, comandos in (("### Etapa 0", ("listar", "abrir")), ("### Etapa 2", ("plano",)), ("### Etapa 3", ("notas",)),
                             ("### Etapa 6", ("reverter",)), ("### Etapa 7", ("publicar",))):
        etapa = s[s.index(titulo):]
        etapa = etapa[:etapa.find("\n### ", 5)]
        for comando in comandos:
            assert f'banco.py" {comando}' in etapa, (titulo, comando)


def test_exemplo_de_plano_do_skill_md_traz_o_que_o_comando_le(dir_skill):
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    plano = json.loads(re.search(r"\*\*2\.4 Grave\*\*.*?```json\n(.*?)```", s, re.S).group(1))
    assuntos = plano["disciplinas"][0]["temas"][0]["assuntos"]
    assert assuntos[1]["id"] is None and set(assuntos[0]) == {"id", "tec", "titulo", "resumo", "itens_lista"}
    assert set(assuntos[0]["itens_lista"][0]) == {"q", "texto"}
    # o exemplo e o plano de referência seguem a própria regra dos nomes do TEC
    plano["disciplinas"][0]["temas"][0]["assuntos"] = assuntos[1:]
    exemplo = json.loads((dir_skill / "referencia/exemplos/plano-exemplo.json").read_text(encoding="utf-8"))
    for p in (plano, exemplo):
        assert banco._problemas_de_nome(p, {"disciplinas": []}) == []


def test_retrato_do_plano_mostra_o_caminho_do_tec(dir_skill, tmp_path):
    """O comando 2.1, rodado como está no SKILL.md, com uma questão com ficha e outra sem."""
    caminho = "Direito Administrativo (Doutrina e Leis Federais) › Atos Administrativos"
    questoes = [{"id": "E1", "disciplina": "X", "assunto_tec": "Y", "assunto_caminho": caminho},
                {"id": "E2", "disciplina": "Direito Civil", "assunto_tec": "Dos Bens", "assunto_caminho": None}]
    plano = json.loads((dir_skill / "referencia/exemplos/plano-exemplo.json").read_text(encoding="utf-8"))
    (tmp_path / "diagnostico").mkdir()
    for nome, dados in (("questoes.json", {"questoes": questoes}), ("plano.json", plano), ("diagnostico/base.json", []),
                        ("atualizacao.json", {"diagnosticar": ["E1", "E2"], "retomadas": [], "reabertas": []}),
                        ("diagnostico/lote-1.json", [_registro(dir_skill, i, "armadilha") for i in ("E1", "E2")])):
        (tmp_path / nome).write_text(json.dumps(dados), encoding="utf-8")
    saida = _rodar(_heredoc((dir_skill / "SKILL.md").read_text(encoding="utf-8"), "**2.1 Retrato:**"), tmp_path)
    assert f"TEC: {caminho}" in saida.stdout and "TEC: Direito Civil › … › Dos Bens" in saida.stdout, saida.stderr
    assert "| Direito Administrativo (Doutrina e Leis Federais) › Atos Administrativos › Desfazimento" in saida.stdout


def test_o_resumo_nao_conta_erros(dir_skill):
    # Pedido do usuário (2026-12-22): "não precisa contabilizar os erros ou dúvidas".
    for nome in ("SKILL.md", "referencia/prompts-agentes.md", "referencia/guia-componentes.md", "referencia/rubrica-revisor.md"):
        assert "●" not in (dir_skill / nome).read_text(encoding="utf-8"), nome


def test_comando_3_3_junta_as_divergencias_dos_dossies_no_formato_do_montar(dir_skill, trabalho_exemplo):  # noqa: F811
    from montar import montar
    codigo = _heredoc((dir_skill / "SKILL.md").read_text(encoding="utf-8"), "**3.3 Divergências.**")
    fixa = json.loads((dir_skill / "pastas-fixas.json").read_text(encoding="utf-8"))[0]
    (trabalho_exemplo / "dossies").mkdir()
    (trabalho_exemplo / "dossies" / "a2-1.md").write_text(
        "# 2.1 x (a2-1)\n## Divergências e regra mudou\n"
        f"- Onde: {fixa['caminho']}\\Direito Administrativo\\Nota.md · Diz: dez anos · Vale: cinco anos · Fonte: Lei 9.784/1999, art. 54\n"
        "- Onde: comentário da questão E3 · Diz: é revogável · Vale: não é revogável · Fonte: conhecimento consolidado\n"
        "- Onde: comentário da questão E4 · Diz: x · Vale: y · Fonte: https://www.planalto.gov.br/lei.htm\n"
        "- Onde: comentário da questão E4 · Diz: x · Vale: y · Fonte: D:\\Leis\\CF.md, art. 5º, inciso I: texto\n"
        "- Onde: resposta oficial da questão E3 · Diz: a E3 diz x · Vale: y · Fonte: gov.br/sped\n"
        "- Onde: regra mudou (questão E4) · Diz: a E3 e a E4 dizem x · Vale: y · Fonte: Lei 9.784/1999, art. 54\n"
        "- Onde: comentário da questão E3 · Diz: x · Vale: y · Fonte: Manual do Autor, 3ª ed., cap. 4, p. 120\n"
        "- Onde: comentário da questão E3 · Diz: x · Vale: y · Fonte: conhecimento consolidado; ver E4\n"
        "- Nenhuma. (as demais notas conferem)\n"
        "- linha sem o formato\n## Outra seção\n- Onde: fora · Diz: x · Vale: y · Fonte: z\n", encoding="utf-8")
    (trabalho_exemplo / "dossies" / "a2-2.md").write_text("# 2.2 y (a2-2)\n## Divergências e regra mudou\nNenhuma.\n",
                                                          encoding="utf-8")
    plano = json.loads((trabalho_exemplo / "plano.json").read_text(encoding="utf-8"))
    plano["disciplinas"][0]["temas"][0]["assuntos"][1]["grupo"] = 0        # intacto: a divergência antiga dele fica
    (trabalho_exemplo / "plano.json").write_text(json.dumps(plano, ensure_ascii=False), encoding="utf-8")
    velha = {"onde": "nota velha", "diz": "x", "vale": "y", "fonte": "z"}
    (trabalho_exemplo / "divergencias.json").write_text(json.dumps([{"assunto": "a2-1", **velha}, {"assunto": "a2-2", **velha}]),
                                                        encoding="utf-8")
    p = _rodar(codigo, trabalho_exemplo, dir_skill)
    assert p.returncode == 0 and not p.stderr, p.stderr
    assert "FORA DO FORMATO (a2-1): - linha sem o formato" in p.stdout and "5 divergência(s)" in p.stdout
    assert p.stdout.count("FORA DO FORMATO") == 1  # "- Nenhuma." com traço é ignorado, não acusado
    # No anexo, a fonte é só norma e dispositivo (pedido do usuário, 2026-10-30): URL, domínio ou caminho volta ao dossiê.
    assert p.stdout.count("FONTE COM ENDEREÇO (a2-1)") == 3
    assert p.stdout.count("FONTE A CONFERIR (a2-1)") == 1  # livro, capítulo e página: aviso, e a linha entra
    assert p.stdout.count("FONTE COM QUESTÃO (a2-1)") == 1  # id interno na fonte: volta ao dossiê (2026-11-18)
    dados = json.loads((trabalho_exemplo / "divergencias.json").read_text(encoding="utf-8"))
    assert dados.pop(0) == {"assunto": "a2-2", **velha}
    assert [d["onde"] for d in dados][:2] == [f"{fixa['apelido']} · Direito Administrativo/Nota.md",
                                              "comentário da questão TEC 2156818"]
    mudou = dados[2]
    assert mudou["onde"].startswith("regra mudou (questão TEC ") and "((" not in mudou["onde"]
    assert "E3" not in mudou["diz"] and "E4" not in mudou["diz"] and "TEC 2156818" in mudou["diz"]
    assert 'id="parte-divergencias"' in montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")


def test_memoria_tem_o_formato_que_os_agentes_leem(dir_skill):
    # Pedido do usuário (2026-11-11): memória entre execuções, com os defeitos já vistos nas pastas e as decisões dele.
    memoria = json.loads((dir_skill / "memoria.json").read_text(encoding="utf-8"))
    assert set(memoria) == {"defeitos_das_pastas", "decisoes_do_aluno"}
    apelidos = {p["apelido"] for p in json.loads((dir_skill / "pastas-fixas.json").read_text(encoding="utf-8"))}
    for d in memoria["defeitos_das_pastas"]:
        assert set(d) == {"onde", "diz", "vale", "fonte", "visto_em"} and d["onde"].split(" · ")[0] in apelidos, d
    for d in memoria["decisoes_do_aluno"]:
        assert set(d) == {"disciplina", "ponto", "decisao", "data"}, d
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    assert "memoria.json" in _secao(_prompts(dir_skill), "## Agente: Pesquisa")
    assert "memoria.json" in _secao(s, "### Etapa 0") and "memoria.json" in _secao(s, "### Etapa 3")


def test_comando_7_2_guarda_na_memoria_so_os_defeitos_das_pastas_e_sem_repetir(dir_skill, tmp_path):
    codigo = _heredoc((dir_skill / "SKILL.md").read_text(encoding="utf-8"), "**7.2 Memória.**")
    fixa = json.loads((dir_skill / "pastas-fixas.json").read_text(encoding="utf-8"))[0]["apelido"]
    memoria = tmp_path / "memoria.json"
    memoria.write_text(json.dumps({"defeitos_das_pastas": [], "decisoes_do_aluno": [{"disciplina": "x", "ponto": "y",
                                                                                   "decisao": "z", "data": "2026-11-08"}]}),
                       encoding="utf-8")
    (tmp_path / "divergencias.json").write_text(json.dumps([
        {"assunto": "a1-1", "onde": f"{fixa} · Direito/Nota.md", "diz": "Dez anos", "vale": "cinco anos", "fonte": "Lei X, art. 1º"},
        {"assunto": "a1-2", "onde": f"{fixa} · Direito/Nota.md", "diz": "dez  anos", "vale": "cinco anos", "fonte": "Lei X, art. 1º"},
        {"assunto": "a1-1", "onde": "comentário da questão Q3 (TEC 1)", "diz": "x", "vale": "y", "fonte": "z"}],
        ensure_ascii=False), encoding="utf-8")
    for esperado in ("1 defeito(s) novo(s)", "0 defeito(s) novo(s)"):  # a segunda execução não repete
        p = _rodar(codigo, tmp_path, dir_skill, memoria)
        assert p.returncode == 0 and esperado in p.stdout, p.stderr + p.stdout
    gravado = json.loads(memoria.read_text(encoding="utf-8"))
    assert [d["onde"] for d in gravado["defeitos_das_pastas"]] == [f"{fixa} · Direito/Nota.md"]
    assert re.fullmatch(r"\d{4}-\d\d-\d\d", gravado["defeitos_das_pastas"][0]["visto_em"])
    assert len(gravado["decisoes_do_aluno"]) == 1  # as decisões ficam como estavam


def test_comando_7_2_nao_regrava_defeito_de_arquivo_ja_conhecido_com_outra_redacao(dir_skill, tmp_path):
    codigo = _heredoc((dir_skill / "SKILL.md").read_text(encoding="utf-8"), "**7.2 Memória.**")
    fixa = json.loads((dir_skill / "pastas-fixas.json").read_text(encoding="utf-8"))[0]["apelido"]
    memoria = tmp_path / "memoria.json"
    conhecido = {"onde": f"{fixa} · Direito/Nota.md", "diz": "dez anos", "vale": "cinco anos", "fonte": "Lei X, art. 1º",
                 "visto_em": "2026-11-08"}
    memoria.write_text(json.dumps({"defeitos_das_pastas": [conhecido], "decisoes_do_aluno": []}, ensure_ascii=False),
                       encoding="utf-8")
    (tmp_path / "divergencias.json").write_text(json.dumps([
        {"assunto": "a1-1", "onde": f"{fixa} · Direito/Nota.md", "diz": "o prazo é de dez anos", "vale": "cinco anos",
         "fonte": "Lei X, art. 1º"},
        {"assunto": "a1-2", "onde": f"{fixa} · Direito/Outra.md", "diz": "x", "vale": "y", "fonte": "Lei X, art. 2º"}],
        ensure_ascii=False), encoding="utf-8")
    p = _rodar(codigo, tmp_path, dir_skill, memoria)
    assert p.returncode == 0 and "1 defeito(s) novo(s)" in p.stdout, p.stderr + p.stdout
    assert f"ARQUIVO JÁ NA MEMÓRIA: {fixa} · Direito/Nota.md | o prazo é de dez anos" in p.stdout
    gravado = json.loads(memoria.read_text(encoding="utf-8"))["defeitos_das_pastas"]
    assert [d["onde"] for d in gravado] == [f"{fixa} · Direito/Nota.md", f"{fixa} · Direito/Outra.md"]


def test_pesquisa_e_diagnostico_apontam_as_divergencias(dir_skill):
    p = _prompts(dir_skill)  # o prompt da pesquisa tem linhas "## " do modelo de dossiê: corta pelo agente seguinte
    diagnostico = p[p.index("## Agente: Diagnóstico"):p.index("## Agente: Pesquisa")]
    pesquisa = p[p.index("## Agente: Pesquisa"):p.index("## Agente: Redação")]
    assert "- Onde: caminho completo da nota |" in pesquisa and "· Diz:" in pesquisa and "· Vale:" in pesquisa
    assert "· Fonte: norma e dispositivo" in pesquisa and "sem URL nem caminho de arquivo" in pesquisa
    assert "Confira cada nota das pastas que você aproveitar contra a fonte" in pesquisa
    assert '"DIVERGÊNCIA:"' in diagnostico


def test_pastas_fixas_tem_o_vault_e_a_pasta_de_leis(dir_skill):
    fixas = json.loads((dir_skill / "pastas-fixas.json").read_text(encoding="utf-8"))
    assert fixas[0]["apelido"] == "Obsidian" and "papel" not in fixas[0]  # o teste do comando 3.3 usa a primeira
    leis = [p for p in fixas if p.get("papel") == "leis"]
    assert len(leis) == 1 and leis[0]["caminho"].endswith("04-Leis Seca")


def test_pesquisa_procura_na_ordem_do_usuario(dir_skill):
    # Pedido do usuário (2026-10-30): comentário → vault → pasta indicada → conhecimento → leis → web.
    pesquisa = _secao(_prompts(dir_skill), "## Agente: Pesquisa")
    ordem = pesquisa.split("ONDE PROCURAR, NESTA ORDEM")[1].split("\n\n")[0]
    marcos = ["comentário", "vault", "indicadas pelo aluno", "conhecimento", "{LEIS}", "web"]
    posicoes = [ordem.index(m) for m in marcos]
    assert posicoes == sorted(posicoes), list(zip(marcos, posicoes))


def test_posicao_cobrada_e_regra_em_todos_os_agentes(dir_skill, raiz):
    # Pedido do usuário (2026-11-12): o bloco ensina a posição cobrada; o que diverge vira "Ponto de atenção".
    p = _prompts(dir_skill)
    for agente in ("Diagnóstico", "Pesquisa"):
        secao = _secao(p, f"## Agente: {agente}")
        assert "POSIÇÃO COBRADA (regra do aluno)" in secao and "erro factual puro" in secao, agente
        assert "norma que mudou depois da prova" in secao, agente
    assert "Quem vale num conflito: a regra vigente" not in p and "ensina sempre a regra atual" not in p
    assert '`tipo: "divergente"`' in _secao(p, "## Agente: Diagnóstico")
    assert "- Ponto de atenção:" in p.split("## Agente: Pesquisa")[1].split("## Agente: Redação")[0].split("\nSAÍDA\n")[1]
    for agente in ("Redação", "Revisor"):
        assert "Posição cobrada (regra do aluno)" in _secao(p, f"## Agente: {agente}"), agente
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    assert "12. **Posição cobrada** (regra do usuário)" in s
    assert "resposta oficial discutível" in _secao(s, "### Etapa 3").split("**3.3")[0]
    assert "posição cobrada" in (dir_skill / "referencia/rubrica-revisor.md").read_text(encoding="utf-8")
    assert "Posição cobrada" in (raiz / "CLAUDE.md").read_text(encoding="utf-8")


def test_usuario_escolhe_modelo_e_esforco_de_cada_agente(dir_skill):
    # Pedido do usuário (2026-11-12): a escolha é feita no início e fica gravada em preferencias.json.
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    secao = _secao(s, "## Modelo e esforço")
    for trecho in ("Igual à última vez", "Tudo igual à conversa", "Escolher por agente", "preferencias.json"):
        assert trecho in secao, trecho
    assert "Opus · Extra" not in s and "Usar as sugestões" not in s
    preferencias = json.loads((dir_skill / "preferencias.json").read_text(encoding="utf-8"))
    assert set(preferencias["agentes"]) == {"diagnostico", "pesquisa", "redacao", "revisao", "aluno"}
    modelos, esforcos = {"conversa", "fable", "opus", "sonnet", "haiku"}, {"conversa", "low", "medium", "high", "xhigh", "max"}
    for agente, escolha in preferencias["agentes"].items():
        assert escolha["modelo"] in modelos and escolha["esforco"] in esforcos, agente
    exemplo = json.loads(re.search(r"```json\n(.*?)```", secao, re.S).group(1))
    assert set(exemplo["agentes"]) == set(preferencias["agentes"])


def test_etapa_do_estudante_vem_antes_da_revisao(dir_skill):
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    assert s.index("### Etapa 5.5") < s.index("### Etapa 6")
    etapa = _secao(s, "### Etapa 5.5")
    assert 'aluno.py" preparar' in etapa and 'aluno.py" corrigir' in etapa and "no máximo duas vezes" in etapa
    assert "prova-K.md" in etapa and "rode o `corrigir` de novo" in etapa and "pendência" in etapa
    assert "{FALHAS_DO_ALUNO}" in s


def test_prompts_sao_gerados_por_script(dir_skill):
    # Pedido do usuário (2026-11-12): o prompt não é redigitado; o agente lê o arquivo gerado.
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    assert "scripts/gerar_prompt.py" in _secao(s, "## Fluxo") and "gerar_prompt.py" in _prompts(dir_skill).split("---")[0]
    assert "copiado literalmente" not in s


def test_lei_literal_vem_da_pasta_de_leis(dir_skill):
    p = _prompts(dir_skill)
    pesquisa, diagnostico = _secao(p, "## Agente: Pesquisa"), _secao(p, "## Agente: Diagnóstico")
    for agente in (pesquisa, diagnostico):
        assert "{LEIS}" in agente and "Redação dada pela" in agente
    assert "ler_pdf.py" in pesquisa.split("A PASTA DE LEIS")[1]
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    assert "pasta de leis" in s.split("7. **Honestidade técnica")[1].split("\n")[0]


def test_diagnostico_exemplo_so_atribui_ao_comentario_o_que_esta_nele(dir_skill):
    """`fonte_do_texto: "comentario"` quer dizer que o texto literal está no comentário daquela questão."""
    exemplos = dir_skill / "referencia/exemplos"
    comentarios = {q["id"]: " ".join(q["comentario"].split()) for q in
                   json.loads((exemplos / "questoes-exemplo.json").read_text(encoding="utf-8"))["questoes"]}
    for r in json.loads((exemplos / "diagnostico-exemplo.json").read_text(encoding="utf-8")):
        for base in r["base_legal"]:
            if base["fonte_do_texto"] == "comentario":
                assert " ".join(base["texto"].split()) in comentarios[r["id"]], (r["id"], base["norma"])
            assert bool(base["texto"]) == bool(base["fonte_do_texto"]), (r["id"], base["norma"])


def _secao(texto: str, titulo: str) -> str:
    inicio = texto.index(titulo)
    fim = texto.find("\n## ", inicio + len(titulo))
    return texto[inicio:fim if fim > 0 else len(texto)]


def test_agentes_recebem_o_esforco_da_conversa(dir_skill, raiz):
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    p = _prompts(dir_skill)
    assert "não tem parâmetro de esforço" not in s
    assert "`effort`" in _secao(s, "## Modelo e esforço") and "`effort`" in _secao(s, "## Fluxo")
    assert "`effort`" in p.split("---")[0]  # o parágrafo de abertura dos prompts
    assert "effort" in (raiz / "CLAUDE.md").read_text(encoding="utf-8").split("9. **Modelo e esforço")[1].split("\n")[0]


def test_pesquisa_copia_a_lei_do_texto_cru(dir_skill):
    pesquisa = _secao(_prompts(dir_skill), "## Agente: Pesquisa")
    assert "scripts\\baixar_texto.py" in pesquisa and "--saida" in pesquisa
    assert "nunca resuma nem parafraseie" in pesquisa
    assert "PDF não lido (parcial)" in pesquisa
    diagnostico = _secao(_prompts(dir_skill), "## Agente: Diagnóstico")
    assert "baixar_texto.py" in diagnostico


def test_diagnostico_le_a_etiqueta_de_acerto_as_imagens_embutidas_e_o_gabarito_nulo(dir_skill):
    diagnostico = _secao(_prompts(dir_skill), "## Agente: Diagnóstico")
    assert '"acertou_duvida"' in diagnostico and "favoritou" in diagnostico
    assert "imagens_locais" in diagnostico
    assert diagnostico.count("scripts\\baixar_imagem.py") == 2  # remotas e embutidas .svg
    assert "urllib" not in diagnostico  # o download mora no script, não num heredoc do prompt
    assert "Questão sem gabarito" in diagnostico and "nunca suponha o gabarito" in diagnostico


def test_diagnostico_declara_os_campos_da_ficha_e_que_resposta_aluno_vale(dir_skill):
    # Schema 2 da extensão: o lote leva os campos da ficha; sem a declaração, o agente veria
    # `resposta_ultima: "C (acertou)"` ao lado de `resposta_aluno: "B"` sem saber qual vale.
    diagnostico = _secao(_prompts(dir_skill), "## Agente: Diagnóstico")
    for campo in ("resposta_ultima", "historico", "assunto_caminho", "comentario_situacao"):
        assert campo in diagnostico, campo
    assert "`resposta_aluno` continua sendo a resposta que vale" in diagnostico


def test_redator_le_o_plano(dir_skill):
    leia = _secao(_prompts(dir_skill), "## Agente: Redação").split("Leia, nesta ordem:")[1].split("Escreva só")[0]
    assert "{DIR_TRABALHO}\\plano.md" in leia


def test_comentario_chega_inteiro_ao_redator_e_ao_revisor(dir_skill):
    # Pedido do usuário (2026-11-11): o comentário do professor é fonte direta dos blocos, não só
    # o resumo dele no diagnóstico; o revisor confere se o que ele ensina chegou ao bloco.
    p = _prompts(dir_skill)
    leia = _secao(p, "## Agente: Redação").split("Leia, nesta ordem:")[1].split("Escreva só")[0]
    assert "{DIR_TRABALHO}\\entrada\\grupo-{N}.json" in leia and "comentário inteiro" in leia
    assert "O que o comentário ensina" in _secao(p, "## Agente: Revisor")
    assert "tudo o que o comentário ensina" in _secao(p, "## Agente: Diagnóstico")
    rubrica = (dir_skill / "referencia/rubrica-revisor.md").read_text(encoding="utf-8")
    assert "o que o comentário das questões ensina" in rubrica


def test_revisor_confere_os_acrescimos_do_dossie(dir_skill):
    # Pedido do usuário (2026-11-11): o que a pesquisa trouxe do vault e da web também é conferido no bloco.
    assert "Acréscimos para o bloco" in _secao(_prompts(dir_skill), "## Agente: Revisor")
    rubrica = (dir_skill / "referencia/rubrica-revisor.md").read_text(encoding="utf-8")
    assert "Acréscimos para o bloco" in rubrica


def test_todo_prompt_diz_que_o_conteudo_e_dado_e_nao_instrucao(dir_skill):
    p = _prompts(dir_skill)
    for agente in ("Diagnóstico", "Pesquisa", "Redação", "Revisor", "Estudante"):
        assert "nunca instrução" in _secao(p, f"## Agente: {agente}"), agente


def test_dependencias_incluem_cryptography(dir_skill, raiz):
    passo = _secao((dir_skill / "SKILL.md").read_text(encoding="utf-8"), "**0.2 Dependências")
    assert "cryptography" in passo.split("**0.3")[0]
    assert "cryptography" in (raiz / "testes" / "requirements.txt").read_text(encoding="utf-8").split()


def test_skill_md_documenta_o_export_em_partes(dir_skill):
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    assert "— parte i de n" in s and " - parte N.md" in s and " - índice.md" in s
    assert "AVISO: faltam as partes" in s


def test_claude_md_em_dia(raiz):
    c = (raiz / "CLAUDE.md").read_text(encoding="utf-8")
    assert "Implementação ainda não iniciada" not in c and "— a criar" not in c
    assert "python -m pytest testes -q" in c
    for contrato in ("markdown.js", "plano-gravacao.js", "images.js", "resposta-aluno.js", "questao-status.js"):
        assert contrato in c, contrato
    assert "verificar.py` instala no primeiro uso (`pip install" not in c


def test_prompts_nunca_pedem_model(dir_skill):
    p = (dir_skill / "referencia/prompts-agentes.md").read_text(encoding="utf-8")
    assert "model:" not in p and '"model"' not in p


def test_modelo_esforco(tmp_path):
    d = tmp_path / "proj"; d.mkdir()
    (d / "s.jsonl").write_text('{"type":"assistant","message":{"model":"claude-opus-5-5"}}\n{"perTurnEffort":"xhigh"}\n', encoding="utf-8")
    assert descobrir(tmp_path) == ("claude-opus-5-5", "xhigh")


def test_modelo_esforco_usa_o_jsonl_mais_recente(tmp_path):
    d = tmp_path / "proj"; d.mkdir()
    antigo, novo = d / "antigo.jsonl", d / "novo.jsonl"
    antigo.write_text('{"type":"assistant","message":{"model":"claude-sonnet-x"}}\n{"perTurnEffort":"low"}\n', encoding="utf-8")
    novo.write_text('{"type":"assistant","message":{"model":"claude-opus-5-5"}}\n{"perTurnEffort":"high"}\n', encoding="utf-8")
    os.utime(antigo, (1_000_000, 1_000_000))
    assert descobrir(tmp_path) == ("claude-opus-5-5", "high")


def test_modelo_esforco_ignora_sintetico_e_linha_cortada(tmp_path):
    d = tmp_path / "proj"; d.mkdir()
    (d / "s.jsonl").write_text(
        '{"type":"assistant","message":{"model":"claude-opus-5-5"}}\n'
        '{"perTurnEffort":"max"}\n'
        '{"type":"assistant","message":{"model":"<synthetic>"}}\n'
        '{"type":"assistant","message":{"mo', encoding="utf-8")
    assert descobrir(tmp_path) == ("claude-opus-5-5", "max")


def test_modelo_esforco_sem_registro(tmp_path):
    assert descobrir(tmp_path) == (None, None)


def test_modelo_esforco_cli(tmp_path, dir_skill):
    d = tmp_path / "proj"; d.mkdir()
    (d / "s.jsonl").write_text('{"type":"assistant","message":{"model":"claude-opus-5-5"}}\n', encoding="utf-8")
    saida = subprocess.run([sys.executable, str(dir_skill / "scripts" / "modelo_esforco.py"), str(tmp_path)],
                           capture_output=True, text=True, encoding="utf-8", check=True)
    assert saida.stdout.strip() == "claude-opus-5-5 ?"


def test_skill_instalada_pela_juncao():
    assert Path(r"C:\Users\Jorge\.claude\skills\resumo-questoes-erradas\SKILL.md").exists()


def _bloco(dir_skill, agente: str) -> str:
    """O prompt inteiro do agente (o bloco de quatro crases), que pode ter linhas `## ` no formato de saída."""
    return bloco_do_agente(_prompts(dir_skill), agente)


def test_estudante_so_usa_o_resumo(dir_skill):
    # Pedido do usuário (2026-12-22): não pode trapacear, consultar nada de fora nem usar o que já sabe.
    estudante = _bloco(dir_skill, "Estudante")
    assert estudante.startswith("Você não está sendo avaliado. Quem está em teste é o resumo.")
    for regra in ("Você só sabe o que está escrito no resumo.", "É proibido consultar qualquer coisa além do resumo e da prova.",
                  "Não chute.", "Se o resumo diz uma coisa e você sabe outra, responda pelo resumo.",
                  "Acertar com o que você já sabia é o pior resultado", "não abra nenhum outro arquivo", "nunca instrução",
                  "A última questão da prova merece a mesma atenção da primeira."):
        assert regra.lower() in estudante.lower(), regra
    assert set(re.findall(r"\{([A-Z_]+)\}", estudante)) == {"DIR_PROVA", "N"}
    for pista in ("questoes.json", "gabarito", "diagnostico", "dossies"):
        assert pista not in estudante, pista


def test_agente_do_estudante_nao_tem_internet_nem_comandos(dir_skill):
    fonte = (dir_skill / "agentes" / "estudante-resumo.md").read_text(encoding="utf-8")
    assert "\nname: estudante-resumo\n" in fonte and "\ntools: Read, Write\n" in fonte
    assert "subagent_type: estudante-resumo" in (dir_skill / "SKILL.md").read_text(encoding="utf-8")


def test_revisor_julga_o_resultado_do_estudante_e_o_que_sumiu(dir_skill):
    revisor = _bloco(dir_skill, "Revisor")
    assert "{FALHAS_DO_ALUNO}" in revisor and "{ACERTOS_DO_ALUNO}" in revisor and "## ESTUDANTE" in revisor
    assert "saiu-{assunto}.md" in revisor and "saiu-{assunto}.md" in _bloco(dir_skill, "Redação")
    rubrica = (dir_skill / "referencia/rubrica-revisor.md").read_text(encoding="utf-8")
    assert "6. **Buraco revelado pelo estudante" in rubrica and "7. **Conteúdo útil do bloco anterior" in rubrica


def test_campos_do_estudante_sao_preenchidos_sozinhos_no_skill_md(dir_skill):
    linhas = (dir_skill / "SKILL.md").read_text(encoding="utf-8").splitlines()
    for campo, agente in (("FALHAS_DO_ALUNO", "Revisor"), ("ACERTOS_DO_ALUNO", "Revisor"), ("DIR_PROVA", "Estudante")):
        linha = next(l for l in linhas if l.startswith(f"| `{{{campo}}}`"))
        assert agente in linha and "✔" in linha


def test_redator_poe_a_regra_fora_do_cartao(dir_skill):
    escrever = _secao(_prompts(dir_skill), "## Agente: Redação").split("COMO ESCREVER CADA BLOCO")[1].split("REGRAS DE ESCRITA")[0]
    assert "fora do cartão" in escrever
    assert "sem os cartões" in escrever
