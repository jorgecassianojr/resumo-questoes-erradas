"""aluno.py: o resumo sem cartões, as provas cegas do estudante e a correção."""
import json
import shutil

import pytest
from bs4 import BeautifulSoup

from aluno import (
    QUESTOES_POR_PROVA, CorrecaoError, acertos_do_lote, corrigir, falhas_do_lote, imagens_do_enunciado, main, motivo_fora,
    normalizar_resposta, pasta_do_estudante, preparar, resumo_sem_cartoes, trecho_existe,
)
from montar import montar
from test_montar import trabalho_exemplo  # noqa: F401  (fixture reaproveitada)


@pytest.fixture
def trabalho_montado(trabalho_exemplo, dir_skill):
    """Trabalho do exemplo, com `resumo.html` montado e o diagnóstico do exemplo em `diagnostico\\lote-1.json`."""
    (trabalho_exemplo / "diagnostico").mkdir()
    shutil.copyfile(dir_skill / "referencia" / "exemplos" / "diagnostico-exemplo.json",
                    trabalho_exemplo / "diagnostico" / "lote-1.json")
    montar(trabalho_exemplo, dir_skill)
    return trabalho_exemplo


def _html(trabalho):
    return (trabalho / "resumo.html").read_text(encoding="utf-8")


def _questao(**campos):
    return {"id": "E1", "gabarito": "C", "enunciado": "x", "alternativas": [], "comentario": "",
            "imagens_locais": [], "imagens": [], **campos}


def test_resumo_sem_cartoes_tem_os_blocos_e_nada_que_entregue_o_item(trabalho_montado):
    html = _html(trabalho_montado)
    md = resumo_sem_cartoes(html)
    assert "[a2-1]" in md and "[a2-2]" in md
    assert "Onde você errou" not in md and "Neles o chefe do Executivo atua" not in md   # erro-card fora (o "Por quê")
    assert "Véspera da prova" not in md and "Divergências apontadas" not in md
    # a frase errada de cada item do cartão (o parágrafo inteiro, com o riscado) não chega ao aluno
    for item in BeautifulSoup(html, "html.parser").select("div.erro-card li > p:first-of-type"):
        assert item.find("s", class_="trocado") is not None
        assert " ".join(item.get_text().split()).replace("Armadilha", "", 1).strip()[:30] not in md
    assert "não se revoga" in md                       # o título do bloco ficou


def test_resumo_sem_cartoes_mantem_regra_tabela_e_matadores(trabalho_montado):
    md = resumo_sem_cartoes(_html(trabalho_montado))
    assert "Regra que decide" in md and "Bulletpoints matadores" in md and "|" in md  # tabela em linhas
    assert "Ato material | Reforma de prédio, limpeza de ruas | Não | Só executa" in md
    assert "# 2 Atos Administrativos" in md                                          # título de tema
    assert "- **Vinculados**: não há juízo" in md                                    # lista


def test_riscado_fora_do_cartao_some_e_o_certo_fica_sem_parenteses():
    html = ('<main class="conteudo"><div class="parte-titulo" data-escopo="assuntos"></div>'
            '<h2 id="a1-1">1.1 Título</h2>'
            '<p>O prazo conta <s class="trocado">do ato</s> <span class="certo">(do pagamento)</span>.</p>'
            '<div class="parte-titulo" data-escopo="vespera"></div><p>Fora</p></main>')
    md = resumo_sem_cartoes(html)
    assert "do ato" not in md and "O prazo conta do pagamento." in md
    assert md.startswith("## [a1-1] 1.1 Título") and "Fora" not in md


def _md_de(corpo):
    return resumo_sem_cartoes('<main class="conteudo"><div class="parte-titulo" data-escopo="assuntos"></div>'
                              f'<h2 id="a1-1">1.1 T</h2>{corpo}</main>')


def test_comentario_html_nao_chega_ao_aluno():
    md = _md_de('<p>Texto <!-- E5 errada --> fim.</p><div class="box"><!-- nota --><p>Caixa.</p></div>'
                '<ul><li>Item <!-- E7 --> um</li></ul><!-- solto -->')
    assert "Texto fim." in md and "Caixa." in md and "- Item um" in md
    assert "E5" not in md and "nota" not in md and "E7" not in md and "solto" not in md


def test_expoente_indice_e_quebra_de_linha_nao_se_achatam():
    md = _md_de("<p>Vale 10<sup>3</sup> e 2<sup>n+1</sup>, H<sub>2</sub>O e x<sub>ij</sub>.</p>"
                "<p>linha1<br>linha2</p>")
    assert "10^3 e 2^(n+1), H_2O e x_(ij)." in md
    assert "linha1 linha2" in md


def test_fora_da_prova_regra_mudou_e_gabarito_vazio():
    q = _questao()
    assert motivo_fora(q, "markdown", {"itens": [{"tipo": "regra_mudou"}]}) == "regra mudou: o resumo ensina a regra atual"
    assert motivo_fora({**q, "gabarito": ""}, "markdown", None) == "gabarito nulo ou anulada"
    assert motivo_fora({**q, "gabarito": None}, "markdown", None) == "gabarito nulo ou anulada"
    assert motivo_fora(q, "markdown", {"itens": [{"tipo": "armadilha"}]}) is None


def test_imagem_so_no_comentario_fica_fora_da_prova():
    q = _questao(enunciado="Julgue.", comentario="Veja ![x](imagens/a.png)",
                 imagens_locais=["entrada/imagens/E1-1.png"])
    assert imagens_do_enunciado(q, None) == [] and motivo_fora(q, "markdown", None) is None


def test_imagem_do_enunciado_entra_pelo_arquivo_local():
    q = _questao(enunciado="Observe ![g](imagens/b.png)", comentario="Veja ![x](imagens/a.png)",
                 imagens_locais=["entrada/imagens/E1-1.png", "entrada/imagens/E1-2.png"])
    assert imagens_do_enunciado(q, None) == ["entrada/imagens/E1-1.png"]
    assert motivo_fora(q, "markdown", None) is None


def test_imagem_de_alternativa_entra_depois_da_do_enunciado():
    q = _questao(enunciado="Veja ![g](imagens/b.png)", comentario="![x](imagens/a.png)",
                 alternativas=[{"letra": "A", "texto": "![y](imagens/c.png)"}],
                 imagens_locais=["entrada/imagens/E1-1.png", "entrada/imagens/E1-2.png",
                                 "entrada/imagens/E1-3.png"])
    assert imagens_do_enunciado(q, None) == ["entrada/imagens/E1-1.png", "entrada/imagens/E1-2.png"]


def test_imagem_local_sem_arquivo_correspondente_deixa_a_questao_fora():
    # o extrair_tec pulou um arquivo que não estava ao lado do .md: a ordem não casa mais com os nomes
    q = _questao(enunciado="Veja ![g](imagens/b.png)", comentario="![x](imagens/a.png)",
                 imagens_locais=["entrada/imagens/E1-1.png"])
    assert motivo_fora(q, "markdown", None) == "imagem do enunciado indisponível"


def test_imagem_omitida_no_enunciado_usa_o_arquivo_do_diagnostico_ou_fica_fora():
    url = "https://exemplo/x.png"
    q = _questao(enunciado=f"Veja [imagem omitida: grafico]({url})", imagens=[url])
    diag = {"itens": [], "imagens": [{"url": url, "arquivo": "entrada/imagens/E1-1.png", "situacao": "examinada"}]}
    assert imagens_do_enunciado(q, diag) == ["entrada/imagens/E1-1.png"]
    assert motivo_fora(q, "markdown", diag) is None
    assert motivo_fora(q, "markdown", {"itens": [], "imagens": []}) == "imagem do enunciado indisponível"
    assert motivo_fora(q, "markdown", None) == "imagem do enunciado indisponível"
    nao_examinada = {"itens": [], "imagens": [{"url": url, "arquivo": "", "situacao": "link quebrado"}]}
    assert motivo_fora(q, "markdown", nao_examinada) == "imagem do enunciado indisponível"


def test_html_com_imagem_embutida_fica_fora():
    q = _questao(imagens_locais=["entrada/imagens/E1-1.png"])
    assert motivo_fora(q, "html-atual", None) == "imagem sem origem conhecida"
    assert motivo_fora(_questao(), "html-legado", None) is None


def test_html_com_imagem_remota_so_fica_fora_se_o_diagnostico_a_examinou():
    q = _questao(imagens=["https://exemplo/x.png"])
    examinada = {"itens": [], "imagens": [{"url": "https://exemplo/x.png", "arquivo": "entrada/imagens/E1-1.png",
                                           "situacao": "examinada"}]}
    dispensada = {"itens": [], "imagens": [{"url": "https://exemplo/x.png", "arquivo": "", "situacao": "não necessária"}]}
    assert motivo_fora(q, "html-legado", examinada) == "imagem sem origem conhecida"
    assert motivo_fora(q, "html-legado", dispensada) is None
    assert motivo_fora(q, "html-legado", None) is None


def test_prova_nao_tem_gabarito_nem_comentario(trabalho_montado):
    resultado = preparar(trabalho_montado)
    prova = (pasta_do_estudante(trabalho_montado) / "prova-1.md").read_text(encoding="utf-8")
    q = json.loads((trabalho_montado / "questoes.json").read_text(encoding="utf-8"))["questoes"][0]
    assert q["id"] in prova and q["enunciado"][:40] in prova
    assert q["comentario"][:40] not in prova and "gabarito" not in prova.lower()
    assert f"## {q['id']} · C/E" in prova
    assert resultado["provas"] == 1 and resultado["na_prova"] == 4 and resultado["fora"] == []
    assert (pasta_do_estudante(trabalho_montado) / "resumo.md").is_file()
    assert json.loads((trabalho_montado / "aluno" / "fora.json").read_text(encoding="utf-8")) == []


def test_preparar_poe_em_fora_json_as_questoes_que_ficam_de_fora(trabalho_montado):
    dg = json.loads((trabalho_montado / "diagnostico" / "lote-1.json").read_text(encoding="utf-8"))
    dg[1]["itens"][0]["tipo"] = "regra_mudou"
    (trabalho_montado / "diagnostico" / "lote-1.json").write_text(json.dumps(dg), encoding="utf-8")
    resultado = preparar(trabalho_montado)
    assert resultado["fora"] == [{"id": dg[1]["id"], "motivo": "regra mudou: o resumo ensina a regra atual"}]
    assert resultado["na_prova"] == 3
    prova = (pasta_do_estudante(trabalho_montado) / "prova-1.md").read_text(encoding="utf-8")
    assert f"## {dg[1]['id']} ·" not in prova
    fora = json.loads((trabalho_montado / "aluno" / "fora.json").read_text(encoding="utf-8"))
    assert fora == resultado["fora"]


def _trabalho_sintetico(tmp_path, n, formato="CE", imagem_no_enunciado=False):
    tmp_path = tmp_path / "trabalho"
    (tmp_path / "entrada" / "imagens").mkdir(parents=True, exist_ok=True)
    (tmp_path / "entrada" / "imagens" / "E1-1.png").write_bytes(b"png")
    questoes = []
    for k in range(1, n + 1):
        q = {"id": f"E{k}", "formato": formato, "enunciado": f"Enunciado {k}.", "gabarito": "C",
             "comentario": f"Comentário secreto {k}.", "imagens": [], "imagens_locais": [],
             "alternativas": [] if formato == "CE" else
             [{"letra": "A", "texto": "Primeira", "correta": True}, {"letra": "B", "texto": "Segunda"}]}
        questoes.append(q)
    if imagem_no_enunciado:
        questoes[0]["enunciado"] = "Veja ![g](imagens/b.png)"
        questoes[0]["imagens_locais"] = ["entrada/imagens/E1-1.png"]
    (tmp_path / "questoes.json").write_text(
        json.dumps({"export": {"formato_export": "markdown"}, "questoes": questoes}), encoding="utf-8")
    assunto = {"id": "a1-1", "grupo": 1, "questoes": [q["id"] for q in questoes]}
    (tmp_path / "plano.json").write_text(json.dumps({"disciplinas": [{"temas": [{"assuntos": [assunto]}]}]}), encoding="utf-8")
    (tmp_path / "resumo.html").write_text(
        '<main class="conteudo"><div class="parte-titulo" data-escopo="assuntos"></div>'
        '<h2 id="a1-1">1.1 Assunto</h2><p>Texto.</p></main>', encoding="utf-8")
    return tmp_path


def test_preparar_reparte_em_provas_de_ate_40(tmp_path):
    trab = _trabalho_sintetico(tmp_path, 81)
    resultado = preparar(trab)
    assert QUESTOES_POR_PROVA == 40 and resultado["provas"] == 3 and resultado["na_prova"] == 81
    ids = []
    for k in (1, 2, 3):
        prova = (pasta_do_estudante(trab) / f"prova-{k}.md").read_text(encoding="utf-8")
        achados = [linha.split()[1] for linha in prova.splitlines() if linha.startswith("## ")]
        assert len(achados) == 27 and prova.startswith(f"# Prova {k}")
        ids += achados
    assert ids == [f"E{k}" for k in range(1, 82)]              # na ordem, sem repetir
    assert not (pasta_do_estudante(trab) / "prova-4.md").exists()


def test_preparar_de_novo_apaga_prova_que_sobrou(tmp_path):
    trab = _trabalho_sintetico(tmp_path, 81)
    preparar(trab)
    _trabalho_sintetico(tmp_path, 5)
    assert preparar(trab)["provas"] == 1
    assert not (pasta_do_estudante(trab) / "prova-2.md").exists()


def test_questao_me_leva_as_alternativas(tmp_path):
    trab = _trabalho_sintetico(tmp_path, 1, formato="ME")
    preparar(trab)
    prova = (pasta_do_estudante(trab) / "prova-1.md").read_text(encoding="utf-8")
    assert "## E1 · ME" in prova and "- A) Primeira" in prova and "- B) Segunda" in prova
    assert "Comentário secreto" not in prova


def test_imagem_do_enunciado_vai_junto_para_a_pasta_do_estudante(tmp_path):
    trab = _trabalho_sintetico(tmp_path, 2, imagem_no_enunciado=True)
    preparar(trab)
    prova = (pasta_do_estudante(trab) / "prova-1.md").read_text(encoding="utf-8")
    copia = pasta_do_estudante(trab) / "imagens" / "E1-1.png"
    assert str(copia) in prova and copia.read_bytes() == b"png" and str(trab) not in prova
    assert "imagens/b.png" not in prova


def test_main_imprime_o_resumo_da_preparacao(tmp_path, capsys):
    trab = _trabalho_sintetico(tmp_path, 3)
    questoes = json.loads((trab / "questoes.json").read_text(encoding="utf-8"))
    questoes["questoes"][1]["gabarito"] = ""
    (trab / "questoes.json").write_text(json.dumps(questoes), encoding="utf-8")
    assert main(["preparar", str(trab)]) == 0
    saida = capsys.readouterr().out
    assert "2 questões em 1 prova(s); 1 fora da prova" in saida
    assert "FORA: E2 — gabarito nulo ou anulada" in saida
    assert "resumo.md: 3 linhas, 30 caracteres" in saida and str(pasta_do_estudante(trab)) in saida


def test_main_erro_de_uso_e_de_dados(tmp_path, capsys):
    assert main([]) == 1
    assert main(["preparar"]) == 1
    capsys.readouterr()
    assert main(["preparar", str(tmp_path)]) == 1
    assert "ERRO:" in capsys.readouterr().out


# --- corrigir e falhas_do_lote -------------------------------------------------------------------

@pytest.fixture
def trabalho_preparado(trabalho_montado):
    """O trabalho montado, com `aluno\\prova-1.md` (E2, E3, E4, E13; blocos a2-1 e a2-2) já preparada."""
    preparar(trabalho_montado)
    return trabalho_montado


TRECHO = "o que não se revoga"       # está no título do bloco a2-1 do exemplo


def _resposta(id_, resposta, suporte="sim", bloco="a2-1", trecho=None, falta="", como="porque sim"):
    trecho = TRECHO if trecho is None else trecho
    return {"id": id_, "resposta": resposta, "suporte": suporte, "bloco": bloco, "trecho": trecho, "como": como,
            "falta": falta}


def _grava_respostas(trab, respostas, k=1):
    (pasta_do_estudante(trab) / f"respostas-{k}.json").write_text(json.dumps({"respostas": respostas}), encoding="utf-8")


RESPOSTAS_DO_EXEMPLO = [   # gabaritos: E2 = E, E3 = C, E4 = C, E13 = C
    _resposta("E2", "E"), _resposta("E3", "E"), _resposta("E4", "C", trecho=""),
    _resposta("E13", "", "nao", bloco="", trecho="", como="", falta="o termo inicial"),
]


def test_certa_com_suporte_nao_e_falha_e_errada_e(trabalho_preparado):
    _grava_respostas(trabalho_preparado, RESPOSTAS_DO_EXEMPLO)
    r = corrigir(trabalho_preparado)
    assert r["na_prova"] == 4 and r["certas_com_suporte"] == 1 and r["fora"] == []
    assert [f["id"] for f in r["falhas"]] == ["E3", "E4", "E13"]
    gravadas = json.loads((trabalho_preparado / "aluno/falhas.json").read_text(encoding="utf-8"))
    assert gravadas == r["falhas"]
    assert gravadas[0]["blocos"] == ["a2-1"] and gravadas[2]["blocos"] == ["a2-2"]
    assert gravadas[0] == {"id": "E3", "formato": "CE", "resposta": "E", "gabarito": "C", "defeito": "resposta errada",
                           "bloco": "a2-1", "trecho": TRECHO, "como": "porque sim", "falta": "", "blocos": ["a2-1"]}
    assert [f["defeito"] for f in gravadas[1:]] == ["resposta sem trecho do resumo", "o resumo não decide"]
    acertos = json.loads((trabalho_preparado / "aluno/acertos.json").read_text(encoding="utf-8"))
    assert [(a["id"], a["trecho"], a["como"]) for a in acertos] == [("E2", TRECHO, "porque sim")]


def test_acerto_com_trecho_que_nao_existe_no_resumo_e_falha(trabalho_preparado):
    # Pedido do usuário (2026-12-22): o estudante não pode responder pelo que já sabe.
    inventado = _resposta("E2", "E", trecho="O veto é ato de governo, conforme a doutrina majoritária")
    _grava_respostas(trabalho_preparado, [inventado, _resposta("E3", "C"), _resposta("E4", "C"), _resposta("E13", "C")])
    r = corrigir(trabalho_preparado)
    assert [(f["id"], f["defeito"]) for f in r["falhas"]] == [("E2", "o trecho citado não existe no resumo ou é curto demais")]


def test_trecho_existe_ignora_marcacao_e_aceita_reticencias():
    resumo = "- **Vinculados**: não há juízo de `mérito`\nAto material | Reforma de prédio | Não"
    assert trecho_existe("Vinculados: não há juízo de mérito", resumo)
    assert trecho_existe("vinculados: não há … ato material, Reforma de prédio", resumo)
    assert not trecho_existe("Vinculados: há juízo de mérito", resumo)     # sem o "não"
    assert not trecho_existe("juízo de mér", resumo)                       # palavra inteira
    assert not trecho_existe("ato material … não há juízo", resumo)        # fora de ordem
    assert not trecho_existe("não", resumo) and not trecho_existe("Vinculados … Não", resumo)   # curto demais
    dois = "## [a1-1] Um\nprazo de cinco anos\n## [a1-2] Dois\nconta do pagamento"
    assert trecho_existe("prazo de cinco anos", dois) and not trecho_existe("cinco anos … do pagamento", dois)
    assert not trecho_existe("…", resumo) and not trecho_existe("", resumo)


def test_resposta_por_extenso_e_minuscula_e_normalizada():
    assert normalizar_resposta("Certo", "CE") == "C" and normalizar_resposta("errado", "CE") == "E"
    assert normalizar_resposta("C", "CE") == "C" and normalizar_resposta(" e ", "CE") == "E"
    assert normalizar_resposta(" b ", "ME") == "B" and normalizar_resposta("", "CE") == ""
    assert normalizar_resposta("", "ME") == ""


def test_resposta_por_extenso_acerta_na_correcao(trabalho_preparado):
    respostas = [_resposta("E2", "errado"), _resposta("E3", "Certo"), _resposta("E4", "c"), _resposta("E13", "C")]
    _grava_respostas(trabalho_preparado, respostas)
    r = corrigir(trabalho_preparado)
    assert r["certas_com_suporte"] == 4 and r["falhas"] == []


def test_resposta_vazia_e_falha(trabalho_preparado):
    respostas = [_resposta("E2", ""), _resposta("E3", "C"), _resposta("E4", "C"), _resposta("E13", "C")]
    _grava_respostas(trabalho_preparado, respostas)
    r = corrigir(trabalho_preparado)
    assert [f["id"] for f in r["falhas"]] == ["E2"] and r["falhas"][0]["resposta"] == ""


def test_questao_me_compara_a_letra(trabalho_preparado):
    dados = json.loads((trabalho_preparado / "questoes.json").read_text(encoding="utf-8"))
    dados["questoes"][0].update(formato="ME", gabarito="B",
                                alternativas=[{"letra": "A", "texto": "x"}, {"letra": "B", "texto": "y"}])
    (trabalho_preparado / "questoes.json").write_text(json.dumps(dados), encoding="utf-8")
    respostas = [_resposta("E2", "b"), _resposta("E3", "C"), _resposta("E4", "C"), _resposta("E13", "C")]
    _grava_respostas(trabalho_preparado, respostas)
    assert corrigir(trabalho_preparado)["falhas"] == []
    _grava_respostas(trabalho_preparado, [_resposta("E2", "A"), *respostas[1:]])
    falha = corrigir(trabalho_preparado)["falhas"][0]
    assert falha["id"] == "E2" and falha["formato"] == "ME" and falha["gabarito"] == "B" and falha["resposta"] == "A"


def test_fora_da_prova_vem_do_fora_json_e_nao_conta(trabalho_montado):
    dg = json.loads((trabalho_montado / "diagnostico" / "lote-1.json").read_text(encoding="utf-8"))
    dg[1]["itens"][0]["tipo"] = "regra_mudou"
    (trabalho_montado / "diagnostico" / "lote-1.json").write_text(json.dumps(dg), encoding="utf-8")
    preparar(trabalho_montado)
    fora_id = dg[1]["id"]
    respostas = [_resposta(i, "C") for i in ("E2", "E3", "E4", "E13") if i != fora_id]
    _grava_respostas(trabalho_montado, respostas)
    r = corrigir(trabalho_montado)
    assert r["na_prova"] == 3 and [f["id"] for f in r["fora"]] == [fora_id]


@pytest.mark.parametrize("estrago, trecho_do_erro", [
    ("sem arquivo", "prova 1: respostas-1.json não existe"),
    ("json invalido", "prova 1: respostas-1.json JSON inválido"),
    ("sem lista", "prova 1: respostas-1.json sem a lista"),
    ("falta E13", "prova 1: respostas-1.json falta E13"),
    ("sobra E99", "prova 1: respostas-1.json E99 não está na prova"),
    ("suporte talvez", 'prova 1: respostas-1.json E2: suporte "talvez"'),
])
def test_erros_que_mandam_refazer_a_prova(trabalho_preparado, estrago, trecho_do_erro):
    arquivo = pasta_do_estudante(trabalho_preparado) / "respostas-1.json"
    respostas = [dict(r) for r in RESPOSTAS_DO_EXEMPLO]
    if estrago == "json invalido":
        arquivo.write_text("{ não é json", encoding="utf-8")
    elif estrago == "sem lista":
        arquivo.write_text(json.dumps({"respostas": "x"}), encoding="utf-8")
    elif estrago != "sem arquivo":
        if estrago == "falta E13":
            respostas = respostas[:3]
        elif estrago == "sobra E99":
            respostas.append(_resposta("E99", "C"))
        else:
            respostas[0]["suporte"] = "talvez"
        _grava_respostas(trabalho_preparado, respostas)
    with pytest.raises(CorrecaoError) as erro:
        corrigir(trabalho_preparado)
    assert trecho_do_erro in str(erro.value)


def test_preparar_de_novo_apaga_respostas_e_falhas_velhas(trabalho_preparado):
    _grava_respostas(trabalho_preparado, RESPOSTAS_DO_EXEMPLO)
    corrigir(trabalho_preparado)
    preparar(trabalho_preparado)
    assert not list(pasta_do_estudante(trabalho_preparado).glob("respostas-*.json"))
    assert not (trabalho_preparado / "aluno" / "falhas.json").exists()
    with pytest.raises(CorrecaoError, match="prova 1"):
        corrigir(trabalho_preparado)


def _planos_com_e4_repartida(trab):
    plano = json.loads((trab / "plano.json").read_text(encoding="utf-8"))
    assuntos = plano["disciplinas"][0]["temas"][0]["assuntos"]
    assuntos[1]["questoes"] = ["E4", "E13"]
    (trab / "plano.json").write_text(json.dumps(plano), encoding="utf-8")


def test_questao_repartida_aparece_nos_dois_lotes(trabalho_preparado):
    _planos_com_e4_repartida(trabalho_preparado)
    _grava_respostas(trabalho_preparado, RESPOSTAS_DO_EXEMPLO)
    falha = [f for f in corrigir(trabalho_preparado)["falhas"] if f["id"] == "E4"][0]
    assert falha["blocos"] == ["a2-1", "a2-2"]
    assert "E4" in falhas_do_lote(trabalho_preparado, "a2-1 (grupo 1)")
    assert "E4" in falhas_do_lote(trabalho_preparado, "a2-2 (grupo 1)")


def test_falhas_do_lote_linha_e_filtro_por_palavra_inteira(trabalho_preparado):
    _grava_respostas(trabalho_preparado, RESPOSTAS_DO_EXEMPLO)
    corrigir(trabalho_preparado)
    texto = falhas_do_lote(trabalho_preparado, "a2-1 (grupo 1)")
    assert texto.splitlines() == [
        f"- E3 (C/E) · resposta errada · respondeu E, gabarito C · trecho citado: {TRECHO} (bloco a2-1) "
        "· como decide: porque sim · faltou: —",
        "- E4 (C/E) · resposta sem trecho do resumo · respondeu C, gabarito C · trecho citado: — (bloco a2-1) "
        "· como decide: porque sim · faltou: —",
    ]
    lote2 = falhas_do_lote(trabalho_preparado, "a2-2, a2-3")
    assert lote2 == ("- E13 (C/E) · o resumo não decide · respondeu nada, gabarito C · trecho citado: — (bloco —) "
                     "· como decide: — · faltou: o termo inicial")
    assert acertos_do_lote(trabalho_preparado, "a2-1") == (
        f"- E2 · respondeu E (certo) · trecho citado: {TRECHO} (bloco a2-1) · como decide: porque sim")
    assert acertos_do_lote(trabalho_preparado, "a2-2") == "nenhuma"
    assert falhas_do_lote(trabalho_preparado, "a2-10") == "nenhuma"   # a2-1 não é palavra inteira de a2-10


def test_falhas_do_lote_sem_falha_e_sem_arquivo(trabalho_preparado, tmp_path):
    respostas = [_resposta("E2", "E"), _resposta("E3", "C"), _resposta("E4", "C"), _resposta("E13", "C", "nao")]
    _grava_respostas(trabalho_preparado, respostas)
    corrigir(trabalho_preparado)
    assert falhas_do_lote(trabalho_preparado, "a2-1 (grupo 1)") == "nenhuma"
    assert falhas_do_lote(tmp_path / "vazio", "a2-1 (grupo 1)") == "nenhuma (o estudante não rodou)"


def test_cli_corrigir_imprime_o_resumo(trabalho_preparado, capsys):
    _grava_respostas(trabalho_preparado, RESPOSTAS_DO_EXEMPLO)
    assert main(["corrigir", str(trabalho_preparado)]) == 0
    assert "4 questões na prova: o resumo decide 1 e não decide 3; 0 fora da prova" in capsys.readouterr().out


def test_cli_corrigir_erro_de_prova_e_de_uso(trabalho_preparado, capsys):
    assert main(["corrigir", str(trabalho_preparado)]) == 1
    assert "ERRO: prova 1: respostas-1.json não existe" in capsys.readouterr().out
    assert main(["corrigir"]) == 1


# --- correções da revisão final ------------------------------------------------------------------

def _respostas_certas(trab, ids, k=1):
    _grava_respostas(trab, [_resposta(i, "C", trecho="1.1 Assunto Texto") for i in ids], k)


@pytest.mark.parametrize("enunciado", ["Código:\n## carrega os dados\nfim.", "Antes\n## \ndepois"])
def test_cabecalho_no_enunciado_nao_quebra_a_correcao(tmp_path, enunciado):
    trab = _trabalho_sintetico(tmp_path, 2)
    dados = json.loads((trab / "questoes.json").read_text(encoding="utf-8"))
    dados["questoes"][0]["enunciado"] = enunciado
    (trab / "questoes.json").write_text(json.dumps(dados), encoding="utf-8")
    preparar(trab)
    assert json.loads((trab / "aluno" / "provas.json").read_text(encoding="utf-8")) == {"1": ["E1", "E2"]}
    _respostas_certas(trab, ["E1", "E2"])
    r = corrigir(trab)
    assert r["na_prova"] == 2 and r["falhas"] == []


def test_provas_json_por_prova_e_prova_apagada_nao_conta(tmp_path):
    trab = _trabalho_sintetico(tmp_path, 81)
    preparar(trab)
    provas = json.loads((trab / "aluno" / "provas.json").read_text(encoding="utf-8"))
    assert list(provas) == ["1", "2", "3"] and provas["2"][0] == "E28" and len(provas["3"]) == 27
    _respostas_certas(trab, provas["1"], 1)
    _respostas_certas(trab, provas["3"], 3)
    (pasta_do_estudante(trab) / "prova-2.md").unlink()          # prova desistida: as outras são corrigidas
    assert corrigir(trab)["na_prova"] == 54


def test_preparar_sem_prova_grava_provas_json_vazio(tmp_path):
    trab = _trabalho_sintetico(tmp_path, 3)
    preparar(trab)
    dados = json.loads((trab / "questoes.json").read_text(encoding="utf-8"))
    for q in dados["questoes"]:
        q["gabarito"] = ""
    (trab / "questoes.json").write_text(json.dumps(dados), encoding="utf-8")
    assert preparar(trab)["provas"] == 0
    assert json.loads((trab / "aluno" / "provas.json").read_text(encoding="utf-8")) == {}


def test_me_com_menos_de_duas_alternativas_fica_fora():
    me = _questao(formato="ME", gabarito="A", alternativas=[{"letra": "A", "texto": "Única"}])
    assert motivo_fora(me, "markdown", None) == "múltipla escolha sem alternativas para escolher"
    assert motivo_fora({**me, "alternativas": []}, "markdown", None) == "múltipla escolha sem alternativas para escolher"
    duas = {**me, "alternativas": [{"letra": "A", "texto": "x"}, {"letra": "B", "texto": "y"}]}
    assert motivo_fora(duas, "markdown", None) is None
    assert motivo_fora(_questao(formato="CE"), "markdown", None) is None


def test_resposta_por_extenso_com_sinonimos_e_pontuacao():
    for certo in ("Correto", "correta", "C.", "Certo.", "certa"):
        assert normalizar_resposta(certo, "CE") == "C", certo
    for errado in ("Errada", "Incorreto", "incorreta", "E.", "Errado!"):
        assert normalizar_resposta(errado, "CE") == "E", errado
    assert normalizar_resposta("b.", "ME") == "B" and normalizar_resposta("B)", "ME") == "B"


@pytest.mark.parametrize("resposta, formato", [("Talvez", "CE"), ("X", "CE"), ("D", "ME")])
def test_resposta_fora_das_opcoes_manda_refazer_a_prova(trabalho_preparado, resposta, formato):
    dados = json.loads((trabalho_preparado / "questoes.json").read_text(encoding="utf-8"))
    dados["questoes"][0].update(formato=formato, gabarito="B" if formato == "ME" else dados["questoes"][0]["gabarito"],
                                alternativas=[{"letra": "A", "texto": "x"}, {"letra": "B", "texto": "y"}])
    (trabalho_preparado / "questoes.json").write_text(json.dumps(dados), encoding="utf-8")
    _grava_respostas(trabalho_preparado, [_resposta("E2", resposta), *RESPOSTAS_DO_EXEMPLO[1:]])
    with pytest.raises(CorrecaoError, match=f'prova 1: E2: resposta "{resposta}" fora das opções'):
        corrigir(trabalho_preparado)
    assert not (trabalho_preparado / "aluno" / "falhas.json").exists()


def test_id_repetido_nas_respostas_manda_refazer_a_prova(trabalho_preparado):
    _grava_respostas(trabalho_preparado, [*RESPOSTAS_DO_EXEMPLO, _resposta("E3", "C")])
    with pytest.raises(CorrecaoError, match="prova 1: E3 repetida"):
        corrigir(trabalho_preparado)


def test_falha_com_varias_linhas_e_chaves_vira_uma_linha(trabalho_preparado):
    respostas = [_resposta("E2", "C", trecho="usa ${HOME}\n  e {{NOME}}", falta="o prazo\r\nde cinco anos"),
                 *RESPOSTAS_DO_EXEMPLO[1:]]
    _grava_respostas(trabalho_preparado, respostas)
    corrigir(trabalho_preparado)
    linha = falhas_do_lote(trabalho_preparado, "a2-1").splitlines()[0]
    assert linha == ("- E2 (C/E) · resposta errada · respondeu C, gabarito E · trecho citado: usa ${HOME} e {{NOME}} "
                     "(bloco a2-1) · como decide: porque sim · faltou: o prazo de cinco anos")


@pytest.mark.parametrize("envolve", ["article", "li", "td"])
def test_cartao_dentro_de_outro_elemento_nao_chega_ao_aluno(envolve):
    cartao = ('<div class="erro-card"><div class="tag">1 armadilha</div><p>Segredo do item '
              '<s class="trocado">errado</s></p></div>')
    corpo = {"article": f"<article>{cartao}<p>Fica.</p></article>",
             "li": f"<ul><li>Fica. {cartao}</li></ul>",
             "td": f"<table><tr><td>Fica. {cartao}</td></tr></table>"}[envolve]
    md = _md_de(corpo)
    assert "Fica." in md and "Segredo" not in md and "armadilha" not in md and "errado" not in md


def test_lista_e_paragrafos_em_celula_nao_colam():
    md = _md_de("<table><tr><td><ul><li>x</li><li>y</li></ul></td><td><p>a</p><p>b</p></td><td>Não</td></tr></table>")
    assert "x; y | a; b | Não" in md


# --- banco de resumos: só os atingidos, pasta à parte e reteste ------------------------------------

def _com_dois_temas(trab):
    """a1-1 atingido e a1-2 intacto no tema 1; a2-1 intacto no tema 2 (três questões, uma de cada)."""
    temas = [{"assuntos": [{"id": "a1-1", "grupo": 1, "questoes": ["E1"]}, {"id": "a1-2", "grupo": 0, "questoes": ["E2"]}]},
             {"assuntos": [{"id": "a2-1", "grupo": 0, "questoes": ["E3"]}]}]
    (trab / "plano.json").write_text(json.dumps({"disciplinas": [{"temas": temas}]}), encoding="utf-8")
    (trab / "resumo.html").write_text(
        '<main class="conteudo"><div class="parte-titulo" data-escopo="assuntos"></div>'
        '<div class="tema-titulo">1 Um</div><h2 id="a1-1">1.1 A</h2><p>Alfa.</p><h2 id="a1-2">1.2 B</h2><p>Beta.</p>'
        '<div class="tema-titulo">2 Dois</div><h2 id="a2-1">2.1 C</h2><p>Gama.</p></main>', encoding="utf-8")
    return trab


def test_prova_so_com_os_assuntos_atingidos_e_resumo_so_com_os_temas_deles(tmp_path):
    trab = _com_dois_temas(_trabalho_sintetico(tmp_path, 3))
    assert preparar(trab)["na_prova"] == 1
    resumo = (pasta_do_estudante(trab) / "resumo.md").read_text(encoding="utf-8")
    assert "# 1 Um" in resumo and "Alfa." in resumo and "Beta." in resumo    # o tema inteiro
    assert "Dois" not in resumo and "Gama." not in resumo


def test_pasta_do_estudante_fica_a_parte_e_so_tem_o_que_ele_pode_ver(trabalho_preparado):
    pasta = pasta_do_estudante(trabalho_preparado)
    assert pasta.parent == trabalho_preparado.parent and pasta != trabalho_preparado
    assert sorted(p.name for p in pasta.iterdir()) == ["prova-1.md", "resumo.md"]


def test_formato_do_export_vale_por_questao(tmp_path):
    # O banco junta cadernos: a imagem embutida só tira da prova a questão que veio em HTML.
    trab = _trabalho_sintetico(tmp_path, 2, imagem_no_enunciado=True)
    dados = json.loads((trab / "questoes.json").read_text(encoding="utf-8"))
    dados["questoes"][0]["formato_export"] = "html-atual"
    (trab / "questoes.json").write_text(json.dumps(dados), encoding="utf-8")
    assert preparar(trab)["fora"] == [{"id": "E1", "motivo": "imagem sem origem conhecida"}]


def test_diagnostico_da_base_vale_e_o_do_lote_o_substitui(tmp_path):
    trab = _trabalho_sintetico(tmp_path, 2)
    (trab / "diagnostico").mkdir()
    mudou, normal = [{"tipo": "regra_mudou"}], [{"tipo": "armadilha"}]
    (trab / "diagnostico" / "base.json").write_text(
        json.dumps([{"id": "E1", "itens": mudou}, {"id": "E2", "itens": mudou}]), encoding="utf-8")
    (trab / "diagnostico" / "lote-1.json").write_text(json.dumps([{"id": "E2", "itens": normal}]), encoding="utf-8")
    assert [f["id"] for f in preparar(trab)["fora"]] == ["E1"]


def test_reteste_so_com_as_questoes_dadas_sem_mexer_na_prova(trabalho_preparado, capsys):
    _grava_respostas(trabalho_preparado, RESPOSTAS_DO_EXEMPLO)
    corrigir(trabalho_preparado)
    antes = (trabalho_preparado / "aluno" / "falhas.json").read_text(encoding="utf-8")
    assert main(["preparar", str(trabalho_preparado), "--reteste", "E13"]) == 0
    nova = pasta_do_estudante(trabalho_preparado, reteste=True)
    assert nova != pasta_do_estudante(trabalho_preparado)
    (nova / "respostas-1.json").write_text(json.dumps({"respostas": [_resposta("E13", "C")]}), encoding="utf-8")
    capsys.readouterr()
    assert main(["corrigir", str(trabalho_preparado), "--reteste"]) == 0
    assert "1 questões na prova: o resumo decide 1 e não decide 0" in capsys.readouterr().out
    assert (trabalho_preparado / "aluno" / "falhas.json").read_text(encoding="utf-8") == antes
    assert main(["preparar", str(trabalho_preparado), "--reteste", "E99"]) == 1
    assert main(["preparar", str(trabalho_preparado), "--reteste"]) == 1
