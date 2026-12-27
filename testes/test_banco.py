"""Testes do `banco.py`: abrir, planejar, reverter e publicar, sempre num banco temporário."""
import hashlib
import json
import re
import shutil
import subprocess
from datetime import datetime, timedelta

import pytest

import banco as b
from montar import montar

DISC = "Direito Administrativo"
NOME = f"{DISC} - Erros"


def ler(caminho):
    return json.loads(caminho.read_text(encoding="utf-8"))


def gravar(caminho, dados):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")


def questao(n, tec=None, **campos):
    return {"id": f"E{n}", "tec_id": str(1000 + n) if tec is None else tec, "disciplina": DISC, "assunto_tec": "Atos",
            "formato": "CE", "enunciado": f"Enunciado número {n}.", "alternativas": [], "gabarito": "E",
            "resposta_aluno": "C", "historico": None, "imagens": [], "imagens_locais": [], "comentario": "", **campos}


def diagnostico(id_, **campos):
    return {"id": id_, "disciplina": DISC, "tema": "Atos", "assunto": "x", "itens": [{"tipo": "armadilha"}], **campos}


def item(*ids, texto="o ponto"):
    return {"q": list(ids), "texto": texto}


def assunto(titulo, *itens, id=None, tec="fora da árvore: teste"):
    return {"id": id, "tec": tec, "titulo": titulo, "resumo": f"Resumo de {titulo}.", "itens_lista": list(itens)}


def bloco(a, marca=""):
    itens = "".join(f'<li data-q="{" ".join(i["q"])}"><p><span class="chip erro">Armadilha</span>{i["texto"]}</p>'
                    '<p class="porque"><b>Por quê</b>Porque sim.</p></li>' for i in a["itens_lista"])
    return (f'<h2 id="{a["id"]}">{a["num"]} {a["titulo"]}</h2>\n<p class="definicao">Definição do {a["id"]}. {marca}</p>\n'
            f'<div class="erro-card"><div class="t">Onde você errou</div><ol>{itens}</ol></div>\n'
            f'<div class="matadores"><div class="t">⚡</div><ul><li><strong>{a["id"]}</strong>: afirmação.</li></ul></div>\n')


class Banco:
    """Um banco temporário e os passos de uma atualização."""

    def __init__(self, raiz):
        self.raiz, self.n = raiz, 0
        self.config = {"banco": raiz / "00-resumos-finais", "cadernos": raiz / "cadernos", "copia": raiz / "drive" / "cópia"}
        (raiz / "drive").mkdir(parents=True)
        self.base = self.config["banco"] / "_base" / NOME
        self.html = self.config["banco"] / DISC / f"{NOME}.html"

    def abrir(self, questoes, disciplina=DISC, qual="erros", nova=False, tipo="erradas", formato="markdown"):
        self.n += 1
        trab = self.raiz / f"trab-{self.n}"
        export = {"arquivo": f"Caderno {self.n}.md", "titulo": f"Caderno {self.n}", "tipo": tipo, "formato_export": formato}
        gravar(trab / "caderno" / "questoes.json", {"export": export, "questoes": questoes})
        arquivo = trab / "caderno" / "original.md"
        arquivo.write_text(json.dumps(questoes), encoding="utf-8")
        return trab, b.abrir(trab, disciplina, qual, [arquivo], self.config, nova)

    def diagnosticar(self, trab):
        for i, lote in enumerate(ler(trab / "atualizacao.json")["lotes"], 1):
            gravar(trab / "diagnostico" / f"lote-{i}.json", [diagnostico(q) for q in lote])

    def planejar(self, trab, *temas):
        plano, config = ler(trab / "plano.json"), ler(trab / "config.json")
        plano["disciplinas"] = [{"nome": DISC, "temas": [{"nome": nome, "assuntos": list(assuntos)} for nome, assuntos in temas]}]
        config["marca_sub"] = "Atos · Prazo · Controle"
        gravar(trab / "plano.json", plano)
        gravar(trab / "config.json", config)
        return b.conferir_plano(trab)

    def redigir(self, trab, marca=""):
        grupos = {}
        for a in b.assuntos_do(ler(trab / "plano.json")):
            if a["grupo"]:
                grupos.setdefault(a["grupo"], []).append(bloco(a, marca))
        for g, blocos in grupos.items():
            (trab / "fragmentos" / f"grupo-{g}.html").write_text("\n".join(blocos), encoding="utf-8")

    def verificar(self, trab, falhas=0):
        """O laudo que o verificar.py deixaria (o Chromium é testado em test_verificar)."""
        html = montar(trab, b.DIR_SKILL)
        gravar(trab / "_verif" / "resultado.json",
               {"sha256": hashlib.sha256(html.read_bytes()).hexdigest(), "falhas": falhas})

    def atualizar(self, questoes, *temas, marca="", **kw):
        trab, _ = self.abrir(questoes, **kw)
        self.diagnosticar(trab)
        self.planejar(trab, *temas)
        self.redigir(trab, marca)
        self.verificar(trab)
        return trab, b.publicar(trab, self.config)


@pytest.fixture
def bc(tmp_path):
    return Banco(tmp_path)


@pytest.fixture
def com_resumo(bc):
    """Resumo publicado: tema Atos, com a1-1 (E1, E2) e a1-2 (E3)."""
    bc.atualizar([questao(1), questao(2), questao(3)],
                 ("Atos", [assunto("Revogação", item("E1"), item("E2")), assunto("Prazo", item("E3"))]))
    return bc


def velhos(bc):
    """O plano da base, pronto para receber assuntos."""
    return ler(bc.base / "plano.json")["disciplinas"][0]["temas"][0]["assuntos"]


# --- nomes e cadernos -----------------------------------------------------------------------------

def test_nome_de_disciplina():
    assert b.nome_de_disciplina("  Direito   Tributário. ") == "Direito Tributário"
    assert b.nome_de_disciplina("LTE: AL/PE") == "LTE- AL-PE"
    for ruim in ("", "...", "_base", "??"):
        with pytest.raises(b.BancoError):
            b.nome_de_disciplina(ruim)


def test_disciplina_existente_parecida_e_nova(tmp_path):
    (tmp_path / "Direito Tributário").mkdir()
    (tmp_path / "LTE-AL").mkdir()
    (tmp_path / "_base").mkdir()
    assert b.escolher_disciplina(tmp_path, "direito tributario", False) == "Direito Tributário"
    with pytest.raises(b.BancoError, match="DISCIPLINA PARECIDA.*Direito Tributário"):
        b.escolher_disciplina(tmp_path, "Tributário", False)
    assert b.escolher_disciplina(tmp_path, "Tributário", True) == "Tributário"
    assert b.escolher_disciplina(tmp_path, "LTE-PE", False) == "LTE-PE"
    assert b.escolher_disciplina(tmp_path, "Direito Administrativo", False) == "Direito Administrativo"


def test_cadernos_da_pasta_agrupa_as_partes(tmp_path):
    sub = tmp_path / "Caderno X"
    sub.mkdir()
    for nome in ("Caderno X - parte 1.md", "Caderno X - parte 2.md", "Caderno X - índice.md"):
        (sub / nome).write_text(nome, encoding="utf-8")
    (tmp_path / "Outro.html").write_text("x", encoding="utf-8")
    (tmp_path / "foto.png").write_bytes(b"x")
    assert sorted([a.name for a in g] for g in b.cadernos_da_pasta(tmp_path)) == [
        ["Caderno X - parte 1.md", "Caderno X - parte 2.md"], ["Outro.html"]]
    assert b.cadernos_da_pasta(tmp_path / "nao-existe") == []


def test_listar_mostra_o_que_ja_entrou(com_resumo, capsys):
    pasta = com_resumo.config["cadernos"]
    pasta.mkdir()
    shutil.copyfile(com_resumo.raiz / "trab-1/caderno/original.md", pasta / "renomeado.md")
    (pasta / "novo.md").write_text("novo", encoding="utf-8")
    config = com_resumo.raiz / "banco.json"
    gravar(config, {k: str(v) for k, v in com_resumo.config.items()})
    assert b.main(["--config", str(config), "listar"]) == 0
    saida = capsys.readouterr().out
    assert f"já usado em {NOME} | {pasta / 'renomeado.md'}" in saida and f"NOVO | {pasta / 'novo.md'}" in saida
    assert f"disciplinas no banco: {DISC}" in saida


# --- comparação de questões --------------------------------------------------------------------------

def test_questao_sem_numero_do_tec_e_identificada_pelo_texto():
    a = questao(1, tec="", enunciado="O ATO é nulo.")
    assert b.identidade(a) == b.identidade({**a, "enunciado": "O ato  é nulo"})
    assert b.identidade(a) != b.identidade({**a, "enunciado": "O ato é anulável."})
    assert b.identidade(questao(1)) == "tec:1001"


def _ficha(erros, dia):
    return {"erros": erros, "acertos": 0, "ultima_resolucao": dia, "reincidente": False}


def test_motivo_de_reabrir():
    antes = questao(1, historico=_ficha(1, "10/07/2026"))
    mais = questao(1, historico=_ficha(2, "11/07/2026"))
    igual_mais_tarde = questao(1, historico=_ficha(1, "02/08/2026"))
    assert "errou de novo" in b.motivo_de_reabrir(antes, mais, "erradas")
    assert b.motivo_de_reabrir(antes, igual_mais_tarde, "erradas") is None
    assert "continua em dúvida" in b.motivo_de_reabrir(antes, igual_mais_tarde, "duvidas")
    assert b.motivo_de_reabrir(antes, antes, "duvidas") is None
    assert b.motivo_de_reabrir(questao(1), mais, "erradas") is None          # a primeira ficha é só ponto de partida
    assert "gabarito" in b.motivo_de_reabrir(questao(1), questao(1, gabarito="C"), "duvidas")
    assert b.motivo_de_reabrir(questao(1), questao(1, gabarito=""), "erradas") is None


# --- primeiro resumo --------------------------------------------------------------------------------------

def test_primeiro_caderno_cria_o_resumo(com_resumo):
    bc = com_resumo
    assert bc.html.is_file()
    registro = ler(bc.base / "banco.json")
    assert (registro["versao"], registro["proximo"], registro["pendentes"]) == (1, 4, [])
    assert [q["id"] for q in ler(bc.base / "questoes.json")["questoes"]] == ["E1", "E2", "E3"]
    assert ler(bc.base / "questoes.json")["questoes"][0]["formato_export"] == "markdown"
    assert sorted(p.name for p in (bc.base / "blocos").iterdir()) == ["a1-1.html", "a1-2.html"]
    assert set(registro["conferido_em"]) == {"a1-1", "a1-2"}
    assert (bc.config["copia"] / DISC / f"{NOME}.html").read_bytes() == bc.html.read_bytes()
    assert (bc.config["copia"] / "_base" / NOME / "plano.json").is_file()
    assert not (bc.config["copia"] / "_base" / "_versoes").exists()
    assert "Revisão dos Erros" in bc.html.read_text(encoding="utf-8")


def test_tipo_do_caderno_diferente_do_pedido(bc):
    with pytest.raises(b.BancoError, match="CONFLITO DE TIPO"):
        bc.abrir([questao(1)], qual="duvidas")


def test_questoes_sem_diagnostico_ou_fora_do_plano_sao_acusadas(bc):
    trab, _ = bc.abrir([questao(1), questao(2)])
    with pytest.raises(b.BancoError) as erro:
        bc.planejar(trab, ("Atos", [assunto("Revogação", item("E1"))]))
    assert "E2: questão fora do plano" in str(erro.value) and "E1: sem diagnóstico" in str(erro.value)


def test_mais_de_oito_itens_no_bloco_e_recusado(bc):
    qs = [questao(n) for n in range(1, 10)]
    trab, _ = bc.abrir(qs)
    bc.diagnosticar(trab)
    with pytest.raises(b.BancoError, match="9 itens"):
        bc.planejar(trab, ("Atos", [assunto("Tudo", *(item(q["id"]) for q in qs))]))
    # nove questões que pegam o mesmo ponto são um item só
    plano = bc.planejar(trab, ("Atos", [assunto("Tudo", item(*(q["id"] for q in qs)))]))
    assert (b.assuntos_do(plano)[0]["itens"], len(b.assuntos_do(plano)[0]["questoes"])) == (1, 9)


def test_grupos_respeitam_os_limites(bc):
    qs = [questao(n) for n in range(1, 13)]
    trab, _ = bc.abrir(qs)
    bc.diagnosticar(trab)
    plano = bc.planejar(trab, ("Atos", [assunto(f"A{q['id']}", item(q["id"])) for q in qs]))
    assert [a["grupo"] for a in b.assuntos_do(plano)] == [1] * 5 + [2] * 5 + [3] * 2
    assert len(ler(trab / "diagnostico" / "grupo-1.json")) == 5


# --- nomes da árvore do TEC ----------------------------------------------------------------------------------

ATOS = "Direito Administrativo (Doutrina e Leis Federais) › Atos Administrativos"
DESFAZIMENTO = f"{ATOS} › Desfazimento do Ato Administrativo (Anulação, Revogação, Cassação, Caducidade, Contraposição)"


def _planejar_um(bc, tema, titulo, tec):
    trab, _ = bc.abrir([questao(1)])
    bc.diagnosticar(trab)
    return bc.planejar(trab, (tema, [assunto(titulo, item("E1"), tec=tec)]))


@pytest.mark.parametrize("titulo, tec", [
    ("Desfazimento do Ato Administrativo", DESFAZIMENTO),                                 # sem o que está entre parênteses
    (DESFAZIMENTO.rpartition(" › ")[2], DESFAZIMENTO),                                    # nome inteiro
    ("Desfazimento do Ato Administrativo: prazo de cinco anos", DESFAZIMENTO),            # com o recorte do bloco
    ("Atos Administrativos: o que não se revoga", ATOS),                                  # nível de cima, para o que cruza vários
    ("Nome livre", "fora da árvore: assunto que o site não tem")])
def test_nome_do_tec_aceito(bc, titulo, tec):
    assert b.assuntos_do(_planejar_um(bc, "Atos Administrativos", titulo, tec))[0]["tec"] == tec


@pytest.mark.parametrize("tema, titulo, tec, erro", [
    ("Atos Administrativos", "Revogação", "", "sem tec"),
    ("Atos Administrativos", "Revogação", "fora da árvore: ", "diga qual é o assunto"),
    ("Atos Administrativos", "Revogação", f"{ATOS} › Desfazimento do Ato", "não está na árvore do TEC; parecidos: " + DESFAZIMENTO.replace("(", r"\(").replace(")", r"\)")),
    ("Atos Administrativos", "Revogação", ATOS.split(" › ")[0], "não está na árvore do TEC"),
    ("Atos administrativos", "Desfazimento do Ato Administrativo", DESFAZIMENTO, 'o tema "Atos administrativos" não é um nível do caminho'),
    ("Atos Administrativos", "Prazo para anular", DESFAZIMENTO, "o título começa pelo nome do assunto no TEC"),
    ("Atos Administrativos", "Desfazimento do Ato Administrativo e mais", DESFAZIMENTO, "o título começa pelo nome"),
    ("Atos Administrativos", "Tópicos Mesclados de Atos Administrativos", f"{ATOS} › Tópicos Mesclados de Atos Administrativos", "nó genérico")])
def test_nome_do_tec_recusado(bc, tema, titulo, tec, erro):
    with pytest.raises(b.BancoError, match=erro):
        _planejar_um(bc, tema, titulo, tec)


def test_titulo_de_lei_aceita_so_o_numero(bc):
    lei = next(c for c in b.caminhos_do_tec() if c.endswith("Lei Estadual nº 6.555/2004 - IPVA (AL)"))
    _planejar_um(bc, lei.split(" › ")[1], "Lei Estadual nº 6.555/2004: base de cálculo", lei)


def test_assunto_ja_publicado_nao_trava_se_o_site_mudar_o_nome(com_resumo):
    """A árvore é atualizada de tempos em tempos; o assunto que já está no resumo fica como está."""
    base = ler(com_resumo.base / "plano.json")
    for a in b.assuntos_do(base):
        a["tec"] = f"{ATOS} › Nome que o site já trocou"
    gravar(com_resumo.base / "plano.json", base)
    trab, _ = com_resumo.abrir([questao(4)])
    com_resumo.diagnosticar(trab)
    com_resumo.planejar(trab, ("Atos", [*velhos(com_resumo), assunto("Outro", item("E4"))]))


def test_arvore_e_mapa_das_disciplinas():
    """Todo arquivo da árvore é lido, e todo ramo citado no mapa existe no arquivo citado antes dele."""
    caminhos = b.caminhos_do_tec()
    materias = {c.split(" › ")[0] for c in caminhos}
    arquivos = [f for f in b.ARVORE.glob("*.md") if f.name != "README.md"]
    assert len(arquivos) == len(materias) >= 44 and len(caminhos) > 6500
    mapa = (b.ARVORE / "README.md").read_text(encoding="utf-8")
    linhas = [l for l in mapa.splitlines() if l.startswith("| ") and "](" in l]
    assert len(linhas) == 25
    for linha in linhas:
        for arquivo, ramos in re.findall(r"\]\(([\w-]+\.md)\)([^\[]*)", linha):
            materia = (b.ARVORE / arquivo).read_text(encoding="utf-8").splitlines()[0].removeprefix("# ")
            for ramo in re.findall(r"`([^`]+)`", ramos):
                assert f"{materia} › {ramo}" in caminhos, (linha.split("|")[1], ramo)


# --- segunda atualização -------------------------------------------------------------------------------------

def _melhorar(bc):
    """E4 cria um assunto no começo do tema; E5 entra no Prazo (a1-2); a1-1 fica intacto."""
    trab, a = bc.abrir([questao(2), questao(40), questao(50)])
    assert (a["novas"], a["repetidas"]) == (["E4", "E5"], ["E2"])
    bc.diagnosticar(trab)
    revogacao, prazo = velhos(bc)
    prazo["itens_lista"].append(item("E5", texto="outro ponto"))
    bc.planejar(trab, ("Atos", [assunto("Conceito", item("E4")), revogacao, prazo]))
    return trab


def test_assunto_novo_no_meio_renumera_e_preserva_ids_e_bloco_intacto(com_resumo):
    bc = com_resumo
    antes = (bc.base / "blocos" / "a1-1.html").read_text(encoding="utf-8")
    trab = _melhorar(bc)
    plano = ler(trab / "plano.json")
    assert [(a["id"], a["num"], a["grupo"]) for a in b.assuntos_do(plano)] == [("a1-3", "1.1", 1), ("a1-1", "1.2", 0), ("a1-2", "1.3", 1)]
    assert ler(trab / "atualizacao.json")["atingidos"] == ["a1-3", "a1-2"]
    assert [p.name for p in (trab / "anterior").iterdir()] == ["a1-2.html"]
    md = (trab / "plano.md").read_text(encoding="utf-8")
    assert "### Grupo 1" in md and "### Grupo 0" not in md and "a1-1" not in md.split("## Grupos")[1]
    assert r"MELHORAR: o bloco atual está em anterior\a1-2.html" in md
    bc.redigir(trab, "Reescrito.")
    bc.verificar(trab)
    b.publicar(trab, bc.config)
    assert (bc.base / "blocos" / "a1-1.html").read_text(encoding="utf-8") == antes
    assert "Reescrito." in (bc.base / "blocos" / "a1-2.html").read_text(encoding="utf-8")
    assert ">1.2 Revogação</h2>" in bc.html.read_text(encoding="utf-8")
    assert ler(bc.base / "banco.json")["versao"] == 2
    versao, = (bc.config["banco"] / "_base" / "_versoes" / NOME).iterdir()
    assert (versao / f"{NOME}.html").is_file() and ler(versao / "base" / "banco.json")["versao"] == 1


def test_mudancas_proibidas_no_plano(com_resumo):
    bc = com_resumo
    trab, _ = bc.abrir([questao(60)])
    bc.diagnosticar(trab)
    revogacao, prazo = velhos(bc)
    junto = {**prazo, "itens_lista": prazo["itens_lista"] + revogacao["itens_lista"]}
    with pytest.raises(b.BancoError, match="a1-1: o assunto está no resumo e sumiu"):
        bc.planejar(trab, ("Atos", [junto, assunto("Outro", item("E4"))]))
    with pytest.raises(b.BancoError, match='dois assuntos com o título "prazo"'):
        bc.planejar(trab, ("Atos", [revogacao, prazo, assunto("PRAZO", item("E4"))]))
    with pytest.raises(b.BancoError, match='o tema era "Atos" e virou "Outros"'):
        bc.planejar(trab, ("Outros", [revogacao, prazo, assunto("Outro", item("E4"))]))


def test_caderno_repetido_nao_muda_nada(com_resumo):
    bc = com_resumo
    html = bc.html.read_bytes()
    with pytest.raises(b.NadaNovo):
        bc.abrir([questao(1, historico=_ficha(1, "10/07/2026"))])
    assert bc.html.read_bytes() == html and ler(bc.base / "banco.json")["versao"] == 1
    # a ficha que chegou virou ponto de partida: mais um erro agora reabre
    _, a = bc.abrir([questao(1, historico=_ficha(2, "12/08/2026"))])
    assert [r["id"] for r in a["reabertas"]] == ["E1"] and a["novas"] == []


def test_gabarito_que_mudou_reabre_com_o_diagnostico_anterior(com_resumo):
    bc = com_resumo
    trab, a = bc.abrir([questao(3, gabarito="C")])
    assert a["diagnosticar"] == ["E3"] and a["reabertas"] == [{"id": "E3", "motivo": "o gabarito mudou"}]
    gravar(trab / "diagnostico" / "lote-1.json", [diagnostico("E3", ponto_cobrado="agora")])
    bc.planejar(trab, ("Atos", velhos(bc)))
    assert ler(trab / "atualizacao.json")["atingidos"] == ["a1-2"]
    registro, = ler(trab / "diagnostico" / "grupo-1.json")
    assert registro["ponto_cobrado"] == "agora" and registro["reaberta"] == "o gabarito mudou"
    assert registro["diagnostico_anterior"]["id"] == "E3" and "ponto_cobrado" not in registro["diagnostico_anterior"]
    assert "REFORÇAR (E3: o gabarito mudou)" in (trab / "plano.md").read_text(encoding="utf-8")


def test_questao_repetida_no_mesmo_caderno_entra_uma_vez(bc):
    _, a = bc.abrir([questao(1), questao(1)])
    assert a["novas"] == ["E1"]


def test_imagem_recebe_o_id_permanente(com_resumo):
    bc = com_resumo
    trab = bc.raiz / "trab-2"
    (trab / "caderno/entrada/imagens").mkdir(parents=True)
    (trab / "caderno/entrada/imagens/E1-1.png").write_bytes(b"nova")
    bc.abrir([questao(70, imagens_locais=["entrada/imagens/E1-1.png"])])
    nova = ler(trab / "questoes.json")["questoes"][-1]
    assert (nova["id"], nova["imagens_locais"]) == ("E4", ["entrada/imagens/E4-1.png"])
    assert (trab / "entrada/imagens/E4-1.png").read_bytes() == b"nova"


# --- reverter ---------------------------------------------------------------------------------------------------

def test_bloco_reprovado_mantem_o_anterior_e_a_questao_volta_na_proxima(com_resumo):
    bc = com_resumo
    antes = (bc.base / "blocos" / "a1-2.html").read_text(encoding="utf-8")
    trab = _melhorar(bc)
    bc.redigir(trab, "Ruim.")
    assert b.reverter(trab, ["a1-2"], "não fechou") == ["E5"]
    bc.verificar(trab)
    b.publicar(trab, bc.config)
    assert (bc.base / "blocos" / "a1-2.html").read_text(encoding="utf-8") == antes
    pendente, = ler(bc.base / "banco.json")["pendentes"]
    assert (pendente["questao"]["id"], pendente["motivo"], pendente["assunto"]) == ("E5", "não fechou", "Prazo")
    assert "E5" not in [q["id"] for q in ler(bc.base / "questoes.json")["questoes"]]
    # a próxima atualização tenta de novo, sem novo diagnóstico, e o id não é reaproveitado
    trab, a = bc.abrir([questao(80)])
    assert (a["retomadas"], a["novas"], a["diagnosticar"]) == (["E5"], ["E6"], ["E6"])
    bc.diagnosticar(trab)
    conceito, revogacao, prazo = velhos(bc)
    prazo["itens_lista"].append(item("E5", "E6"))
    bc.planejar(trab, ("Atos", [conceito, revogacao, prazo]))
    bc.redigir(trab, "Bom.")
    bc.verificar(trab)
    b.publicar(trab, bc.config)
    assert ler(bc.base / "banco.json")["pendentes"] == []
    assert "Bom." in (bc.base / "blocos" / "a1-2.html").read_text(encoding="utf-8")


def test_assunto_novo_reprovado_nao_entra(com_resumo):
    bc = com_resumo
    trab = _melhorar(bc)
    bc.redigir(trab)
    assert b.reverter(trab, ["a1-3"], "sem base") == ["E4"]
    bc.verificar(trab)
    b.publicar(trab, bc.config)
    assert "Conceito" not in bc.html.read_text(encoding="utf-8")
    assert [a["num"] for a in velhos(bc)] == ["1.1", "1.2"]


def test_reaberta_revertida_volta_a_versao_antiga_e_fica_pendente(com_resumo):
    bc = com_resumo
    trab, _ = bc.abrir([questao(3, gabarito="C")])
    bc.diagnosticar(trab)
    bc.planejar(trab, ("Atos", velhos(bc)))
    bc.redigir(trab, "Ruim.")
    assert b.reverter(trab, ["a1-2"], "não fechou") == ["E3"]
    bc.verificar(trab)
    b.publicar(trab, bc.config)
    assert [q["gabarito"] for q in ler(bc.base / "questoes.json")["questoes"]] == ["E", "E", "E"]
    _, a = bc.abrir([questao(90)])
    assert a["retomadas"] == ["E3"] and a["reabertas"] == [{"id": "E3", "motivo": "o gabarito mudou"}]


def test_reverter_recusa_quando_a_questao_mudou_de_assunto(com_resumo):
    bc = com_resumo
    trab, _ = bc.abrir([questao(60)])
    bc.diagnosticar(trab)
    revogacao, prazo = velhos(bc)
    prazo["itens_lista"].append(revogacao["itens_lista"].pop())
    bc.planejar(trab, ("Atos", [revogacao, prazo, assunto("Outro", item("E4"))]))
    bc.redigir(trab)
    with pytest.raises(b.BancoError, match="reverta junto: a1-1, a1-2"):
        b.reverter(trab, ["a1-1"], "x")
    with pytest.raises(b.BancoError, match="não são assuntos atingidos"):
        b.reverter(trab, ["a9-9"], "x")
    assert b.reverter(trab, ["a1-1", "a1-2"], "x") == []


# --- publicar -----------------------------------------------------------------------------------------------------

def _pronto(bc):
    trab = _melhorar(bc)
    bc.redigir(trab)
    bc.verificar(trab)
    return trab


def test_publicar_exige_laudo_sem_falhas_do_html_atual(com_resumo):
    trab = _pronto(com_resumo)
    com_resumo.verificar(trab, falhas=2)
    with pytest.raises(b.BancoError, match=r"2 falha\(s\)"):
        b.publicar(trab, com_resumo.config)
    (trab / "_verif" / "resultado.json").unlink()
    with pytest.raises(b.BancoError, match="não passou pelo verificar"):
        b.publicar(trab, com_resumo.config)
    com_resumo.verificar(trab)
    com_resumo.redigir(trab, "mudou depois do laudo")
    with pytest.raises(b.BancoError, match="rode o verificar.py de novo"):
        b.publicar(trab, com_resumo.config)
    assert ler(com_resumo.base / "banco.json")["versao"] == 1


def _mexer_no_intacto(trab, troca):
    arquivo = trab / "fragmentos" / "intacto-a1-1.html"
    arquivo.write_text(troca(arquivo.read_text(encoding="utf-8")), encoding="utf-8")


def test_bloco_nao_atingido_so_muda_como_retoque(com_resumo):
    bc = com_resumo
    trab = _pronto(bc)
    _mexer_no_intacto(trab, lambda s: s.replace("Definição do", "Conceito do"))
    bc.verificar(trab)
    with pytest.raises(b.BancoError, match="a1-1: assunto não atingido com o bloco alterado"):
        b.publicar(trab, bc.config)
    b.publicar(trab, bc.config, ["a1-1"])
    assert "Conceito do" in (bc.base / "blocos" / "a1-1.html").read_text(encoding="utf-8")


def test_retoque_grande_demais_e_recusado(com_resumo):
    bc = com_resumo
    trab = _pronto(bc)
    _mexer_no_intacto(trab, lambda s: s.replace("Definição do", "Texto novo inteiro. " * 30))
    bc.verificar(trab)
    with pytest.raises(b.BancoError, match="grande demais"):
        b.publicar(trab, bc.config, ["a1-1"])


def test_publicar_recusa_se_o_banco_mudou(com_resumo):
    bc = com_resumo
    primeira, segunda = _pronto(bc), _pronto(bc)
    b.publicar(primeira, bc.config)
    with pytest.raises(b.BancoError, match="o banco mudou"):
        b.publicar(segunda, bc.config)
    with pytest.raises(b.BancoError):
        b.publicar(primeira, bc.config)
    assert ler(bc.base / "banco.json")["versao"] == 2


def _foto(pasta):
    return {p.relative_to(pasta).as_posix(): p.read_bytes() for p in pasta.rglob("*") if p.is_file()}


def test_troca_que_falha_devolve_a_versao_anterior(com_resumo, monkeypatch):
    bc = com_resumo
    trab, antes = _pronto(bc), (_foto(bc.base), bc.html.read_bytes())
    real = b.os.replace

    def falhar(origem, destino):
        if str(destino).endswith(".html"):
            raise OSError("arquivo em uso")
        return real(origem, destino)
    monkeypatch.setattr(b.os, "replace", falhar)
    with pytest.raises(OSError, match="em uso"):
        b.publicar(trab, bc.config)
    assert (_foto(bc.base), bc.html.read_bytes()) == antes
    monkeypatch.undo()
    b.publicar(trab, bc.config)  # e a mesma atualização ainda pode ser publicada


def test_troca_interrompida_e_desfeita_na_abertura_seguinte(com_resumo, monkeypatch):
    bc = com_resumo
    trab, antes = _pronto(bc), (_foto(bc.base), bc.html.read_bytes())
    desfazer = b.desfazer_troca_interrompida
    monkeypatch.setattr(b, "desfazer_troca_interrompida", lambda banco: None)  # queda de energia: ninguém desfaz
    monkeypatch.setattr(b.os, "replace", lambda o, d: (_ for _ in ()).throw(OSError()) if str(d).endswith(".html")
                        else shutil.move(o, d))
    with pytest.raises(OSError):
        b.publicar(trab, bc.config)
    monkeypatch.undo()
    assert ler(bc.base / "banco.json")["versao"] == 2      # ficou pela metade
    assert b.desfazer_troca_interrompida is desfazer
    _, a = bc.abrir([questao(99)])
    assert a["versao_base"] == 1 and (_foto(bc.base), bc.html.read_bytes()) == antes


def test_guarda_so_as_cinco_ultimas_versoes(com_resumo):
    bc = com_resumo
    for n in range(100, 107):
        assuntos = velhos(bc)
        proximo = ler(bc.base / "banco.json")["proximo"]
        assuntos[1]["itens_lista"][0]["q"].append(f"E{proximo}")
        bc.atualizar([questao(n)], ("Atos", assuntos))
    versoes = sorted((bc.config["banco"] / "_base" / "_versoes" / NOME).iterdir())
    assert [ler(v / "base" / "banco.json")["versao"] for v in versoes] == [3, 4, 5, 6, 7]


def test_drive_fora_do_ar_avisa_e_publica(com_resumo):
    bc = com_resumo
    bc.config["copia"] = bc.raiz / "sem-drive" / "cópia"
    trab = _pronto(bc)
    assert "não está acessível" in b.publicar(trab, bc.config)["aviso"]
    assert ler(bc.base / "banco.json")["versao"] == 2 and not (bc.raiz / "sem-drive").exists()


def test_copia_nao_mexe_em_mais_nada(com_resumo):
    bc = com_resumo
    alheio = bc.config["copia"] / "_base" / "Outro - Erros" / "banco.json"
    gravar(alheio, {})
    (bc.config["copia"] / "anotação.txt").write_text("minha", encoding="utf-8")
    b.publicar(_pronto(bc), bc.config)
    assert alheio.is_file() and (bc.config["copia"] / "anotação.txt").is_file()
    assert _foto(bc.config["copia"] / "_base" / NOME) == _foto(bc.base)


# --- divergências -----------------------------------------------------------------------------------------------------

def test_notas_mudadas_so_de_assunto_intacto_e_arquivo_alterado(com_resumo, tmp_path):
    bc = com_resumo
    skill, vault = tmp_path / "skill", tmp_path / "vault"
    gravar(skill / "pastas-fixas.json", [{"apelido": "Vault", "caminho": str(vault)}])
    for nome in ("mudou.md", "igual.md", "atingido.md"):
        gravar(vault / nome, {})
    trab = _melhorar(bc)
    agora = datetime.now()
    antes, depois = (agora - timedelta(days=1)).isoformat(), (agora + timedelta(days=1)).isoformat()
    div = lambda a, nome, visto, tinha=True: {"assunto": a, "onde": f"Vault · {nome}", "diz": "x", "vale": "y",
                                             "visto_em": visto, "tinha_arquivo": tinha}
    gravar(trab / "divergencias.json", [
        div("a1-1", "mudou.md", antes), div("a1-1", "igual.md", depois), div("a1-2", "atingido.md", antes),
        div("a1-1", "sumiu.md", antes), div("a1-1", "nunca-achado.md", antes, tinha=False),
        {**div("a1-1", "q", antes), "onde": "Questão 1001"}])
    assert [(d["onde"], s) for d, s in b.notas_mudadas(trab, skill)] == [
        ("Vault · mudou.md", "MUDOU"), ("Vault · sumiu.md", "SUMIU")]


# --- o banco fica fora do Git --------------------------------------------------------------------------------------------

def test_banco_e_cadernos_ficam_fora_do_git(raiz, dir_skill):
    config = b.ler_config(dir_skill / "banco.json")
    for pasta in (config["banco"], config["cadernos"]):
        assert pasta.parent == raiz
        p = subprocess.run(["git", "check-ignore", "-q", f"{pasta.name}/x/y.html"], cwd=raiz)
        assert p.returncode == 0, pasta
        assert not subprocess.run(["git", "ls-files", pasta.name], cwd=raiz, capture_output=True).stdout


def test_cli_devolve_1_no_erro_e_3_sem_novidade(com_resumo, capsys):
    bc = com_resumo
    config = bc.raiz / "banco.json"
    gravar(config, {k: str(v) for k, v in bc.config.items()})
    trab = bc.raiz / "cli"
    shutil.copytree(bc.raiz / "trab-1" / "caderno", trab / "caderno")
    argumentos = ["--config", str(config), "abrir", str(trab), DISC, "erros", str(trab / "caderno" / "original.md")]
    assert b.main(argumentos) == 3 and "NADA NOVO" in capsys.readouterr().out
    argumentos[5] = "duvidas"
    assert b.main(argumentos) == 1 and "ERRO: CONFLITO DE TIPO" in capsys.readouterr().out


def test_pasta_dos_cadernos_renomeada_e_achada_pelo_01(tmp_path):
    config = tmp_path / "banco.json"
    gravar(config, {"banco": str(tmp_path / "00-b"), "cadernos": str(tmp_path / "01-antigo"), "copia": str(tmp_path / "c")})
    (tmp_path / "01-novo nome").mkdir()
    assert b.ler_config(config)["cadernos"].name == "01-novo nome"
    (tmp_path / "01-outra").mkdir()                              # duas candidatas: não adivinha
    assert b.ler_config(config)["cadernos"].name == "01-antigo"


def test_reaberta_chega_ao_diagnostico_com_o_motivo_e_o_registro_anterior(com_resumo):
    trab, _ = com_resumo.abrir([questao(1, gabarito="C"), questao(9)])
    lote = {q["id"]: q for q in ler(trab / "entrada" / "lote-1.json")["questoes"]}
    assert "gabarito" in lote["E1"]["reaberta"] and lote["E1"]["diagnostico_anterior"]["id"] == "E1"
    assert "reaberta" not in lote["E4"]


def test_reaberta_em_dois_assuntos_reverte_os_dois(bc):
    bc.atualizar([questao(1), questao(2)], ("Atos", [assunto("Um", item("E1")), assunto("Dois", item("E1"), item("E2"))]))
    trab, _ = bc.abrir([questao(1, gabarito="C")])
    bc.diagnosticar(trab)
    bc.planejar(trab, ("Atos", velhos(bc)))
    bc.redigir(trab)
    with pytest.raises(b.BancoError, match="reverta junto: a1-1, a1-2"):
        b.reverter(trab, ["a1-1"], "x")
    assert b.reverter(trab, ["a1-1", "a1-2"], "x") == ["E1"]
    bc.verificar(trab)
    b.publicar(trab, bc.config)


def test_figura_baixada_da_pendente_volta_na_retomada(com_resumo):
    bc = com_resumo
    trab = _melhorar(bc)
    (trab / b.IMAGENS).mkdir(parents=True, exist_ok=True)
    (trab / b.IMAGENS / "E5-1.png").write_bytes(b"figura")          # baixada pelo diagnóstico, fora de imagens_locais
    bc.redigir(trab)
    b.reverter(trab, ["a1-2"], "x")
    bc.verificar(trab)
    b.publicar(trab, bc.config)
    trab, _ = bc.abrir([questao(90)])
    assert (trab / b.IMAGENS / "E5-1.png").read_bytes() == b"figura"


def test_pasta_da_disciplina_renomeada_nao_recomeca_do_zero(com_resumo):
    bc = com_resumo
    bc.html.parent.rename(bc.html.parent.with_name("Dir Adm"))
    with pytest.raises(b.BancoError, match="PASTA RENOMEADA.*" + DISC):
        bc.abrir([questao(9)], disciplina="Dir Adm")
    _, a = bc.abrir([questao(9)])                                    # pelo nome antigo, continua o mesmo resumo
    assert a["versao_base"] == 1 and a["novas"] == ["E4"]


def test_publicacao_que_parou_antes_de_anotar_e_reconhecida(com_resumo):
    bc = com_resumo
    trab = _pronto(bc)
    b.publicar(trab, bc.config)
    registro = ler(trab / "atualizacao.json")
    gravar(trab / "atualizacao.json", {**registro, "publicada": None})
    assert b.publicar(trab, bc.config)["atualizacao"]["publicada"]
    assert ler(bc.base / "banco.json")["versao"] == 2


def test_ficha_da_pendente_que_volta_igual_vira_ponto_de_partida(com_resumo):
    bc = com_resumo
    trab = _melhorar(bc)
    bc.redigir(trab)
    b.reverter(trab, ["a1-2"], "x")
    bc.verificar(trab)
    b.publicar(trab, bc.config)
    trab, a = bc.abrir([questao(50, historico=_ficha(3, "10/07/2026")), questao(91)])
    assert "E5" not in a["diagnosticar"]
    assert {q["id"]: q for q in ler(trab / "questoes.json")["questoes"]}["E5"]["historico"]["erros"] == 3
