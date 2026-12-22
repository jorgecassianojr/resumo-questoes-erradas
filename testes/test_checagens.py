"""Testes do `checagens.py`: as checagens estáticas do HTML montado."""
import json
import re
import shutil

import pytest

from checagens import (
    LIMIAR_DENSIDADE, MAX_CHARS_PARAGRAFO, MINIMOS_POR_PESO, PREAMBULOS, TERMOS_PROIBIDOS, Relatorio, checar,
)
from montar import montar
from test_montar import fabricar_trabalho, trabalho_exemplo  # noqa: F401  (fixture reaproveitada)


# --- fixtures e auxiliares ----------------------------------------------------------

@pytest.fixture
def html_ok(trabalho_exemplo, dir_skill):  # noqa: F811
    return montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")


@pytest.fixture
def plano_ok(trabalho_exemplo):  # noqa: F811
    return json.loads((trabalho_exemplo / "plano.json").read_text(encoding="utf-8"))


def _na_definicao_do_mapa(html, trecho):
    """O primeiro `p.definicao` do documento é o do mapa."""
    return html.replace('<p class="definicao">', f'<p class="definicao">{trecho} ', 1)


def _com_itens(plano, id_, itens):
    novo = json.loads(json.dumps(plano))
    for d in novo["disciplinas"]:
        for t in d["temas"]:
            for a in t["assuntos"]:
                if a["id"] == id_:
                    a["itens"] = itens
    return novo


def _tem(mensagens, *trechos):
    return any(all(t in m for t in trechos) for m in mensagens)


# --- o exemplo ----------------------------------------------------------------------

def test_exemplo_sem_falhas(html_ok, plano_ok):
    assert checar(html_ok, plano_ok).falhas == []


def test_exemplo_sem_avisos(html_ok, plano_ok):
    assert checar(html_ok, plano_ok).avisos == []


def test_relatorio_comeca_vazio():
    assert Relatorio() == Relatorio(falhas=[], avisos=[])
    assert Relatorio().falhas is not Relatorio().falhas


def test_html_sem_main_conteudo_falha(plano_ok):
    assert _tem(checar("<html><body><p>oi</p></body></html>", plano_ok).falhas, "main.conteudo")


# --- termos proibidos ---------------------------------------------------------------

@pytest.mark.parametrize("trecho,termo", [
    ("segundo o professor", "professor"), ("o gabarito oficial", "gabarito"),
    ("a banca adora", "banca"), ("CESPE cobra", "CESPE"), ("segundo Thomas Erl", "Thomas Erl")])
def test_termo_proibido_falha(html_ok, plano_ok, trecho, termo):
    html = html_ok.replace('<p class="definicao">', f'<p class="definicao">{trecho} ', 1)
    assert any(termo in f for f in checar(html, plano_ok).falhas)


def test_bancada_nao_e_banca(html_ok, plano_ok):
    html = html_ok.replace('<p class="definicao">', '<p class="definicao">a bancada ', 1)
    assert checar(html, plano_ok).falhas == []


@pytest.mark.parametrize("termo", [t.replace("\\b", "") for t in TERMOS_PROIBIDOS])
def test_cada_termo_da_lista_falha_em_qualquer_caixa(html_ok, plano_ok, termo):
    for escrito in (termo, termo.upper(), termo.lower()):
        falhas = checar(_na_definicao_do_mapa(html_ok, f"veja {escrito} aqui"), plano_ok).falhas
        assert _tem(falhas, f'"{termo}"', escrito), (escrito, falhas)


def test_trecho_da_falha_mantem_a_pontuacao(html_ok, plano_ok):
    html = _na_definicao_do_mapa(html_ok, "segundo o <strong>gabarito</strong>, que (salvo engano) vale.")
    assert _tem(checar(html, plano_ok).falhas, "segundo o gabarito, que (salvo engano) vale.")


def test_termo_composto_atravessa_marcas_de_texto(html_ok, plano_ok):
    html = _na_definicao_do_mapa(html_ok, "segundo Di <strong>Pietro</strong>,")
    assert _tem(checar(html, plano_ok).falhas, "Di Pietro")


def test_falha_de_termo_mostra_o_trecho_e_o_bloco(html_ok, plano_ok):
    html = html_ok.replace("Atos materiais, enunciativos", "Atos materiais, segundo o gabarito, enunciativos")
    falhas = checar(html, plano_ok).falhas
    assert len(falhas) == 1 and falhas[0].startswith("a2-1: ") and "segundo o gabarito" in falhas[0]


def test_termo_na_vespera_e_na_capa_tambem_falha(html_ok, plano_ok):
    no_matador = html_ok.replace("Atos de controle</strong>: anulação", "Atos de controle</strong>: banca, anulação")
    assert _tem(checar(no_matador, plano_ok).falhas, "véspera: ", "banca")
    na_capa = html_ok.replace('<p class="sub">', '<p class="sub">Questões da FGV. ', 1)
    assert _tem(checar(na_capa, plano_ok).falhas, "capa: ", "FGV")


def test_css_e_js_nao_entram_na_busca_de_termos(html_ok, plano_ok):
    # "#b9dfcc" contém "fcc": é o caso real do CSS do template
    assert "#b9dfcc" in html_ok.lower()
    html = html_ok.replace("<main class=\"conteudo\">", "<main class=\"conteudo\"><style>.x{color:#b9dfcc}</style>"
                                                       "<script>var banca = 'CESPE';</script>", 1)
    assert checar(html, plano_ok).falhas == []


def test_texto_fora_do_conteudo_e_da_capa_nao_e_procurado(html_ok, plano_ok):
    html = html_ok.replace('<div class="rodape">', '<div class="rodape">banca ', 1)
    assert checar(html, plano_ok).falhas == []


def test_anexo_de_divergencias_pode_citar_a_origem(trabalho_exemplo, dir_skill, plano_ok):  # noqa: F811
    """O anexo existe para o aluno corrigir o material: nomeia nota, comentário e gabarito de propósito."""
    (trabalho_exemplo / "divergencias.json").write_text(json.dumps([{
        "assunto": "a2-1", "onde": "Comentário da questão Q3 (TEC Concursos)",
        "diz": "O professor diz que a banca CESPE deu gabarito Certo.", "vale": "Errado.", "fonte": "conhecimento consolidado",
    }], ensure_ascii=False), encoding="utf-8")
    html = montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")
    relatorio = checar(html, plano_ok)
    assert relatorio.falhas == [] and relatorio.avisos == []
    # o que vem antes do anexo continua checado
    assert _tem(checar(html.replace("Atos de controle</strong>: anulação", "Atos de controle</strong>: banca, anulação"),
                       plano_ok).falhas, "véspera: ", "banca")
    # dado pessoal continua proibido no anexo
    com_cpf = html.replace("Errado.</td>", "Errado. 123.456.789-09</td>", 1)
    assert _tem(checar(com_cpf, plano_ok).falhas, "anexo: ", "CPF")


def test_titulo_de_anexo_fora_do_lugar_nao_desliga_as_checagens(html_ok, plano_ok):
    """Só o anexo que vem depois da véspera é dispensado da procura de termos; um título de anexo num bloco, não."""
    html = html_ok.replace('<div class="matadores">', '<div class="parte-titulo anexo" id="x"></div>'
                           '<p class="definicao">O gabarito da banca.</p><div class="matadores">', 1)
    falhas = checar(html, plano_ok).falhas
    assert _tem(falhas, "gabarito") and _tem(falhas, "banca")


# --- termos de origem em lei literal e "comentário" (ruling I6) ---------------------------------

LEI_LITERAL = ("<p>CF, art. 37, XVI: “é vedada a acumulação remunerada de cargos públicos, exceto, quando houver "
               "compatibilidade de horários: a) a de dois cargos de {termo};”</p>")


def _na_regra(html, paragrafo):
    """Um parágrafo a mais na "Regra que decide" do a2-1 (a primeira do documento)."""
    ancora = '<div class="box-t">★ Regra que decide</div>'
    assert html.index(ancora) < html.index('<h2 id="a2-2">')
    return html.replace(ancora, ancora + paragrafo, 1)


@pytest.mark.parametrize("termo", ["professor", "gabarito", "enunciado", "comentário"])
def test_palavra_de_origem_entre_aspas_na_regra_que_decide_so_avisa(html_ok, plano_ok, termo):
    r = checar(_na_regra(html_ok, LEI_LITERAL.format(termo=termo)), plano_ok)
    assert r.falhas == [] and _tem(r.avisos, "a2-1: ", f'"{termo}"')


def test_palavra_de_origem_fora_das_aspas_na_regra_falha(html_ok, plano_ok):
    html = _na_regra(html_ok, "<p>Na CF, art. 37, XVI, o professor pode acumular dois cargos.</p>")
    assert _tem(checar(html, plano_ok).falhas, "a2-1: ", '"professor"')


def test_palavra_de_origem_entre_aspas_fora_da_regra_falha(html_ok, plano_ok):
    html = html_ok.replace("por autotutela. <strong>Ato político</strong>",
                           "por autotutela, “dois cargos de professor”. <strong>Ato político</strong>", 1)
    assert _tem(checar(html, plano_ok).falhas, "a2-1: ", '"professor"')


@pytest.mark.parametrize("termo", ["FGV", "TEC Concursos", "Di Pietro", "comentário do professor"])
def test_banca_autor_plataforma_e_comentario_do_professor_falham_ate_na_lei_literal(html_ok, plano_ok, termo):
    assert _tem(checar(_na_regra(html_ok, LEI_LITERAL.format(termo=termo)), plano_ok).falhas, "a2-1: ", f'"{termo}"')


@pytest.mark.parametrize("texto", ["o comentário de linha começa com //", "comentários de bloco não aninham"])
def test_comentario_sozinho_e_aviso_em_todo_o_documento(html_ok, plano_ok, texto):
    html = html_ok.replace("<li><strong>Vinculados</strong>", f"<li><strong>Código</strong>: {texto}.</li><li><strong>Vinculados</strong>", 1)
    r = checar(html, plano_ok)
    assert r.falhas == [] and _tem(r.avisos, "a2-1: ", '"comentário"')


def test_comentario_do_professor_e_uma_falha_so(html_ok, plano_ok):
    r = checar(_na_definicao_do_mapa(html_ok, "segundo o comentário do professor,"), plano_ok)
    assert len(r.falhas) == 1 and '"comentário do professor"' in r.falhas[0]
    assert not _tem(r.avisos, '"comentário"')


@pytest.mark.parametrize("trecho,nome", [
    ("CPF 123.456.789-09 do aluno", "CPF"), ("escreva para fulano.silva+x@exemplo.com.br", "e-mail")])
def test_dado_pessoal_falha(html_ok, plano_ok, trecho, nome):
    falhas = checar(_na_definicao_do_mapa(html_ok, trecho), plano_ok).falhas
    assert _tem(falhas, nome, "mapa: ")


# --- texto solto direto em main.conteudo (o montar o deixa passar) ------------------------------

def _texto_solto_antes_do_a2_2(html, texto):
    """Texto sem elemento em volta, entre o fim do bloco a2-1 e o `h2` do a2-2."""
    assert html.count('<h2 id="a2-2">') == 1
    return html.replace('<h2 id="a2-2">', f'{texto}\n<h2 id="a2-2">', 1)


def test_termo_proibido_em_texto_solto_falha_com_o_bloco(html_ok, plano_ok):
    controle = checar(_na_definicao_do_mapa(html_ok, "Segundo o professor, a banca adora isso."), plano_ok).falhas
    assert _tem(controle, '"professor"') and _tem(controle, '"banca"')  # o mesmo texto dentro de um <p> já falhava
    falhas = checar(_texto_solto_antes_do_a2_2(html_ok, "Segundo o professor, a banca adora isso."), plano_ok).falhas
    assert _tem(falhas, "a2-1: ", '"professor"', "Segundo o professor") and _tem(falhas, "a2-1: ", '"banca"')


def test_dado_pessoal_e_preambulo_em_texto_solto_tambem_sao_achados(html_ok, plano_ok):
    r = checar(_texto_solto_antes_do_a2_2(html_ok, "Como vimos, CPF 123.456.789-09 e fulano@exemplo.com."), plano_ok)
    assert _tem(r.falhas, "a2-1: CPF no texto") and _tem(r.falhas, "a2-1: e-mail no texto")
    assert _tem(r.avisos, "a2-1: ", "como vimos")


def test_texto_solto_depois_do_ultimo_bloco_leva_o_rotulo_da_vespera(html_ok, plano_ok):
    html = html_ok.replace('<div class="checklist-rodape', 'segundo o gabarito\n<div class="checklist-rodape', 1)
    assert _tem(checar(html, plano_ok).falhas, "véspera: ", '"gabarito"')


def test_comentario_html_e_espaco_entre_elementos_nao_sao_texto(html_ok, plano_ok):
    html = _texto_solto_antes_do_a2_2(html_ok, "<!-- professor banca -->\n   \n")
    assert checar(html, plano_ok).falhas == []


# --- estrutura do documento -----------------------------------------------------------

def test_tabela_fora_de_tabela_scroll_falha(html_ok, plano_ok):
    html = html_ok.replace('<div class="tabela-scroll">\n<table class="tab tab-comp">', '<div>\n<table class="tab tab-comp">', 1)
    assert _tem(checar(html, plano_ok).falhas, "a2-1: tabela fora de div.tabela-scroll", "Comparativa")


def test_tabela_sem_div_nenhuma_falha(html_ok, plano_ok):
    html = re.sub(r'<div class="tabela-scroll">\s*(<table class="tab tab-exp">.*?</table>)\s*</div>', r"\1", html_ok, count=1, flags=re.S)
    assert _tem(checar(html, plano_ok).falhas, "tabela fora de div.tabela-scroll", "Explicativa")


def test_h2_duplicado_falha(html_ok, plano_ok):
    html = html_ok.replace('<h2 id="a2-2">', '<h2 id="a2-1">', 1)
    falhas = checar(html, plano_ok).falhas
    assert _tem(falhas, "a2-1", "h2 duplicado")


def test_link_interno_quebrado_falha(html_ok, plano_ok):
    html = html_ok.replace('href="#a2-2"', 'href="#a9-9"', 1)
    falhas = checar(html, plano_ok).falhas
    assert _tem(falhas, "link interno quebrado", "#a9-9")


def test_link_para_o_topo_e_externo_nao_falham(html_ok, plano_ok):
    html = html_ok.replace('<div class="rodape">', '<div class="rodape"><a href="#">topo</a><a href="https://x.org">x</a>', 1)
    assert checar(html, plano_ok).falhas == []


def test_h2_dentro_de_outro_elemento_falha(html_ok, plano_ok):
    html = re.sub(r'(<h2 id="a2-2">.*?</h2>)', r"<section>\1</section>", html_ok, count=1, flags=re.S)
    falhas = checar(html, plano_ok).falhas
    assert _tem(falhas, "h2", "não é filho direto de main.conteudo", "<section>")


def test_componente_dentro_de_invólucro_falha(html_ok, plano_ok):
    html = re.sub(r'(<div class="matadores">.*?</div>\s*)(?=<h2 id="a2-2")', r"<section>\1</section>\n", html_ok, count=1, flags=re.S)
    assert _tem(checar(html, plano_ok).falhas, "a2-1: ", "div.matadores", "não é filho direto")


def test_aninhamento_natural_nao_falha(html_ok, plano_ok):
    html = html_ok.replace('<div class="box box-nc"><div class="box-t">⚠ Não confunda</div>',
                           '<div class="box box-nc"><div class="box-t">⚠ Não confunda</div><ul class="bullets"><li>x</li></ul>', 1)
    assert checar(html, plano_ok).falhas == []


def test_data_q_que_sobrou_falha(html_ok, plano_ok):
    html = html_ok.replace('<li><p><span class="chip erro">', '<li data-q="E3"><p><span class="chip erro">', 1)
    assert _tem(checar(html, plano_ok).falhas, "a2-1: ", 'data-q="E3"')


def test_placeholder_que_sobrou_falha_mas_chaves_de_conteudo_nao(html_ok, plano_ok):
    assert _tem(checar(html_ok.replace("<title>", "<title>{{TITULO}} ", 1), plano_ok).falhas, "{{TITULO}}")
    assert checar(_na_definicao_do_mapa(html_ok, "Interpolação {{ valor }}"), plano_ok).falhas == []


def test_bloco_do_plano_ausente_e_h2_fora_do_plano_falham(html_ok, plano_ok):
    sem_bloco = re.sub(r'<h2 id="a2-2">.*?(?=<div class="parte-titulo vespera")', "", html_ok, count=1, flags=re.S)
    assert _tem(checar(sem_bloco, plano_ok).falhas, "a2-2", "ausente")
    intruso = html_ok.replace('<h2 id="a2-2">', '<h2 id="a9-9">', 1)
    falhas = checar(intruso, plano_ok).falhas
    assert _tem(falhas, "h2 fora do plano", "a9-9") and _tem(falhas, "a2-2", "ausente")


# --- itens do cartão ------------------------------------------------------------------

def test_item_sem_porque_falha(html_ok, plano_ok):
    html = re.sub(r'<p class="porque">.*?</p>', "", html_ok, count=1, flags=re.S)
    assert any("Por quê" in f for f in checar(html, plano_ok).falhas)


def test_trocado_sem_certo_falha(html_ok, plano_ok):
    html = re.sub(r'(<s class="trocado">.*?</s>)\s*<span class="certo">.*?</span>', r"\1", html_ok, count=1, flags=re.S)
    assert any("trocado" in f for f in checar(html, plano_ok).falhas)


def test_trocado_so_aceita_espaco_antes_do_certo(html_ok, plano_ok):
    # a legenda da capa também tem <s> + .certo: o alvo é o primeiro par do bloco
    par = 'administrativos de controle</s> <span class="certo">'
    assert par in html_ok
    com_texto = html_ok.replace(par, 'administrativos de controle</s> ou <span class="certo">', 1)
    assert _tem(checar(com_texto, plano_ok).falhas, "a2-1: s.trocado sem span.certo")
    colado = html_ok.replace(par, 'administrativos de controle</s><span class="certo">', 1)
    assert checar(colado, plano_ok).falhas == []


def test_cartao_com_menos_itens_que_o_plano_falha(html_ok, plano_ok):
    html = re.sub(r'<li><p><span class="chip erro">Armadilha</span>A certidão.*?</li>', "", html_ok, count=1, flags=re.S)
    assert _tem(checar(html, plano_ok).falhas, "a2-1: cartão com 2 itens", "prevê 3")


def test_cartao_com_mais_itens_que_o_plano_falha(html_ok, plano_ok):
    assert _tem(checar(html_ok, _com_itens(plano_ok, "a2-1", 2)).falhas, "a2-1: cartão com 3 itens", "prevê 2")


# --- chips do cartão conforme o tipo do resumo ------------------------------------------

@pytest.fixture
def html_duvidas(trabalho_exemplo, dir_skill):  # noqa: F811
    """O exemplo montado como resumo de dúvidas, com os itens do cartão trocados para chip duvida."""
    c = json.loads((trabalho_exemplo / "config.json").read_text(encoding="utf-8"))
    c.update(tipo="duvidas", titulo="Revisão das Dúvidas")
    (trabalho_exemplo / "config.json").write_text(json.dumps(c), encoding="utf-8")
    arq = trabalho_exemplo / "fragmentos" / "grupo-1.html"
    arq.write_text(arq.read_text(encoding="utf-8").replace('<span class="chip erro">Armadilha</span>',
                                                           '<span class="chip duvida">Dúvida</span>'), encoding="utf-8")
    return montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")


def test_chip_duvida_num_resumo_de_erradas_falha(html_ok, plano_ok):
    html = html_ok.replace('<span class="chip erro">Armadilha</span>', '<span class="chip duvida">Dúvida</span>', 1)
    assert _tem(checar(html, plano_ok, "erradas").falhas, "a2-1: ", "chip duvida", "erradas")


def test_resumo_de_duvidas_com_chips_certos_passa(html_duvidas, plano_ok):
    # as tabelas continuam com chip erro "Não": só o cartão é conferido
    assert 'chip erro">Não' in html_duvidas
    assert checar(html_duvidas, plano_ok, "duvidas").falhas == []


def test_chip_erro_num_resumo_de_duvidas_falha(html_duvidas, plano_ok):
    html = html_duvidas.replace('<span class="chip duvida">Dúvida</span>', '<span class="chip erro">Armadilha</span>', 1)
    assert _tem(checar(html, plano_ok, "duvidas").falhas, "a2-1: ", "chip erro", "dúvidas")


def test_chip_regra_vale_nos_dois_tipos(html_ok, html_duvidas, plano_ok):
    regra = '<span class="chip regra">Regra mudou</span>'
    assert checar(html_ok.replace('<span class="chip erro">Armadilha</span>', regra, 1), plano_ok, "erradas").falhas == []
    assert checar(html_duvidas.replace('<span class="chip duvida">Dúvida</span>', regra, 1), plano_ok, "duvidas").falhas == []


def test_tipo_explicito_vale_para_o_fragmento(dir_skill, plano_ok):
    # a conferência do redator passa o tipo do config.json
    fragmento = ((dir_skill / "referencia/exemplos/bloco-referencia.html").read_text(encoding="utf-8")
                 + (dir_skill / "referencia/exemplos/bloco-simples.html").read_text(encoding="utf-8"))
    html = f'<main class="conteudo">{fragmento}</main>'
    falhas = [f for f in checar(html, plano_ok, tipo="duvidas").falhas if "data-q=" not in f]
    assert _tem(falhas, "a2-1: ", "chip erro") and _tem(falhas, "a2-2: ", "chip erro")
    assert not _tem(checar(html, plano_ok, tipo="erradas").falhas, "chip")
    with pytest.raises(ValueError, match="tipo"):
        checar(html, plano_ok, tipo="tudo")


# --- matadores ------------------------------------------------------------------------

def test_matador_pergunta_falha(html_ok, plano_ok):
    html = html_ok.replace("ambos por autotutela.", "ambos por autotutela?", 1)
    assert any("matador" in f for f in checar(html, plano_ok).falhas)


def test_matador_pergunta_entre_aspas_tambem_falha(html_ok, plano_ok):
    html = html_ok.replace("ambos por autotutela.", "ambos por “autotutela?”", 1)
    assert _tem(checar(html, plano_ok).falhas, "a2-1: matador")


@pytest.mark.parametrize("fim", ["autotutela?.", "autotutela?).", "autotutela? ."])
def test_matador_pergunta_com_ponto_no_fim_tambem_falha(html_ok, plano_ok, fim):
    html = html_ok.replace("ambos por autotutela.", f"ambos por {fim}", 1)
    assert _tem(checar(html, plano_ok).falhas, "a2-1: matador")


def test_interrogacao_no_meio_do_matador_nao_falha(html_ok, plano_ok):
    html = html_ok.replace("ambos por autotutela.", "ambos por autotutela (por quê? porque revê).", 1)
    assert checar(html, plano_ok).falhas == []


# --- mínimos por peso -----------------------------------------------------------------

def test_minimos_do_design():
    assert MINIMOS_POR_PESO[1]["matadores"] == 2 and MINIMOS_POR_PESO[2]["matadores"] == 3
    assert MINIMOS_POR_PESO[3]["matadores"] == 4 and {"tab_exp", "tab_comp"} <= set(MINIMOS_POR_PESO[3])
    assert (LIMIAR_DENSIDADE, MAX_CHARS_PARAGRAFO) == (0.75, 330)


def test_bloco_peso3_sem_comparativa_falha(html_ok, plano_ok):
    html = re.sub(r'<div class="tabela-scroll">\s*<table class="tab tab-comp">.*?</table>\s*</div>', "", html_ok, count=1, flags=re.S)
    assert any("a2-1" in f and "tab_comp" in f for f in checar(html, plano_ok).falhas)


@pytest.mark.parametrize("padrao,chave", [
    (r'<div class="box box-nc">.*?</p></div>', "box_nc"),
    (r'<h4 class="fechar">.*?(?=<div class="matadores">)', "fechar"),
    (r'<div class="box box-regra">.*?</p></div>', "box_regra"),
    (r'<div class="tabela-scroll">\s*<table class="tab tab-exp">.*?</table>\s*</div>', "tab_exp"),
    (r'(?<=o que não se revoga</h2>)\s*<p class="definicao">.*?</p>', "definicao")])
def test_bloco_peso3_sem_componente_obrigatorio_falha(html_ok, plano_ok, padrao, chave):
    html = re.sub(padrao, "", html_ok, count=1, flags=re.S)
    assert _tem(checar(html, plano_ok).falhas, "a2-1: abaixo do mínimo do peso 3", f"{chave} 0 de 1")


def test_bloco_com_poucos_matadores_falha(html_ok, plano_ok):
    # o a2-1 tem 5 matadores e o mínimo do peso 3 é 4
    sem_um = re.sub(r"<li><strong>Atos de controle</strong>.*?</li>", "", html_ok, count=1, flags=re.S)
    assert not _tem(checar(sem_um, plano_ok).falhas, "abaixo do mínimo")
    sem_dois = re.sub(r"<li><strong>Revogação</strong>.*?</li>", "", sem_um, count=1, flags=re.S)
    assert _tem(checar(sem_dois, plano_ok).falhas, "a2-1: abaixo do mínimo do peso 3", "matadores 3 de 4")


def test_bloco_peso1_sem_tabela_falha(html_ok, plano_ok):
    sem_tabela = re.sub(r'<div class="tabela-scroll">.*?</table>\s*</div>', "", html_ok.split('<h2 id="a2-2">')[1], count=1, flags=re.S)
    html = html_ok.split('<h2 id="a2-2">')[0] + '<h2 id="a2-2">' + sem_tabela
    assert _tem(checar(html, plano_ok).falhas, "a2-2: abaixo do mínimo do peso 1", "tabelas 0 de 1")


def test_peso_vem_dos_itens_do_plano_e_nao_do_texto_do_bloco(html_ok, plano_ok):
    # com 1 item o a2-1 só precisa do mínimo do peso 1: sem "Para fechar" não há falha de mínimo
    html = re.sub(r'<h4 class="fechar">.*?(?=<div class="matadores">)', "", html_ok, count=1, flags=re.S)
    falhas = checar(html, _com_itens(plano_ok, "a2-1", 1)).falhas
    assert not _tem(falhas, "abaixo do mínimo")


def test_nao_confunda_e_obrigatorio_ate_com_um_item(html_ok, plano_ok):
    antes, depois = html_ok.split('<h2 id="a2-2">')
    html = antes + '<h2 id="a2-2">' + re.sub(r'<div class="box box-nc">.*?</p></div>', "", depois, count=1, flags=re.S)
    assert _tem(checar(html, plano_ok).falhas, "a2-2: abaixo do mínimo do peso 1", "box_nc 0 de 1")


@pytest.mark.parametrize("contagem", ['<div class="tag">3 armadilhas neste assunto</div>', '<span class="peso">●</span>'])
def test_contagem_ou_peso_no_bloco_falha(html_ok, plano_ok, contagem):
    html = html_ok.replace('<div class="matadores">', f'{contagem}<div class="matadores">', 1)
    assert _tem(checar(html, plano_ok).falhas, "a2-1", "não mostra contagem")


def test_script_e_style_dentro_do_bloco_falham(html_ok, plano_ok):
    com_script = html_ok.replace('<div class="matadores">', '<script>var x = 1;</script><div class="matadores">', 1)
    assert _tem(checar(com_script, plano_ok).falhas, "a2-1: <script> dentro do bloco")
    com_style = html_ok.replace('<h4 class="fechar">', '<style>p{color:red}</style><h4 class="fechar">', 1)
    assert _tem(checar(com_style, plano_ok).falhas, "a2-1: <style> dentro do bloco")


@pytest.mark.parametrize("trecho,acusado", [
    ('<p class="definicao" onclick="x()">', "onclick="),
    ('<p class="definicao" style="color:red">', "style="),
    ('<p class="definicao"><a href="javascript:alert(1)">x</a> ', "javascript:"),
    ('<p class="definicao"><iframe src="x.html"></iframe> ', "<iframe>"),
    ('<p class="definicao"><object data="x"></object> ', "<object>"),
    ('<p class="definicao"><form action="x"></form> ', "<form>"),
    ('<p class="definicao"><img src="x.png" alt=""> ', "<img>"),
])
def test_marcacao_proibida_no_bloco_falha(html_ok, plano_ok, trecho, acusado):
    # o guia proíbe atributo style, eventos, imagens, formulários e conteúdo embutido nos fragmentos
    alvo = html_ok.index('<h2 id="a2-1">')
    i = html_ok.index('<p class="definicao">', alvo)
    html = html_ok[:i] + trecho + html_ok[i + len('<p class="definicao">'):]
    assert _tem(checar(html, plano_ok).falhas, "a2-1: ", acusado)


# --- avisos -----------------------------------------------------------------------------

def test_preambulo_e_aviso_nao_falha(html_ok, plano_ok):
    html = html_ok.replace('<p class="definicao">', '<p class="definicao">Como vimos, ', 1)
    r = checar(html, plano_ok)
    assert r.falhas == [] and any("como vimos" in a.lower() for a in r.avisos)


@pytest.mark.parametrize("preambulo", PREAMBULOS)
def test_todo_preambulo_gera_aviso_com_o_bloco(html_ok, plano_ok, preambulo):
    html = html_ok.replace("Neles o chefe do Executivo", f"{preambulo.capitalize()}: neles o chefe do Executivo", 1)
    r = checar(html, plano_ok)
    assert r.falhas == [] and _tem(r.avisos, "a2-1: ", preambulo)


def test_paragrafo_longo_e_aviso(html_ok, plano_ok):
    longo = "Texto corrido. " * 30
    assert len(longo) > MAX_CHARS_PARAGRAFO
    r = checar(html_ok.replace("Neles o chefe do Executivo", longo + "Neles o chefe do Executivo", 1), plano_ok)
    assert r.falhas == [] and _tem(r.avisos, "a2-1: parágrafo com", "caracteres")


def test_paragrafo_longo_dentro_da_regra_que_decide_nao_avisa(html_ok, plano_ok):
    # a transcrição literal de lei mora em .box-regra: não é "texto corrido"
    longo = "Texto de lei transcrito. " * 20
    assert len(longo) > MAX_CHARS_PARAGRAFO
    na_regra = html_ok.replace("Quem só executa, encaminha, atesta ou opina", longo + "Quem só executa, encaminha, atesta ou opina", 1)
    assert longo.strip() in na_regra
    r = checar(na_regra, plano_ok)
    assert r.falhas == [] and r.avisos == []
    fora = html_ok.replace("revendo os próprios atos, por autotutela.", longo + "revendo os próprios atos, por autotutela.", 1)  # o mesmo texto, no "Não confunda"
    assert _tem(checar(fora, plano_ok).avisos, "a2-1: parágrafo com")


def test_paragrafo_no_limite_nao_avisa(html_ok, plano_ok):
    texto = "x" * (MAX_CHARS_PARAGRAFO - len("Por quê"))
    html = re.sub(r'(<p class="porque"><b>Por quê</b>).*?(</p>)', rf"\g<1>{texto}\g<2>", html_ok, count=1, flags=re.S)
    assert checar(html, plano_ok).avisos == []


def test_comparativa_com_menos_de_tres_linhas_e_aviso(html_ok, plano_ok):
    html = re.sub(r'(<tr><th scope="row">Estudado em</th>.*?</tr>)|(<tr><th scope="row">Exemplos</th>.*?</tr>)', "", html_ok, flags=re.S)
    r = checar(html, plano_ok)
    assert r.falhas == [] and _tem(r.avisos, "a2-1: tabela comparativa com 2 linha(s)")


# --- documento grande e densidade -------------------------------------------------------

def _documento_grande(tmp_path, dir_skill, n_blocos=8):
    """n_blocos cópias do bloco de referência (3 itens cada), em temas de 4, com as questões renumeradas."""
    exemplos = dir_skill / "referencia" / "exemplos"
    referencia = (exemplos / "bloco-referencia.html").read_text(encoding="utf-8")
    shutil.copyfile(exemplos / "config-exemplo.json", tmp_path / "config.json")
    (tmp_path / "fragmentos").mkdir()
    temas, ids_questoes, blocos = [], [], []
    for k in range(n_blocos):
        tema, n = k // 4 + 1, k % 4 + 1
        id_ = f"a{tema}-{n}"
        qs = [f"Q{k}_{i}" for i in (2, 3, 4)]
        ids_questoes += qs
        blocos.append(re.sub(r'data-q="E(\d)"', lambda m: f'data-q="Q{k}_{m.group(1)}"', referencia).replace("a2-1", id_))
        if n == 1:
            temas.append({"num": tema, "nome": f"Tema {tema}", "assuntos": []})
        temas[-1]["assuntos"].append({"id": id_, "num": f"{tema}.{n}", "titulo": f"Assunto {tema}.{n}", "resumo": "Resumo.",
                                      "peso": 3, "questoes": qs, "itens": 3, "grupo": 1})
    plano = {"doc_id": "dir-adm-erros-4821", "disciplinas": [{"nome": "Direito Administrativo", "cor": 1, "temas": temas}]}
    (tmp_path / "plano.json").write_text(json.dumps(plano, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "questoes.json").write_text(json.dumps({"export": {}, "questoes": [{"id": q} for q in ids_questoes]}), encoding="utf-8")
    (tmp_path / "fragmentos" / "grupo-1.html").write_text("\n".join(blocos), encoding="utf-8")
    return tmp_path, plano


def _enxugar(html, ids):
    """Tira tabelas e explicações dos blocos `ids`: o mesmo número de itens com menos texto."""
    for id_ in ids:
        inicio = html.index(f'<h2 id="{id_}">')
        fim = html.index("<h2", inicio + 1) if "<h2" in html[inicio + 1:] else len(html)
        bloco = re.sub(r'<div class="tabela-scroll">.*?</div>', "", html[inicio:fim], flags=re.S)
        bloco = re.sub(r'(<p class="porque"><b>Por quê</b>).*?</p>', r"\1x.</p>", bloco, flags=re.S)
        html = html[:inicio] + bloco + html[fim:]
    return html


def test_documento_grande_montado_passa_sem_falhas_nem_avisos(tmp_path, dir_skill):
    trabalho, plano = _documento_grande(tmp_path, dir_skill)
    html = montar(trabalho, dir_skill).read_text(encoding="utf-8")
    assert html.count("<h2") == 9  # mapa + 8 blocos
    r = checar(html, plano)
    assert r.falhas == [] and r.avisos == []


def test_densidade_baixa_no_ultimo_terco_avisa(tmp_path, dir_skill):
    trabalho, plano = _documento_grande(tmp_path, dir_skill)
    html = _enxugar(montar(trabalho, dir_skill).read_text(encoding="utf-8"), ["a2-2", "a2-3", "a2-4"])
    avisos = checar(html, plano).avisos
    assert _tem(avisos, "queda de densidade", "a2-3 a a2-4")  # último terço de 8 blocos = 2 blocos
    assert not _tem(avisos, "parágrafo")


def test_densidade_cai_so_no_meio_nao_avisa(tmp_path, dir_skill):
    trabalho, plano = _documento_grande(tmp_path, dir_skill)
    html = _enxugar(montar(trabalho, dir_skill).read_text(encoding="utf-8"), ["a1-3", "a1-4", "a2-1", "a2-2"])
    assert not _tem(checar(html, plano).avisos, "densidade")


@pytest.mark.parametrize("n_blocos,ids_enxutos,avisa", [
    (5, ["a1-4", "a2-1"], False),  # com 5 blocos a densidade não é medida
    (6, ["a2-1", "a2-2"], True)])
def test_densidade_so_vale_com_seis_blocos_ou_mais(tmp_path, dir_skill, n_blocos, ids_enxutos, avisa):
    trabalho, plano = _documento_grande(tmp_path, dir_skill, n_blocos=n_blocos)
    html = _enxugar(montar(trabalho, dir_skill).read_text(encoding="utf-8"), ids_enxutos)
    assert _tem(checar(html, plano).avisos, "queda de densidade") is avisa


def test_densidade_compara_blocos_de_mesmo_peso(tmp_path, dir_skill):
    # Mais itens no plano não é bloco raso: a medida é caracteres por bloco, entre blocos de mesmo peso
    # (dois usos reais deram aviso falso quando a medida era por item; design §14).
    trabalho, plano = _documento_grande(tmp_path, dir_skill)
    html = montar(trabalho, dir_skill).read_text(encoding="utf-8")
    for a in plano["disciplinas"][0]["temas"][1]["assuntos"][2:]:
        a["itens"] = 5
    assert not _tem(checar(html, plano).avisos, "densidade")


def test_densidade_sem_peso_em_comum_nao_avisa():
    from checagens import _avisos_de_densidade
    # primeiro terço só com blocos de 1 item, último só com blocos de 3: não há o que comparar
    medidas = [("a1", 3000, 1), ("a2", 3000, 1), ("a3", 4000, 2), ("a4", 4000, 2), ("a5", 3100, 3), ("a6", 3100, 3)]
    assert _avisos_de_densidade(medidas) == []
    raso = [("a1", 6000, 3), ("a2", 3000, 1), ("a3", 4000, 2), ("a4", 4000, 2), ("a5", 3100, 3), ("a6", 1000, 1)]
    assert _tem(_avisos_de_densidade(raso), "queda de densidade", "a5 a a6")


def test_regra_mudou_sem_ponto_de_atencao_avisa(html_ok, plano_ok):
    regra = '<span class="chip regra">Regra mudou</span>'
    html = html_ok.replace('<span class="chip erro">Armadilha</span>', regra, 1)
    sem_box = "box-atencao" not in html.split('<h2 id="a2-1">')[1].split("<h2")[0]
    assert _tem(checar(html, plano_ok).avisos, "a2-1", "Regra mudou", "Ponto de atenção") is sem_box
    assert not _tem(checar(html_ok, plano_ok).avisos, "Regra mudou")


def test_documento_gerado_por_fabricar_trabalho_so_falha_nos_minimos(tmp_path, dir_skill):
    trabalho = fabricar_trabalho(tmp_path, disciplinas=2, assuntos=40, questoes=120, matadores_por_bloco=3)
    html = montar(trabalho, dir_skill).read_text(encoding="utf-8")
    plano = json.loads((trabalho / "plano.json").read_text(encoding="utf-8"))
    r = checar(html, plano)
    assert r.falhas and all("abaixo do mínimo" in f for f in r.falhas)
    assert len(r.falhas) == 40 and r.avisos == []


# --- código da questão em <code> -------------------------------------------------------

def test_nome_de_codigo_em_code_nao_e_termo_proibido(html_ok, plano_ok):
    html = html_ok.replace("<li><strong>Vinculados</strong>",
                           "<li><strong>Chave</strong>: <code>cod_professor</code> liga <code>professores</code> a "
                           "<code>-- comentário</code>.</li><li><strong>Vinculados</strong>", 1)
    r = checar(html, plano_ok)
    assert r.falhas == [] and not _tem(r.avisos, '"comentário"')


def test_termo_proibido_fora_do_code_continua_falha(html_ok, plano_ok):
    html = html_ok.replace("<li><strong>Vinculados</strong>",
                           "<li>O professor usa <code>cod_professor</code>.</li><li><strong>Vinculados</strong>", 1)
    falhas = [f for f in checar(html, plano_ok).falhas if '"professor"' in f]
    assert len(falhas) == 1 and "O professor usa" in falhas[0]


def test_dado_pessoal_em_code_continua_falha(html_ok, plano_ok):
    html = html_ok.replace("<li><strong>Vinculados</strong>",
                           "<li><code>fulano@exemplo.com</code></li><li><strong>Vinculados</strong>", 1)
    assert _tem(checar(html, plano_ok).falhas, "e-mail")
