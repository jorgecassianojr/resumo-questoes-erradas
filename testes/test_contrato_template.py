"""Contrato entre o conteúdo (fragmentos dos redatores) e o template fixo."""
import json
import re

PALETA = {
    "cor-1": "#1e6b52", "cor-2": "#0f6674", "cor-3": "#2f5d8a", "cor-4": "#4b5563",
    "cor-5": "#7a3b69", "cor-6": "#3f6212", "vespera": "#8a4b00",
}


def _css(dir_skill) -> str:
    t = (dir_skill / "referencia/template.html").read_text(encoding="utf-8")
    return re.search(r"<style>(.*?)</style>", t, re.S).group(1)


def test_placeholders_presentes(dir_skill):
    t = (dir_skill / "referencia/template.html").read_text(encoding="utf-8")
    for ph in ["SUBTITULO","DISCIPLINA","MARCA_SUB","DOC_ID","CAPA_CARTOES","N_MATADORES","MAPA","TOC","ASSUNTOS","VESPERA",
               "DIVERGENCIAS"]:
        assert t.count("{{" + ph + "}}") == 1, ph
    assert "{{TITULO}}" in t


def test_classes_do_guia_existem_no_css(dir_skill):
    guia = (dir_skill / "referencia/guia-componentes.md").read_text(encoding="utf-8")
    css = re.search(r"<style>(.*?)</style>", (dir_skill / "referencia/template.html").read_text(encoding="utf-8"), re.S).group(1)
    for grupo in set(re.findall(r'class="([^"]+)"', guia)):
        for c in grupo.split():
            assert re.search(r"\." + re.escape(c) + r"\b", css), c


def test_template_sem_recurso_externo(dir_skill):
    t = (dir_skill / "referencia/template.html").read_text(encoding="utf-8")
    assert not re.search(r'(src|href)="https?://', t)


def test_exemplos_seguem_contrato(dir_skill):
    b = (dir_skill / "referencia/exemplos/bloco-referencia.html").read_text(encoding="utf-8")
    assert b.lstrip().startswith('<h2 id="a2-1"')
    assert "<style" not in b and 'class="neg"' not in b
    assert b.count("data-q=") >= 3 and b.count('class="porque"') == b.count("data-q=")


def test_paleta_de_partes_e_vespera_por_ultimo(dir_skill):
    css = _css(dir_skill)
    posicoes = {}
    for classe, cor in PALETA.items():
        regra = re.search(r"\." + classe + r"\s*,[^{]*\{[^}]*--acc:\s*" + cor, css)
        assert regra, classe
        posicoes[classe] = regra.start()
    assert max(posicoes, key=posicoes.get) == "vespera"
    assert re.search(r"#parte-vespera\s*\{[^}]*counter-reset:\s*cl", css)


def test_ids_e_classes_que_o_js_e_a_verificacao_usam(dir_skill):
    t = (dir_skill / "referencia/template.html").read_text(encoding="utf-8")
    for i in ["topo", "aviso", "buscaPainel", "buscaInput", "sidebar", "btnMarcar",
              "btnIrMarcador", "btnEssencial", "btnPdf", "progresso", "pct", "clStatus", "clReset"]:
        assert f'id="{i}"' in t, i
    for filtro in ["tudo", "assuntos", "vespera"]:
        assert f'data-filtro="{filtro}"' in t, filtro
    assert "getAttribute('data-escopo')" in t
    assert "0 de {{N_MATADORES}} dominados" in t
    assert "querySelectorAll('.checklist li')" in t
    # o montar.py e os testes dele contam estas marcas no documento montado: o template não pode tê-las
    script = re.search(r"<script>(.*?)</script>", t, re.S).group(1)
    assert 'data-escopo="' not in t and 'id="parte-vespera"' not in t and 'class="vgrupo"' not in t
    assert 'id="parte-divergencias"' not in t
    assert "<li" not in script


def test_bloco_simples_segue_contrato(dir_skill):
    b = (dir_skill / "referencia/exemplos/bloco-simples.html").read_text(encoding="utf-8")
    assert b.lstrip().startswith('<h2 id="a2-2"')
    assert "<style" not in b and 'class="neg"' not in b and b.count("<h2") == 1
    assert b.count('data-q="E13"') == 1 and b.count('class="porque"') == 1
    assert b.count('<div class="matadores">') == 1 and b.count('class="tabela-scroll"') >= 1


def test_bloco_referencia_tem_o_markup_que_as_checagens_procuram(dir_skill):
    b = (dir_skill / "referencia/exemplos/bloco-referencia.html").read_text(encoding="utf-8")
    assert "ambos por autotutela." in b and b.count("<h2") == 1
    assert re.search(r'<div class="tabela-scroll">\s*<table class="tab tab-comp">', b)
    assert re.search(r'<div class="tabela-scroll">\s*<table class="tab tab-exp">', b)
    assert re.search(r'<s class="trocado">[^<]*</s> <span class="certo">\(', b)
    assert '<h4 class="fechar">' in b and '<span class="chip erro">Armadilha</span>' in b


def test_exemplos_json_coerentes(dir_skill):
    pasta = dir_skill / "referencia/exemplos"
    config = json.loads((pasta / "config-exemplo.json").read_text(encoding="utf-8"))
    plano = json.loads((pasta / "plano-exemplo.json").read_text(encoding="utf-8"))
    questoes = json.loads((pasta / "questoes-exemplo.json").read_text(encoding="utf-8"))
    assert config["tipo"] == "erradas" and config["doc_id"] == plano["doc_id"]
    assert set(config) == {"tipo", "titulo", "subtitulo", "disciplina", "marca_sub", "doc_id"}
    assert [d["cor"] for d in plano["disciplinas"]] == [1]
    assuntos = [a for d in plano["disciplinas"] for t in d["temas"] for a in t["assuntos"]]
    assert [(a["id"], a["peso"], a["itens"], a["questoes"]) for a in assuntos] == [
        ("a2-1", 3, 3, ["E2", "E3", "E4"]), ("a2-2", 1, 1, ["E13"])]
    assert questoes["export"]["n"] == len(questoes["questoes"]) == 4
    assert [q["id"] for q in questoes["questoes"]] == ["E2", "E3", "E4", "E13"]
