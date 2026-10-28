"""Testes da leitura de exports Markdown, de `preparar` e da linha de comando de `extrair_tec`."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from extrair_tec import TipoIndefinido, extrair_arquivo, preparar

SCRIPT = Path(__file__).resolve().parent.parent / "skill" / "scripts" / "extrair_tec.py"

CAMPOS = ["tec_id", "numero", "disciplina", "assunto_tec", "formato", "gabarito", "resposta_aluno", "imagens_remotas"]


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
    f.write_text(ti["erradas_md"].read_text(encoding="utf-8").replace("schema_version: 1", "schema_version: 2", 1), encoding="utf-8")
    with pytest.raises(ValueError, match="schema_version"):
        extrair_arquivo(f)


@pytest.mark.parametrize("ext", ["md", "html"])
def test_sinteticas_erros(sinteticas, ext):
    qs = {q["tec_id"]: q for q in extrair_arquivo(sinteticas / f"Revisão Erradas Sintética (Erros).{ext}")["questoes"]}
    assert qs["9000001"]["formato"] == "ME" and qs["9000001"]["gabarito"] == "C" and qs["9000001"]["resposta_aluno"] == "E"
    # desde 2026-10-25 a extensão exporta só o gabarito e o erro mais recente, sem "você também já marcou"
    assert len(qs["9000001"]["alternativas"]) == 2
    assert {a["letra"]: a["aluno"] for a in qs["9000002"]["alternativas"] if a["aluno"]} == {"A": "errou"}
    # errou e depois acertou com dúvida: a correta leva o acerto, mas nas erradas a resposta é o erro
    assert {a["letra"]: a["aluno"] for a in qs["9000003"]["alternativas"]} == {"C": "errou_depois_acertou", "E": "acertou_duvida"}
    assert qs["9000003"]["resposta_aluno"] == "C"


@pytest.mark.parametrize("ext", ["md", "html"])
def test_sinteticas_erros_tipo_e_escopo(sinteticas, ext):
    r = extrair_arquivo(sinteticas / f"Revisão Erradas Sintética (Erros).{ext}")
    assert r["tipo"] == "erradas" and r["escopo"] == "erros" and len(r["questoes"]) == 3
    assert [q["numero"] for q in r["questoes"]] == ["Q1", "Q2", "Q3"]


@pytest.mark.parametrize("ext", ["md", "html"])
def test_sinteticas_duvidas(sinteticas, ext):
    r = extrair_arquivo(sinteticas / f"Revisão Dúvidas Sintética (Dúvidas).{ext}")
    assert r["tipo"] == "duvidas" and r["escopo"] == "duvidas"
    qs = {q["tec_id"]: q for q in r["questoes"]}
    respondida, em_branco = qs["9000004"], qs["9000005"]
    # a favorita respondida: a correta leva "sua resposta — acertou, mas ficou em dúvida entre as outras"
    assert respondida["comentario"] == ""
    assert [a["aluno"] for a in respondida["alternativas"]] == ["acertou_duvida", None]
    assert (respondida["resposta_aluno"], respondida["resposta_origem"]) == ("C", "etiqueta")
    # a favorita ainda em branco: nenhuma etiqueta
    assert all(a["aluno"] is None for a in em_branco["alternativas"]) and em_branco["resposta_aluno"] is None


def test_sinteticas_md_e_html_equivalentes(sinteticas):
    # As imagens diferem de propósito: o HTML as embute (data:), o Markdown fica com o link.
    sem_imagem = [c for c in CAMPOS if c != "imagens_remotas"]
    for nome in ("Revisão Erradas Sintética (Erros)", "Revisão Dúvidas Sintética (Dúvidas)"):
        a, b = (extrair_arquivo(sinteticas / f"{nome}.{ext}")["questoes"] for ext in ("md", "html"))
        assert [[x[c] for c in sem_imagem] for x in a] == [[y[c] for c in sem_imagem] for y in b]
        assert [x["alternativas"] for x in a] == [y["alternativas"] for y in b]
        assert [bool(x["imagens"]) for x in a] == [bool(y["imagens_embutidas"]) for y in b]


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


def test_cli_arquivo_que_nao_e_export_ou_versao_desconhecida_sai_com_1(ti, tmp_path):
    saida = tmp_path / "q.json"
    nao_export = tmp_path / "nota.md"
    nao_export.write_text("# Só anotações\n", encoding="utf-8")
    p = _cli(saida, nao_export)
    assert p.returncode == 1 and "schema_version" in p.stderr and not saida.exists()
    v2 = tmp_path / "v2.md"
    v2.write_text(ti["erradas_md"].read_text(encoding="utf-8").replace("schema_version: 1", "schema_version: 2", 1), encoding="utf-8")
    p = _cli(saida, v2)
    assert p.returncode == 1 and "schema_version" in p.stderr
    p = _cli(saida, tmp_path / "nao_existe.md")
    assert p.returncode == 1 and "nao_existe.md" in p.stderr


def test_cli_uso_incorreto_nao_se_confunde_com_tipo_indefinido(ti, tmp_path):
    assert _cli(tmp_path / "q.json", ti["erradas_md"], "--tipo", "outro").returncode == 1
    assert _cli(tmp_path / "q.json").returncode == 1
