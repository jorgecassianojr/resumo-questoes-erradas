"""aluno.py preparar: o resumo sem cartões e as provas cegas do aluno simulado."""
import json
import shutil

import pytest
from bs4 import BeautifulSoup

from aluno import (
    QUESTOES_POR_PROVA, imagens_do_enunciado, main, motivo_fora, preparar, resumo_sem_cartoes,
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
    assert "não se revoga" in md                       # o título do bloco ficou, sem o peso
    assert "●" not in md and "armadilhas neste assunto" not in md


def test_resumo_sem_cartoes_mantem_regra_tabela_e_matadores(trabalho_montado):
    md = resumo_sem_cartoes(_html(trabalho_montado))
    assert "Regra que decide" in md and "Bulletpoints matadores" in md and "|" in md  # tabela em linhas
    assert "Ato material | Reforma de prédio, limpeza de ruas | Não | Só executa" in md
    assert "# 2 Atos administrativos" in md                                          # título de tema
    assert "- **Vinculados**: não há juízo" in md                                    # lista


def test_riscado_fora_do_cartao_some_e_o_certo_fica_sem_parenteses():
    html = ('<main class="conteudo"><div class="parte-titulo" data-escopo="assuntos"></div>'
            '<h2 id="a1-1">1.1 Título <span class="peso">●</span></h2>'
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
    prova = (trabalho_montado / "aluno" / "prova-1.md").read_text(encoding="utf-8")
    q = json.loads((trabalho_montado / "questoes.json").read_text(encoding="utf-8"))["questoes"][0]
    assert q["id"] in prova and q["enunciado"][:40] in prova
    assert q["comentario"][:40] not in prova and "gabarito" not in prova.lower()
    assert f"## {q['id']} · C/E" in prova
    assert resultado["provas"] == 1 and resultado["na_prova"] == 4 and resultado["fora"] == []
    assert (trabalho_montado / "aluno" / "resumo.md").is_file()
    assert json.loads((trabalho_montado / "aluno" / "fora.json").read_text(encoding="utf-8")) == []


def test_preparar_poe_em_fora_json_as_questoes_que_ficam_de_fora(trabalho_montado):
    dg = json.loads((trabalho_montado / "diagnostico" / "lote-1.json").read_text(encoding="utf-8"))
    dg[1]["itens"][0]["tipo"] = "regra_mudou"
    (trabalho_montado / "diagnostico" / "lote-1.json").write_text(json.dumps(dg), encoding="utf-8")
    resultado = preparar(trabalho_montado)
    assert resultado["fora"] == [{"id": dg[1]["id"], "motivo": "regra mudou: o resumo ensina a regra atual"}]
    assert resultado["na_prova"] == 3
    prova = (trabalho_montado / "aluno" / "prova-1.md").read_text(encoding="utf-8")
    assert f"## {dg[1]['id']} ·" not in prova
    fora = json.loads((trabalho_montado / "aluno" / "fora.json").read_text(encoding="utf-8"))
    assert fora == resultado["fora"]


def _trabalho_sintetico(tmp_path, n, formato="CE", imagem_no_enunciado=False):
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
        prova = (trab / "aluno" / f"prova-{k}.md").read_text(encoding="utf-8")
        achados = [linha.split()[1] for linha in prova.splitlines() if linha.startswith("## ")]
        assert len(achados) == 27 and prova.startswith(f"# Prova {k}")
        ids += achados
    assert ids == [f"E{k}" for k in range(1, 82)]              # na ordem, sem repetir
    assert not (trab / "aluno" / "prova-4.md").exists()


def test_preparar_de_novo_apaga_prova_que_sobrou(tmp_path):
    trab = _trabalho_sintetico(tmp_path, 81)
    preparar(trab)
    _trabalho_sintetico(tmp_path, 5)
    assert preparar(trab)["provas"] == 1
    assert not (trab / "aluno" / "prova-2.md").exists()


def test_questao_me_leva_as_alternativas(tmp_path):
    trab = _trabalho_sintetico(tmp_path, 1, formato="ME")
    preparar(trab)
    prova = (trab / "aluno" / "prova-1.md").read_text(encoding="utf-8")
    assert "## E1 · ME" in prova and "- A) Primeira" in prova and "- B) Segunda" in prova
    assert "Comentário secreto" not in prova


def test_imagem_do_enunciado_vira_o_caminho_absoluto_na_prova(tmp_path):
    trab = _trabalho_sintetico(tmp_path, 2, imagem_no_enunciado=True)
    preparar(trab)
    prova = (trab / "aluno" / "prova-1.md").read_text(encoding="utf-8")
    assert str(trab / "entrada" / "imagens" / "E1-1.png") in prova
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
    assert "aluno\\resumo.md: 3 linhas, 30 caracteres" in saida


def test_main_erro_de_uso_e_de_dados(tmp_path, capsys):
    assert main([]) == 1
    assert main(["preparar"]) == 1
    capsys.readouterr()
    assert main(["preparar", str(tmp_path)]) == 1
    assert "ERRO:" in capsys.readouterr().out
