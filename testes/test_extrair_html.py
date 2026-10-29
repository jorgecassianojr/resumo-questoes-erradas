"""Testes da leitura de exports HTML (legado e atual) por `extrair_tec`."""
import base64
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

import extrair_tec
from extrair_tec import extrair_arquivo, preparar, texto_limpo


# --- amostras reais -------------------------------------------------------

def test_legado_14_questoes(amostra_legado):
    r = extrair_arquivo(amostra_legado)
    assert r["formato_export"] == "html-legado" and r["tipo"] == "erradas"   # "Erradas" no nome
    assert r["titulo"].startswith("Revisão Erradas Direito Administrativo 01")
    assert len(r["questoes"]) == 14 and all(q["formato"] == "CE" for q in r["questoes"])


def test_legado_q1(amostra_legado):
    q1 = extrair_arquivo(amostra_legado)["questoes"][0]
    assert (q1["tec_id"], q1["numero"], q1["gabarito"]) == ("3075566", "Q1", "C")
    assert q1["disciplina"] == "Direito Administrativo (Doutrina e Leis Federais)"
    assert q1["assunto_tec"] == "Princípios Expressos, Explícitos ou Constitucionais"
    assert q1["resposta_aluno"] == "E" and q1["resposta_origem"] == "inferida"
    assert q1["enunciado"].startswith("Relativamente aos poderes e aos princípios da administração pública, julgue o item a seguir.\n\nA publicação dos atos administrativos é insuficiente")


def test_legado_comentario_preserva_paragrafos(amostra_legado):
    q13 = extrair_arquivo(amostra_legado)["questoes"][12]
    assert re.search(r"(^|\n)Art\. 54\. O direito da Administração de anular", q13["comentario"])
    assert "§ 1º No caso de efeitos patrimoniais contínuos, o prazo de decadência contar-se-á da percepção do primeiro pagamento." in q13["comentario"]
    assert q13["imagens_remotas"] is True


def test_html_atual_erradas_ti(ti):
    r = extrair_arquivo(ti["erradas_html"])
    assert r["formato_export"] == "html-atual" and r["escopo"] == "filtrado" and r["tipo"] == "erradas"
    qs = r["questoes"]
    assert [q["tec_id"] for q in qs] == ["1510075","3373824","3077533","1908489","1970671","1392936","389820","2780344"]
    q1 = qs[0]
    assert q1["disciplina"] == "TI - Desenvolvimento de Sistemas" and q1["assunto_tec"] == "Arquitetura em Camadas"
    assert q1["gabarito"] == "C" and q1["resposta_aluno"] == "E" and q1["resposta_origem"] == "etiqueta"
    assert [a["aluno"] for a in q1["alternativas"]] == [None, "errou"]
    assert qs[2]["comentario"] == ""                                     # Q3 sem comentário
    assert [q["numero"] for q in qs if q["imagens_remotas"]] == ["Q2", "Q4", "Q8"]
    assert "~~registro central~~" in qs[3]["comentario"]                 # riscado do professor preservado


def test_html_atual_duvidas_ti(ti):
    r = extrair_arquivo(ti["duvidas_html"])
    assert r["tipo"] == "duvidas" and len(r["questoes"]) == 5
    assert all(q["resposta_aluno"] is None for q in r["questoes"])


def test_arquivo_sem_questoes_falha(tmp_path):
    f = tmp_path / "x.html"; f.write_text("<html><body>nada</body></html>", encoding="utf-8")
    with pytest.raises(ValueError, match="nenhuma questão"):
        extrair_arquivo(f)


# --- texto_limpo ----------------------------------------------------------

def test_texto_limpo_blocos_linhas_e_riscado():
    html = (
        "<p>A&nbsp;&amp; B</p>\n&nbsp;\n<p>C<br>D</p>"
        "<ul><li>x</li><li>y</li></ul><p><s>velho</s> novo</p>"
    )
    assert texto_limpo(html) == "A & B\n\nC\nD\n\nx\ny\n\n~~velho~~ novo"


def test_texto_limpo_ignora_paragrafos_vazios_e_colapsa_espacos():
    assert texto_limpo("<p>um   \n dois</p><p>&nbsp;</p><p>tr&ecirc;s</p>") == "um dois\n\ntrês"


def test_texto_limpo_riscado_mantem_espaco_fora_das_marcas():
    assert texto_limpo("<p>a <del>velho </del>b</p>") == "a ~~velho~~ b"


def test_texto_limpo_pre_mantem_quebras_e_recuo():
    html = "<p>antes</p><pre>def f(x):\n    if x:\n\n        return 1\n</pre><p>depois</p>"
    assert texto_limpo(html) == "antes\n\ndef f(x):\n    if x:\n\n        return 1\n\ndepois"


def test_texto_limpo_pre_com_marcacao_interna_entidades_e_recuo_na_primeira_linha():
    html = '<pre class="java"><code>  if (a &lt; b) {\n\tx&nbsp;= 1;\n  }</code></pre>'
    assert texto_limpo(html) == "  if (a < b) {\n    x = 1;\n  }"


def test_texto_limpo_pre_so_afeta_o_proprio_bloco():
    assert texto_limpo("<p>um   dois</p><pre>a  b</pre><p>três   quatro</p>") == "um dois\n\na  b\n\ntrês quatro"


def test_fonte_do_extrator_nao_tem_caracteres_invisiveis():
    # Sentinelas e zero-width são escritos como escapes (\uXXXX), nunca como o caractere literal.
    fonte = Path(extrair_tec.__file__).read_text(encoding="utf-8")
    assert re.findall("[\ue000-\uf8ff\u200b\ufeff]", fonte) == []


# --- tipo do arquivo (design §4.2) e resposta inferida ---------------------

def _alt(letra, texto, correta, etiqueta=""):
    # como em html.js: na correta, a etiqueta do aluno ganha também ec-tag-aluno-acerto
    classe = "ec-tag-aluno ec-tag-aluno-acerto" if correta else "ec-tag-aluno"
    tag = f' <span class="{classe}">{etiqueta}</span>' if etiqueta else ""
    return (
        f'<li class="{"correcao" if correta else "erro"}"><label>'
        f'<span class="questao-enunciado-alternativa-opcao"><label>{letra}</label></span>'
        f'<div class="questao-enunciado-alternativa-texto">{texto}{tag}</div></label></li>'
    )


def _html(gabarito="C", etiqueta="", escopo_frase="", info="", atual=False, etiqueta_correta=""):
    errada = "E" if gabarito == "C" else "C"
    nome = {"C": "Certo", "E": "Errado"}
    alts = _alt(gabarito, nome[gabarito], True, etiqueta_correta) + _alt(errada, nome[errada], False, etiqueta)
    marca_atual = '<main class="ec-folha"></main>' if atual else ""
    return (
        f"<html><body>{marca_atual}<header class='ec-doc-cabecalho'><h1>Caderno</h1>"
        f"{escopo_frase}<div class='ec-doc-info'>{info}</div></header>"
        '<div class="questao"><div class="ec-questao-cabecalho"><span class="ec-questao-numero">Q1</span>'
        ' • <a class="ec-questao-link" href="x">#10</a> • Disciplina • Assunto</div>'
        '<article><div class="questao-enunciado-texto"><p>Afirmação.</p></div>'
        f'<ul class="questao-enunciado-alternativas">{alts}</ul></article></div></body></html>'
    )


def _ler(tmp_path, nome, html):
    f = tmp_path / nome
    f.write_text(html, encoding="utf-8")
    return extrair_arquivo(f)


FRASE_ERROS = '<p class="ec-doc-escopo">Todas as questões contidas nesse arquivo o aluno errou e precisa aprender os assuntos.</p>'


def test_tipo_frase_de_escopo_vence_o_nome(tmp_path):
    r = _ler(tmp_path, "Revisão Dúvidas x.html", _html(escopo_frase=FRASE_ERROS, atual=True))
    assert (r["escopo"], r["tipo"]) == ("erros", "erradas")


def test_tipo_escopo_do_info_vence_o_nome(tmp_path):
    r = _ler(tmp_path, "Revisão Erradas x.html", _html(info="1 questão(ões) • escopo: duvidas • exportado em 2026-10-24"))
    assert (r["escopo"], r["tipo"]) == ("duvidas", "duvidas")


def test_tipo_pelo_nome_ignora_acento_e_caixa(tmp_path):
    r = _ler(tmp_path, "REVISAO_DUVIDAS_x.html", _html(info="escopo: filtrado"))
    assert (r["escopo"], r["tipo"]) == ("filtrado", "duvidas")


def test_tipo_pelo_titulo_quando_o_nome_nao_diz(tmp_path):
    html = _html().replace("<h1>Caderno</h1>", "<h1>Meus erros de março</h1>")
    assert _ler(tmp_path, "x.html", html)["tipo"] == "erradas"


def test_tipo_pela_etiqueta_do_aluno(tmp_path):
    r = _ler(tmp_path, "x.html", _html(etiqueta="sua resposta — errou", atual=True))
    assert r["tipo"] == "erradas"
    assert r["questoes"][0]["resposta_origem"] == "etiqueta"


ACERTOU_DUVIDA = "sua resposta — acertou, mas ficou em dúvida entre as outras"


def test_acerto_com_duvida_na_correta_e_a_resposta_do_aluno(tmp_path):
    frase = '<p class="ec-doc-escopo">Todas as questões contidas nesse arquivo o aluno acertou, mas ficou em dúvida.</p>'
    r = _ler(tmp_path, "x.html", _html(escopo_frase=frase, etiqueta_correta=ACERTOU_DUVIDA, atual=True))
    q = r["questoes"][0]
    assert r["tipo"] == "duvidas" and [a["aluno"] for a in q["alternativas"]] == ["acertou_duvida", None]
    assert [a["texto"] for a in q["alternativas"]] == ["Certo", "Errado"]
    assert (q["resposta_aluno"], q["resposta_origem"]) == ("C", "etiqueta")


def test_tipo_pelas_etiquetas_conta_so_as_de_erro(tmp_path):
    # sem escopo e sem pista no nome, o acerto com dúvida não faz o arquivo virar "erradas"
    assert _ler(tmp_path, "x.html", _html(etiqueta_correta=ACERTOU_DUVIDA, atual=True))["tipo"] is None
    com_erro_antigo = _html(etiqueta_correta=ACERTOU_DUVIDA, etiqueta="você já errou esta (depois acertou)", atual=True)
    assert _ler(tmp_path, "y.html", com_erro_antigo)["tipo"] is None


def test_escopo_do_info_com_filtro_da_extensao_atual(tmp_path):
    info = ("1 questão(ões) exportada(s) de 1 • escopo: erros • filtro: manual (o próprio aluno separou as questões)"
            " • 1 comentário(s) • exportado em 2026-10-24")
    r = _ler(tmp_path, "Caderno - Dúvidas.html", _html(info=info, atual=True))
    assert (r["escopo"], r["tipo"]) == ("erros", "erradas")


def test_tipo_sem_pista_fica_indefinido_e_nao_infere_resposta(tmp_path):
    r = _ler(tmp_path, "x.html", _html())
    assert r["tipo"] is None
    assert r["questoes"][0]["resposta_aluno"] is None and r["questoes"][0]["resposta_origem"] is None


def test_resposta_inferida_so_em_erradas_do_legado(tmp_path):
    legado_erradas = _ler(tmp_path, "Erradas.html", _html(gabarito="E"))
    assert legado_erradas["questoes"][0]["resposta_aluno"] == "C"
    legado_duvidas = _ler(tmp_path, "Dúvidas.html", _html(gabarito="E"))
    assert legado_duvidas["questoes"][0]["resposta_aluno"] is None
    atual_erradas = _ler(tmp_path, "Erradas_atual.html", _html(gabarito="E", atual=True))
    assert atual_erradas["questoes"][0]["resposta_aluno"] is None


def test_etiqueta_desconhecida_falha_com_mensagem_clara(tmp_path):
    with pytest.raises(ValueError, match="etiqueta do aluno desconhecida"):
        _ler(tmp_path, "x.html", _html(etiqueta="marcação nova", atual=True))


# --- imagens embutidas (data:) ----------------------------------------------

PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")
SCRIPT = Path(__file__).resolve().parent.parent / "skill" / "scripts" / "extrair_tec.py"


def _html_com_imagens(*srcs):
    imagens = "".join(f'<img src="{s}" alt="figura">' for s in srcs)
    return _html(atual=True).replace("<p>Afirmação.</p>", f"<p>Afirmação.</p><p>{imagens}</p>")


def test_imagem_embutida_vira_arquivo_local_pela_cli(tmp_path):
    uri = "data:image/png;base64," + base64.b64encode(PNG_1X1).decode()
    export = tmp_path / "Revisão Erradas x.html"
    export.write_text(_html_com_imagens(uri, uri, "https://ex.com/remota.png"), encoding="utf-8")
    trabalho = tmp_path / "trabalho"
    trabalho.mkdir()
    p = subprocess.run([sys.executable, str(SCRIPT), str(trabalho / "questoes.json"), str(export)],
                       capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stderr
    texto = (trabalho / "questoes.json").read_text(encoding="utf-8")
    assert "base64" not in texto  # o JSON leva o caminho, nunca a imagem
    q = json.loads(texto)["questoes"][0]
    assert q["imagens_locais"] == ["entrada/imagens/E1-1.png"]  # a mesma imagem duas vezes: um arquivo
    assert (trabalho / "entrada" / "imagens" / "E1-1.png").read_bytes() == PNG_1X1
    assert q["imagens"] == ["https://ex.com/remota.png"] and q["imagens_remotas"] is True
    assert "imagens_embutidas" not in q


@pytest.mark.parametrize("uri,arquivo,conteudo", [
    ("data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8jpeg").decode(), "E1-1.jpg", b"\xff\xd8jpeg"),
    ("data:image/gif;base64,R0lGODlh", "E1-1.gif", base64.b64decode("R0lGODlh")),
    ("data:image/svg+xml,%3Csvg%20xmlns%3D%22x%22%2F%3E", "E1-1.svg", b'<svg xmlns="x"/>'),
])
def test_tipos_de_imagem_embutida(tmp_path, uri, arquivo, conteudo):
    export = tmp_path / "Erradas.html"
    export.write_text(_html_com_imagens(uri), encoding="utf-8")
    q = preparar(export, dir_trabalho=tmp_path)["questoes"][0]
    assert q["imagens_locais"] == [f"entrada/imagens/{arquivo}"] and q["imagens_remotas"] is False
    assert (tmp_path / "entrada" / "imagens" / arquivo).read_bytes() == conteudo


def test_imagem_do_arquivo_continua_a_numeracao_das_embutidas(tmp_path):
    origem = tmp_path / "Q1-comentario-1.png"
    origem.write_bytes(PNG_1X1)
    questao = {"id": "E1", "imagens_embutidas": ["data:image/png;base64," + base64.b64encode(b"embutida").decode()],
               "imagens_arquivo": [str(origem)]}
    r = extrair_tec._trocar_embutidas(questao, tmp_path / "t")
    assert r["imagens_locais"] == ["entrada/imagens/E1-1.png", "entrada/imagens/E1-2.png"]
    assert (tmp_path / "t" / "entrada" / "imagens" / "E1-2.png").read_bytes() == PNG_1X1
    assert "imagens_embutidas" not in r and "imagens_arquivo" not in r


def test_amostra_sintetica_html_traz_a_imagem_embutida(sinteticas, tmp_path):
    r = preparar(sinteticas / "Revisão Erradas Sintética (Erros).html", dir_trabalho=tmp_path)
    assert [q["imagens_locais"] for q in r["questoes"]] == [["entrada/imagens/E1-1.png"], [], []]
    assert (tmp_path / "entrada" / "imagens" / "E1-1.png").read_bytes() == PNG_1X1


# --- schema 2: ficha de dados por questão (dl.ec-ficha, design §4.1.1) ----------------

FICHA_HTML = {
    "id_questao": "10",
    "link": '<a class="ec-ficha-link" href="https://www.tecconcursos.com.br/questoes/10" target="_blank">'
            "https://www.tecconcursos.com.br/questoes/10</a>",
    "tipo": "Certo/Errado",
    "materia": "Disciplina",
    "assunto": "Disciplina › Tema › Assunto",
    "gabarito": "Certo",
    "sua_resposta": "Errado (errou)",
    "historico": '3 erros, 1 acerto; última resolução em 23/10/2026 — <span class="ec-ficha-alerta">'
                 "⚠ errou 2 vezes ou mais</span>",
    "comentario": '<span class="ec-ficha-aviso">possivelmente incompleto</span>',
}
COMENTARIO_INCOMPLETO = (
    '<div class="ec-comentario"><div class="ec-comentario-titulo">💬 Comentário do professor</div>'
    '<div class="questao-enunciado-texto"><p>Vejamos: Por</p></div>'
    '<div class="ec-comentario-incompleto">⚠ Comentário possivelmente incompleto: o texto do TEC termina em '
    "“Vejamos: Por”, sem pontuação final.</div></div>"
)


def _html_v2(ficha=FICHA_HTML, schema="2", comentario=COMENTARIO_INCOMPLETO):
    """O HTML atual com a `<meta>` do schema e a ficha logo depois do cabeçalho da questão (html.js)."""
    itens = "".join(f'<dt>{c}</dt><dd data-campo="{c}">{v}</dd>' for c, v in ficha.items())
    html = _html(etiqueta="sua resposta — errou", atual=True, escopo_frase=FRASE_ERROS)
    html = html.replace("<html>", f'<html><head><meta name="tec-export-schema" content="{schema}"></head>')
    html = html.replace("Assunto</div>", f'Assunto</div><dl class="ec-ficha">{itens}</dl>')
    return html.replace("</ul></article>", f"</ul>{comentario}</article>")


def test_html_v2_ficha_lida_pelo_data_campo(tmp_path):
    q = _ler(tmp_path, "x.html", _html_v2())["questoes"][0]
    assert q["resposta_ultima"] == "Errado (errou)"
    assert q["historico"] == {"erros": 3, "acertos": 1, "ultima_resolucao": "23/10/2026", "reincidente": True}
    assert q["assunto_caminho"] == "Disciplina › Tema › Assunto" and q["comentario_situacao"] == "possivelmente incompleto"
    # o que já existia não muda: vem do cabeçalho, das etiquetas e do corpo
    assert (q["tec_id"], q["disciplina"], q["assunto_tec"], q["gabarito"], q["resposta_aluno"]) == (
        "10", "Disciplina", "Assunto", "C", "E")
    assert q["comentario"] == "Vejamos: Por"  # sem o aviso âmbar do exportador


def test_html_v2_nao_disponivel_e_ausente(tmp_path):
    ficha = {**FICHA_HTML, "assunto": "não disponível", "historico": "não disponível", "sua_resposta": "em branco",
             "comentario": "não tem"}
    q = _ler(tmp_path, "x.html", _html_v2(ficha, comentario=""))["questoes"][0]
    assert (q["assunto_caminho"], q["historico"], q["resposta_ultima"], q["comentario_situacao"]) == (
        None, None, "em branco", "não tem")


def test_html_sem_a_meta_do_schema_ignora_a_ficha(tmp_path):
    html = _html_v2().replace('<meta name="tec-export-schema" content="2">', "")
    q = _ler(tmp_path, "x.html", html)["questoes"][0]
    assert {c: q[c] for c in ("resposta_ultima", "historico", "assunto_caminho", "comentario_situacao")} == {
        "resposta_ultima": None, "historico": None, "assunto_caminho": None, "comentario_situacao": None}


def test_html_schema_3_falha_com_mensagem_clara(tmp_path):
    with pytest.raises(ValueError, match=r"tec-export-schema 3 não suportado.*atualize extrair_tec.py"):
        _ler(tmp_path, "x.html", _html_v2(schema="3"))


# --- export parcial (completude) ----------------------------------------------

def test_export_html_parcial_e_com_falhas(tmp_path):
    info = "3 questão(ões) exportada(s) de 40 • escopo: erros • exportado em 2026-10-24"
    html = _html(info=info, atual=True).replace(
        "</header>", '<div class="ec-doc-aviso">⚠ 2 questão(ões) falharam e não foram incluídas. '
                     '1 imagem(ns) não puderam ser incorporadas; o arquivo manteve os links originais.</div></header>')
    html = html.replace("<h1>Caderno</h1>", "<h1>Caderno - Erradas - Filtro manual - parcial 3 de 40</h1>")
    f = tmp_path / "Caderno - Erradas - Filtro manual - parcial 3 de 40.html"
    f.write_text(html, encoding="utf-8")
    export = preparar(f)["export"]
    assert (export["questoes_no_caderno"], export["questoes_com_falha"], export["exportacao_interrompida"]) == (40, 2, True)


def test_export_html_completo(ti):
    export = preparar(ti["erradas_html"])["export"]
    # o HTML não diz se a exportação foi interrompida: só o nome "… - parcial N de M" diz
    assert (export["questoes_no_caderno"], export["questoes_com_falha"], export["exportacao_interrompida"]) == (8, 0, None)


def test_extensao_nao_suportada_falha(tmp_path):
    f = tmp_path / "x.pdf"; f.write_bytes(b"%PDF")
    with pytest.raises(ValueError, match="formato de arquivo não suportado"):
        extrair_arquivo(f)
