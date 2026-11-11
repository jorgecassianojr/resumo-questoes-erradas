"""Testes da leitura de exports Markdown, de `preparar` e da linha de comando de `extrair_tec`."""
import base64
import json
import subprocess
import sys
from pathlib import Path

import pytest

from extrair_tec import TipoIndefinido, extrair_arquivo, preparar

SCRIPT = Path(__file__).resolve().parent.parent / "skill" / "scripts" / "extrair_tec.py"

CAMPOS = ["tec_id", "numero", "disciplina", "assunto_tec", "formato", "gabarito", "resposta_aluno", "imagens_remotas"]
# Lidos da ficha do schema 2 (design §4.1.2); None nos exports sem ficha.
CAMPOS_DA_FICHA = ["resposta_ultima", "historico", "assunto_caminho", "comentario_situacao"]


# --- amostras reais e sintéticas -------------------------------------------

def test_md_erradas_ti(ti):
    r = extrair_arquivo(ti["erradas_md"])
    assert r["formato_export"] == "markdown" and r["escopo"] == "filtrado" and r["tipo"] == "erradas"
    q = r["questoes"]
    assert len(q) == 8 and q[0]["assunto_tec"] == "Arquitetura em Camadas"
    assert q[1]["resposta_aluno"] == "C" and q[2]["comentario"] == ""
    assert q[1]["imagens"] and q[1]["imagens"][0].startswith("https://")


@pytest.mark.parametrize("par", [("erradas_md", "erradas_html"), ("duvidas_md", "duvidas_html")])
def test_md_e_html_equivalentes_ti(ti, par):
    a, b = (extrair_arquivo(ti[k])["questoes"] for k in par)
    assert [[x[c] for c in CAMPOS] for x in a] == [[y[c] for c in CAMPOS] for y in b]
    assert [bool(x["comentario"]) for x in a] == [bool(y["comentario"]) for y in b]


def test_md_schema_desconhecido(tmp_path, ti):
    f = tmp_path / "x.md"
    f.write_text(ti["erradas_md"].read_text(encoding="utf-8").replace("schema_version: 1", "schema_version: 3", 1), encoding="utf-8")
    with pytest.raises(ValueError, match="schema_version"):
        extrair_arquivo(f)


@pytest.mark.parametrize("ext", ["md", "html"])
def test_sinteticas_erros(sintetica, ext):
    qs = {q["tec_id"]: q for q in extrair_arquivo(sintetica("Revisão Erradas Sintética (Erros)", ext))["questoes"]}
    assert qs["9000001"]["formato"] == "ME" and qs["9000001"]["gabarito"] == "C" and qs["9000001"]["resposta_aluno"] == "E"
    # desde 2026-10-25 a extensão exporta só o gabarito e o erro mais recente, sem "você também já marcou"
    assert len(qs["9000001"]["alternativas"]) == 2
    assert {a["letra"]: a["aluno"] for a in qs["9000002"]["alternativas"] if a["aluno"]} == {"A": "errou"}
    # errou e depois acertou com dúvida: a correta leva o acerto, mas nas erradas a resposta é o erro
    assert {a["letra"]: a["aluno"] for a in qs["9000003"]["alternativas"]} == {"C": "errou_depois_acertou", "E": "acertou_duvida"}
    assert qs["9000003"]["resposta_aluno"] == "C"


@pytest.mark.parametrize("ext", ["md", "html"])
def test_sinteticas_erros_tipo_e_escopo(sintetica, ext):
    r = extrair_arquivo(sintetica("Revisão Erradas Sintética (Erros)", ext))
    assert r["tipo"] == "erradas" and r["escopo"] == "erros" and len(r["questoes"]) == 3
    assert [q["numero"] for q in r["questoes"]] == ["Q1", "Q2", "Q3"]


@pytest.mark.parametrize("ext", ["md", "html"])
def test_sinteticas_duvidas(sintetica, ext):
    r = extrair_arquivo(sintetica("Revisão Dúvidas Sintética (Dúvidas)", ext))
    assert r["tipo"] == "duvidas" and r["escopo"] == "duvidas"
    qs = {q["tec_id"]: q for q in r["questoes"]}
    respondida, em_branco = qs["9000004"], qs["9000005"]
    # a favorita respondida: a correta leva "sua resposta — acertou, mas ficou em dúvida entre as outras"
    assert respondida["comentario"] == ""
    assert [a["aluno"] for a in respondida["alternativas"]] == ["acertou_duvida", None]
    assert (respondida["resposta_aluno"], respondida["resposta_origem"]) == ("C", "etiqueta")
    # a favorita ainda em branco: nenhuma etiqueta
    assert all(a["aluno"] is None for a in em_branco["alternativas"]) and em_branco["resposta_aluno"] is None


@pytest.mark.parametrize("ext", ["md", "html"])
def test_sinteticas_ficha_historico_e_imagem_salva(sintetica, ext, tmp_path):
    erradas = {q["tec_id"]: q for q in preparar(sintetica("Revisão Erradas Sintética (Erros)", ext), dir_trabalho=tmp_path)["questoes"]}
    me1, me2 = erradas["9000001"], erradas["9000002"]
    assert me1["historico"] == {"erros": 2, "acertos": 1, "ultima_resolucao": "23/10/2026", "reincidente": True}
    assert me1["assunto_caminho"] == "Direito Administrativo › Licitações e Contratos › Licitações: Modalidades"
    assert (me1["resposta_ultima"], me1["comentario_situacao"]) == ("E (errou)", "possivelmente incompleto")
    assert me1["imagens_locais"] == ["entrada/imagens/E1-1.png"] and me1["imagens"] == []
    assert (tmp_path / "entrada" / "imagens" / "E1-1.png").read_bytes() == PNG_1X1
    # sem caminho no índice a ficha cai em matéria › assunto; 1 erro e nenhum acerto não é reincidente
    assert me2["assunto_caminho"] == "Direito Administrativo › Improbidade Administrativa: Prescrição"
    assert me2["historico"] == {"erros": 1, "acertos": 0, "ultima_resolucao": "20/10/2026", "reincidente": False}
    duvidas = preparar(sintetica("Revisão Dúvidas Sintética (Dúvidas)", ext))["questoes"]
    assert [q["comentario_situacao"] for q in duvidas] == ["não tem", "sim"]
    assert duvidas[1]["historico"] == {"erros": 0, "acertos": 0, "ultima_resolucao": None, "reincidente": False}


def test_sinteticas_md_e_html_equivalentes(sintetica):
    # As imagens diferem de propósito: o HTML as embute (data:), o Markdown as salva ao lado do arquivo.
    sem_imagem = [c for c in CAMPOS if c != "imagens_remotas"] + CAMPOS_DA_FICHA
    for nome in ("Revisão Erradas Sintética (Erros)", "Revisão Dúvidas Sintética (Dúvidas)"):
        a, b = (extrair_arquivo(sintetica(nome, ext))["questoes"] for ext in ("md", "html"))
        assert [[x[c] for c in sem_imagem] for x in a] == [[y[c] for c in sem_imagem] for y in b]
        assert [x["alternativas"] for x in a] == [y["alternativas"] for y in b]
        assert [bool(x["comentario"]) for x in a] == [bool(y["comentario"]) for y in b]
        assert [bool(x["imagens_arquivo"]) for x in a] == [bool(y["imagens_embutidas"]) for y in b]


# --- gramática do Markdown (design 4.1.2) com documentos mínimos ------------

def _md(corpo, frontmatter='schema_version: 1\ntitulo: "Caderno"\nescopo: "filtrado"'):
    return f"---\n{frontmatter}\n---\n\n# Caderno\n\n## Resumo operacional\n\nTexto de abertura.\n\n{corpo}"


def _questao(alternativas, enunciado="Afirmação.", comentario=None, cabecalho="Direito › Tema A › Tema B", gabarito="**C**"):
    com = f"\n\n### Comentário do professor\n\n{comentario}" if comentario is not None else ""
    return (
        f"## Questão 1 — {cabecalho}\n\n"
        f"A Questão 1, de {cabecalho}, tem gabarito {gabarito} e corresponde a [#10](https://www.tecconcursos.com.br/questoes/10) no TEC Concursos.\n\n"
        f"### Enunciado\n\n{enunciado}\n\n### Alternativas\n\n{alternativas}{com}\n"
    )


def _ler_md(tmp_path, texto):
    f = tmp_path / "x.md"
    f.write_text(texto, encoding="utf-8")
    return extrair_arquivo(f)


def test_md_cabecalho_assunto_com_varios_niveis(tmp_path):
    alts = "- **C)** Certo (gabarito correto ✓)\n- **E)** Errado (gabarito incorreto ✗)"
    q = _ler_md(tmp_path, _md(_questao(alts)))["questoes"][0]
    assert (q["numero"], q["tec_id"], q["disciplina"], q["assunto_tec"]) == ("Q1", "10", "Direito", "Tema A › Tema B")


def test_md_etiqueta_e_o_texto_depois_da_marca_do_gabarito(tmp_path):
    # A etiqueta tem " — " dentro (e o texto da alternativa também): vale tudo depois da marca.
    alts = (
        "- **A)** 5 anos — contados do fato (gabarito incorreto ✗) — sua resposta neste caderno — errou\n"
        "- **B)** 8 anos (gabarito correto ✓)"
    )
    q = _ler_md(tmp_path, _md(_questao(alts, gabarito="**B**")))["questoes"][0]
    a, b = q["alternativas"]
    assert a["texto"] == "5 anos — contados do fato" and a["aluno"] == "errou_neste_caderno" and not a["correta"]
    assert b["aluno"] is None and b["correta"] and q["gabarito"] == "B" and q["resposta_aluno"] == "A"


def test_md_alternativa_de_varias_linhas(tmp_path):
    alts = (
        "- **A)** primeira linha\n  segunda linha\n\n  outro parágrafo (gabarito incorreto ✗) — você também já marcou\n"
        "- **B)** curta (gabarito correto ✓)"
    )
    a = _ler_md(tmp_path, _md(_questao(alts, gabarito="**B**")))["questoes"][0]["alternativas"][0]
    assert a["texto"] == "primeira linha\nsegunda linha\n\noutro parágrafo" and a["aluno"] == "tambem_marcou"


ACERTOU_DUVIDA = "sua resposta — acertou, mas ficou em dúvida entre as outras"
FM_DUVIDAS = 'schema_version: 1\ntitulo: "Caderno"\nescopo: "duvidas"'


def test_md_acerto_com_duvida_na_correta_e_a_resposta_do_aluno(tmp_path):
    alts = f"- **C)** Certo (gabarito correto ✓) — {ACERTOU_DUVIDA}\n- **E)** Errado (gabarito incorreto ✗)"
    q = _ler_md(tmp_path, _md(_questao(alts), FM_DUVIDAS))["questoes"][0]
    assert [(a["letra"], a["texto"], a["correta"], a["aluno"]) for a in q["alternativas"]] == [
        ("C", "Certo", True, "acertou_duvida"), ("E", "Errado", False, None)]
    assert (q["resposta_aluno"], q["resposta_origem"]) == ("C", "etiqueta")


def test_md_acerto_com_duvida_vence_o_erro_antigo(tmp_path):
    # a última resolução foi o acerto; o erro do histórico é anterior
    alts = (f"- **C)** Certo (gabarito correto ✓) — {ACERTOU_DUVIDA}\n"
            "- **E)** Errado (gabarito incorreto ✗) — você já errou esta (depois acertou)")
    q = _ler_md(tmp_path, _md(_questao(alts), FM_DUVIDAS))["questoes"][0]
    assert q["resposta_aluno"] == "C"


def test_md_nas_erradas_o_erro_vence_o_acerto_com_duvida(tmp_path):
    # desde 2026-10-25 a extensão marca o acerto com dúvida em qualquer arquivo: nas erradas vale o erro
    alts = (f"- **C)** Certo (gabarito correto ✓) — {ACERTOU_DUVIDA}\n"
            "- **E)** Errado (gabarito incorreto ✗) — você já errou esta (depois acertou)")
    fm = 'schema_version: 1\ntitulo: "Caderno"\nescopo: "erros"'
    q = _ler_md(tmp_path, _md(_questao(alts), fm))["questoes"][0]
    assert (q["resposta_aluno"], q["resposta_origem"]) == ("E", "etiqueta")


def test_md_tipo_pelas_etiquetas_conta_so_as_de_erro(tmp_path):
    # sem escopo e sem pista no nome: dúvidas respondidas (só acerto com dúvida) não viram "erradas"
    fm = 'schema_version: 1\ntitulo: "Caderno"\nescopo: "filtrado"'
    acerto = f"- **C)** Certo (gabarito correto ✓) — {ACERTOU_DUVIDA}\n- **E)** Errado (gabarito incorreto ✗)"
    assert _ler_md(tmp_path, _md(_questao(acerto), fm))["tipo"] is None
    erro = "- **C)** Certo (gabarito correto ✓)\n- **E)** Errado (gabarito incorreto ✗) — sua resposta — errou"
    assert _ler_md(tmp_path, _md(_questao(erro), fm))["tipo"] == "erradas"


def test_md_etiqueta_desconhecida_falha_com_mensagem_clara(tmp_path):
    alts = "- **C)** Certo (gabarito correto ✓)\n- **E)** Errado (gabarito incorreto ✗) — marcação nova"
    with pytest.raises(ValueError, match="etiqueta do aluno desconhecida"):
        _ler_md(tmp_path, _md(_questao(alts)))


def test_md_sem_marcas_de_gabarito_e_sem_alternativas(tmp_path):
    sem_tag = _ler_md(tmp_path, _md(_questao("- **A)** um\n- **B)** dois", gabarito="não disponível")))["questoes"][0]
    assert [a["correta"] for a in sem_tag["alternativas"]] == [False, False] and sem_tag["gabarito"] is None
    vazia = _ler_md(tmp_path, _md(_questao("- ⚠ Alternativas/gabarito não disponíveis", enunciado="_(sem enunciado)_")))["questoes"][0]
    assert vazia["alternativas"] == [] and vazia["gabarito"] is None and vazia["enunciado"] == ""


def test_md_avisos_do_exportador_e_imagens(tmp_path):
    enunciado = (
        "Veja a figura [imagem omitida: sem link]\n\n"
        "> ⚠ O enunciado contém imagem(ns) omitida(s) e pode depender delas para ser compreendido."
    )
    link = "https://exemplo.com/a%28b%29.png"
    comentario = (
        "Explicação.\n\n"
        f"[\\[imagem omitida: sem descrição\\]({link})]({link})\n\n"
        "> ⚠ O comentário do professor contém imagem(ns) omitida(s)."
    )
    alts = "- **C)** Certo (gabarito correto ✓)\n- **E)** Errado (gabarito incorreto ✗)\n\n> ⚠ Uma ou mais alternativas contêm imagens omitidas."
    q = _ler_md(tmp_path, _md(_questao(alts, enunciado=enunciado, comentario=comentario)))["questoes"][0]
    assert q["enunciado"] == "Veja a figura [imagem omitida: sem link]"
    assert q["comentario"].startswith("Explicação.") and "⚠" not in q["comentario"]
    assert q["imagens"] == [link] and q["imagens_remotas"] is True
    assert [a["texto"] for a in q["alternativas"]] == ["Certo", "Errado"]


def test_md_imagem_dentro_de_link_usa_o_endereco_da_imagem(tmp_path):
    comentario = (
        "[\\[imagem omitida: figura \\\\\\[2\\\\\\]\\](https://ex.com/c.png)](https://ex.com/outra-pagina)\n\n"
        "Veja [imagem omitida: sem link] e [um link](https://ex.com/so-link)."
    )
    alts = "- **C)** Certo (gabarito correto ✓)\n- **E)** Errado (gabarito incorreto ✗)"
    q = _ler_md(tmp_path, _md(_questao(alts, comentario=comentario)))["questoes"][0]
    assert q["imagens"] == ["https://ex.com/c.png"]


def test_md_imagem_sem_link_nao_e_remota(tmp_path):
    alts = "- **C)** Certo (gabarito correto ✓)\n- **E)** Errado (gabarito incorreto ✗)"
    q = _ler_md(tmp_path, _md(_questao(alts, enunciado="Figura [imagem omitida: sem descrição]")))["questoes"][0]
    assert q["imagens"] == [] and q["imagens_remotas"] is False


def test_md_titulo_e_escopo_vem_do_frontmatter(tmp_path):
    alts = "- **C)** Certo (gabarito correto ✓)\n- **E)** Errado (gabarito incorreto ✗)"
    erros = _ler_md(tmp_path, _md(_questao(alts), 'schema_version: 1\ntitulo: "Meu \\"caderno\\""\nescopo: "erros"'))
    assert (erros["titulo"], erros["escopo"], erros["tipo"]) == ('Meu "caderno"', "erros", "erradas")
    modo = _ler_md(tmp_path, _md(_questao(alts), 'schema_version: 1\ntitulo: "Caderno"\nescopo: "tudo"'))
    assert modo["escopo"] is None and modo["tipo"] is None   # "tudo" é um modo, não um escopo


def test_md_sem_frontmatter_ou_sem_questoes_falha(tmp_path):
    with pytest.raises(ValueError, match="schema_version"):
        _ler_md(tmp_path, "# Só um título\n\n## Questão 1 — x\n")
    with pytest.raises(ValueError, match="nenhuma questão"):
        _ler_md(tmp_path, _md("Sem questões aqui."))


def test_md_lido_com_bom_e_quebras_do_windows(tmp_path):
    alts = "- **C)** Certo (gabarito correto ✓)\n- **E)** Errado (gabarito incorreto ✗)"
    f = tmp_path / "x.md"
    f.write_bytes(("﻿" + _md(_questao(alts)).replace("\n", "\r\n")).encode("utf-8"))
    assert extrair_arquivo(f)["questoes"][0]["gabarito"] == "C"


# --- schema_version 2: ficha de dados por questão (design §4.1.2) -------------

FICHA_Q6 = {
    "id_questao": "3041622",
    "link": "https://www.tecconcursos.com.br/questoes/3041622",
    "tipo": "Certo/Errado",
    "materia": "Economia e Finanças Públicas",
    "assunto": "Economia e Finanças Públicas › Microeconomia › Demanda e Oferta",
    "gabarito": "Errado",
    "sua_resposta": "Certo (errou)",
    "historico": "3 erros, 1 acerto; última resolução em 23/10/2026 — ⚠ errou 2 vezes ou mais",
    "comentario": "possivelmente incompleto",
}
ALTS_CE_ERROU_EM_C = (
    "- **C)** Certo (gabarito incorreto ✗) — sua resposta — errou\n"
    "- **E)** Errado (gabarito correto ✓)"
)
AVISO_INCOMPLETO = "> ⚠ Comentário possivelmente incompleto: o texto do TEC termina em “Por”, sem pontuação final."
FM_V2 = 'schema_version: 2\ntitulo: "Caderno"\nescopo: "erros"'
PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")


def _md_v2(pasta, ficha=FICHA_Q6, alternativas=ALTS_CE_ERROU_EM_C, comentario=None, enunciado="Afirmação.",
           frontmatter=FM_V2, nome="x.md"):
    """Um export Markdown schema 2 mínimo, gravado em `pasta`: a ficha entre o título e `### Enunciado`."""
    linhas = "\n".join(f"- {campo}: {valor}" for campo, valor in ficha.items())
    titulo = f" — {ficha['assunto']}" if ficha.get("assunto", "não disponível") != "não disponível" else ""
    com = f"\n\n### Comentário do professor\n\n{comentario}" if comentario is not None else ""
    corpo = (f"## Questão 6{titulo}\n\n{linhas}\n\n### Enunciado\n\n{enunciado}\n\n"
             f"### Alternativas\n\n{alternativas}{com}\n")
    arquivo = Path(pasta) / nome
    arquivo.write_text(_md(corpo, frontmatter), encoding="utf-8")
    return arquivo


def test_md_v2_ficha_vira_campos_novos_sem_mudar_os_antigos(tmp_path):
    q = extrair_arquivo(_md_v2(tmp_path, comentario=f"Vejamos: Por\n\n{AVISO_INCOMPLETO}"))["questoes"][0]
    assert q["tec_id"] == "3041622" and q["disciplina"] == "Economia e Finanças Públicas"
    assert q["assunto_tec"] == "Demanda e Oferta"  # a folha, como no HTML; não o resto do título
    assert q["assunto_caminho"] == "Economia e Finanças Públicas › Microeconomia › Demanda e Oferta"
    assert q["historico"] == {"erros": 3, "acertos": 1, "ultima_resolucao": "23/10/2026", "reincidente": True}
    assert q["resposta_ultima"] == "Certo (errou)" and q["comentario_situacao"] == "possivelmente incompleto"
    assert q["comentario"] == "Vejamos: Por" and "Comentário possivelmente incompleto" not in q["comentario"]
    assert (q["numero"], q["formato"], q["gabarito"], q["resposta_aluno"], q["resposta_origem"]) == (
        "Q6", "CE", "E", "C", "etiqueta")


def test_md_v2_nas_erradas_resposta_aluno_continua_sendo_o_erro(tmp_path):
    # a ficha traz a ÚLTIMA resolução ("C (acertou)"); resposta_aluno segue vindo das etiquetas: o erro marcado
    alts = (f"- **A)** um (gabarito incorreto ✗)\n- **B)** dois (gabarito incorreto ✗) — você já errou esta (depois acertou)\n"
            f"- **C)** três (gabarito correto ✓) — {ACERTOU_DUVIDA}")
    ficha = {**FICHA_Q6, "tipo": "Múltipla escolha", "gabarito": "C", "sua_resposta": "C (acertou)",
             "historico": "1 erro, 2 acertos; última resolução em 02/03/2026", "comentario": "não tem"}
    q = extrair_arquivo(_md_v2(tmp_path, ficha, alts))["questoes"][0]
    assert (q["resposta_aluno"], q["resposta_origem"], q["resposta_ultima"]) == ("B", "etiqueta", "C (acertou)")
    assert q["historico"] == {"erros": 1, "acertos": 2, "ultima_resolucao": "02/03/2026", "reincidente": False}
    assert q["comentario_situacao"] == "não tem" and q["formato"] == "ME"


@pytest.mark.parametrize("quem", ["erradas_md", "erradas_html", "duvidas_md", "duvidas_html"])
def test_md_v1_e_html_sem_ficha_seguem_lidos_com_campos_novos_none(ti, quem):
    for q in extrair_arquivo(ti[quem])["questoes"]:
        assert {c: q[c] for c in CAMPOS_DA_FICHA} == dict.fromkeys(CAMPOS_DA_FICHA)
        assert q["imagens_arquivo"] == []


def test_html_legado_segue_lido_com_campos_novos_none(amostra_legado):
    q = extrair_arquivo(amostra_legado)["questoes"][0]
    assert {c: q[c] for c in CAMPOS_DA_FICHA} == dict.fromkeys(CAMPOS_DA_FICHA)


def test_md_v2_nao_disponivel_e_ausente_nao_vira_disciplina(tmp_path):
    ficha = {**FICHA_Q6, "materia": "não disponível", "assunto": "não disponível", "sua_resposta": "não disponível",
             "historico": "não disponível", "comentario": "não incluído"}
    q = extrair_arquivo(_md_v2(tmp_path, ficha))["questoes"][0]
    assert (q["disciplina"], q["assunto_tec"], q["assunto_caminho"]) == ("", "", None)
    assert (q["historico"], q["resposta_ultima"], q["comentario_situacao"]) == (None, None, "não incluído")


@pytest.mark.parametrize("historico,esperado", [
    ("nunca resolvida", {"erros": 0, "acertos": 0, "ultima_resolucao": None, "reincidente": False}),
    ("1 erro, 0 acertos; última resolução em 02/03/2026",
     {"erros": 1, "acertos": 0, "ultima_resolucao": "02/03/2026", "reincidente": False}),
    ("2 erros, 1 acerto", {"erros": 2, "acertos": 1, "ultima_resolucao": None, "reincidente": True}),
    ("0 erros, 4 acertos; última resolução em 10/10/2026",
     {"erros": 0, "acertos": 4, "ultima_resolucao": "10/10/2026", "reincidente": False}),
    ("não disponível", None),
])
def test_md_v2_formas_do_historico(tmp_path, historico, esperado):
    q = extrair_arquivo(_md_v2(tmp_path, {**FICHA_Q6, "historico": historico}))["questoes"][0]
    assert q["historico"] == esperado


def test_md_v2_historico_desconhecido_falha_com_mensagem_clara(tmp_path):
    with pytest.raises(ValueError, match="historico.*desconhecido|desconhecido.*historico"):
        extrair_arquivo(_md_v2(tmp_path, {**FICHA_Q6, "historico": "errou várias vezes"}))


def test_md_schema_3_falha_com_mensagem_clara(tmp_path):
    with pytest.raises(ValueError, match=r"schema_version 3 não suportado.*1 ou 2"):
        extrair_arquivo(_md_v2(tmp_path, frontmatter=FM_V2.replace("schema_version: 2", "schema_version: 3")))


def test_md_v2_discursiva_sem_ficha_segue_lida_pela_frase(tmp_path):
    # a extensão não põe ficha nas discursivas; o leitor não as trata, mas o arquivo não pode quebrar
    corpo = ("## Questão 2 — Direito › Tema\n\nA Questão 2 (discursiva), de Direito › Tema, corresponde a "
             "[#77](https://www.tecconcursos.com.br/questoes/77) no TEC Concursos.\n\n### Enunciado\n\nDiscorra.\n")
    f = tmp_path / "d.md"
    f.write_text(_md(corpo, FM_V2), encoding="utf-8")
    q = extrair_arquivo(f)["questoes"][0]
    assert q["tec_id"] == "77" and q["disciplina"] == "Direito" and q["assunto_tec"] == "Tema"
    assert {c: q[c] for c in CAMPOS_DA_FICHA} == dict.fromkeys(CAMPOS_DA_FICHA)


# --- schema 2: imagens salvas ao lado do Markdown (imagens/…) -------------------

def _export_com_imagens(tmp_path, comentario, arquivos=("Q6-comentario-1.png",), enunciado="Afirmação."):
    """`{tmp}/export/x.md` com `imagens/` ao lado, como a extensão grava; devolve o caminho do .md."""
    pasta = tmp_path / "export"
    (pasta / "imagens").mkdir(parents=True)
    for nome in arquivos:
        (pasta / "imagens" / nome).write_bytes(PNG_1X1 + nome.encode())
    return _md_v2(pasta, comentario=comentario, enunciado=enunciado)


def test_md_v2_imagem_local_copiada_para_entrada_imagens(tmp_path):
    comentario = "Veja:\n\n![esquema das modalidades](imagens/Q6-comentario-1.png)\n\nFim."
    export = _export_com_imagens(tmp_path, comentario)
    lida = extrair_arquivo(export)["questoes"][0]
    assert lida["imagens_arquivo"] == [str((export.parent / "imagens" / "Q6-comentario-1.png").resolve())]
    assert lida["imagens"] == [] and lida["imagens_remotas"] is False   # não há URL para baixar
    trabalho = tmp_path / "trabalho"
    q = preparar(export, dir_trabalho=trabalho)["questoes"][0]
    assert q["imagens_locais"] == ["entrada/imagens/E1-1.png"] and "imagens_arquivo" not in q
    assert (trabalho / "entrada" / "imagens" / "E1-1.png").read_bytes() == PNG_1X1 + b"Q6-comentario-1.png"
    assert q["imagens"] == [] and q["imagens_remotas"] is False


def test_md_v2_varias_imagens_locais_a_mesma_so_uma_vez_e_rotulo_com_colchetes(tmp_path):
    enunciado = "![fig \\[2\\]](imagens/Q6-enunciado-1.png)"
    comentario = ("![a](imagens/Q6-comentario-1.png)\n\ntexto ![de novo](imagens/Q6-enunciado-1.png) e "
                  "![b](imagens/Q6-comentario-2.png)")
    export = _export_com_imagens(tmp_path, comentario, ("Q6-enunciado-1.png", "Q6-comentario-1.png", "Q6-comentario-2.png"),
                                 enunciado)
    q = preparar(export, dir_trabalho=tmp_path / "t")["questoes"][0]
    assert q["imagens_locais"] == ["entrada/imagens/E1-1.png", "entrada/imagens/E1-2.png", "entrada/imagens/E1-3.png"]
    conteudos = [(tmp_path / "t" / c).read_bytes() for c in q["imagens_locais"]]
    assert [c[len(PNG_1X1):] for c in conteudos] == [b"Q6-enunciado-1.png", b"Q6-comentario-1.png", b"Q6-comentario-2.png"]


def test_md_v2_imagem_local_faltando_avisa_e_segue(tmp_path, capsys):
    export = _export_com_imagens(
        tmp_path, "![some](imagens/Q6-comentario-1.png)\n\n![existe](imagens/Q6-comentario-2.png)",
        ("Q6-comentario-2.png",))
    q = preparar(export, dir_trabalho=tmp_path / "t")["questoes"][0]
    err = capsys.readouterr().err
    assert err.startswith("AVISO:") and "Q6-comentario-1.png" in err and "Q6" in err and "x.md" in err
    assert q["imagens_locais"] == ["entrada/imagens/E1-1.png"]   # só a que existe; a faltante não vira URL
    assert q["imagens"] == []


def test_md_v2_so_imagens_dentro_de_imagens_ao_lado_do_arquivo(tmp_path, capsys):
    (tmp_path / "segredo.png").write_bytes(b"nao")
    export = _export_com_imagens(
        tmp_path, "![x](imagens/../../segredo.png) ![y](imagens/sub/a.png) ![z](../imagens/a.png)", ())
    assert extrair_arquivo(export)["questoes"][0]["imagens_arquivo"] == []
    assert capsys.readouterr().err == ""   # nem copia, nem avisa: não é uma imagem da extensão


def test_md_v2_imagem_local_nao_atrapalha_a_remota_omitida(tmp_path):
    link = "https://exemplo.com/falhou.png"
    export = _export_com_imagens(
        tmp_path, f"![ok](imagens/Q6-comentario-1.png)\n\n [imagem omitida: falhou]({link})")
    q = extrair_arquivo(export)["questoes"][0]
    assert q["imagens"] == [link] and q["imagens_remotas"] is True and len(q["imagens_arquivo"]) == 1


# --- preparar ---------------------------------------------------------------

def test_preparar_ids_e_tipo(ti):
    r = preparar(ti["duvidas_md"])
    assert r["export"]["tipo"] == "duvidas" and [q["id"] for q in r["questoes"]] == ["D1","D2","D3","D4","D5"]


def test_preparar_export_e_ids_de_erradas(ti):
    r = preparar(ti["erradas_md"])
    assert r["export"] == {
        "arquivo": ti["erradas_md"].name, "titulo": r["export"]["titulo"], "escopo": "filtrado",
        "formato_export": "markdown", "tipo": "erradas", "n": 8,
        "questoes_no_caderno": 8, "questoes_com_falha": 0, "exportacao_interrompida": False,
    }
    assert r["export"]["titulo"].startswith("Revisão Erradas TI - DES 01")
    assert [q["id"] for q in r["questoes"]] == [f"E{i}" for i in range(1, 9)]
    assert r["questoes"][0]["tec_id"] == "1510075"


def test_preparar_leva_ao_export_a_completude_do_frontmatter(tmp_path):
    alts = "- **C)** Certo (gabarito correto ✓)\n- **E)** Errado (gabarito incorreto ✗)"
    fm = ('schema_version: 1\ntitulo: "Caderno - Erradas - Filtro manual - parcial 1 de 40"\nescopo: "erros"\n'
          "questoes_no_caderno: 40\nquestoes_com_falha: 2\nexportacao_interrompida: true")
    f = tmp_path / "Caderno - Erradas - Filtro manual - parcial 1 de 40.md"
    f.write_text(_md(_questao(alts), fm), encoding="utf-8")
    export = preparar(f)["export"]
    assert (export["questoes_no_caderno"], export["questoes_com_falha"], export["exportacao_interrompida"]) == (40, 2, True)
    sem_campos = tmp_path / "Erradas.md"
    sem_campos.write_text(_md(_questao(alts)), encoding="utf-8")
    export = preparar(sem_campos, "erradas")["export"]
    assert (export["questoes_no_caderno"], export["questoes_com_falha"], export["exportacao_interrompida"]) == (None, None, None)


def test_preparar_tipo_indefinido_e_tipo_forcado(sinteticas):
    arq = sinteticas / "Caderno Sem Pista (Caderno filtrado).md"
    with pytest.raises(TipoIndefinido):
        preparar(arq)
    assert issubclass(TipoIndefinido, ValueError)
    r = preparar(arq, "duvidas")
    assert r["export"]["tipo"] == "duvidas" and [q["id"] for q in r["questoes"]] == ["D1"]
    with pytest.raises(ValueError, match="tipo"):
        preparar(arq, "tudo")


def test_preparar_tipo_forcado_vence_o_detectado(ti):
    assert preparar(ti["erradas_md"], "duvidas")["export"]["tipo"] == "duvidas"


def test_preparar_tipo_forcado_erradas_infere_resposta_no_legado(tmp_path, amostra_legado):
    html = amostra_legado.read_text(encoding="utf-8").replace("Revisão Erradas", "Revisão")
    f = tmp_path / "Caderno de revisão.html"
    f.write_text(html, encoding="utf-8")
    with pytest.raises(TipoIndefinido):
        preparar(f)
    q1 = preparar(f, "erradas")["questoes"][0]
    assert q1["id"] == "E1" and q1["resposta_aluno"] == "E" and q1["resposta_origem"] == "inferida"
    assert preparar(f, "duvidas")["questoes"][0]["resposta_aluno"] is None


# --- linha de comando -------------------------------------------------------

def _cli(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, encoding="utf-8")


def test_cli_tipo_indefinido_sai_com_2(sinteticas, tmp_path):
    arq = sinteticas / "Caderno Sem Pista (Caderno filtrado).md"
    p = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "q.json"), str(arq)], capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 2 and "TIPO INDEFINIDO: Caderno Sem Pista (Caderno filtrado).md" in p.stdout
    p = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "q.json"), str(arq), "--tipo", "duvidas"], capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0


def test_cli_grava_o_resultado_de_preparar(ti, tmp_path):
    saida = tmp_path / "q.json"
    p = _cli(saida, ti["erradas_md"])
    assert p.returncode == 0, p.stderr
    texto = saida.read_text(encoding="utf-8")
    assert "Arquitetura em Camadas" in texto and "\\u00e" not in texto     # UTF-8 legível, sem escapes
    gravado = json.loads(texto)
    assert gravado == preparar(ti["erradas_md"])
    assert [q["id"] for q in gravado["questoes"]][:2] == ["E1", "E2"]


def test_cli_copia_as_imagens_salvas_e_avisa_da_que_falta_no_stderr(tmp_path):
    export = _export_com_imagens(tmp_path, "![a](imagens/Q6-comentario-1.png) ![b](imagens/Q6-comentario-2.png)")
    trabalho = tmp_path / "trabalho"
    trabalho.mkdir()
    p = _cli(trabalho / "questoes.json", export)
    assert p.returncode == 0, p.stderr
    assert p.stderr.startswith("AVISO:") and "Q6-comentario-2.png" in p.stderr and "1 questões" in p.stdout
    texto = (trabalho / "questoes.json").read_text(encoding="utf-8")
    assert "imagens_arquivo" not in texto   # o JSON leva só o caminho relativo da cópia
    assert json.loads(texto)["questoes"][0]["imagens_locais"] == ["entrada/imagens/E1-1.png"]
    assert (trabalho / "entrada" / "imagens" / "E1-1.png").is_file()


def test_cli_arquivo_que_nao_e_export_ou_versao_desconhecida_sai_com_1(ti, tmp_path):
    saida = tmp_path / "q.json"
    nao_export = tmp_path / "nota.md"
    nao_export.write_text("# Só anotações\n", encoding="utf-8")
    p = _cli(saida, nao_export)
    assert p.returncode == 1 and "schema_version" in p.stderr and not saida.exists()
    v3 = tmp_path / "v3.md"
    v3.write_text(ti["erradas_md"].read_text(encoding="utf-8").replace("schema_version: 1", "schema_version: 3", 1), encoding="utf-8")
    p = _cli(saida, v3)
    assert p.returncode == 1 and "schema_version" in p.stderr
    p = _cli(saida, tmp_path / "nao_existe.md")
    assert p.returncode == 1 and "nao_existe.md" in p.stderr


def test_cli_uso_incorreto_nao_se_confunde_com_tipo_indefinido(ti, tmp_path):
    assert _cli(tmp_path / "q.json", ti["erradas_md"], "--tipo", "outro").returncode == 1
    assert _cli(tmp_path / "q.json").returncode == 1


def test_cli_avisa_quando_o_arquivo_de_erradas_so_tem_acerto_com_duvida(sinteticas, tmp_path):
    # Uso real (Dúvidas TI - SOF 01): caderno de dúvidas exportado como "Erradas" no filtro manual.
    original = (sinteticas / "Revisão Dúvidas Sintética (Dúvidas).md").read_text(encoding="utf-8")
    assert ACERTOU_DUVIDA in original and 'escopo: "duvidas"' in original
    trocado = tmp_path / "Caderno.md"
    trocado.write_text(original.replace('escopo: "duvidas"', 'escopo: "erros"'), encoding="utf-8")
    p = _cli(tmp_path / "q.json", trocado)
    assert p.returncode == 0 and "(erradas," in p.stdout
    assert "AVISO: o arquivo se declara de erradas" in p.stdout and "--tipo duvidas" in p.stdout
    p = _cli(tmp_path / "q.json", trocado, "--tipo", "erradas")   # o usuário decidiu: sem aviso
    assert p.returncode == 0 and "AVISO" not in p.stdout


def test_cli_nao_avisa_conflito_de_tipo_nas_erradas_de_verdade(ti, tmp_path):
    p = _cli(tmp_path / "q.json", ti["erradas_md"])
    assert p.returncode == 0 and "AVISO" not in p.stdout
