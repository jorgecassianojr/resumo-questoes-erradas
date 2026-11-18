"""Testes do `montar.py`: fragmentos + plano + template fixo → `resumo.html`."""
import json
import shutil

import pytest
from bs4 import BeautifulSoup

from montar import (
    MontagemError, aplicar_negacao, checar_cobertura, coletar_matadores, main, montar,
    nome_arquivo_final, remover_data_q, render_assuntos, render_capa_cartoes, render_divergencias,
    render_mapa, render_toc, render_vespera, separar_blocos,
)


# --- fixtures e auxiliares ----------------------------------------------------------

def _json(caminho):
    return json.loads(caminho.read_text(encoding="utf-8"))


def _gravar_json(caminho, dados):
    caminho.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")


def _sopa(html):
    return BeautifulSoup(html, "html.parser")


@pytest.fixture
def trabalho_exemplo(tmp_path, dir_skill):
    """Pasta de trabalho montada a partir dos exemplos da skill."""
    exemplos = dir_skill / "referencia" / "exemplos"
    for origem, destino in [("config-exemplo.json", "config.json"),
                            ("plano-exemplo.json", "plano.json"),
                            ("questoes-exemplo.json", "questoes.json")]:
        shutil.copyfile(exemplos / origem, tmp_path / destino)
    (tmp_path / "fragmentos").mkdir()
    referencia = (exemplos / "bloco-referencia.html").read_text(encoding="utf-8")
    simples = (exemplos / "bloco-simples.html").read_text(encoding="utf-8")
    (tmp_path / "fragmentos" / "grupo-1.html").write_text(referencia + "\n" + simples, encoding="utf-8")
    return tmp_path


@pytest.fixture
def config_exemplo(dir_skill):
    return _json(dir_skill / "referencia/exemplos/config-exemplo.json")


@pytest.fixture
def plano_exemplo(dir_skill):
    return _json(dir_skill / "referencia/exemplos/plano-exemplo.json")


def _bloco_minimo(assunto, ids_questoes, n_matadores):
    itens = "".join(
        f'<li data-q="{q}"><p><span class="chip erro">Armadilha</span>Item {q}.</p>'
        f'<p class="porque"><b>Por quê</b>Porque sim.</p></li>' for q in ids_questoes)
    matadores = "".join(
        f'<li><strong>Conceito {i}</strong>: afirmação do {assunto["id"]}.</li>' for i in range(n_matadores))
    return (
        f'<h2 id="{assunto["id"]}">{assunto["num"]} {assunto["titulo"]} <span class="peso p3">●●●</span></h2>\n'
        f'<div class="tag">{len(ids_questoes)} armadilhas neste assunto</div>\n'
        f'<p class="definicao">Definição do {assunto["id"]}.</p>\n'
        f'<div class="erro-card"><div class="t">Onde você errou</div><ol>{itens}</ol></div>\n'
        f'<div class="matadores"><div class="t">⚡ Bulletpoints matadores</div><ul>{matadores}</ul></div>\n')


def fabricar_trabalho(tmp_path, disciplinas=1, assuntos=2, questoes=2, matadores_por_bloco=2):
    """Trabalho mínimo válido: `assuntos` blocos no total, repartidos entre as disciplinas
    (temas de 5 assuntos); as `questoes` são distribuídas em rodízio, uma por item."""
    por_disciplina = assuntos // disciplinas
    ids_questoes = [f"E{n}" for n in range(1, questoes + 1)]
    lista_assuntos, plano_disciplinas, tema_num = [], [], 0
    (tmp_path / "fragmentos").mkdir()
    for d in range(1, disciplinas + 1):
        temas = []
        for inicio in range(0, por_disciplina, 5):
            tema_num += 1
            lote = []
            for n in range(1, min(5, por_disciplina - inicio) + 1):
                lote.append({"id": f"a{tema_num}-{n}", "num": f"{tema_num}.{n}", "titulo": f"Assunto {tema_num}.{n}",
                             "resumo": "Resumo.", "peso": 3, "questoes": [], "itens": 0, "grupo": d})
            temas.append({"num": tema_num, "nome": f"Tema {tema_num}", "assuntos": lote})
            lista_assuntos.extend(lote)
        plano_disciplinas.append({"nome": f"Disciplina {d}", "cor": d, "temas": temas})
    for k, q in enumerate(ids_questoes):
        lista_assuntos[k % len(lista_assuntos)]["questoes"].append(q)
    for a in lista_assuntos:
        a["itens"] = len(a["questoes"])
    for d, disc in enumerate(plano_disciplinas, 1):
        blocos = [_bloco_minimo(a, a["questoes"], matadores_por_bloco)
                  for t in disc["temas"] for a in t["assuntos"]]
        (tmp_path / "fragmentos" / f"grupo-{d}.html").write_text("\n".join(blocos), encoding="utf-8")
    _gravar_json(tmp_path / "plano.json", {"doc_id": "doc-teste", "disciplinas": plano_disciplinas})
    _gravar_json(tmp_path / "config.json", {
        "tipo": "erradas", "titulo": "Revisão dos Erros", "subtitulo": "Subtítulo.",
        "disciplina": " · ".join(d["nome"] for d in plano_disciplinas), "marca_sub": "Marca", "doc_id": "doc-teste"})
    _gravar_json(tmp_path / "questoes.json", {
        "export": {"arquivo": "x.md", "titulo": "x", "escopo": "filtrado", "formato_export": "md",
                   "tipo": "erradas", "n": questoes},
        "questoes": [{"id": q} for q in ids_questoes]})
    return tmp_path


# --- aplicar_negacao ----------------------------------------------------------------

def test_aplicar_negacao_palavra_inteira_e_idempotente():
    h = '<h2 id="a1-1">O que não é</h2><p>Não cabe; nunca. Nenhuma exceção, nem uma. Canãozinho.</p><span class="chip erro">Não</span>'
    out = aplicar_negacao(h)
    assert out.count('class="neg"') == 4
    assert '<h2 id="a1-1">O que não é</h2>' in out and 'chip erro">Não<' in out
    assert aplicar_negacao(out) == out


def test_aplicar_negacao_fora_de_trocado_e_certo():
    h = '<p><s class="trocado">não pode</s> <span class="certo">(não pode ser revogada)</span> e não se revoga.</p>'
    assert aplicar_negacao(h).count('class="neg"') == 1


def test_aplicar_negacao_preserva_a_caixa_e_cobre_todas_as_palavras():
    out = aplicar_negacao("<p>NÃO, Nunca, jamais, NEM, Nenhum, nenhuma.</p>")
    marcadas = [s.get_text() for s in _sopa(out).select("span.neg")]
    assert marcadas == ["NÃO", "Nunca", "jamais", "NEM", "Nenhum", "nenhuma"]


@pytest.mark.parametrize("html", [
    '<h2 id="a1-1">Não se revoga</h2>',
    '<h3>Não se revoga</h3>',
    '<h4 class="fechar">Para fechar: o que não se revoga</h4>',
    '<table><caption>Explicativa: não é ato</caption><tbody><tr><td>x</td></tr></tbody></table>',
    '<table><thead><tr><th>Não</th></tr></thead><tbody><tr><td>x</td></tr></tbody></table>',
    '<span class="chip erro">Não</span>',
    '<div class="box box-nc"><div class="box-t">⚠ Não confunda</div><p>texto</p></div>',
    '<div class="tema-titulo" id="tema-2"><span class="num">2</span> Nenhum ato</div>',
    '<div class="vgrupo">2.1 · O que não se revoga</div>',
    '<p><span class="certo">(não pode)</span></p>',
    '<p><s class="trocado">não pode</s></p>',
    '<p><span class="neg">não</span></p>',
    '<p><code>SELECT nome FROM t WHERE nem IS NULL</code></p>',
])
def test_aplicar_negacao_respeita_as_exclusoes(html):
    assert aplicar_negacao(html) == html


def test_aplicar_negacao_age_no_corpo_das_tabelas_e_nas_listas():
    h = ('<table><tbody><tr><th scope="row">Não vinculado</th><td>nunca</td></tr></tbody></table>'
         '<ul class="bullets"><li>nem um</li></ul><p class="porque"><b>Por quê</b>jamais</p>')
    assert aplicar_negacao(h).count('class="neg"') == 4


def test_aplicar_negacao_so_em_no_de_texto_nunca_em_atributo():
    h = '<p title="não">sem nada</p><a href="#nunca">ok</a>'
    assert aplicar_negacao(h) == h


# --- separar_blocos -----------------------------------------------------------------

def test_separar_blocos_vai_do_h2_ate_antes_do_proximo():
    frag = '\n<h2 id="a1-1">Um</h2>\n<p>texto</p>\n<h2 id="a1-2">Dois</h2><p>outro</p>\n'
    blocos = separar_blocos(frag)
    assert list(blocos) == ["a1-1", "a1-2"]
    assert blocos["a1-1"].startswith('<h2 id="a1-1">Um</h2>') and "<p>texto</p>" in blocos["a1-1"]
    assert "a1-2" not in blocos["a1-1"]
    assert blocos["a1-2"].endswith("<p>outro</p>")


@pytest.mark.parametrize("fragmento, trecho", [
    ('<p>solto</p><h2 id="a1-1">x</h2>', "antes do primeiro h2"),
    ('<section><h2 id="a1-1">x</h2></section>', "irmãos diretos"),
    ('<h2>sem id</h2>', "sem id"),
    ('<h2 id="a1-1">x</h2><h2 id="a1-1">y</h2>', "repetido"),
])
def test_separar_blocos_recusa_fragmento_mal_formado(fragmento, trecho):
    with pytest.raises(MontagemError, match=trecho):
        separar_blocos(fragmento)


def test_separar_blocos_aceita_comentario_no_topo():
    assert list(separar_blocos('<!-- grupo 1 -->\n<h2 id="a1-1">x</h2>')) == ["a1-1"]


# --- cobertura, data-q e matadores ---------------------------------------------------

def test_cobertura_item_com_varios_ids_e_ordem_das_questoes():
    blocos = {"a1-1": '<ol><li data-q="E3 E7"></li><li data-q="E1"></li></ol>',
              "a1-2": '<ol><li data-q="E2\n\tE5"></li></ol>'}
    questoes = [{"id": f"E{n}"} for n in (9, 7, 1, 3, 2, 5, 8)]
    assert checar_cobertura(questoes, blocos) == ["E9", "E8"]


def test_cobertura_completa_devolve_lista_vazia():
    assert checar_cobertura([{"id": "E1"}], {"a1-1": '<li data-q="E1"></li>'}) == []


def test_remover_data_q_tira_so_o_atributo():
    out = remover_data_q('<ol><li data-q="E3 E7" class="x"><p>texto data-q=</p></li></ol>')
    assert 'data-q="' not in out and 'class="x"' in out and "texto data-q=" in out
    assert remover_data_q("<p>nada</p>") == "<p>nada</p>"


def test_coletar_matadores_devolve_o_html_interno_de_cada_li():
    blocos = {"a1-1": '<h2 id="a1-1">x</h2><div class="matadores"><div class="t">⚡</div><ul>'
                      '<li><strong>A</strong>: <span class="excecao">salvo B</span>.</li><li>C</li></ul></div>',
              "a1-2": '<h2 id="a1-2">y</h2><p>sem matadores</p>'}
    assert coletar_matadores(blocos) == {
        "a1-1": ['<strong>A</strong>: <span class="excecao">salvo B</span>.', "C"], "a1-2": []}


# --- montar: o exemplo ----------------------------------------------------------------

def test_cobertura_acusa_questao_faltando(trabalho_exemplo, dir_skill):
    q = json.loads((trabalho_exemplo / "questoes.json").read_text(encoding="utf-8"))
    q["questoes"].append({**q["questoes"][0], "id": "E99"})
    (trabalho_exemplo / "questoes.json").write_text(json.dumps(q), encoding="utf-8")
    with pytest.raises(MontagemError, match="E99"):
        montar(trabalho_exemplo, dir_skill)


def test_montar_exemplo(trabalho_exemplo, dir_skill):
    html = montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")
    assert "{{" not in html and "data-q=" not in html
    assert html.index('id="tema-2"') < html.index('id="a2-1"') < html.index('id="a2-2"') < html.index('id="parte-vespera"')
    vesp = html[html.index('id="parte-vespera"'):]
    frag = (trabalho_exemplo / "fragmentos/grupo-1.html").read_text(encoding="utf-8")
    assert vesp.count("<li") == sum(len(v) for v in coletar_matadores(separar_blocos(frag)).values())
    assert 'class="neg"' in html and "3 armadilhas" in html and "Revisão dos Erros" in html


def test_montar_grava_resumo_html_na_pasta_de_trabalho(trabalho_exemplo, dir_skill):
    assert montar(trabalho_exemplo, dir_skill) == trabalho_exemplo / "resumo.html"
    assert (trabalho_exemplo / "resumo.html").is_file()


def test_montar_duvidas_usa_rotulos_de_duvida(trabalho_exemplo, dir_skill):
    c = json.loads((trabalho_exemplo / "config.json").read_text(encoding="utf-8"))
    c.update(tipo="duvidas", titulo="Revisão das Dúvidas")
    (trabalho_exemplo / "config.json").write_text(json.dumps(c), encoding="utf-8")
    html = montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")
    assert "3 dúvidas" in html and "3 armadilhas" not in html
    sopa = _sopa(html)
    assert [e.get_text() for e in sopa.select(".mapa .arm.d")] == ["3 dúvidas", "1 dúvida"]
    assert not sopa.select(".mapa .arm.e")
    assert "Da dúvida à regra" in html and "hesitou" in html


def test_montar_documento_grande_duas_disciplinas(tmp_path, dir_skill):
    trab = fabricar_trabalho(tmp_path, disciplinas=2, assuntos=40, questoes=120, matadores_por_bloco=3)
    html = montar(trab, dir_skill).read_text(encoding="utf-8")
    assert html.count('data-escopo="assuntos"') == 2 and 'parte-titulo cor-2' in html
    vesp = html[html.index('id="parte-vespera"'):]
    assert vesp.count("<li") == 120 and vesp.count('class="vgrupo"') == 40


def test_montar_deixa_todo_o_conteudo_como_filho_direto_de_main_conteudo(trabalho_exemplo, dir_skill):
    sopa = _sopa(montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8"))
    conteudo = sopa.select_one("main.conteudo")
    seletor = "h2, h4, .tag, .definicao, .erro-card, .box, .tabela-scroll, .matadores, .bullets, .parte-titulo, .tema-titulo, .vgrupo, .checklist, .mapa, .mapa-tema"
    for el in conteudo.select(seletor):
        # elementos aninhados por natureza (ul.bullets dentro de box) ficam fora desta conferência
        if el.find_parent(class_=["box", "matadores", "erro-card", "tabela-scroll", "mapa"]):
            continue
        assert el.parent is conteudo, el.name + str(el.get("class"))


def test_montar_ordem_do_documento(trabalho_exemplo, dir_skill):
    html = montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")
    ordem = [html.index(x) for x in ['class="capa"', 'id="mapa"', 'id="parte-d1"', 'id="tema-2"', 'id="a2-1"',
                                     'id="a2-2"', 'id="parte-vespera"', 'id="clStatus"']]
    assert ordem == sorted(ordem)


def _ordem_dos_assuntos(html):
    """(ids dos h2 de assunto, rótulos dos vgrupo, texto do primeiro li da véspera) do documento montado."""
    sopa = _sopa(html)
    ids = [h["id"] for h in sopa.select("main.conteudo > h2") if h["id"] != "mapa"]
    return ids, [g.get_text().split(" · ")[0] for g in sopa.select(".vgrupo")], sopa.select_one(".checklist li").get_text()


def test_blocos_seguem_a_ordem_do_plano_e_nao_a_dos_fragmentos(trabalho_exemplo, dir_skill):
    # grupo-10.html vem antes de grupo-2.html na ordem lexicográfica; ele guarda o assunto que o plano põe depois
    exemplos = dir_skill / "referencia/exemplos"
    (trabalho_exemplo / "fragmentos/grupo-1.html").unlink()
    (trabalho_exemplo / "fragmentos/grupo-10.html").write_text(
        (exemplos / "bloco-simples.html").read_text(encoding="utf-8"), encoding="utf-8")
    (trabalho_exemplo / "fragmentos/grupo-2.html").write_text(
        (exemplos / "bloco-referencia.html").read_text(encoding="utf-8"), encoding="utf-8")
    assert sorted(p.name for p in (trabalho_exemplo / "fragmentos").glob("*.html"))[0] == "grupo-10.html"
    html = montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")
    ids, vgrupos, primeiro_li = _ordem_dos_assuntos(html)
    assert ids == ["a2-1", "a2-2"] and vgrupos == ["2.1", "2.2"]
    assert primeiro_li.startswith("Sanção e veto")  # matador do 2.1, o primeiro assunto do plano
    assert html.index('id="tema-2"') < html.index('id="a2-1"') < html.index('id="a2-2"')


def test_blocos_fora_da_ordem_do_plano_dentro_do_mesmo_fragmento(trabalho_exemplo, dir_skill):
    arq = trabalho_exemplo / "fragmentos/grupo-1.html"
    blocos = separar_blocos(arq.read_text(encoding="utf-8"))
    arq.write_text(blocos["a2-2"] + "\n" + blocos["a2-1"], encoding="utf-8")
    ids, vgrupos, primeiro_li = _ordem_dos_assuntos(montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8"))
    assert ids == ["a2-1", "a2-2"] and vgrupos == ["2.1", "2.2"] and primeiro_li.startswith("Sanção e veto")


def test_ordem_do_plano_entre_disciplinas_com_fragmentos_trocados(tmp_path, dir_skill):
    trab = fabricar_trabalho(tmp_path, disciplinas=2, assuntos=4, questoes=4)
    # a disciplina 1 passa a ficar num arquivo que sorteia depois do da disciplina 2
    (trab / "fragmentos/grupo-1.html").rename(trab / "fragmentos/grupo-3.html")
    ids, vgrupos, primeiro_li = _ordem_dos_assuntos(montar(trab, dir_skill).read_text(encoding="utf-8"))
    assert ids == ["a1-1", "a1-2", "a2-1", "a2-2"] and vgrupos == ["1.1", "1.2", "2.1", "2.2"]
    assert primeiro_li.startswith("Conceito 0") and "a1-1" in primeiro_li


# --- montar: rulings ------------------------------------------------------------------

def test_titulo_de_tema_tem_espaco_depois_do_num(trabalho_exemplo, dir_skill):
    html = montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")
    assert '<div class="tema-titulo" id="tema-2"><span class="num">2</span> Atos administrativos</div>' in html


def test_marca_sub_leva_a_disciplina_antes_da_marca(trabalho_exemplo, dir_skill):
    html = montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")
    assert "Revisão de questões · Direito Administrativo · Atos · Controle · Processo</small>" in html


def test_marca_sub_com_varias_disciplinas(tmp_path, dir_skill):
    html = montar(fabricar_trabalho(tmp_path, disciplinas=2, assuntos=4, questoes=4), dir_skill).read_text(encoding="utf-8")
    assert "Revisão de questões · Disciplina 1 · Disciplina 2 · Marca</small>" in html


def test_negacao_so_nos_blocos_e_na_vespera(trabalho_exemplo, dir_skill):
    p = _json(trabalho_exemplo / "plano.json")
    a = p["disciplinas"][0]["temas"][0]["assuntos"][0]
    a["titulo"], a["resumo"] = "O que não é nunca", "Nenhum jamais nem"
    _gravar_json(trabalho_exemplo / "plano.json", p)
    sopa = _sopa(montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8"))
    assert not sopa.select(".partes .neg, .sidebar .neg, .mapa .neg, .mapa-tema .neg, h2 .neg, .parte-titulo .neg, .vgrupo .neg")
    assert sopa.select(".conteudo .definicao .neg, .conteudo .erro-card .neg, .conteudo .matadores .neg")
    assert sopa.select("#parte-vespera ~ .checklist .neg")


def test_vespera_vem_dos_matadores_ja_com_negacao(trabalho_exemplo, dir_skill):
    sopa = _sopa(montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8"))
    lis = sopa.select(".checklist li")
    assert len(lis) == 8
    assert str(lis[0]).startswith("<li><strong>Sanção e veto</strong>: atos políticos, <span class=\"neg\">nunca</span> atos")
    assert [g.get_text() for g in sopa.select(".vgrupo")] == [
        "2.1 · Ato administrativo: o que é, o que não é e o que não se revoga",
        "2.2 · Prazo para anular: cinco anos e o primeiro pagamento"]


def test_contador_do_bloco_segue_o_plano_e_o_tipo(trabalho_exemplo, dir_skill):
    sopa = _sopa(montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8"))
    assert [t.get_text() for t in sopa.select("div.tag")] == ["3 armadilhas neste assunto", "1 armadilha neste assunto"]


def test_titulo_do_cartao_segue_o_tipo(trabalho_exemplo, dir_skill):
    # o redator escreveu o título do outro tipo num bloco: a montagem reescreve todos a partir do config
    arq = trabalho_exemplo / "fragmentos/grupo-1.html"
    texto = arq.read_text(encoding="utf-8")
    assert texto.count('<div class="t">Onde você errou</div>') == 2
    arq.write_text(texto.replace('<div class="t">Onde você errou</div>', '<div class="t">Onde você hesitou</div>', 1),
                   encoding="utf-8")
    titulos = lambda: [t.get_text() for t in _sopa(montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8"))
                       .select("div.erro-card > div.t")]
    assert titulos() == ["Onde você errou", "Onde você errou"]
    c = _json(trabalho_exemplo / "config.json")
    c.update(tipo="duvidas", titulo="Revisão das Dúvidas")
    _gravar_json(trabalho_exemplo / "config.json", c)
    assert titulos() == ["Onde você hesitou", "Onde você hesitou"]


def test_item_com_dois_ids_cobre_as_duas_questoes(trabalho_exemplo, dir_skill):
    arq = trabalho_exemplo / "fragmentos/grupo-1.html"
    texto = arq.read_text(encoding="utf-8")
    assert texto.count('<li data-q="E2">') == 1
    arq.write_text(texto.replace('<li data-q="E2">', '<li data-q="E2 E9">'), encoding="utf-8")
    q = _json(trabalho_exemplo / "questoes.json")
    q["questoes"].append({**q["questoes"][0], "id": "E9"})
    _gravar_json(trabalho_exemplo / "questoes.json", q)
    html = montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")
    assert "data-q=" not in html


# --- montar: erros ---------------------------------------------------------------------

def test_montar_acusa_bloco_do_plano_que_falta_nos_fragmentos(trabalho_exemplo, dir_skill):
    (trabalho_exemplo / "fragmentos/grupo-1.html").write_text(
        (dir_skill / "referencia/exemplos/bloco-referencia.html").read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(MontagemError, match="falta.*a2-2"):
        montar(trabalho_exemplo, dir_skill)


def test_montar_acusa_bloco_que_nao_esta_no_plano(trabalho_exemplo, dir_skill):
    extra = '<h2 id="a9-9">9.9 Intruso</h2><p>x</p>'
    arq = trabalho_exemplo / "fragmentos/grupo-2.html"
    arq.write_text(extra, encoding="utf-8")
    with pytest.raises(MontagemError, match="fora do plano.*a9-9"):
        montar(trabalho_exemplo, dir_skill)


def test_montar_acusa_bloco_repetido_entre_fragmentos(trabalho_exemplo, dir_skill):
    shutil.copyfile(trabalho_exemplo / "fragmentos/grupo-1.html", trabalho_exemplo / "fragmentos/grupo-2.html")
    with pytest.raises(MontagemError, match="repetido"):
        montar(trabalho_exemplo, dir_skill)


def test_montar_sem_fragmentos(trabalho_exemplo, dir_skill):
    (trabalho_exemplo / "fragmentos/grupo-1.html").unlink()
    with pytest.raises(MontagemError, match="fragmento"):
        montar(trabalho_exemplo, dir_skill)


def test_montar_acusa_placeholder_que_sobrou(trabalho_exemplo, tmp_path_factory, dir_skill):
    skill_falsa = tmp_path_factory.mktemp("skill")
    (skill_falsa / "referencia").mkdir()
    modelo = (dir_skill / "referencia/template.html").read_text(encoding="utf-8")
    (skill_falsa / "referencia/template.html").write_text(
        modelo.replace("</main>", "{{CAMPO_NOVO}}</main>"), encoding="utf-8")
    with pytest.raises(MontagemError, match="CAMPO_NOVO"):
        montar(trabalho_exemplo, skill_falsa)


def test_montar_acusa_placeholder_escrito_no_fragmento(trabalho_exemplo, dir_skill):
    # VESPERA é preenchido depois de ASSUNTOS: o conteúdo inserido não pode ser reinterpretado
    arq = trabalho_exemplo / "fragmentos/grupo-1.html"
    arq.write_text(arq.read_text(encoding="utf-8").replace("Despacho de encaminhamento", "{{VESPERA}}"), encoding="utf-8")
    with pytest.raises(MontagemError, match="VESPERA"):
        montar(trabalho_exemplo, dir_skill)


def test_montar_aceita_chaves_duplas_de_conteudo_que_nao_sao_placeholder(trabalho_exemplo, dir_skill):
    arq = trabalho_exemplo / "fragmentos/grupo-1.html"
    arq.write_text(arq.read_text(encoding="utf-8").replace("Despacho de encaminhamento", "Interpolação {{ valor }}"), encoding="utf-8")
    assert "Interpolação {{ valor }}" in montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")


def test_montar_config_incompleto_ou_tipo_invalido(trabalho_exemplo, dir_skill):
    c = _json(trabalho_exemplo / "config.json")
    del c["marca_sub"]
    _gravar_json(trabalho_exemplo / "config.json", c)
    with pytest.raises(MontagemError, match="marca_sub"):
        montar(trabalho_exemplo, dir_skill)
    c.update(marca_sub="x", tipo="outro")
    _gravar_json(trabalho_exemplo / "config.json", c)
    with pytest.raises(MontagemError, match="tipo"):
        montar(trabalho_exemplo, dir_skill)


# --- escape ---------------------------------------------------------------------------------

def test_textos_do_config_e_do_plano_entram_com_escape(trabalho_exemplo, dir_skill):
    c = _json(trabalho_exemplo / "config.json")
    c.update(titulo='Erros <i>&</i> "dúvidas"', subtitulo="<script>x</script>", marca_sub="a<b", doc_id='x"y')
    _gravar_json(trabalho_exemplo / "config.json", c)
    p = _json(trabalho_exemplo / "plano.json")
    assunto = p["disciplinas"][0]["temas"][0]["assuntos"][1]
    assunto["titulo"], assunto["resumo"] = "Titulo <u>", "Resumo & <b>"
    p["disciplinas"][0]["temas"][0]["nome"] = "Tema <em>"
    _gravar_json(trabalho_exemplo / "plano.json", p)
    html = montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")
    for cru in ("<script>x</script>", "<i>&</i>", "Titulo <u>", "Resumo & <b>", "Tema <em>", 'data-doc-id="x"y"'):
        assert cru not in html, cru
    for escapado in ("&lt;script&gt;x&lt;/script&gt;", "Titulo &lt;u&gt;", "Resumo &amp; &lt;b&gt;", "Tema &lt;em&gt;", 'data-doc-id="x&quot;y"'):
        assert escapado in html, escapado


# --- funções de render, isoladas --------------------------------------------------------------

def test_render_mapa_agrupa_por_tema_com_peso_e_etiqueta(plano_exemplo, config_exemplo):
    h = render_mapa(plano_exemplo, config_exemplo)
    assert '<div class="mapa-tema">Atos administrativos</div>' in h and '<div class="mapa cor-1">' in h
    assert ('<a href="#a2-1"><span class="n">2.1</span><span><b>Ato administrativo: o que é, o que não é e o que não se revoga '
            '<span class="peso p3">●●●</span></b><small>Ato propriamente dito, ato político e atos irrevogáveis.</small><br>'
            '<span class="arm e">3 armadilhas</span></span></a>') in h
    assert '<span class="peso">●</span></b>' in h and '<span class="arm e">1 armadilha</span>' in h
    assert "mapa-disciplina" not in h


def test_render_mapa_peso_dois_e_varias_disciplinas(plano_exemplo, config_exemplo):
    plano = json.loads(json.dumps(plano_exemplo))
    plano["disciplinas"][0]["temas"][0]["assuntos"][1]["itens"] = 2
    segunda = json.loads(json.dumps(plano["disciplinas"][0]))
    segunda.update(nome="Direito Constitucional", cor=2)
    plano["disciplinas"].append(segunda)
    h = render_mapa(plano, config_exemplo)
    assert '<span class="peso p2">●●</span>' in h and '<span class="arm e">2 armadilhas</span>' in h
    assert '<div class="mapa-disciplina cor-2">Direito Constitucional</div>' in h and '<div class="mapa cor-2">' in h


def test_render_toc_um_grupo_por_disciplina_mais_a_vespera(plano_exemplo):
    h = render_toc(plano_exemplo)
    assert '<div class="toc-grupo cor-1">' in h and '<div class="parte">Assuntos</div>' in h
    assert '<div class="toc-tema">2 · Atos administrativos</div>' in h
    assert '<li><a href="#a2-1">2.1 Ato administrativo: o que é, o que não é e o que não se revoga</a></li>' in h
    assert h.rstrip().endswith('<ul><li><a href="#parte-vespera">Todos os matadores</a></li></ul>\n</div>')
    plano = json.loads(json.dumps(plano_exemplo))
    plano["disciplinas"].append({**plano["disciplinas"][0], "nome": "Direito Constitucional", "cor": 2})
    assert '<div class="parte">Direito Constitucional</div>' in render_toc(plano)


def test_render_capa_cartoes(plano_exemplo, config_exemplo):
    h = render_capa_cartoes(plano_exemplo, config_exemplo, 8)
    assert '<a class="cor-1" href="#parte-d1"><b>Assuntos · 2 blocos</b><span>Do erro à regra: armadilhas, tabelas, “Não confunda”, conexos e matadores.</span></a>' in h
    assert '<a class="vespera" href="#parte-vespera"><b>Véspera da prova · 8 matadores</b><span>Todos os bulletpoints matadores num checklist marcável.</span></a>' in h
    plano = json.loads(json.dumps(plano_exemplo))
    plano["disciplinas"].append({**plano["disciplinas"][0], "nome": "Direito Constitucional", "cor": 2})
    h2 = render_capa_cartoes(plano, {**config_exemplo, "tipo": "duvidas"}, 1)
    assert '<a class="cor-2" href="#parte-d2"><b>Direito Constitucional · 2 blocos</b><span>Da dúvida à regra: dúvidas, tabelas' in h2
    assert "Véspera da prova · 1 matador</b>" in h2


def test_render_assuntos_titulos_de_parte_e_de_tema(plano_exemplo):
    blocos = {"a2-1": '<h2 id="a2-1">um</h2>', "a2-2": '<h2 id="a2-2">dois</h2>'}
    h = render_assuntos(plano_exemplo, blocos)
    assert ('<div class="parte-titulo cor-1" id="parte-d1" data-escopo="assuntos"><span class="num">Assuntos</span>'
            '<span class="nome">Do erro à regra</span><span class="desc">Os 2 blocos, cada um do ponto em que você errou '
            'até a regra que decide a questão.</span></div>') in h
    assert h.index('id="tema-2"') < h.index('id="a2-1"') < h.index('id="a2-2"')
    d = render_assuntos(plano_exemplo, blocos, tipo="duvidas")
    assert 'Da dúvida à regra' in d and 'em que você hesitou' in d


def test_render_vespera_agrupa_por_assunto_e_pula_assunto_sem_matadores(plano_exemplo):
    h = render_vespera(plano_exemplo, {"a2-1": ["<strong>A</strong>: x.", "<strong>B</strong>: y."], "a2-2": []})
    assert ('<div class="parte-titulo vespera" id="parte-vespera" data-escopo="vespera"><span class="num">Fechamento</span>'
            '<span class="nome">Véspera da prova</span>') in h
    assert h.count('class="vgrupo"') == 1 and "2.1 · Ato administrativo" in h
    assert h.count("<li>") == 2 and '<ul class="checklist">' in h


# --- anexo de divergências (pedido do aluno, 2026-10-29) ---------------------------------------------

DIVERGENCIA = {"assunto": "a2-2", "onde": "Vault · Direito Administrativo/Prazo de anulação.md",
               "diz": "O prazo para anular é de 10 anos.", "vale": "Cinco anos, salvo má-fé.",
               "fonte": "https://www.planalto.gov.br/ccivil_03/leis/l9784.htm"}


def test_render_divergencias_sem_nenhuma_devolve_texto_vazio(plano_exemplo):
    assert render_divergencias(plano_exemplo, []) == ""


def test_render_divergencias_agrupa_por_assunto_na_ordem_do_plano_com_escape(plano_exemplo):
    outra = {**DIVERGENCIA, "assunto": "a2-1", "onde": "Comentário da questão Q3 <b>", "diz": "A & B"}
    h = render_divergencias(plano_exemplo, [DIVERGENCIA, outra])
    assert ('<div class="parte-titulo anexo" id="parte-divergencias" data-escopo="anexo"><span class="num">Anexo</span>'
            '<span class="nome">Divergências apontadas</span>') in h
    assert h.index("2.1 · Ato administrativo") < h.index("2.2 · Prazo para anular")
    assert h.count('class="vgrupo"') == 2 and h.count('<div class="tabela-scroll">') == 2
    assert "Comentário da questão Q3 &lt;b&gt;" in h and "A &amp; B" in h
    assert '<th scope="row">Vault · Direito Administrativo/Prazo de anulação.md</th>' in h
    assert "<td>Cinco anos, salvo má-fé.</td>" in h and "l9784.htm" in h and "<a " not in h


def test_montar_sem_divergencias_nao_tem_anexo(trabalho_exemplo, dir_skill):
    html = montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")
    assert 'id="parte-divergencias"' not in html and "#parte-divergencias" not in html


def test_montar_com_divergencias_poe_o_anexo_depois_da_vespera_e_no_sumario(trabalho_exemplo, dir_skill):
    _gravar_json(trabalho_exemplo / "divergencias.json", [DIVERGENCIA])
    html = montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")
    assert html.index('id="parte-vespera"') < html.index('id="clStatus"') < html.index('id="parte-divergencias"')
    assert '<a href="#parte-divergencias">Divergências apontadas</a>' in html
    conteudo = _sopa(html).select_one("main.conteudo")
    assert conteudo.find(id="parte-divergencias").parent is conteudo


@pytest.mark.parametrize("dados, trecho", [
    ({"x": 1}, "lista"),
    ([{**DIVERGENCIA, "assunto": "a9-9"}], "a9-9"),
    ([{k: v for k, v in DIVERGENCIA.items() if k != "vale"}], "vale"),
    ([{**DIVERGENCIA, "diz": "  "}], "diz"),
    ([{**DIVERGENCIA, "diz": 5}], "diz"),
    ([{**DIVERGENCIA, "assunto": ["a2-1"]}], "assunto"),
    ([1], "item 1"),
])
def test_montar_acusa_divergencia_invalida(trabalho_exemplo, dir_skill, dados, trecho):
    _gravar_json(trabalho_exemplo / "divergencias.json", dados)
    with pytest.raises(MontagemError, match="divergencias.json") as erro:
        montar(trabalho_exemplo, dir_skill)
    assert trecho in str(erro.value)


def test_cli_conta_as_divergencias(trabalho_exemplo, dir_skill, capsys):
    _gravar_json(trabalho_exemplo / "divergencias.json", [DIVERGENCIA, DIVERGENCIA])
    assert main([str(trabalho_exemplo), str(dir_skill)]) == 0
    assert capsys.readouterr().out.strip().endswith("| 8 matadores | 2 divergências")


# --- nome do arquivo e linha de comando -------------------------------------------------------------

def test_nome_arquivo_final_preserva_nome_do_export():
    ex = {"arquivo": "Revisão Erradas TI - DES 01_ 01_07_2026 a 23_10_2026(Caderno filtrado + comentários).md"}
    assert nome_arquivo_final(ex) == "Resumo Revisão Erradas TI - DES 01_ 01_07_2026 a 23_10_2026(Caderno filtrado + comentários) (Claude).html"


def test_nome_arquivo_final_de_export_html():
    assert nome_arquivo_final({"arquivo": "Revisão Dúvidas x.v2.html"}) == "Resumo Revisão Dúvidas x.v2 (Claude).html"


def test_cli_imprime_resumo_da_montagem(trabalho_exemplo, dir_skill, capsys):
    assert main([str(trabalho_exemplo), str(dir_skill)]) == 0
    saida = capsys.readouterr().out.strip()
    kb = round((trabalho_exemplo / "resumo.html").stat().st_size / 1024)
    assert saida == f"ok {kb} KB | 2 assuntos | 8 matadores"


def test_cli_erro_devolve_codigo_1(trabalho_exemplo, dir_skill, capsys):
    (trabalho_exemplo / "fragmentos/grupo-1.html").unlink()
    assert main([str(trabalho_exemplo), str(dir_skill)]) == 1
    assert capsys.readouterr().err.startswith("ERRO: ")


def test_cli_sem_argumentos_e_pasta_inexistente(tmp_path, dir_skill, capsys):
    assert main([]) == 1 and "ERRO: " in capsys.readouterr().err
    assert main([str(tmp_path / "nao-existe"), str(dir_skill)]) == 1
    assert "ERRO: " in capsys.readouterr().err
