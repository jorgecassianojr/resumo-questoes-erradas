# Skill resumo-questoes-erradas — Plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Construir a skill do Claude Code `resumo-questoes-erradas`. Ela transforma **um** export de questões (erradas **ou** dúvidas, em HTML ou Markdown, gerado pela extensão do usuário a partir do TEC Concursos) em **um** HTML de revisão consolidado por assunto. O trabalho é feito por agentes em paralelo e verificado por scripts e por um revisor.

**Architecture:** A skill é um orquestrador (`SKILL.md`) mais quatro tipos de agente com prompts literais: diagnóstico, pesquisa, redação e revisor. Três scripts Python fazem a parte mecânica:
- `extrair_tec.py` lê o export e grava `questoes.json`;
- `montar.py` junta os fragmentos dos redatores no template fixo;
- `verificar.py`, usando `checagens.py`, testa o resultado no Chromium e aplica as checagens estáticas.

Os agentes só escrevem fragmentos HTML, com o vocabulário de `guia-componentes.md`.

**Tech Stack:**
- Python 3.15 (Windows 11) com beautifulsoup4;
- pytest para os testes;
- Playwright para Python no `verificar.py`; o Chromium já está instalado em `%LOCALAPPDATA%\ms-playwright`;
- Node 26, só para a ferramenta de projeto que gera amostras sintéticas com o renderizador da extensão.

**Spec:** `docs/2026-10-24-resumo-questoes-erradas-design.md`, junto com os modelos aprovados em `docs/mockups/`. Leia o design inteiro antes de qualquer tarefa; este plano só fixa as decisões de implementação. Onde o plano e o design divergirem, vale o plano (§8 do design: `itens` passa a ser um número).

## Global Constraints

- **Idioma:** tudo em português brasileiro: textos da skill, prompts, mensagens, comentários de código, nomes de funções e campos.
- **Um export → um resumo.** Nunca juntar arquivos. Erradas e dúvidas sempre em resumos separados. Dois arquivos de uma vez = duas execuções completas, uma depois da outra.
- **Entradas aceitas:**
  - HTML legado (a amostra de Direito Administrativo);
  - HTML atual (a extensão a partir de 2026-10-24 à tarde);
  - Markdown `schema_version: 1`.
- **Windows:**
  - caminhos com acento, espaço, dois-pontos trocados por `_` e parênteses (ex.: `Revisão Erradas TI - DES 01_ 01_07_2026 a 23_10_2026(Caderno filtrado + comentários).md`);
  - todo arquivo aberto com `encoding="utf-8"` explícito;
  - scripts aceitam caminhos absolutos entre aspas.
- **Onde a skill fica:** a fonte está em `C:\Claude-Code\resumo-questoes-erradas\skill\`; a instalação é uma junção em `C:\Users\Jorge\.claude\skills\resumo-questoes-erradas`.
- **Dependências de runtime da skill:** só `beautifulsoup4` (extração e montagem) e `playwright` (verificação). O HTML final não usa CDN: é autocontido e funciona offline.
- **Origem do HTML final:** sai sempre de `skill/referencia/template.html`, preenchido por `montar.py`. Agentes nunca escrevem CSS nem JS.
- **Classes do contrato** (design §6.3–§6.4), exatamente estas:
  - estrutura do bloco: `erro-card`, `div.tag`, `p.definicao`, `h4.fechar`, `div.matadores`;
  - etiquetas: `chip erro` ("Armadilha", só em erradas), `chip duvida` ("Dúvida", só em dúvidas), `chip regra` ("Regra mudou");
  - marcas de leitura: `s.trocado`, `span.certo`, `span.neg`, `span.excecao`, `p.porque` (com `<b>Por quê</b>`), `span.destaque`, `mark`;
  - caixas: `box box-regra`, `box box-nc`, `box box-atencao`, `box box-numeros`;
  - tabelas: `tab tab-exp`, `tab tab-comp`.
- **Tipo do resumo:** `config.json` → `"tipo": "erradas" | "duvidas"`.
  - Título da capa: "Revisão dos Erros" / "Revisão das Dúvidas".
  - Título do cartão: "Onde você errou" / "Onde você hesitou".
  - Etiqueta do mapa: "N armadilhas" / "N dúvidas".
- **Peso:** ●●● = 3 ou mais itens, ●● = 2, ● = 1.
- **Nome do arquivo final:** `Resumo {nome do export sem extensão, intacto} (Claude).html`, gravado na pasta do export.
- **Termos proibidos no texto final** (falha):
  - palavras de origem: `professor`, `comentário`/`comentários`, `gabarito`, `enunciado`, `\bbanca\b`, `julgue o item`;
  - bancas: `Cebraspe`, `CESPE`, `FCC`, `FGV`, `VUNESP`, `FADESP`;
  - plataformas e cursinhos: `TEC Concursos`, `tecconcursos`, `Estratégia Concursos`, `Gran Cursos`;
  - autores: `Di Pietro`, `Hely Lopes`, `Carvalho Filho`, `Rafael Oliveira`, `Rezende Oliveira`, `Ricardo Alexandre`, `Odete Medauar`, `Sommerville`, `Thomas Erl`;
  - dados pessoais: CPF (`\d{3}\.\d{3}\.\d{3}-\d{2}`) e e-mail.
- **Preâmbulos proibidos** (aviso): "como vimos", "é importante ressaltar", "vale destacar", "cabe lembrar", "vale lembrar".
- **Pastas consultadas:** somente leitura.
- **Agentes:** herdam modelo e esforço da conversa (omitir `model` no `Agent`).
- **Sem git:** o projeto não é repositório e o usuário não pediu commits. Não há passos de commit. Ao fim de cada tarefa, rodar a suíte inteira: `python -m pytest testes -q`. Os testes marcados `lento` também rodam.

## Review Focus

1. **Nome de export com acento, espaço, `_` no lugar de `:`, e parênteses.** Extração, montagem e nome do arquivo final devem funcionar sem escapar nada à mão. Testes: Task 1 usa os arquivos reais; Task 4 tem `test_nome_arquivo_final_preserva_nome_do_export`.
2. **O mesmo caderno em HTML e em Markdown.** Os dois devem produzir as mesmas questões, com os mesmos ids, gabaritos, respostas, assuntos e presença de comentário. Teste em Task 2: `test_md_e_html_equivalentes_ti`.
3. **Questão sem comentário ou com imagem omitida.** Deve sair `comentario == ""` ou `imagens_remotas == True`, sem quebrar nada adiante. Testes em Task 1 e Task 2, que usam a Q3 sem comentário e as Q2/Q4/Q8 com imagem do caderno de TI.
4. **"não/nunca/nem/nenhum" em títulos, chips, dentro de outras palavras ou já marcados.** A marcação automática só pega palavra inteira em texto corrido e pode rodar duas vezes sem mudar nada. Testes em Task 4: `test_aplicar_negacao_*`.
5. **Entrada grande (100+ questões, várias disciplinas).** A véspera sai numerada de 1 a N sem buracos, com um progresso salvo por item; mapa e sumário saem agrupados; cada parte tem sua cor. Testes em Task 4 (`test_montar_documento_grande_duas_disciplinas`) e Task 6.

---

### Task 1: Base do projeto e extração do HTML (legado e atual)

**Files:**
- Create: `skill/scripts/extrair_tec.py`
- Create: `skill/pastas-fixas.json`
- Create: `testes/conftest.py`, `testes/test_extrair_html.py`, `testes/requirements.txt`
- Create: `amostras/legado/` — cópia do export de Direito Administrativo da raiz
- Create: `amostras/ti/` — cópias dos quatro arquivos "Revisão Erradas/Dúvidas TI - DES 01 …" (`.md` e `.html`) da raiz

  Use sempre Copy-Item; nunca mova nem apague os originais.
- Create (junção): `C:\Users\Jorge\.claude\skills\resumo-questoes-erradas` → `C:\Claude-Code\resumo-questoes-erradas\skill`

**Interfaces:**
- Produces:
  - **`extrair_arquivo(caminho: Path) -> dict`.** Nesta tarefa lê só `.html`/`.htm`; a Task 2 acrescenta `.md`. Devolve:

    ```
    {"arquivo": nome do arquivo, "titulo": str,
     "escopo": "erros"|"duvidas"|"filtrado"|None,
     "formato_export": "html-legado"|"html-atual"|"markdown",
     "tipo": "erradas"|"duvidas"|None,
     "questoes": list[dict]}
    ```
  - **Campos de cada questão** (fixos, usados pelas tarefas seguintes):

    | Campo | Valor |
    |---|---|
    | `tec_id` | str |
    | `numero` | str ("Q1") |
    | `disciplina` | str |
    | `assunto_tec` | str |
    | `formato` | "CE" \| "ME" |
    | `enunciado` | str |
    | `alternativas` | lista de `{"letra": str, "texto": str, "correta": bool, "aluno": None\|"errou"\|"errou_depois_acertou"\|"tambem_marcou"\|"errou_neste_caderno"}` |
    | `gabarito` | str \| None |
    | `resposta_aluno` | str \| None |
    | `resposta_origem` | "etiqueta" \| "inferida" \| None |
    | `comentario` | str (`""` quando não houver) |
    | `imagens_remotas` | bool |
    | `imagens` | lista de URLs |
  - **`texto_limpo(fragmento_html: str) -> str`:** devolve o texto sem tags, com entidades resolvidas e espaços colapsados. Parágrafos, itens de lista e `<br>` viram `\n`; blocos ficam separados por `\n\n`; `<s>`/`<del>` viram `~~…~~`.
  - **`pastas-fixas.json`:** `[{"caminho": "D:\\Google Drive\\03-Inteligência Artificial (IA)\\Obsidian - Material Concursos", "apelido": "Obsidian"}]`.
  - **`testes/conftest.py`:**
    - põe `skill/scripts` no `sys.path`;
    - fixtures `raiz`, `dir_skill`, `amostra_legado` (o Path do HTML legado) e `ti` (dict com `erradas_md`, `erradas_html`, `duvidas_md`, `duvidas_html`);
    - registra o marcador `lento`.

- [ ] **Step 1: Preparar o ambiente**

```powershell
python -m pip install -r testes/requirements.txt   # beautifulsoup4, pytest, playwright
New-Item -ItemType Junction -Path "C:\Users\Jorge\.claude\skills\resumo-questoes-erradas" -Target "C:\Claude-Code\resumo-questoes-erradas\skill"
```
Expected: depois de criar o JSON, `Test-Path "C:\Users\Jorge\.claude\skills\resumo-questoes-erradas\pastas-fixas.json"` → `True`.

- [ ] **Step 2: Escrever os testes que falham** — `testes/test_extrair_html.py`

```python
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
```

- [ ] **Step 3: Rodar e ver falhar** — `python -m pytest testes/test_extrair_html.py -q` → FAIL (`ModuleNotFoundError: extrair_tec`).

- [ ] **Step 4: Implementar `extrair_arquivo` (HTML) e `texto_limpo` em `skill/scripts/extrair_tec.py`.** Use os seletores do design §4.1/§4.1.1 com BeautifulSoup (`html.parser`) e remova `<style>`, `<script>` e `<nav>` antes. Regras:
  - **Formato:** `html-atual` se existir `main.ec-folha` ou `nav#ec-sumario`; senão, `html-legado`.
  - **Cabeçalho:** o texto de `.ec-questao-cabecalho`, dividido por `•`, dá [número, `#id`, disciplina, assunto].
  - **Etiquetas:** `span.ec-tag-aluno`, mapeadas pelos quatro textos do design.
  - **Tipo do arquivo:** na ordem do design §4.2.
  - **Resposta inferida:** só no legado, em CE de erradas sem etiqueta.
  - **Imagens:** todo `<img src="http...">` dentro da questão vai para `imagens`.

- [ ] **Step 5: Rodar e ver passar** — `python -m pytest testes -q` → todos PASS.

---

### Task 2: Markdown, equivalência, amostras sintéticas e CLI

**Files:**
- Modify: `skill/scripts/extrair_tec.py`
- Create: `ferramentas/gerar_amostras.mjs`
- Create (geradas): em `amostras/sinteticas/`, `Revisão Erradas Sintética (Erros).md` e `.html`, `Revisão Dúvidas Sintética (Dúvidas).md` e `.html`, e `Caderno Sem Pista (Caderno filtrado).md`
- Create: `testes/test_extrair_md.py`

**Interfaces:**
- Consumes: `extrair_arquivo` e os campos de questão (Task 1).
- Produces:
  - **`extrair_arquivo`** passa a aceitar `.md`, com `formato_export: "markdown"`, seguindo a gramática do design §4.1.2. Se `schema_version != 1`, levanta `ValueError("schema_version …")`.
  - **`preparar(caminho: Path, tipo_forcado: str | None = None) -> dict`** devolve:

    ```
    {"export": {"arquivo", "titulo", "escopo", "formato_export", "tipo", "n"},
     "questoes": [questão + "id"]}
    ```
    Os ids são `E1..En` (erradas) ou `D1..Dn` (dúvidas), na ordem do arquivo. Se não houver tipo nem `tipo_forcado`, levanta `TipoIndefinido` (subclasse de `ValueError`).
  - **CLI:** `python extrair_tec.py <saida.json> <export> [--tipo erradas|duvidas]`. Grava o resultado de `preparar` e sai com:
    - **0** — ok;
    - **2** — tipo indefinido; imprime `TIPO INDEFINIDO: <arquivo>`;
    - **1** — o arquivo não é um export ou tem versão desconhecida.
  - **`ferramentas/gerar_amostras.mjs`:** `node ferramentas/gerar_amostras.mjs` gera os arquivos de `amostras/sinteticas/` em HTML e em Markdown, chamando `renderHtmlDocument` (`extensao-chrome/src/render/html.js`) e o renderizador de `extensao-chrome/src/render/markdown.js` (use a função exportada que monta o documento). A variável `EXTENSAO_TEC` é opcional; o padrão é `C:/Claude-Code/extensao-tec`.

- [ ] **Step 1: Escrever `ferramentas/gerar_amostras.mjs`**

O conteúdo é fixo no próprio script. Cada questão segue o modelo da extensão:

```
{id, numero, meta: {disciplina, assunto}, enunciadoHtml,
 alternativas: [{letra, textoHtml, correta, percentual, marcadaPorMim}],
 gabarito, minhaResposta, acertouUltima, errosMarcados, comentarioHtml, modoSelecao?}
```

| Arquivo | `info` | Questões |
|---|---|---|
| `Revisão Erradas Sintética (Erros)` | `escopo: "erros", modo: "original"` | **ME1**: aluno marcou E, `acertouUltima: false`. **ME2**: `errosMarcados: ["A","D"]`, `modoSelecao: "meus-erros"`. **CE1**: "errou e depois acertou", ou seja `minhaResposta` = gabarito, `errosMarcados: [oposto]`, `acertouUltima: true`. |
| `Revisão Dúvidas Sintética (Dúvidas)` | `escopo: "duvidas", modo: "tudo"` | **CE2**: acertou, sem comentário. **CE3**: favorita não respondida (`minhaResposta: null, acertouUltima: null`). |
| `Caderno Sem Pista (Caderno filtrado)` (só `.md`) | `escopo: "filtrado", modo: "tudo"` | **CE2** de novo, sem nenhuma etiqueta. |

**ME1** (`tec_id` 9000001):
- Enunciado: "São modalidades de licitação previstas na Lei 14.133/2021, EXCETO:"
- Alternativas: A) pregão; B) concorrência; C) tomada de preços **(correta)**; D) leilão; E) diálogo competitivo.
- Comentário: "Art. 28. São modalidades de licitação: I - pregão; II - concorrência; III - concurso; IV - leilão; V - diálogo competitivo."

**ME2** (`tec_id` 9000002):
- Enunciado: "Segundo a Lei 8.429/1992, na redação da Lei 14.230/2021, a ação para a aplicação das sanções prescreve em:"
- Alternativas: A) 5 anos, contados do término do mandato; B) 8 anos, contados a partir da ocorrência do fato **(correta)**; C) 10 anos, contados da ciência do fato; D) a ação é imprescritível; E) 5 anos, contados da ciência do fato.
- Comentário: o art. 23, caput.

**CE1/CE2/CE3** (`tec_id` 9000003, 9000004, 9000005): três itens curtos de Direito Administrativo, com gabaritos E, C e C.

Run: `node ferramentas/gerar_amostras.mjs` → os cinco arquivos aparecem em `amostras/sinteticas/`.

- [ ] **Step 2: Escrever os testes que falham** — `testes/test_extrair_md.py`

```python
CAMPOS = ["tec_id","numero","disciplina","assunto_tec","formato","gabarito","resposta_aluno","imagens_remotas"]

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
    assert len(qs["9000001"]["alternativas"]) == 5
    assert {a["letra"]: a["aluno"] for a in qs["9000002"]["alternativas"] if a["aluno"]} == {"A": "errou", "D": "tambem_marcou"}
    assert any(a["aluno"] == "errou_depois_acertou" for a in qs["9000003"]["alternativas"])

@pytest.mark.parametrize("ext", ["md", "html"])
def test_sinteticas_duvidas(sinteticas, ext):
    r = extrair_arquivo(sinteticas / f"Revisão Dúvidas Sintética (Dúvidas).{ext}")
    assert r["tipo"] == "duvidas" and r["escopo"] == "duvidas"
    qs = {q["tec_id"]: q for q in r["questoes"]}
    assert qs["9000004"]["comentario"] == "" and qs["9000005"]["resposta_aluno"] is None

def test_preparar_ids_e_tipo(ti):
    r = preparar(ti["duvidas_md"])
    assert r["export"]["tipo"] == "duvidas" and [q["id"] for q in r["questoes"]] == ["D1","D2","D3","D4","D5"]

def test_cli_tipo_indefinido_sai_com_2(sinteticas, tmp_path):
    arq = sinteticas / "Caderno Sem Pista (Caderno filtrado).md"
    p = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "q.json"), str(arq)], capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 2 and "TIPO INDEFINIDO: Caderno Sem Pista (Caderno filtrado).md" in p.stdout
    p = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "q.json"), str(arq), "--tipo", "duvidas"], capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0
```
Acrescente a fixture `sinteticas` ao `conftest.py`.

- [ ] **Step 3: Rodar e ver falhar** — `python -m pytest testes/test_extrair_md.py -q` → FAIL.
- [ ] **Step 4: Implementar** o leitor de Markdown (frontmatter YAML simples, sem dependência nova: só pares `chave: valor` e listas), `preparar`, `TipoIndefinido` e a CLI. No Markdown:
  - a etiqueta do aluno é o texto depois do último " — " numa linha de alternativa;
  - a letra correta vem de "(gabarito correto ✓)";
  - as imagens vêm de `[imagem omitida: …](url)`.
- [ ] **Step 5: Rodar e ver passar** — `python -m pytest testes -q` → todos PASS.

---

### Task 3: Template, guia de componentes e exemplos

**Files:**
- Create: `skill/referencia/template.html`
- Create: `skill/referencia/guia-componentes.md`
- Create: em `skill/referencia/exemplos/`, `bloco-referencia.html`, `bloco-simples.html`, `plano-exemplo.json`, `config-exemplo.json` e `questoes-exemplo.json`
- Create: `testes/test_contrato_template.py`

**Interfaces:**
- Consumes:
  - os modelos aprovados em `docs/mockups/` (CSS das marcas, erro-card, matadores, mapa e capa);
  - o template de origem `…\resumo-material-pdf\referencia\template.html` (barra, busca, marcador, retomada, sumário e impressão).
- Produces:
  - **Placeholders**, cada um exatamente uma vez: `{{SUBTITULO}} {{DISCIPLINA}} {{MARCA_SUB}} {{DOC_ID}} {{CAPA_CARTOES}} {{N_MATADORES}} {{MAPA}} {{TOC}} {{ASSUNTOS}} {{VESPERA}}`. `{{TITULO}}` pode aparecer várias vezes: em `<title>`, na barra, na capa e no rodapé.
  - **Estrutura que o `montar.py` gera e o JS do template espera.** Todos os elementos abaixo são filhos diretos de `main.conteudo`:
    - por disciplina, `div.parte-titulo.cor-N#parte-d{i}[data-escopo=assuntos]`, com N de 1 a 6;
    - por tema, `div.tema-titulo#tema-{num}`;
    - cada bloco de assunto começa por `h2#a{tema}-{n}`;
    - a véspera abre com `div.parte-titulo.vespera#parte-vespera[data-escopo=vespera]` e tem, por assunto, `div.vgrupo` + `ul.checklist`.
  - **Paleta de partes** (`--acc`, `--acc-bg`, `--acc-bd`):

    | Classe | Cor |
    |---|---|
    | cor-1 | `#1e6b52` |
    | cor-2 | `#0f6674` |
    | cor-3 | `#2f5d8a` |
    | cor-4 | `#4b5563` |
    | cor-5 | `#7a3b69` |
    | cor-6 | `#3f6212` |
    | vespera | `#8a4b00` |

    A regra da véspera fica por último no CSS, para a regra `~ *` valer na ordem do documento.
  - **`config-exemplo.json`:** `{"tipo": "erradas", "titulo": "Revisão dos Erros", "subtitulo": "…", "disciplina": "Direito Administrativo", "marca_sub": "Atos · Controle · Processo", "doc_id": "dir-adm-erros-4821"}`.
  - **`plano-exemplo.json`:** formato do design §8, com `itens` como número. Tem 1 disciplina (`cor: 1`), 2 temas e 2 assuntos:
    - `a2-1`, peso 3, `itens: 3`, questões `E2,E3,E4`;
    - `a2-2`, peso 1, `itens: 1`, questão `E13`.
  - **`questoes-exemplo.json`:** no formato de `preparar`, com esses 4 ids.
  - **`bloco-referencia.html`:** o bloco aprovado (`docs/mockups/bloco-assunto-aprovado.html`) em formato de fragmento:
    - começa por `h2#a2-1` e não tem `<style>`;
    - tem `div.tag` e `data-q` nos `li` do cartão;
    - tem `h4.fechar` e chips com as classes do contrato;
    - **não** tem `.neg`, porque essa marca é aplicada pelo `montar`.
  - **`bloco-simples.html`:** bloco ● de `a2-2` (prazo decadencial, art. 54) com os mínimos do peso 1.

- [ ] **Step 1: Escrever os testes que falham** — `testes/test_contrato_template.py`

```python
def test_placeholders_presentes(dir_skill):
    t = (dir_skill / "referencia/template.html").read_text(encoding="utf-8")
    for ph in ["SUBTITULO","DISCIPLINA","MARCA_SUB","DOC_ID","CAPA_CARTOES","N_MATADORES","MAPA","TOC","ASSUNTOS","VESPERA"]:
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
```

- [ ] **Step 2: Rodar e ver falhar** — `python -m pytest testes/test_contrato_template.py -q` → FAIL.
- [ ] **Step 3: Escrever `template.html`.** Parta do template do `resumo-material-pdf` e aplique:
  - **Capa:** `{{CAPA_CARTOES}}`, a legenda "Como ler as marcas" e as dicas.
  - **Corpo:** `{{MAPA}}`, `{{ASSUNTOS}}` e `{{VESPERA}}`, seguido de `div.checklist-rodape` ("0 de {{N_MATADORES}} dominados").
  - **CSS:** o dos mockups aprovados, para as classes do contrato, `.tema-titulo`, `.vgrupo`, `.tag`, os chips `duvida` (âmbar) e `regra` (roxo) e a paleta de partes.
  - **Busca:** escopos `tudo`, `assuntos` e `vespera`, lidos do `data-escopo` da `parte-titulo` anterior.
  - **Checklist:** lê **todos** os `.checklist li` do documento. A numeração é contínua (`counter-reset` em `#parte-vespera`) e o progresso é salvo por índice.
  - **Impressão:** `.matadores` e chips com `print-color-adjust: exact`; `.erro-card li` sem quebra interna.
- [ ] **Step 4: Escrever `guia-componentes.md` e os exemplos.** O guia lista:
  - cada componente do design §6.3, com o HTML exato;
  - os títulos e chips de cada tipo de resumo;
  - a tabela de mínimos por peso;
  - as marcas da §6.4, deixando claro que `.neg` é automática;
  - as regras de escrita da §6.6.

  Os exemplos seguem a Interface.
- [ ] **Step 5: Rodar e ver passar** — `python -m pytest testes -q` → todos PASS.

---

### Task 4: `montar.py`

**Files:**
- Create: `skill/scripts/montar.py`
- Create: `testes/test_montar.py`

**Interfaces:**
- Consumes: template e exemplos (Task 3); o resultado de `preparar` gravado como `questoes.json` (Task 2).
- Produces:
  - **`separar_blocos(fragmento: str) -> dict[str, str]`:** mapeia o id de cada `h2` para o HTML do bloco, do `h2` até antes do próximo `h2`.
  - **`checar_cobertura(questoes: list[dict], blocos: dict[str, str]) -> list[str]`:** devolve os ids que não aparecem em nenhum `data-q`.
  - **`aplicar_negacao(html: str) -> str`:** envolve `\b(não|nunca|jamais|nem|nenhum|nenhuma)\b` (sem diferenciar maiúsculas) em `<span class="neg">`. Só age em nós de texto e fica fora de `h2`, `h3`, `caption`, `thead`, `.chip`, `s.trocado`, `.certo` e `.neg`.
  - **`remover_data_q(html: str) -> str`.**
  - **`coletar_matadores(blocos: dict[str, str]) -> dict[str, list[str]]`:** mapeia o id do assunto para o HTML interno de cada `li` de `.matadores`.
  - **Funções de render:** `render_capa_cartoes(plano, config, n_matadores) -> str`, `render_mapa(plano, config) -> str`, `render_toc(plano) -> str`, `render_assuntos(plano, blocos) -> str` e `render_vespera(plano, matadores) -> str`.
  - **`nome_arquivo_final(export: dict) -> str`.**
  - **`montar(dir_trabalho: Path, dir_skill: Path) -> Path`:** lê `config.json`, `plano.json`, `questoes.json` e `fragmentos/*.html`. Grava `dir_trabalho/resumo.html` e devolve esse caminho. Levanta `MontagemError` quando:
    - alguma questão fica sem cobertura;
    - falta nos fragmentos um bloco do plano;
    - sobra um bloco que não está no plano;
    - sobra placeholder.
  - **CLI:** `python montar.py <dir_trabalho> <dir_skill>`. Imprime `ok <KB> KB | <n> assuntos | <n> matadores`, ou `ERRO: …` com código 1.

- [ ] **Step 1: Escrever os testes que falham** — `testes/test_montar.py`. A fixture `trabalho_exemplo(tmp_path)` copia os exemplos da Task 3 para `tmp_path` com os nomes `config.json`, `plano.json`, `questoes.json` e `fragmentos/grupo-1.html` (bloco-referencia + bloco-simples).

```python
def test_aplicar_negacao_palavra_inteira_e_idempotente():
    h = '<h2 id="a1-1">O que não é</h2><p>Não cabe; nunca. Nenhuma exceção, nem uma. Canãozinho.</p><span class="chip erro">Não</span>'
    out = aplicar_negacao(h)
    assert out.count('class="neg"') == 4
    assert '<h2 id="a1-1">O que não é</h2>' in out and 'chip erro">Não<' in out
    assert aplicar_negacao(out) == out

def test_aplicar_negacao_fora_de_trocado_e_certo():
    h = '<p><s class="trocado">não pode</s> <span class="certo">(não pode ser revogada)</span> e não se revoga.</p>'
    assert aplicar_negacao(h).count('class="neg"') == 1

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

def test_montar_duvidas_usa_rotulos_de_duvida(trabalho_exemplo, dir_skill):
    c = json.loads((trabalho_exemplo / "config.json").read_text(encoding="utf-8"))
    c.update(tipo="duvidas", titulo="Revisão das Dúvidas")
    (trabalho_exemplo / "config.json").write_text(json.dumps(c), encoding="utf-8")
    html = montar(trabalho_exemplo, dir_skill).read_text(encoding="utf-8")
    assert "3 dúvidas" in html and "3 armadilhas" not in html

def test_montar_documento_grande_duas_disciplinas(tmp_path, dir_skill):
    trab = fabricar_trabalho(tmp_path, disciplinas=2, assuntos=40, questoes=120, matadores_por_bloco=3)
    html = montar(trab, dir_skill).read_text(encoding="utf-8")
    assert html.count('data-escopo="assuntos"') == 2 and 'parte-titulo cor-2' in html
    vesp = html[html.index('id="parte-vespera"'):]
    assert vesp.count("<li") == 120 and vesp.count('class="vgrupo"') == 40

def test_nome_arquivo_final_preserva_nome_do_export():
    ex = {"arquivo": "Revisão Erradas TI - DES 01_ 01_07_2026 a 23_10_2026(Caderno filtrado + comentários).md"}
    assert nome_arquivo_final(ex) == "Resumo Revisão Erradas TI - DES 01_ 01_07_2026 a 23_10_2026(Caderno filtrado + comentários) (Claude).html"
```
`fabricar_trabalho` é um helper do próprio arquivo de teste. Ele escreve config, plano, questões e fragmentos mínimos válidos.

- [ ] **Step 2: Rodar e ver falhar** — `python -m pytest testes/test_montar.py -q` → FAIL.
- [ ] **Step 3: Implementar** as funções da Interface com BeautifulSoup:
  - **`render_assuntos`:** para cada disciplina, `parte-titulo cor-{disciplina.cor}`; dentro dela, um `tema-titulo` por tema; dentro do tema, o bloco de cada assunto, tirado dos fragmentos.
  - **Mapa:** cartões agrupados por tema, cada um com `span.peso` (●●●/●●/●) e a etiqueta `arm e` "N armadilhas" (erradas) ou `arm d` "N dúvidas" (dúvidas), tirada de `itens`.
  - **Véspera:** para cada assunto, `div.vgrupo` "{num} · {título}" seguido de `ul.checklist` com os matadores.
- [ ] **Step 4: Rodar e ver passar** — `python -m pytest testes -q` → todos PASS.

---

### Task 5: `checagens.py` (checagens estáticas)

**Files:**
- Create: `skill/scripts/checagens.py`
- Create: `testes/test_checagens.py`

**Interfaces:**
- Consumes: o HTML montado (Task 4) e o `plano.json`.
- Produces:
  - `@dataclass class Relatorio: falhas: list[str]; avisos: list[str]`
  - `checar(html: str, plano: dict) -> Relatorio`
  - **Constantes:**
    - `TERMOS_PROIBIDOS`: a lista das Global Constraints;
    - `PREAMBULOS`;
    - `MINIMOS_POR_PESO`:

      ```python
      {1: {"definicao": 1, "erro_card": 1, "box_regra": 1, "tabelas": 1, "matadores": 2},
       2: {"definicao": 1, "erro_card": 1, "box_regra": 1, "tabelas": 1, "box_nc": 1, "fechar": 1, "matadores": 3},
       3: {"definicao": 1, "erro_card": 1, "box_regra": 1, "tab_exp": 1, "tab_comp": 1, "box_nc": 1, "fechar": 1, "matadores": 4}}
      ```
    - `LIMIAR_DENSIDADE = 0.75`;
    - `MAX_CHARS_PARAGRAFO = 330`.
  - **Falhas** (design §9):
    - termo proibido (o relatório mostra o trecho);
    - CPF ou e-mail;
    - tabela fora de `.tabela-scroll`;
    - `h2` duplicado;
    - link `#` quebrado;
    - `h2` que não é filho direto de `main.conteudo`;
    - `data-q` ou `{{` que sobrou;
    - `li` do cartão sem `p.porque`;
    - `s.trocado` sem `span.certo` como próximo elemento;
    - bloco abaixo de `MINIMOS_POR_PESO`;
    - cartão com menos `li` que os `itens` do plano;
    - matador terminado em `?`.
  - **Avisos:**
    - preâmbulo;
    - `p` acima de `MAX_CHARS_PARAGRAFO`;
    - `tab-comp` com menos de 3 linhas no `tbody`;
    - densidade baixa: a média de caracteres de texto por item no último terço dos blocos fica abaixo de `LIMIAR_DENSIDADE` × a do primeiro terço. Só vale com 6 blocos ou mais.

- [ ] **Step 1: Escrever os testes que falham** — `testes/test_checagens.py`. As fixtures `html_ok` e `plano_ok` são o resultado de `montar` sobre o exemplo da Task 4.

```python
def test_exemplo_sem_falhas(html_ok, plano_ok):
    assert checar(html_ok, plano_ok).falhas == []

@pytest.mark.parametrize("trecho,termo", [
    ("segundo o professor", "professor"), ("o gabarito oficial", "gabarito"),
    ("a banca adora", "banca"), ("CESPE cobra", "CESPE"), ("segundo Thomas Erl", "Thomas Erl")])
def test_termo_proibido_falha(html_ok, plano_ok, trecho, termo):
    html = html_ok.replace('<p class="definicao">', f'<p class="definicao">{trecho} ', 1)
    assert any(termo in f for f in checar(html, plano_ok).falhas)

def test_bancada_nao_e_banca(html_ok, plano_ok):
    html = html_ok.replace('<p class="definicao">', '<p class="definicao">a bancada ', 1)
    assert checar(html, plano_ok).falhas == []

def test_item_sem_porque_falha(html_ok, plano_ok):
    html = re.sub(r'<p class="porque">.*?</p>', "", html_ok, count=1, flags=re.S)
    assert any("Por quê" in f for f in checar(html, plano_ok).falhas)

def test_trocado_sem_certo_falha(html_ok, plano_ok):
    html = re.sub(r'(<s class="trocado">.*?</s>)\s*<span class="certo">.*?</span>', r"\1", html_ok, count=1, flags=re.S)
    assert any("trocado" in f for f in checar(html, plano_ok).falhas)

def test_bloco_peso3_sem_comparativa_falha(html_ok, plano_ok):
    html = re.sub(r'<div class="tabela-scroll">\s*<table class="tab tab-comp">.*?</table>\s*</div>', "", html_ok, count=1, flags=re.S)
    assert any("a2-1" in f and "tab_comp" in f for f in checar(html, plano_ok).falhas)

def test_matador_pergunta_falha(html_ok, plano_ok):
    html = html_ok.replace("ambos por autotutela.", "ambos por autotutela?", 1)
    assert any("matador" in f for f in checar(html, plano_ok).falhas)

def test_preambulo_e_aviso_nao_falha(html_ok, plano_ok):
    html = html_ok.replace('<p class="definicao">', '<p class="definicao">Como vimos, ', 1)
    r = checar(html, plano_ok)
    assert r.falhas == [] and any("como vimos" in a.lower() for a in r.avisos)
```

- [ ] **Step 2: Rodar e ver falhar** — `python -m pytest testes/test_checagens.py -q` → FAIL.
- [ ] **Step 3: Implementar `checar`** com BeautifulSoup. Os termos são procurados no texto visível de `main.conteudo`, da capa e do mapa (fora de `<script>`/`<style>`), sem diferenciar maiúsculas, e com `\b` para `banca`.
- [ ] **Step 4: Rodar e ver passar** — `python -m pytest testes -q` → todos PASS.

---

### Task 6: `verificar.py` (Chromium, screenshots, A4)

**Files:**
- Create: `skill/scripts/verificar.py`
- Create: `testes/test_verificar.py`

**Interfaces:**
- Consumes: `checar` (Task 5); `montar` (Task 4), para gerar o HTML de teste.
- Produces: a CLI `python verificar.py <resumo.html> <plano.json>`.
  - **No terminal:** linhas `FALHA: …`, `AVISO: …` e `OK: …`. A última é `RESULTADO: <n> falha(s), <n> aviso(s), <n> página(s) A4`.
  - **Em `<pasta do html>/_verif/`:** `tela-375.png`, `tela-820.png`, `tela-1440.png` e `resumo.pdf`.
  - **Saída:** código 1 se houver alguma falha.

- [ ] **Step 1: Escrever os testes que falham** — `testes/test_verificar.py`, todos com `@pytest.mark.lento`.

```python
def test_verificar_exemplo_passa(trabalho_montado):
    p = rodar_verificar(trabalho_montado / "resumo.html", trabalho_montado / "plano.json")
    assert p.returncode == 0, p.stdout
    assert "RESULTADO: 0 falha(s)" in p.stdout
    for f in ["tela-375.png", "tela-820.png", "tela-1440.png", "resumo.pdf"]:
        assert (trabalho_montado / "_verif" / f).stat().st_size > 0

def test_verificar_detecta_falha_estatica(trabalho_montado):
    h = trabalho_montado / "resumo.html"
    h.write_text(h.read_text(encoding="utf-8").replace('<p class="definicao">', '<p class="definicao">o gabarito ', 1), encoding="utf-8")
    assert rodar_verificar(h, trabalho_montado / "plano.json").returncode == 1

def test_verificar_interativo_relata_cada_teste(trabalho_montado):
    out = rodar_verificar(trabalho_montado / "resumo.html", trabalho_montado / "plano.json").stdout
    for nome in ["busca", "marcador", "retomada", "checklist", "impressao", "sem rede", "sem erro de console"]:
        assert f"OK: {nome}" in out
```

- [ ] **Step 2: Rodar e ver falhar** — `python -m pytest testes/test_verificar.py -q` → FAIL.
- [ ] **Step 3: Implementar.** Rode `checar` primeiro. Depois use o Playwright síncrono, com o arquivo aberto por `file://`; toda requisição que não seja `file:` é abortada e contada.
  - **Lançamento do Chromium:** tente `chromium.launch()`. Se falhar, use como `executable_path` o `chrome.exe` mais novo em `%LOCALAPPDATA%\ms-playwright\chromium-*\chrome-win*\`. Se não existir nenhum, rode `python -m playwright install chromium` e tente de novo.
  - **Testes interativos.** Cada um imprime `OK: <nome>` ou `FALHA: <nome> — motivo`:
    - **busca:** tecla `/`, digitar **sem acento** a 1ª palavra (≥5 letras) do título do 1º assunto → aparece ≥1 `mark.busca`; `Escape` fecha e limpa;
    - **marcador:** rolar até o 1º `h2`, tecla `M` → existe `.marcado`; recarregar → continua;
    - **retomada:** rolar até 60%, recarregar → `scrollY > 0` e `#aviso.on`;
    - **checklist:** clicar no 1º `.checklist li` → ganha `.feito`; recarregar → continua; o rodapé diz "1 de N";
    - **impressao:** `emulate_media(media="print")` → `#topo` com `display: none`;
    - **sem rede** e **sem erro de console**.
  - **Screenshots:** página inteira nas três larguras.
  - **PDF A4:** `page.pdf(format="A4", print_background=True)`. As páginas são as ocorrências de `/Type /Page` (sem `s`) no arquivo; o número é informativo.
- [ ] **Step 4: Rodar e ver passar** — `python -m pytest testes -q` → todos PASS. Abra os `_verif/tela-1440.png` e `tela-375.png` do teste do exemplo e compare com `docs/mockups/`: marcas, cartão, matadores e véspera.

---

### Task 7: Orquestrador, prompts e rubrica (o conteúdo da skill)

**Files:**
- Create: `skill/SKILL.md`
- Create: `skill/referencia/prompts-agentes.md`
- Create: `skill/referencia/rubrica-revisor.md`
- Create: `skill/referencia/exemplos/diagnostico-exemplo.json`
- Create: `skill/scripts/modelo_esforco.py`
- Create: `testes/test_skill_docs.py`

**Interfaces:**
- Consumes: os comandos exatos das CLIs das Tasks 2, 4 e 6; o contrato da Task 3; os schemas do design §8.
- Produces:
  - **`SKILL.md`.** Frontmatter: `name: resumo-questoes-erradas` e uma `description` com os gatilhos e as exclusões do design §12, mais a frase "um export por resumo; erradas e dúvidas nunca juntas". Seções, nesta ordem:
    1. Missão.
    2. Regras invioláveis: as do `CLAUDE.md` do projeto.
    3. Modelo e esforço: design §11, com `python {SKILL}/scripts/modelo_esforco.py`.
    4. Pastas: fixas, da vez e comandos "adiciona / tira / quais são"; somente leitura.
    5. Um export por execução: com dois arquivos, duas execuções completas em sequência.
    6. Fluxo: Etapas 0–7 do design §7. Cada etapa traz o comando exato, o diretório de trabalho `%TEMP%\resumo-questoes-erradas\{AAAAMMDD-HHMM}-{slug}\` e o que mostrar ou perguntar ao usuário. Na Etapa 0, com `TIPO INDEFINIDO`, perguntar e rodar de novo com `--tipo`. Na Etapa 1, a regra das imagens omitidas: baixar para `entrada\imagens\` e examinar.
    7. Tabela de escala.
    8. Entrega: a mensagem do design §7, etapa 7.
    9. Tabela "Campos dos prompts": cada `{CAMPO}` usado em `prompts-agentes.md` e de onde vem o valor.
  - **`prompts-agentes.md`.** Quatro seções — `## Agente: Diagnóstico`, `## Agente: Pesquisa`, `## Agente: Redação` e `## Agente: Revisor` —, cada uma com um bloco de prompt literal. Conteúdo obrigatório:
    - **Diagnóstico:** regras do design §4.3 e §5.2; imagens omitidas; saída no schema de `diagnostico-exemplo.json`.
    - **Pesquisa:** fontes e ordem de autoridade (§5.1); pastas somente leitura; texto literal verificado com URL oficial; saída em `dossies/{assunto}.md`.
    - **Redação:** ler `guia-componentes.md` e `exemplos/bloco-referencia.html`; usar os títulos e chips do `{TIPO}`; escrever só o fragmento `fragmentos/grupo-{N}.html`; `data-q` em cada item; regras de escrita da §6.6; nada de texto corrido.
    - **Revisor:** a rubrica; o bloco de referência; saída em `revisao/lote-{N}.md`, com seções `## REPROVAÇÕES` e `## AJUSTES` por id de bloco.
  - **`rubrica-revisor.md`:** o design §10 inteiro, mais o controle de rodadas.
  - **`modelo_esforco.py`:** `descobrir(pasta_projetos: Path) -> tuple[str|None, str|None]`. Lê o `.jsonl` mais recente: o modelo é o do último `assistant` que não começa com `<`; o esforço é o do último `perTurnEffort`. A CLI imprime `modelo esforço`.

- [ ] **Step 1: Escrever os testes que falham** — `testes/test_skill_docs.py`

```python
def test_frontmatter(dir_skill):
    fm = (dir_skill / "SKILL.md").read_text(encoding="utf-8").split("---")[1]
    assert "name: resumo-questoes-erradas" in fm and "TEC" in fm and "NÃO use" in fm

def test_referencias_do_skill_md_existem(dir_skill):
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    for rel in set(re.findall(r"(?:referencia|scripts)/[\w./-]+\.(?:md|html|json|py)", s)):
        assert (dir_skill / rel).exists(), rel

def test_campos_dos_prompts_documentados(dir_skill):
    p = (dir_skill / "referencia/prompts-agentes.md").read_text(encoding="utf-8")
    s = (dir_skill / "SKILL.md").read_text(encoding="utf-8")
    for sec in ["Diagnóstico", "Pesquisa", "Redação", "Revisor"]:
        assert f"## Agente: {sec}" in p
    for campo in set(re.findall(r"\{([A-Z_]{3,})\}", p)):
        assert "{" + campo + "}" in s, campo

def test_diagnostico_exemplo_tem_campos(dir_skill):
    reg = json.loads((dir_skill / "referencia/exemplos/diagnostico-exemplo.json").read_text(encoding="utf-8"))[0]
    for k in ["id","disciplina","tema","assunto","ponto_cobrado","itens","regra_que_decide","base_legal","conexos","alerta_gabarito"]:
        assert k in reg
    for k in ["tipo","antes","trocado","correto","depois","por_que"]:
        assert k in reg["itens"][0]

def test_modelo_esforco(tmp_path):
    d = tmp_path / "proj"; d.mkdir()
    (d / "s.jsonl").write_text('{"type":"assistant","message":{"model":"claude-opus-5-5"}}\n{"perTurnEffort":"xhigh"}\n', encoding="utf-8")
    assert descobrir(tmp_path) == ("claude-opus-5-5", "xhigh")

def test_skill_instalada_pela_juncao():
    assert Path(r"C:\Users\Jorge\.claude\skills\resumo-questoes-erradas\SKILL.md").exists()
```

- [ ] **Step 2: Rodar e ver falhar** — `python -m pytest testes/test_skill_docs.py -q` → FAIL.
- [ ] **Step 3: Escrever os arquivos** conforme a Interface. Os prompts falam com o agente em português, citam os caminhos por `{DIR_TRABALHO}` e `{DIR_SKILL}` e nunca pedem `model`.
- [ ] **Step 4: Rodar e ver passar** — `python -m pytest testes -q` → todos PASS.

---

### Task 8: Execução real de ponta a ponta e calibração

Roda na **conversa principal**: é ela que dispara os agentes, e um subagente não consegue orquestrar outros.

**Files:**
- Create (saída): `Resumo Revisão Erradas TI - DES 01_ 01_07_2026 a 23_10_2026(Caderno filtrado + comentários) (Claude).html` na raiz, ao lado do `.md` de erradas.
- Create (saída): `Resumo Revisão Dúvidas TI - DES 01_ 01_07_2026 a 23_10_2026(Caderno filtrado + comentários) (Claude).html` na raiz, ao lado do `.html` de dúvidas.
- Modify:
  - `CLAUDE.md` (Estado atual);
  - `docs/2026-10-24-resumo-questoes-erradas-design.md` (§14, calibração);
  - o que a execução mostrar que precisa de ajuste em `skill/`.

- [ ] **Step 1: Resumo de erradas a partir do Markdown.** Rodar a skill sobre o `.md` de erradas de TI (8 questões), seguindo o `SKILL.md` ao pé da letra. O usuário precisa estar presente: as pastas da vez e a aprovação do plano são decisões dele.
- [ ] **Step 2: Resumo de dúvidas a partir do HTML.** Rodar a skill, em uma **execução separada**, sobre o `.html` de dúvidas de TI (5 questões).
- [ ] **Step 3: Conferir cada resumo.**
  - O `verificar.py` termina com `RESULTADO: 0 falha(s)`.
  - Abrir e olhar os screenshots.
  - Ler o HTML inteiro contra o design:
    - cada questão aparece como item, com os títulos e chips do tipo certo;
    - as marcas de leitura estão corretas;
    - a imagem omitida da Q4 de erradas (diagrama da SOA) foi examinada e aproveitada;
    - nenhum termo proibido aparece (inclui "Sommerville" e "Thomas Erl");
    - o último bloco é tão denso quanto o primeiro.
- [ ] **Step 4: Registrar.**
  - Anote no design §14 os tempos, o número de agentes por etapa e o que precisou de ajuste.
  - Atualize o "Estado atual" do `CLAUDE.md`.
  - Corrija na skill o que a execução revelou, sempre com o teste correspondente na suíte.
  - Rode `python -m pytest testes -q` → todos PASS.
