# Design — skill `resumo-questoes-erradas`

- **Data:** 2026-10-24
- **Status:** desenho aprovado pelo usuário ("faça a skill completa agora"). Construída em 2026-10-24/25 (plano em `docs/superpowers/plans/`); as decisões tomadas durante a construção estão na §13. Falta a primeira execução real com o usuário.
- **Modelos visuais aprovados:** `docs/mockups/` (abrir no navegador). Eles são parte desta especificação.
- **Legenda de autoria:** sem marca = decidido pelo usuário. **[escolha do designer]** = decisão tomada na conversa sem objeção do usuário, pode ser revista. **[construtor]** = deixado para quem implementar.

---

## 1. Intenção e porquê

O usuário estuda para concurso, a prova está chegando e ele **nunca revisou os erros**. Ele exporta do TEC Concursos o caderno com as questões que errou (e, num export separado, as que acertou com dúvida). A skill transforma esses exports em **um HTML de revisão consolidado por assunto**, focado exatamente no ponto em que ele errou ou hesitou, mais o mínimo de assunto conexo necessário para acertar da próxima vez.

O problema que ela resolve não é falta de conteúdo: é material que o aluno **não lê**. Nas palavras dele: "não quero algo enfadonho que eu comece a ler e depois pare, ou que eu saiba que precisarei ler mas não irei ler porque fica muito texto corrido ou conteúdo desnecessário. Tem que ser na medida, nem muito nem pouco." E: "não vai ser uma aula, em texto corrido".

**Teste de sucesso:** o aluno lê o documento até o fim e, depois disso, acerta as questões que errou e as variações desses mesmos pontos.

## 2. Metas, não-metas e anti-metas

**Metas**
- Um bloco **por assunto** (não por questão), consolidando todas as questões daquele assunto. Duas ou três questões costumam pegar pontos diferentes do mesmo assunto; juntar tudo deixa o bloco mais completo.
- Mesmo layout e mesmas ferramentas do `resumo-material-pdf` (cores, boxes, tabelas, grifos, negrito, bullets; % lido, busca, marcador, retomada, PDF A4), refinados com as marcas de leitura da §6.4.
- Qualidade e precisão **uniformes do primeiro ao último assunto**, para qualquer tamanho de entrada (o usuário pode mandar 100+ questões).
- Conteúdo complementado com o vault Obsidian, outras pastas escolhidas e conhecimento próprio verificado (como no `livro-didatico-erros`).

**Não-metas**
- Não resolve questão a questão, não reproduz questões, não gera questões novas.
- Não é livro didático nem aula em texto corrido (isso é o `livro-didatico-erros`).
- **Não há limite de páginas, nem mínimo nem máximo.** O tamanho sai do conteúdo; o foco é qualidade.
- Só aceita o export da extensão do usuário (TEC Concursos), em **HTML ou Markdown**. Outras plataformas e PDFs de questões estão fora de escopo.
- **Nunca junta arquivos.** Cada export gera o seu próprio resumo: um para erros, outro para dúvidas. Juntar faria perder o foco do conteúdo.
- Nunca escreve, altera ou apaga nada nas pastas consultadas.

**Anti-metas** (se acontecer, falhou, mesmo funcionando)
- Texto corrido, parágrafos longos em sequência, tom de aula.
- Conteúdo que não ajuda a acertar a questão.
- Últimos assuntos mais rasos ou menos precisos que os primeiros.
- Artigo, súmula, julgado ou autor inventado; paráfrase apresentada entre aspas como se fosse texto literal.
- Banca, órgão, ano, número de questão, nome de cursinho/plataforma, "professor", "gabarito", "enunciado" ou dados pessoais no texto do resumo.

## 3. Onde roda e estrutura do projeto

- **Claude Code local** (Windows 11, Python 3.15). Dependências de runtime: `beautifulsoup4` (extração e montagem), `playwright` (verificação), `pypdf` (PDFs das pastas) e `cryptography` (para o pypdf abrir PDF com AES); a Etapa 0.2 do `SKILL.md` confere e instala com `pip`, e o `verificar.py` instala só o Chromium. Não roda no claude.ai, porque precisa ler pastas do disco.
- **Fonte única da skill dentro deste projeto**, instalada por junção de diretório **[escolha do designer]**:
  - fonte: `C:\Claude-Code\resumo-questoes-erradas\skill\`
  - instalada em: `C:\Users\Jorge\.claude\skills\resumo-questoes-erradas` → junção (`mklink /J`, não exige administrador) apontando para a fonte. Outras skills do usuário já são links e funcionam.
- Árvore prevista:

```
C:\Claude-Code\resumo-questoes-erradas\
├── CLAUDE.md                         orientações para manter o projeto
├── docs\
│   ├── 2026-10-24-resumo-questoes-erradas-design.md   (este arquivo)
│   └── mockups\                      modelos visuais aprovados
├── amostras\                         exports de teste: legado\ e ti\ (reais), sinteticas\ e partes\ (gerados pela extensão)
├── ferramentas\                      utilitários do projeto, fora da skill: gerar_amostras.mjs
├── testes\                           suíte pytest (python -m pytest testes -q) e requirements.txt
├── skill\
│   ├── SKILL.md                      instruções do orquestrador
│   ├── pastas-fixas.json             lista editável de pastas fixas
│   ├── referencia\
│   │   ├── template.html             layout fixo (derivado do template do resumo-material-pdf)
│   │   ├── guia-componentes.md       contrato HTML entre redatores e template
│   │   ├── prompts-agentes.md        prompts literais dos agentes
│   │   ├── rubrica-revisor.md        reprovação × ajuste, rodadas
│   │   └── exemplos\                 config, plano, lote de diagnóstico, bloco de referência
│   └── scripts\
│       ├── extrair_tec.py            export TEC (ou as partes de um .md) → questoes.json + imagens embutidas
│       ├── montar.py                 fragmentos + plano → HTML final (cobertura, contador, título do cartão, negação, véspera)
│       ├── checagens.py              checagens estáticas do HTML (termos, mínimos, marcas, chips); usado pelo verificar e pelas conferências
│       ├── verificar.py              checagens + testes no Chromium, screenshots, PDF A4
│       ├── ler_pdf.py                texto de PDF das pastas (pypdf)
│       ├── baixar_texto.py           texto cru de página oficial, sem a redação revogada (lei literal)
│       ├── baixar_imagem.py          imagem de questão para a ferramenta Read (baixa; SVG vira PNG)
│       └── modelo_esforco.py         modelo e esforço da conversa
└── Revisão Erradas Direito Administrativo 01_ ... .html   export de exemplo (14 questões C/E)
```

- Referência de origem: `C:\Users\Jorge\.claude\skills\synced\b416ddc5-bcce-4f63-bf90-b6a411668895_2bd8c9c7-7623-4e8f-8da2-37593ede928b\resumo-material-pdf\` (template, `montar.py`, `verificar.py`, prompts, rubrica). Aquela skill foi escrita para o ambiente do claude.ai (`/home/claude`, `/mnt/user-data/outputs`, `device_commit_files`); aqui tudo precisa funcionar com caminhos Windows.

## 4. Entradas

### 4.0 Quem gera o export (contrato com a extensão do usuário)

O "export do TEC" é gerado pela **extensão de Chrome do próprio usuário**, projeto `C:\Claude-Code\extensao-tec` (renderizador: `extensao-chrome\src\render\html.js`, função `renderHtmlDocument`). O formato **mudou em 2026-10-24 à tarde** e continua evoluindo. Por isso:
- `extrair_tec.py` lê **HTML e Markdown**, porque o usuário tem e continua gerando os dois: HTML **legado** (o da amostra das 11:31, §4.1), HTML **atual** (§4.1.1) e **Markdown** (§4.1.2). O Markdown é o formato recomendado (escrito pela extensão para IA, com metadados explícitos), mas nenhum é obrigatório.
- O formato do export é um **contrato entre os dois projetos**: mudou o `html.js`, `markdown.js`, `resposta-aluno.js`, `como-ler.js`, `questao-status.js`, `select-alternativas.js`, `plano-gravacao.js`, `filename.js`, `images.js`, `ficha-questao.js`, `imagens-md.js`, `comentario-completo.js` ou `assunto-caminho.js` da extensão → conferir e atualizar `extrair_tec.py` e regenerar as amostras.
- Amostras no formato atual são **geradas com o próprio renderizador da extensão** (via `node`, importando os módulos dela): `ferramentas\gerar_amostras.mjs` grava `amostras\sinteticas\` e `amostras\partes\` (um export Markdown em 3 partes, com `renderMarkdownDocuments` + `planejarGravacao`) **[construtor]**. O teste `testes\test_amostras_extensao.py` regenera as amostras com a extensão atual numa pasta temporária e as lê: uma mudança da extensão que o leitor não acompanha falha ali (pulado sem `node`).
- Modo de exportação: desde 2026-10-25 a extensão não tem mais "Todas as assertivas" (modo `original`). Toda questão de múltipla escolha sai com o gabarito + o erro do aluno (ou, sem erro, a incorreta mais marcada), e as Certo/Errado saem inteiras (§4.1.1). Recomendado ao usuário: exportar em Markdown com a extensão atual (schema 2, §4.1.2). A skill continua aceitando exports antigos.

### 4.1 Estrutura do export — formato legado (observada na amostra)

Arquivo único `.html`, grande por causa de fontes embutidas em base64 (a amostra de 14 questões tem ~160 KB). Elementos relevantes:

| Elemento | Seletor | Conteúdo |
|---|---|---|
| Cabeçalho do caderno | `header.ec-doc-cabecalho > h1` | Nome do caderno (ex.: "Revisão Erradas Direito Administrativo 01: …") |
| Info | `.ec-doc-info` | "N questão(ões) exportada(s) de N • escopo • N comentário(s) • exportado em AAAA-MM-DD" |
| Aviso | `.ec-doc-aviso` | Imagens que não puderam ser incorporadas (ficaram como link remoto) |
| Questão | `div.questao` | Um por questão |
| Cabeçalho da questão | `.ec-questao-cabecalho` | `.ec-questao-numero` (Q1), `a.ec-questao-link` (#id TEC), depois "Disciplina • Assunto TEC" separados por `•` |
| Enunciado | `article .questao-enunciado-texto` (o primeiro) | Comando + item |
| Alternativas | `ul.questao-enunciado-alternativas > li` | `li.correcao` = alternativa correta pelo gabarito (`span.ec-tag-gabarito` "(gabarito correto ✓)"); `li.erro` = demais (`span.ec-tag-incorreta`) |
| Comentário | `.ec-comentario > .questao-enunciado-texto` | Comentário do professor: explicação, transcrições de lei, citações doutrinárias, jurisprudência |

Pontos que o parser precisa tratar no formato legado:
- **O export legado não registra a resposta do aluno.** Em Certo/Errado de um export de *erradas*, a resposta do aluno é o oposto do gabarito. Em múltipla escolha, não dá para saber qual alternativa ele marcou.
- **Formato:** 2 alternativas "Certo"/"Errado" → `CE`; caso contrário → `ME`.
- Texto vem com HTML do editor (spans com estilos inline, `&nbsp;`, entidades). Extrair texto limpo **preservando** quebras de parágrafo e listas do comentário (transcrições de lei dependem disso).
- Questões com imagem não incorporada: marcar `imagens_remotas: true` para o diagnóstico saber que pode faltar informação.

### 4.1.1 Formato atual (extensão a partir de 2026-10-24 à tarde)

Diferenças em relação ao legado (conferir sempre no `html.js` da extensão):
- Página de estudo navegável: barra, `nav#ec-sumario`, `div.ec-layout > main.ec-folha`, `nav.ec-nav-q`, um `<script id="ec-estudo-dados" type="application/json">` (só `id` e `numero` — não serve como fonte de conteúdo) e script do MathJax. As questões continuam em `div.questao` com o mesmo miolo.
- **Frase de escopo** `p.ec-doc-escopo` logo abaixo do `h1` (escrita pela extensão justamente para a IA saber o tipo):
  - erros: "Todas as questões contidas nesse arquivo o aluno errou e precisa aprender os assuntos."
  - dúvidas: "Todas as questões contidas nesse arquivo o aluno acertou, mas ficou em dúvida e precisa reforçar os assuntos."
  `.ec-doc-info` também traz "escopo: …" e, desde a versão de 2026-10-24 22:52 (commit `af42a4a`), "filtro: manual (o próprio aluno separou as questões)" ou "filtro: automático (a extensão separou as questões pelo histórico do aluno)".
  - Desde essa versão o escopo é **sempre** `erros` ou `duvidas` (o "tipo de caderno" que o aluno escolhe no painel, nos dois filtros), com a frase. É o tipo explícito, e o 1º critério da §4.2. Exports anteriores podem trazer `escopo: filtrado` e nenhuma frase (caso das amostras de TI).
- **Resposta do aluno** etiquetada na alternativa: `span.ec-tag-aluno` com um destes cinco textos (`src\lib\resposta-aluno.js`):
  - numa incorreta: "sua resposta — errou", "você já errou esta (depois acertou)", "você também já marcou" (só nos exports anteriores a 2026-10-25), "sua resposta neste caderno — errou";
  - na correta, quando a última resolução foi acerto: "sua resposta — acertou, mas ficou em dúvida entre as outras" (`span.ec-tag-aluno.ec-tag-aluno-acerto`). Até 2026-10-25, só nos exports de dúvidas; desde a versão de 2026-10-25 (commit `f1fa95d`), em qualquer export, porque segue o histórico real: numa questão de erradas que o aluno errou e depois acertou, a correta leva o acerto com dúvida e a incorreta, "você já errou esta (depois acertou)". Nas dúvidas, sem ela, a favorita ainda não foi respondida.
  O leitor falha com mensagem clara diante de um texto que não conhece.
- **Alternativas** (`src\lib\select-alternativas.js`): desde a versão de 2026-10-25 (commit `f1fa95d`), regra única `ultima-resolucao`: gabarito + o erro mais recente do aluno (errou na última resolução: a que ele marcou; acertou depois: a do último erro; nunca errou: a incorreta mais marcada pelos usuários). No máximo 2 alternativas. Antes havia os modos `tudo` (gabarito + a mais marcada), `erradas` (gabarito + a que ele marcou), `meus-erros` (gabarito + erro mais recente + erro anterior) e `original` (todas).
- **Nomes de arquivo** (`src\lib\plano-gravacao.js`, `tituloExportacao`, sanitizado por `src\lib\filename.js`): `{caderno} - Erradas|Dúvidas - Filtro manual|Filtro automático[ - parcial N de M]`; "parcial" só quando o site interrompeu a exportação. O título do documento é o mesmo texto. Exports anteriores: sufixos `(Erros)`, `(Dúvidas)`, `(Caderno filtrado)`.
- **Imagens:** a extensão embute no HTML, como `data:image/…`, toda imagem que consegue baixar (`src\lib\images.js`); a que falha fica com o link remoto e `data-inline-failed`, e o cabeçalho avisa "N imagem(ns) não puderam ser incorporadas". O `extrair_tec.py` grava as embutidas em `entrada\imagens\{id}-{k}.{ext}` (`imagens_locais`) e lista as remotas em `imagens`. Desde 2026-10-29 isso vale também para as imagens do CDN do TEC (`cdn.tecconcursos.com.br`), que antes saíam sempre com `data-inline-failed` (o content script não as baixava por falta de CORS; agora o service worker as baixa).
- **Completude:** "X questão(ões) exportada(s) de N" em `.ec-doc-info` e, se houver, "N questão(ões) falharam e não foram incluídas" em `.ec-doc-aviso`.
- **Schema 2: ficha de dados por questão** (extensão a partir de 2026-10-29; `src\lib\ficha-questao.js`, `src\render\html.js`). Aditivo: o miolo da questão não muda.
  - `<meta name="tec-export-schema" content="2">` no `<head>`. Só com ela o leitor procura a ficha; sem a meta, o HTML segue como antes (todos os campos novos ficam `None`); com outro valor, `ERRO` pedindo para atualizar o `extrair_tec.py`.
  - `<dl class="ec-ficha">` logo depois de `.ec-questao-cabecalho`, com `<dt>chave</dt><dd data-campo="chave">valor</dd>`. As nove chaves, nesta ordem: `id_questao`, `link` (o `dd` tem um `<a>`), `tipo` (`Certo/Errado` ou `Múltipla escolha`), `materia`, `assunto` (caminho completo, separado por " › "), `gabarito` (`Certo`/`Errado` por extenso nas C/E; a letra nas ME), `sua_resposta`, `historico` e `comentario`. O leitor acha cada dado pelo `data-campo`, nunca pelo texto do `dt`. `span.ec-ficha-alerta` (o "⚠ errou 2 vezes ou mais") e `span.ec-ficha-aviso` ("possivelmente incompleto") só dão cor.
  - Valores: `sua_resposta` = a da **última** resolução, com `(acertou)`/`(errou)` (ex. `Certo (errou)`; `em branco`; só a letra sem gabarito); `historico` = `N erro(s), M acerto(s)[; última resolução em dd/mm/aaaa][ — ⚠ errou 2 vezes ou mais]` (alerta a partir de 2 erros), ou `nunca resolvida`; `comentario` = `sim` | `possivelmente incompleto` | `não tem` | `não incluído` | `não obtido`. Qualquer campo sem dado sai `não disponível`, e o leitor o trata como ausente (nunca como matéria "não disponível").
  - O aviso do comentário cortado (`div.ec-comentario-incompleto`: "⚠ Comentário possivelmente incompleto: o texto do TEC termina em “…”, sem pontuação final.") fica dentro de `.ec-comentario`, irmão de `.questao-enunciado-texto`: o seletor `.ec-comentario > .questao-enunciado-texto` já o deixa fora do texto do comentário.
  - `.ec-questao-cabecalho` não muda (matéria • **folha** do assunto): dele continuam vindo `tec_id`, `disciplina` e `assunto_tec`. A ficha dá só os campos novos (§8).
- Até 2026-10-25 existia o modo de alternativas **"erradas-duvidas"** (`selecao_alternativas` no Markdown): na questão errada mostrava o erro do aluno; na favoritada, a incorreta mais marcada pelos usuários. Era só um modo de seleção: o resumo continua sendo de um arquivo e de um tipo (§4.2).
- O caderno de dúvidas inclui **favoritas ainda não respondidas**.

### 4.1.2 Formato Markdown (`schema_version: 1` e `2`)

Gerado por `extensao-chrome\src\render\markdown.js`. Amostras reais (schema 1): os arquivos "Revisão Erradas/Dúvidas TI - DES 01 …" `.md` em `amostras\ti\`. O schema 2 (extensão a partir de 2026-10-29) acrescenta a ficha de dados por questão, o caminho completo do assunto, as imagens salvas ao lado do arquivo e o aviso de comentário cortado; as amostras dele são as de `amostras\sinteticas\` e `amostras\partes\`.
- **Frontmatter YAML** com, entre outros: `schema_version`, `titulo` (o título base, sem "— parte i de n"), `fonte`, `exportado_em`, `caderno_id`, `escopo` (`erros`/`duvidas`; `filtrado` nos exports anteriores a 2026-10-24 22:52), `filtro` (`manual`/`automatico`), `questoes_no_caderno`, `questoes_exportadas`, `questoes_com_falha`, `exportacao_interrompida`, `comentarios_exportados`, `imagens_omitidas`, `selecao_alternativas` e, nas partes, `parte` e `partes`. No schema 2 há também `imagens_salvas` e `imagens_salvas_nesta_parte`, `comentarios_possivelmente_incompletos` e `comentarios_possivelmente_incompletos_nesta_parte`, e `imagens_omitidas` passa a contar só as que falharam. O leitor confere `schema_version` 1 ou 2 (o índice das partes também tem `schema_version: 2`) e falha com mensagem clara se for outro. `questoes_no_caderno`, `questoes_com_falha` e `exportacao_interrompida` vão para o `export` do `questoes.json` (a Etapa 0 mostra o export incompleto); os contadores novos o leitor não usa.
- **Partes** (`src\render\markdown.js`, `MAX_CARACTERES_PARTE_MD` = 80.000, ~3.300 caracteres por questão, ou seja, acima de ~24 questões; nunca parte uma questão ao meio): a extensão grava, numa subpasta `{base}\`, os arquivos `{base} - parte N.md` (N com zero à esquerda pela largura do total: `parte 01` com 10 partes ou mais) e `{base} - índice.md` (sem questões; frontmatter com `tags: indice` e `titulo: "… — índice"`). Só o `# título` do corpo de cada parte diz "— parte i de n". As partes são **um** export (§4.2).
- **Imagens:** no schema 1 o Markdown nunca embute imagem; fica o link remoto (abaixo). No schema 2 a extensão salva as figuras em `imagens/` ao lado do arquivo (ver "Schema 2", abaixo).
- Seções de abertura ("Resumo operacional", "Como ler este arquivo", avisos `> ⚠`) — ignoradas pelo leitor.
- Cada questão:
  - `## Questão {n} — {Disciplina} › {Assunto}` (o primeiro nível é a disciplina; os demais, unidos por " › ", são o assunto). No schema 2 o título traz o **caminho completo** do assunto (`Matéria › … › assunto`) e o leitor não o usa mais para separar disciplina e assunto: vêm da ficha;
  - **schema 1:** frase "A Questão {n} (Certo/Errado), de …, tem gabarito **{letra}** e corresponde a [#{id}](url) no TEC Concursos." (sem "(Certo/Errado)" na múltipla escolha; "tem gabarito não disponível" quando faltar). **Schema 2:** a ficha de dados no lugar da frase (abaixo);
  - `### Enunciado` + texto;
  - `### Alternativas` (às vezes com aviso de alternativas omitidas) + itens `- **{L})** texto (gabarito correto ✓|gabarito incorreto ✗)[ — {etiqueta do aluno}]` (a etiqueta de acerto com dúvida vem depois de "(gabarito correto ✓)"); alternativas de várias linhas continuam com dois espaços de recuo;
  - `### Comentário do professor` + texto (**seção ausente** quando a questão não tem comentário);
  - imagens como `[imagem omitida: {descrição}]({url})`, às vezes dentro de outro link, e avisos `> ⚠ … imagem(ns) omitida(s)`.
- Etiquetas do aluno: as mesmas cinco do HTML atual (§4.1.1).
- **Schema 2: ficha de dados** (`src\lib\ficha-questao.js`): entre o título da questão e `### Enunciado`, uma linha `- chave: valor` por campo, sem negrito, nas mesmas nove chaves e na mesma ordem do HTML (`id_questao`, `link`, `tipo`, `materia`, `assunto`, `gabarito`, `sua_resposta`, `historico`, `comentario`; valores em §4.1.1). Exemplo:
  ```
  - id_questao: 3041622
  - link: https://www.tecconcursos.com.br/questoes/3041622
  - tipo: Certo/Errado
  - materia: Economia e Finanças Públicas
  - assunto: Economia e Finanças Públicas › Microeconomia › Demanda e Oferta
  - gabarito: Errado
  - sua_resposta: Certo (errou)
  - historico: 3 erros, 1 acerto; última resolução em 23/10/2026 — ⚠ errou 2 vezes ou mais
  - comentario: possivelmente incompleto
  ```
  O leitor só procura a ficha na abertura da questão (antes do primeiro `###`) e a usa quando há `id_questao`; sem ela (schema 1 e as **discursivas**, que continuam com a frase "A Questão {n} (discursiva)…" e que o leitor ainda não trata) cai na frase e no título, como antes. `tec_id` vem de `id_questao`; `disciplina`, de `materia`; `assunto_tec`, do **último trecho** de `assunto` (a folha, igual ao `assunto_tec` do HTML: o `SKILL.md` ordena os lotes por ele). `não disponível` em qualquer campo = ausente. `historico` com texto fora dos formatos conhecidos (`nunca resolvida`, `N erros, M acertos[; última resolução em dd/mm/aaaa]`, `não disponível`) é `ERRO`, como a etiqueta desconhecida.
- **Schema 2: imagens salvas.** A figura que a extensão baixou vira `![descrição](imagens/Q6-comentario-1.png)` (nome `Q{n}-{enunciado|alt-{letra}|comentario|padrao|forum}-{k}.{ext}`; PNG, JPEG, GIF ou WebP até 10 MiB; o rótulo escapa `[`, `]` e `\`), e o arquivo fica em `imagens/` ao lado do `.md`. Com imagem salva, o export de um documento vai para a pasta `{base}\` (`{base}.md` e `imagens\`); em partes, `índice`, `partes` e `imagens\` ficam na mesma subpasta. A figura que não baixou continua `[imagem omitida: …](URL)`. O leitor resolve `imagens/{arquivo}` em relação à pasta de **cada** `.md` (só esse nível: caminho com outra pasta ou `..` não vale) e as lista em `imagens_arquivo`; o `preparar` as copia para `entrada\imagens\` (§8). Arquivo que não está ao lado do `.md` → `AVISO:` no stderr e a imagem fica de fora: não há URL para baixar, então ela não vira `imagens_remotas` (o design antigo a tratava como remota).
- **Schema 2: aviso do comentário cortado.** Logo depois do comentário do professor: `> ⚠ Comentário possivelmente incompleto: o texto do TEC termina em “…”, sem pontuação final.` (o corte vem do próprio TEC, não da extensão). O `_corpo_secao` o tira do texto, como os outros avisos `> ⚠`; a situação fica em `comentario_situacao`.

### 4.2 Um resumo por arquivo e o tipo do arquivo

- **Cada export vira um resumo separado**, sempre. Erros e dúvidas nunca se misturam no mesmo documento (decisão do usuário: juntar faz perder o foco). Se o usuário passar dois arquivos de uma vez, a skill faz **duas execuções completas, uma depois da outra**, cada uma com seu plano.
  - **Exceção: as partes de um export Markdown** (§4.1.2) são um export só. O `extrair_tec.py` aceita vários arquivos só quando são partes do mesmo export (mesmo `caderno_id`, `titulo`, `escopo` e `partes`, sem parte repetida), junta-as na ordem das partes (a do frontmatter, não a dos argumentos) e só então numera as questões. Arquivos de exports diferentes → `ERRO: um export por resumo` (saída 1); o índice → erro específico ("passe as partes"); parte faltando, inclusive uma parte sozinha → `AVISO: faltam as partes …` e saída 0, e a skill pergunta ao usuário. O nome-base é o das partes sem o " - parte N" (= subpasta = índice); arquivos renomeados, sem base comum: o `titulo` sanitizado como no `sanitizeFilename` da extensão. **[ruling da construção]**
  - **O mesmo caderno em `.html` e `.md`** é um export em dois formatos: usa um só (o `.md` é o recomendado) e pergunta qual, se não estiver claro; o script recusa os dois juntos. **[ruling da construção]**
- O **tipo vale para o arquivo inteiro** (`erradas` ou `duvidas`). Ordem de decisão:
  1. Frase de escopo / `escopo` (HTML: `p.ec-doc-escopo` ou "escopo: …" em `.ec-doc-info`; Markdown: frontmatter) → `erros` ⇒ erradas; `duvidas` ⇒ dúvidas. Desde a versão de 2026-10-24 22:52 da extensão, todo export traz o escopo do tipo de caderno (§4.1.1): na prática, é este critério que decide.
  2. Nome do arquivo ou título: "errad", "erro" ⇒ erradas; "dúvid"/"duvid" ⇒ dúvidas (sem diferenciar maiúsculas e acentos). Nos exports anteriores (`escopo: filtrado`), os cadernos do usuário se chamam "Revisão Erradas …" e "Revisão Dúvidas …", e era este critério que decidia.
  3. Todas as questões com etiqueta de **erro** do aluno (as quatro de alternativa incorreta) e nenhuma com a de acerto com dúvida ⇒ erradas. A etiqueta de acerto não conta: senão um arquivo de dúvidas respondidas, sem escopo, viraria "erradas".
  4. Nenhuma pista → **pergunta** ao usuário.
- Ids internos estáveis por questão: `E1..En` num resumo de erradas, `D1..Dn` num de dúvidas.
- Export que mistura disciplinas → cada disciplina vira uma parte do documento, com cor própria **[escolha do designer]**.
- **Resposta do aluno:** real quando há etiqueta (`ec-tag-aluno` no HTML, " — {etiqueta}" no Markdown). Nas dúvidas, a de acerto com dúvida dá a correta (é a última resolução e vence um erro antigo da mesma questão); depois, a incorreta que ele marcou; por último, "você também já marcou". Nas erradas, vale o erro que ele marcou: o acerto com dúvida, que desde 2026-10-25 também aparece nas erradas, só diz que a última resolução foi acerto, e o resumo de erradas parte do erro **[construtor, 2026-10-28]**. Inferida (oposto do gabarito) só em C/E de erradas sem etiqueta (formato legado); desconhecida nos demais casos. Nas dúvidas, a etiqueta de acerto distingue "respondeu com dúvida" de "favoritou e ainda não respondeu" (questão sem nenhuma etiqueta); só os exports de dúvidas anteriores a ela não distinguem.

### 4.3 Do que cada questão vira um "item" de revisão

O item é a unidade do cartão "Onde você errou" (§6.3). Regras:

| Caso | Como montar o item |
|---|---|
| Errada, C/E, gabarito **ERRADO** (aluno disse Certo) | A afirmação continha uma troca. Reescrever a afirmação de forma direta (sem "julgue o item"), riscar o trecho trocado e pôr o correto ao lado, entre parênteses. |
| Errada, C/E, gabarito **CERTO** (aluno disse Errado) | A afirmação estava certa; o erro foi a crença do aluno de que algum trecho era falso. Montar a **versão falsa em que ele acreditou**, riscar o trecho e pôr o correto. O diagnóstico identifica qual trecho mais plausivelmente fez a afirmação parecer falsa, usando o comentário. |
| Dúvida (resumo de dúvidas) | Mesmo formato, com etiqueta **Dúvida**. O riscado mostra a ideia errada que fazia a afirmação parecer duvidosa. Não usar a inferência de resposta. Se a questão tiver histórico de erro ("você já errou esta"), continua Dúvida, e o "Por quê" pode dizer que ele já caiu nessa. |
| Errada, ME, **resposta conhecida** (`ec-tag-aluno`) | Item principal sobre a alternativa que ele marcou; se houver "você também já marcou" (exports anteriores a 2026-10-25), um segundo item sobre ela. |
| Errada, ME, resposta desconhecida | Um item por alternativa errada **tentadora** presente no export, usando o comentário para identificar quais são **[escolha do designer]**. |
| "Você já errou esta (depois acertou)" | Conta como **Armadilha** (ele caiu nela ao menos uma vez) **[escolha do designer]**. |
| Dúvida em favorita ainda não respondida | Conta como **Dúvida**; o item sai da alternativa incorreta presente no export (a mais marcada pelos usuários) **[escolha do designer]**. |
| Gabarito desatualizado ou contrário à lei | Item com etiqueta **"Regra mudou"** (§5.2) **[escolha do designer]**. |
| Questão que pega dois pontos distintos | Pode gerar dois itens. |

Todo item tem uma linha **Por quê** (uma ou duas frases). Nenhum item copia o enunciado literalmente.

## 5. Fontes de conteúdo

### 5.1 As fontes e a ordem de procura

**Ordem de procura (pedido do usuário, 2026-10-30).** Os agentes procuram o conteúdo nesta ordem:
1. **Comentário do professor** no export (HTML ou Markdown): explicação principal de cada questão. Transcrições de lei que ele traz são conferidas antes de irem entre aspas.
2. **Vault Obsidian** (pasta fixa de estudo): dicas, gatilhos, esquemas, tabelas, mnemônicos, pegadinhas, pontos que o diagnóstico pode ter deixado passar.
3. **Pastas indicadas pelo usuário** na execução: o mesmo papel do vault.
4. **Conhecimento do Claude**, só com certeza. Na dúvida, conferir (itens 5 e 6) ou omitir.
5. **Pasta de leis** (`D:\Google Drive\03-Inteligência Artificial (IA)\04-Leis Seca`, pasta fixa com `"papel": "leis"`): as normas por disciplina, convertidas das páginas oficiais, com as notas "Redação dada pela…"; o `.md` de preferência, o PDF (pelo `ler_pdf.py`) quando a norma só estiver nele. O texto vai entre aspas direto do arquivo, conferida a nota de redação e que o trecho não está riscado (`~~…~~`) nem revogado, sem passar pela web.
6. **Web**, para completar ou confirmar: norma que não está na pasta de leis, sinal de mudança posterior à data do arquivo, jurisprudência e o que as pastas não cobrem. Texto oficial (planalto.gov.br, portais do STF/STJ e equivalentes) pela cópia crua do `baixar_texto.py`.

É a ordem de **procura**, não de autoridade (o usuário confirmou). Texto apresentado como literal só sai da pasta de leis ou da fonte oficial. O diagnóstico procura no comentário, no conhecimento, na pasta de leis e na web; o vault e as pastas indicadas ficam com a pesquisa, que segue a ordem inteira.

Conflito entre fontes: vale a **regra atual** da lei/jurisprudência. Arquivo da pasta de leis com redação anterior à vigente também é divergência. A divergência aparece no plano (§7, etapa 2) e, no resumo, num box "Ponto de atenção" (§4.4 abaixo, §6.3).

**Divergências sempre apontadas (pedido do usuário, 2026-10-29).** Além de completar pela web o que o vault não cobre (§5.3), a skill aponta toda divergência: nota das pastas × fonte (o pesquisador confere cada nota que aproveita), comentário × fonte (o diagnóstico marca com "DIVERGÊNCIA:"), gabarito × lei ou doutrina majoritária, regra que mudou. Cada uma vira linha `- Onde: … · Diz: … · Vale: … · Fonte: …` no dossiê; o orquestrador as junta em `divergencias.json` (Etapa 3.3) e o `montar.py` gera o anexo "Divergências apontadas" no fim do resumo (§6.7). Os blocos continuam impessoais.

### 5.2 Gabarito desatualizado ou divergente

Quando a lei mudou depois da prova (ex.: Lei 14.230/2021 na improbidade) ou o gabarito contraria a lei:
- o resumo ensina **sempre a regra atual**;
- o item do cartão leva a etiqueta **"Regra mudou"** (roxa, `chip regra`) **[escolha do designer]**: a regra antiga aparece em `s.trocado` e a atual em `.certo`, entre parênteses; o "Por quê" explica o que mudou. Ex.: "Na improbidade, a sentença ~~se sujeita ao reexame necessário~~ (não se sujeita ao reexame necessário)". Nesse caso pode ser que, pela lei vigente, o aluno não tenha errado — o item ensina a regra atual do mesmo jeito;
- o item **conta** para o peso e para a etiqueta do mapa (entre as armadilhas, se veio de erradas; entre as dúvidas, se veio de dúvidas);
- quando houver detalhe que não cabe no item, o bloco ganha também o box **"Ponto de atenção"**, **sem citar banca nem ano**;
- o plano mostra essas divergências ao usuário antes da redação.

### 5.3 Pastas

- **Pastas fixas** ficam em `skill/pastas-fixas.json`. Valor inicial: o vault Obsidian
  `D:\Google Drive\03-Inteligência Artificial (IA)\Obsidian - Material Concursos` e, desde 2026-10-30, a pasta de leis
  `D:\Google Drive\03-Inteligência Artificial (IA)\04-Leis Seca` (§5.1).
  Formato: `[{"caminho": "...", "apelido": "Obsidian"}, {"caminho": "...", "apelido": "Leis Seca", "papel": "leis"}]` **[construtor]**: sem `papel`, pasta de estudo (`{PASTAS}` dos prompts); com `"papel": "leis"`, pasta de leis (`{LEIS}`). A Etapa 0 mostra o papel de cada uma, e qualquer fixa pode ficar de fora numa execução.
- **Antes de iniciar cada resumo**, a skill avisa quais pastas vai consultar e pergunta se o usuário quer incluir outras. Ele **cola o caminho** (sem janela de seleção). Também pode deixar uma fixa de fora só nesta execução. Caminho inexistente → avisa e segue.
- **Além das pastas, sempre** (pedido do usuário, 2026-10-28): conhecimento seguro + web. O que as pastas não cobrem (um assunto inteiro ou um ponto dele), a pesquisa completa pela web **sem perguntar**: fonte oficial primeiro; na falta dela, fonte técnica confiável, conferida em mais de uma; fórum, blog e cursinho só como pista. Literal só da pasta de leis ou da fonte oficial (desde 2026-10-30, a lei sai primeiro da pasta de leis, e a web completa ou confirma, §5.1). A pergunta do início é só sobre pastas.
- **Mudar a lista fixa** a qualquer momento, em qualquer conversa: "adiciona a pasta X às fixas", "tira a pasta Y", "quais são as pastas fixas?" → a skill edita/mostra `pastas-fixas.json`.
- **Somente leitura.** Nada é criado, alterado ou apagado. O vault tem um `CLAUDE.md` e scripts de build do livro didático: ignorar, não executar.
- Formato das notas do vault (observado): ~500 notas `.md`, organizadas por disciplina (Direito Administrativo tem poucas, mas sobre temas exatos das questões: organizações sociais, prescrição na improbidade, Lei 14.133). Cada nota é um par pergunta/resposta com seções **🎯 O que a questão cobra**, **🗝️ Gatilhos Mata-Questão** (tabela) e **🧠 Entendendo o Conceito**, às vezes tabelas comparativas e mnemônicos. A pesquisa deve garimpar especialmente os gatilhos e as tabelas.
- Tipos de arquivo nas pastas: `.md`, `.txt`, `.pdf`, `.html` **[construtor: ferramentas de extração]**. Pesquisar também em pastas de outras disciplinas quando o tema cruzar.
- O texto do resumo **nunca** indica de onde veio uma informação (sem nome de arquivo, nota, autor ou "segundo…").

## 6. O entregável

### 6.1 Arquivo

- **Um HTML só**, qualquer que seja o tamanho, autocontido (CSS e JS inline), funciona offline. Um arquivo único faz busca, % lido e marcador valerem para o material inteiro **[escolha do designer; o usuário pode pedir divisão]**.
- **Nome:** `Resumo {nome do export sem extensão, intacto} (Claude).html` — um export, um resumo.
- **Local:** a mesma pasta do export **[escolha do designer]**.
- Sem limite de páginas. O `verificar.py` só **informa** as páginas A4.

### 6.2 Anatomia do documento (ordem fixa) — ver `docs/mockups/documento-aprovado.html`

1. **Barra superior** (herdada): ☰ sumário, título + subtítulo curto, **% lido**, filete de progresso, **Buscar**, **Ir ao marcador**, **Marcar aqui**, **PDF A4**.
2. **Capa:** disciplina no alto, título **"Revisão dos Erros"** (erradas) ou **"Revisão das Dúvidas"** (dúvidas) **[escolha do designer]**, subtítulo de uma frase, dois cartões (**Assuntos · N blocos** e **Véspera da prova · N matadores**; com várias disciplinas, um cartão por disciplina + véspera), legenda **"Como ler as marcas"** (uma vez só, aqui) e dicas de atalho. Sem dados do aluno, logo ou banca.
3. **Mapa dos assuntos:** `p.definicao` explicando a ordem e os pesos; assuntos **agrupados por tema** (rótulo de tema com linha); um cartão por assunto com número, título, peso, resumo de uma linha e etiquetas **"N armadilhas"** (vermelho) / **"N dúvidas"** (âmbar).
4. **Assuntos** (parte verde, "Do erro à regra"): os blocos, agrupados pelos mesmos temas, em ordem didática (do conceito base para os derivados), **não** na ordem do arquivo. Numeração `tema.assunto` (1.1, 1.2, 2.1…).
5. **Véspera da prova** (parte âmbar): **todos** os bulletpoints matadores de todos os blocos, agrupados por assunto (rótulo "2.1 · título"), numeração contínua, clicáveis para marcar "dominado", progresso salvo, rodapé "X de N dominados" + "Limpar marcações". **Gerada automaticamente pelo `montar.py`** a partir dos `.matadores` de cada bloco, para nunca divergir do conteúdo **[escolha do designer]**.
6. **Anexo · Divergências apontadas** (parte violeta, só quando há divergência): §6.7.
7. **Rodapé.**

O **sumário lateral** segue os temas (e as disciplinas, se houver várias). A **busca** filtra por Tudo / Assuntos / Véspera **[construtor: com várias disciplinas, pode ganhar filtro por disciplina]**.

### 6.3 Bloco do assunto ("Modelo A consolidado") — ver `docs/mockups/bloco-assunto-aprovado.html`

Ordem fixa dos componentes:

| # | Componente | HTML (classe) | Conteúdo |
|---|---|---|---|
| 1 | Título | `h2 id="a{tema}-{n}"` | "2.1 Título do assunto" + `span.peso` |
| 2 | Contador | `div.tag` | "3 armadilhas neste assunto" / "2 dúvidas neste assunto" (um resumo é de um tipo só); o `montar.py` reescreve o texto a partir do `itens` do plano e do tipo **[ruling da construção]** |
| 3 | Definição | `p.definicao` | Uma frase: o que é o assunto |
| 4 | Onde você errou | `div.erro-card > ol > li` | Um `li` por item (§4.3): etiqueta (`chip erro` "Armadilha", `chip duvida` âmbar "Dúvida" ou `chip regra` roxa "Regra mudou") + afirmação com trecho riscado e correto entre parênteses; abaixo, `p.porque`. Título do cartão: "Onde você errou" (erradas) ou "Onde você hesitou" (dúvidas) **[escolha do designer]**, reescrito pelo `montar.py` a partir do tipo **[ruling da construção]**. Num resumo de erradas os itens são "Armadilha" ou "Regra mudou"; num de dúvidas, "Dúvida" ou "Regra mudou"; o chip do outro tipo no cartão é falha na verificação. |
| 5 | Regra que decide | `div.box.box-regra` | O critério que resolve as questões do bloco; quando o assunto é lei, o texto **literal verificado** entre aspas, com `<mark>` nas palavras decisivas |
| 6 | Tabela explicativa | `table.tab.tab-exp` | Ex.: "É ato administrativo propriamente dito?" — tipo · exemplos · é? · por quê |
| 7 | Tabela comparativa | `table.tab.tab-comp` | X × Y lado a lado, ≥3 linhas de dados |
| 8 | Ponto de atenção | `div.box.box-atencao` | Só quando a regra mudou ou há divergência (§5.2) |
| 9 | Números que caem | `div.box.box-numeros` | Só quando houver prazos/números relevantes |
| 10 | Não confunda | `div.box.box-nc` | Pares que se confundem |
| 11 | Para fechar o assunto | `h4` + `ul.bullets` | Assuntos conexos **necessários** para acertar, curtos |
| 12 | ⚡ Bulletpoints matadores | `div.matadores > ul > li` | `<strong>Conceito</strong>: afirmação` em uma linha; só afirmações completas, nunca perguntas |

**Escala pelo peso** **[escolha do designer, aceita pelo usuário]**. Peso = número de itens (armadilhas + dúvidas) do bloco: **●●● = 3 ou mais**, **●● = 2**, **● = 1**.

| Peso | Mínimo obrigatório |
|---|---|
| ● | 1–5, pelo menos uma tabela (explicativa ou comparativa), matadores (≥2). Demais só se houver confusão real ou conexo necessário. |
| ●● | ● + "Não confunda" + "Para fechar o assunto"; matadores ≥3 |
| ●●● | Todos os componentes 1–7, 10, 11; matadores ≥4 |

Os componentes 8 e 9 entram em qualquer peso quando o conteúdo pede.

### 6.4 Marcas de leitura (contrato visual)

| Marca | HTML | Visual | Onde e quando |
|---|---|---|---|
| **Trocado → correto** | `<s class="trocado">…</s> <span class="certo">(…)</span>` | Trecho cinza riscado em vermelho + correto em verde negrito, entre parênteses, logo ao lado | No cartão "Onde você errou" (e em "Não confunda", se ajudar) |
| **Negação** | `<span class="neg">não</span>` | Vermelho negrito | Toda ocorrência de **não, nunca, jamais, nem, nenhum/nenhuma** no texto do bloco e da véspera. **Aplicada automaticamente pelo `montar.py`** nos nós de texto dos blocos e dos itens da véspera, exceto em `h2`, `h3`, `h4`, `caption`, `thead`, `.chip`, `.box-t`, `.tema-titulo`, `.vgrupo`, `s.trocado`, `.certo` e `.neg` (títulos ficam como no mockup aprovado) **[escolha do designer]**. Os redatores **não** marcam à mão. |
| **Exceção** | `<span class="excecao">…</span>` | Grifo âmbar + sublinhado | Toda exceção/ressalva: "salvo…", "exceto…", "ressalvado…", "a não ser que…", "mas também…", listas de exceções. Marcada pelo redator (é semântica); o revisor confere. |
| **Por quê** | `<p class="porque"><b>Por quê</b>…</p>` | Etiqueta azul cheia + linha com fundo azul claro e filete azul à esquerda | Uma por item do cartão |
| **Destaque** | `<span class="destaque">` | Grifo verde | Ideia-chave |
| **Palavra decisiva em texto literal** | `<mark>` | Amarelo | Só dentro de transcrição de lei/súmula |

Ao lado do riscado não se repete "O certo": a correção já está entre parênteses, e a linha seguinte é o "Por quê".

### 6.5 Cores e papéis

| Cor | Papel |
|---|---|
| Vermelho | Armadilha, erro, negação |
| Verde | Correto; cor da parte "Assuntos" |
| Azul | Explicação e regra ("Por quê", "Regra que decide") |
| Âmbar | Dúvida, exceção, "Véspera da prova", "Ponto de atenção" |
| Roxo | Tabela comparativa, "Números que caem", etiqueta "Regra mudou" |
| Escuro + amarelo | Bulletpoints matadores (negação em vermelho claro e exceção em amarelo translúcido sobre o fundo escuro) |

Com várias disciplinas, cada parte ganha uma cor de destaque própria de uma paleta fixa **[construtor: definir 4–6 cores que não colidam com os papéis acima]**.

### 6.6 Regras de escrita

- Português brasileiro. Frases curtas. Bullets, tabelas e boxes; parágrafo de até 3 linhas e só como exceção.
- Fala direto com o aluno ("você"), impessoal quanto à origem.
- **Proibido no texto:** banca, órgão, ano, número de questão, nome de cursinho ou plataforma (inclusive TEC Concursos), "professor", "comentário", "gabarito", "enunciado", "julgue o item", nomes de autores como fonte ("segundo Di Pietro"). Súmulas, temas de repercussão geral e dispositivos legais **podem** ser citados (são conteúdo).
- **Exceção da lei literal [ruling da construção]:** dentro de texto entre aspas na "Regra que decide" (`.box-regra`), "professor", "gabarito" e "enunciado" não falham (a lei pode dizer "dois cargos de professor", CF art. 37, XVI): viram aviso para o revisor. "Comentário" sozinho é aviso em todo o documento (em TI, "comentário de código" é conteúdo); "comentário do professor" é falha. Bancas, autores, plataformas e dados pessoais são falha em qualquer lugar.
- Proibido preâmbulo: "como vimos", "é importante ressaltar", "vale destacar", "cabe lembrar", "vale lembrar".
- Cada informação aparece **uma vez**, no lugar de maior impacto (vale entre blocos também).
- Texto entre aspas apresentado como lei = literal e verificado. Paráfrase nunca vai entre aspas.
- Nunca inventar artigo, súmula, julgado, número ou atribuição.
- **Exceção do anexo (pedido do usuário, 2026-10-29):** o anexo de divergências (§6.7) nomeia a nota, a questão (número no caderno e no TEC), o comentário e o gabarito, porque existe para o aluno corrigir o material. A fonte aparece só como norma e dispositivo, sem URL nem caminho de arquivo (pedido do usuário, 2026-10-30). As checagens de termos não o percorrem.

### 6.7 Anexo · Divergências apontadas

- **Pedido do usuário (2026-10-29):** "aponte as divergências… incluir junto do html gerado". Fica depois da véspera e do rodapé dela, como título de parte `.parte-titulo.anexo` (cor violeta `#5a4a78`, `data-escopo="anexo"`, só no filtro Tudo da busca), com um grupo por assunto (`.vgrupo` "2.1 · título") e uma tabela `.tab.tab-div` com as colunas Onde, O que diz, O que vale e Fonte (texto, sem link; desde 2026-10-30, só a norma e o dispositivo ou o documento oficial e o item, como "CF, art. 165, § 2º": o comando 3.3 recusa a linha com URL ou caminho, `FONTE COM ENDEREÇO`). Entra no sumário como grupo "Anexo".
- **Gerado pelo `montar.py`** a partir do `divergencias.json` (lista de `{assunto, onde, diz, vale, fonte}`), que o orquestrador grava na Etapa 3.3 juntando as linhas dos dossiês. Sem divergência, o anexo não existe. Contrato do HTML: anexo do `guia-componentes.md`.

## 7. Orquestração

Diagrama aprovado: `docs/mockups/orquestracao-aprovada.html`. Um **orquestrador** (a conversa principal, com visão do todo) e agentes isolados (`Agent`, `general-purpose`). Quanto maior o arquivo, **mais** agentes em paralelo, para que nenhum agente escreva tanto que comece a encurtar.

**Diretório de trabalho:** `%TEMP%\resumo-questoes-erradas\{doc_id}\` com `entrada\`, `diagnostico\`, `dossies\`, `fragmentos\`, `revisao\`, `_verif\` **[escolha do designer]**. Os artefatos ficam até a entrega, para depuração.

| Etapa | Quem | Entrada | Saída |
|---|---|---|---|
| 0 · Preparar | Orquestrador + `extrair_tec.py` | Exports | `questoes.json`; premissas declaradas |
| 1 · Diagnóstico | 1 agente a cada ~15 questões, em paralelo | Lote de `questoes.json` | `diagnostico\lote-N.json` |
| 2 · Plano | Orquestrador | Todos os lotes | `plano.json`, `plano.md`, `config.json` → mostrado ao usuário, e a execução segue |
| 3 · Pesquisa | 1 agente por grupo de assuntos, em paralelo | Diagnóstico do grupo + pastas + web | `dossies\{assunto}.md` |
| 4 · Redação | 1 agente a cada ~5 assuntos, em paralelo | Diagnóstico + dossiês + guia | `fragmentos\grupo-N.html` |
| 5 · Montagem | `montar.py` + `verificar.py` | Fragmentos + plano | `resumo.html` + relatório |
| 6 · Revisão | 1 revisor a cada ~10 blocos, em paralelo | HTML + diagnóstico + dossiês + bloco de referência | `revisao\lote-N.md` |
| 7 · Entrega | Orquestrador | — | HTML na pasta do export + mensagem |

### Etapa 0 — Preparar
1. Descobrir modelo e esforço da conversa (§11).
2. Identificar os exports e seus tipos (§4.2). Rodar `extrair_tec.py` (num export Markdown em partes, todas as partes juntas) → `questoes.json` com ids internos estáveis (`E1..En` para erradas, `D1..Dn` para dúvidas) e as imagens embutidas gravadas em `entrada\imagens\`. Relatar: nº de questões por tipo, C/E × ME, com/sem comentário, com imagem remota ou embutida, export incompleto (interrompido, questões com falha, partes faltando).
3. Mostrar as pastas fixas e perguntar se há outras (§5.3).
4. Declarar as premissas: exports e tipos, nº de questões, pastas, estimativa de agentes por etapa, modelo · esforço de cada agente.

### Etapa 1 — Diagnóstico (paralelo)
- Lotes de ~15 questões **[escolha do designer; calibrar]**. Recomenda-se agrupar por assunto TEC antes de fatiar, para que questões vizinhas caiam no mesmo lote **[construtor]**.
- Para cada questão, o agente produz (schema na §8): disciplina, tema e assunto propostos, ponto cobrado, item(s) do cartão (§4.3) já com trecho trocado e correto, por quê, regra que decide, base legal (com indicação se o texto literal veio do comentário e precisa verificação), exceções, números, conexos necessários, alerta de gabarito (desatualizado/divergente).
- Confere o gabarito contra a lei/jurisprudência vigente e sinaliza divergências.
- **Imagens omitidas:** quando a questão tem imagem omitida com link (`imagens_remotas`), e o enunciado ou o comentário depende dela, o agente baixa a imagem para `entrada\imagens\` com o `baixar_imagem.py` e a examina (ferramenta de leitura de imagem). SVG, que a ferramenta não mostra, o script converte em PNG. O conteúdo da imagem (diagrama, tabela) vira texto no diagnóstico. Link quebrado → segue sem ela e registra.
- **Imagens embutidas ou salvas:** as que vieram dentro do HTML, ou ao lado do `.md` (schema 2), já estão em `entrada\imagens\` (`imagens_locais`); o agente as examina do mesmo jeito (a embutida em `.svg` passa antes pelo `baixar_imagem.py`, que grava o `.png` ao lado).
- **Gabarito nulo:** decide pela lei vigente e pelo comentário, registra em `observacoes`, nunca supõe o gabarito.

### Etapa 2 — Plano (orquestrador)
- **Consolidar assuntos** entre lotes (questões do mesmo assunto que caíram em lotes diferentes são juntadas aqui; só o orquestrador vê todos os lotes).
- Agrupar assuntos em **temas**, definir a **ordem didática**, os **pesos** e a numeração.
- Repartir os assuntos em **grupos de até 5** (equilibrando pelo nº de itens), que servem tanto para a pesquisa quanto para a redação. O comando 2.8 do `SKILL.md` confere `plano.json` × `plano.md` (itens, peso, o grupo de cada assunto, no máximo 5 por grupo) antes de preparar os grupos.
- Busca rápida nas pastas (nomes de arquivo e termos-chave) para uma **cobertura preliminar** por assunto **[construtor: forma da busca]**.
- Gerar `doc_id` (slug + 4 dígitos), `config.json` (título, subtítulo, disciplina(s), marca_sub) e `plano.md`.
- **Apresentar ao usuário e seguir:** tabela tema → assuntos (peso, nº de itens, cobertura das pastas), alertas de gabarito e estimativa de agentes. Desde 2026-10-28 não se espera aprovação (§12).

### Etapa 3 — Pesquisa (paralelo)
- Um agente por grupo. Segue a ordem de procura (§5.1): lê o diagnóstico e o comentário inteiro das questões do grupo, procura no vault e nas pastas indicadas (somente leitura), confere o **texto literal** de cada dispositivo citado na pasta de leis (e na web, quando a norma não está nela ou mudou depois do arquivo) e a jurisprudência, e levanta dicas, esquemas, tabelas, mnemônicos, pegadinhas e conexos que o diagnóstico não trouxe. O que as pastas não cobrem, completa pela pasta de leis e pela web sem perguntar (§5.3).
- O texto literal sai do arquivo da pasta de leis (conferida a nota de redação e sem trecho riscado ou revogado) ou de uma **cópia crua** da página oficial, gravada por `scripts\baixar_texto.py` (sem a redação revogada, que no Planalto só se distingue no HTML pelo riscado `<strike>`/`<s>`/`<del>`), nunca de uma leitura resumida da web, que pode parafrasear; ao citar, nada de resumir ou parafrasear entre aspas **[ruling da construção]**. PDFs das pastas: `scripts\ler_pdf.py`; o que não for lido, inteiro ou em parte, vira a linha "PDF não lido" do dossiê e vai para a entrega.
- Saída: um dossiê por assunto com o texto legal verificado (com o caminho do arquivo da pasta de leis ou a URL da fonte oficial, uso interno), o que veio das pastas (com caminho do arquivo, **só para uso interno** do revisor), os acréscimos sugeridos e as divergências, uma por linha no formato `- Onde: … · Diz: … · Vale: … · Fonte: …` (§5.1).
- **3.3 Divergências:** o orquestrador junta essas linhas em `divergencias.json` (comando do `SKILL.md`, que troca o caminho da nota por "apelido · caminho" e o id interno pelo número da questão), revisa repetições e acrescenta as que só ele viu.

### Etapa 4 — Redação (paralelo)
- Um agente por grupo (~5 assuntos) **[escolha do designer; calibrar]**, todos com o **mesmo prompt literal** e o mesmo `guia-componentes.md`.
- Cada `li` do cartão leva `data-q="E3"` (id interno) para a checagem de cobertura; o `montar.py` remove esses atributos no final.
- O orquestrador confere rápido cada fragmento ao chegar (o bloco "CONFERÊNCIA" do prompt, com `checagens.py`): nº de `h2` = nº de assuntos do grupo, itens = plano, termos proibidos, componentes por peso, chips do tipo do resumo.

### Etapa 5 — Montagem e verificação (scripts) — §9
O orquestrador **abre e olha** os screenshots antes de seguir.

### Etapa 6 — Revisor de qualidade (paralelo)
- Um revisor a cada ~10 blocos **[escolha do designer; calibrar]**. Cada revisor recebe também um **bloco de referência** (o primeiro bloco ●●● do documento) para calibrar a profundidade, garantindo que os últimos fiquem no mesmo nível.
- Aplica `rubrica-revisor.md` (§10) e grava `revisao\lote-N.md` com **REPROVAÇÕES** e **AJUSTES** por bloco.
- **Ajustes:** o orquestrador aplica por find/replace com `assert s.count(antigo) == 1`, nos fragmentos, e remonta.
- **Reprovações:** o bloco volta a um redator (mesmo prompt, só o bloco reprovado + o texto da reprovação).
- **No máximo 2 rodadas.** Na terceira, entrega e declara a pendência.
- Depois das rodadas, o orquestrador faz uma passada **entre blocos**: informação repetida em vários blocos (fica no de maior impacto) e contradições.

### Etapa 7 — Entrega
- Copiar `resumo.html` para a pasta do export com o nome da §6.1.
- Mensagem curta: assuntos e temas; nº de itens por tipo; páginas A4 medidas (informativo); agentes usados por etapa com modelo · esforço; o que o revisor apontou e foi corrigido; pendências; alertas de gabarito tratados; divergências apontadas (quantas, por tipo; a lista está no anexo); o que no export limitou o diagnóstico, com a sugestão para a extensão (registrada em `docs/sugestoes-extensao.md`); lembrete de que busca (`/`), marcador (`M`), retomada e checklist funcionam no arquivo aberto no navegador (não em janela anônima) e que **PDF A4** imprime paginado.

### Escala (padrões a calibrar no primeiro uso)

| Questões | Diagnóstico | Pesquisa / Redação (grupos de ~5 assuntos) | Revisor |
|---|---|---|---|
| 14 (amostra) | 1 | ~2 + ~2 | 1–2 |
| 50 | 4 | ~6 + ~6 | 3 |
| 100+ | 7+ | ~10 + ~10 | 5+ |

### Mecanismos anti-degradação
1. Nenhum agente escreve mais que ~5 assuntos.
2. Mesmo prompt literal e mesmo contrato de componentes para todos os redatores.
3. `verificar.py` (pelas checagens de `checagens.py`) confere, por bloco, a presença de componentes por peso, e compara a densidade do último terço dos blocos com a do primeiro: aviso se cair abaixo de 75% **[construtor: limiar]**. A densidade de um terço é **agregada**: a soma dos caracteres dos blocos do terço dividida pela soma dos `itens` deles (não a média das densidades por bloco). Só é medida com 6 blocos ou mais.
4. Revisores calibrados pelo bloco de referência.
5. Rastreabilidade total: toda questão de `questoes.json` precisa aparecer em ao menos um `data-q`; senão, falha.

## 8. Contratos de dados

**[construtor: nomes exatos dos campos]** — o essencial:

`questoes.json` (o que o `extrair_tec.py` grava)
```json
{"export": {"arquivo": "Revisão Erradas … .html", "titulo": "…", "escopo": "erros", "formato_export": "html-atual",
            "tipo": "erradas", "n": 14, "questoes_no_caderno": 14, "questoes_com_falha": 0, "exportacao_interrompida": null},
 "questoes": [{"id": "E3", "tec_id": "2156818", "numero": "Q3", "disciplina": "Direito Administrativo",
  "assunto_tec": "Atos Administrativos: Espécies, Classificação, Fases de Constituição",
  "formato": "CE", "enunciado": "…",
  "alternativas": [{"letra": "C", "texto": "Certo", "correta": true, "aluno": null},
                   {"letra": "E", "texto": "Errado", "correta": false, "aluno": "errou"}],
  "gabarito": "C", "resposta_aluno": "E", "resposta_origem": "etiqueta", "comentario": "…",
  "imagens_remotas": false, "imagens": [], "imagens_locais": ["entrada/imagens/E3-1.png"],
  "resposta_ultima": "Certo (errou)",
  "historico": {"erros": 3, "acertos": 1, "ultima_resolucao": "23/10/2026", "reincidente": true},
  "assunto_caminho": "Direito Administrativo › Atos Administrativos › Atos Administrativos: Espécies, Classificação, Fases de Constituição",
  "comentario_situacao": "possivelmente incompleto"}]}
```
- `aluno`: `errou`, `errou_depois_acertou`, `tambem_marcou`, `errou_neste_caderno`, `acertou_duvida` ou null (§4.1.1). `resposta_origem`: `etiqueta`, `inferida` ou null.
- **Campos da ficha do schema 2** (§4.1.1 e §4.1.2); **todos `null` num export sem ficha** (HTML legado e atual anteriores a 2026-10-29, Markdown schema 1, discursivas) e quando a ficha diz `não disponível`:
  - `resposta_ultima`: o `sua_resposta` cru da **última** resolução, com o veredito (`"Certo (errou)"`, `"C (acertou)"`) ou `"em branco"`. É um campo à parte: `resposta_aluno` continua vindo das etiquetas e, nas erradas, é o **erro** que ele marcou, mesmo quando a última resolução foi acerto (a ficha diria "C (acertou)").
  - `historico`: `{erros, acertos, ultima_resolucao, reincidente}`. `ultima_resolucao` é `"dd/mm/aaaa"` ou null; `reincidente` = `erros >= 2` (o mesmo limite do "⚠ errou 2 vezes ou mais" da extensão). `nunca resolvida` → 0 erros, 0 acertos, `reincidente` false.
  - `assunto_caminho`: `"Matéria › … › assunto"`, a árvore do TEC. Sem o índice do caderno a extensão cai em `"Matéria › assunto"`.
  - `comentario_situacao`: `sim`, `possivelmente incompleto`, `não tem`, `não incluído` (o aluno exportou sem comentários) ou `não obtido` (falha ao buscá-lo).
- **Não mudam de fonte nem de significado** (a ficha só acrescenta): `tec_id`, `disciplina`, `assunto_tec` (sempre a **folha** do assunto, nos dois formatos), `gabarito`, `formato`, `resposta_aluno` e `resposta_origem` (das etiquetas).
- **Imagens:** `imagens_locais` lista as embutidas do HTML e as salvas ao lado do `.md`, nesta ordem, com `{id}-{k}` contínuo. O `extrair_arquivo` devolve as do `.md` em `imagens_arquivo` (caminhos absolutos, só das que existem); o `preparar` as copia e remove o campo, de modo que o `questoes.json` nunca leva caminho da máquina nem `imagens_arquivo`/`imagens_embutidas`.
- Num export em partes, `export.arquivo` é `{base}.md` e o `export` ganha `partes` (os nomes, na ordem) e `partes_faltando` (os números).
- `questoes_no_caderno`, `questoes_com_falha` e `exportacao_interrompida` ficam null quando o formato não diz (o HTML só diz "interrompida" pelo nome "… - parcial N de M").

`diagnostico\lote-N.json` (um registro por questão)
```json
{"id": "E3", "disciplina": "…", "tema": "Atos administrativos", "assunto": "Atos que não se revogam",
 "ponto_cobrado": "…",
 "itens": [{"tipo": "armadilha", "antes": "A certidão ", "trocado": "pode ser revogada", "correto": "não pode ser revogada", "depois": " por conveniência e oportunidade.",
            "por_que": "…", "excecoes": [], "numeros": []}],
 "regra_que_decide": "…", "base_legal": [{"norma": "Súmula 473 STF", "dispositivo": "", "texto": "…", "fonte_do_texto": "comentario", "verificar": true}],
 "conexos": ["…"], "alerta_gabarito": null}
```

`fonte_do_texto` em `base_legal`: `"comentario"` (transcrito no comentário da questão) ou `"oficial"`, com `url` = o caminho do arquivo da pasta de leis ou o endereço da página oficial (desde 2026-10-30, §5.1).

`plano.json`
```json
{"doc_id": "dir-adm-erros-4821", "disciplinas": [{"nome": "Direito Administrativo", "temas": [
  {"num": 2, "nome": "Atos administrativos", "assuntos": [
    {"id": "a2-1", "num": "2.1", "titulo": "O que é, o que não é e o que não se revoga", "resumo": "…",
     "peso": 3, "questoes": ["E2", "E3", "E4"], "itens": 3, "grupo": 1}]}]}]}
```

Fragmento (`fragmentos\grupo-N.html`): só os blocos, cada um iniciado por seu `h2 id`, todos os elementos como filhos diretos (sem `<section>`/`<div>` envolvendo o bloco), sem `<style>`/`<script>`. O `montar.py` insere os títulos de tema e de parte.

## 9. Scripts

### `extrair_tec.py`
Export (ou as partes de um export Markdown) → `questoes.json` (§4.1, §8). Ignora fontes base64 e scripts; grava as imagens embutidas e copia as salvas ao lado do `.md` para `entrada\imagens\`. Saída 0 ok (com `AVISO:` se faltar parte, ou, no stderr, se faltar uma imagem salva), 2 tipo indefinido, 1 erro com mensagem clara: arquivo sem questões, `schema_version` (ou `tec-export-schema`) desconhecida, etiqueta do aluno ou `historico` da ficha desconhecidos, índice das partes, arquivos de exports diferentes.

### `montar.py`
1. Lê `config.json`, `plano.json`, fragmentos.
2. **Checa cobertura:** todo id de `questoes.json` aparece num `data-q`. Falha se faltar.
3. Insere títulos de parte (por disciplina, se várias) e de tema; ordena os blocos conforme o plano.
4. Aplica `.neg` automaticamente (§6.4).
5. Reescreve, em cada bloco, o contador (`div.tag`, a partir do `itens` e do tipo) e o título do cartão (`.erro-card > .t`, a partir do tipo) **[ruling da construção]**.
6. Gera capa, mapa (com etiquetas de armadilhas/dúvidas), sumário lateral por tema e a **Véspera da prova** a partir dos `.matadores`. A barra superior (`MARCA_SUB`) mostra "{disciplina(s)} · {config.marca_sub}" **[ruling da construção]**.
7. Remove `data-q`. Preenche o template. Falha se sobrar placeholder.
8. Com `divergencias.json` (opcional), gera o anexo "Divergências apontadas" (§6.7) e o link dele no sumário; item sem algum campo ou com assunto fora do plano é erro.

### `checagens.py`
As checagens estáticas do HTML (sem navegador), usadas pelo `verificar.py` e pela conferência de cada fragmento (Etapa 4, que passa o tipo do `config.json`; no documento montado, o tipo sai das etiquetas do mapa). O texto é procurado só onde o aluno lê: `main.conteudo` e a capa (nunca em `<script>`/`<style>`), menos o anexo de divergências (§6.6, exceção do anexo).
- **Falhas:** termos proibidos (§6.6: lista ampliada com Cebraspe, CESPE, FCC, FGV, VUNESP, TEC Concursos etc., com a exceção da lei literal), CPF/e-mail, tabela fora de `.tabela-scroll`, `h2` duplicado ou fora do plano, bloco do plano ausente, link interno quebrado, elemento de conteúdo que não é filho direto de `main.conteudo` (o JS do marcador depende disso), `data-q` remanescente, placeholder remanescente, cartão com número de itens diferente do plano, item sem `p.porque`, `s.trocado` sem `.certo` logo depois, chip do outro tipo no cartão, bloco abaixo do mínimo do peso (§6.3), matador terminado em "?" (também "?." e "?)."), e, dentro dos blocos, `<script>`, `<style>`, `<iframe>`, `<object>`, `<form>`, `<img>`, atributos `on…=` e `style=` e endereços `javascript:`.
- **Avisos:** preâmbulos, parágrafo com mais de ~3 linhas (330 caracteres; não vale dentro de `.box-regra`, onde mora a transcrição literal da lei **[ruling da construção]**), tabela comparativa com menos de 3 linhas, queda de densidade no último terço (§7), "comentário" sozinho e palavra de origem dentro da lei literal (§6.6).

### `verificar.py` (porte do `resumo-material-pdf`)
- Instala só o Chromium do Playwright, quando falta (`python -m playwright install chromium`). Os pacotes `pip` são conferidos e instalados na Etapa 0.2 do `SKILL.md`.
- Roda as checagens de `checagens.py` (falhas e avisos acima).
- **Testes interativos no Chromium:** busca (sem acento, filtros, Enter/Esc), marcador, retomada ao reabrir, checklist da véspera (persistência), impressão sem interface; screenshots em 375/820/1440 px; contagem de páginas A4 (informativa, sem faixa-alvo).
- Grava tudo em `_verif\`; código de saída 1 se houver falha. Nas falhas de rede e de console, cada endereço ou erro aparece uma vez.

### `ler_pdf.py`, `baixar_texto.py`, `baixar_imagem.py`, `modelo_esforco.py`
- `ler_pdf.py`: texto de PDF das pastas, por faixa de páginas, com pypdf (sem poppler) **[ruling da construção]**. `ERRO:` para PDF com senha, AES sem o `cryptography`, escaneado ou corrompido; `AVISO:` com as páginas sem texto.
- `baixar_texto.py`: texto cru de uma página oficial (charset do cabeçalho ou da página; iso-8859-1 lido como windows-1252), sem o texto riscado (redação revogada) e sem código **[ruling da construção]**.
- `baixar_imagem.py`: imagem de questão (endereço http/https/file ou arquivo local) gravada com a extensão certa; SVG é desenhado num `<img>` do Chromium (sem script nem rede) e gravado como PNG, ampliado para 600 px de largura no mínimo, com escala 2. `ERRO:` para link quebrado, arquivo que não é imagem ou SVG ilegível.
- `modelo_esforco.py`: o modelo e o esforço da conversa, pelo `.jsonl` mais recente (§11).

## 10. Rubrica do revisor

**Reprovação** (o bloco volta ao redator):
1. Item do cartão que **não corresponde ao erro real** da questão, ou questão sem item.
2. **Erro técnico**: afirmação incorreta de lei, doutrina ou jurisprudência; regra revogada ensinada como atual.
3. Texto **entre aspas que não é literal**, ou norma/súmula/julgado inexistente.
4. Bloco **abaixo do mínimo do peso** ou visivelmente mais raso que o bloco de referência.
5. **Texto corrido** ou conteúdo desnecessário em escala (padrão, não ocorrência isolada).

**Ajuste** (o orquestrador corrige):
- Termo proibido; exceção sem `.excecao`; "Por quê" ausente ou longo; matador que é pergunta ou tem mais de uma linha; tabela comparativa com menos de 3 linhas; informação repetida entre blocos; preâmbulo; conexo que não ajuda a acertar a questão; "Ponto de atenção" faltando onde houve alerta de gabarito.

**Rodadas:** no máximo 2 com reescrita; na terceira, entrega e declara a pendência em uma frase.

## 11. Modelo e esforço

Mesma regra do `resumo-material-pdf` (seção "Modelo e esforço" do SKILL.md dele):
- Todos os agentes usam o modelo e o esforço da conversa. No `Agent`, **omitir** `model` (o subagente herda o modelo) e **passar `effort`** com o esforço da conversa: o `Agent` tem esse parâmetro e, sem ele, o subagente roda no esforço padrão da definição (só um fork herda o esforço de quem o chama) **[ruling da construção]**. Nunca trocar em silêncio; modelo ou esforço diferente só com aprovação do usuário naquela conversa.
- Descobrir modelo/esforço lendo o `.jsonl` mais recente em `~/.claude/projects/*/` (adaptar o script para Windows).
- Mostrar a tabela de sugestões por tarefa (diagnóstico, pesquisa, redação, revisão, orquestração); se alguma sugestão diferir do atual, perguntar com `AskUserQuestion` ("Manter … em tudo (Recomendado)" / "Usar as sugestões").
- Na entrega, informar modelo · esforço de cada agente (o `effort` efetivamente passado).

## 12. Interação com o usuário

**Sempre prosseguir até o resumo final** (pedido do usuário, 2026-10-28). Terminada uma etapa, começa a seguinte, sem perguntar se pode seguir para os próximos agentes. Perguntas só para o que for muito relevante e mudar a estrutura ou o conteúdo do resumo:
1. **Início:** premissas, com as perguntas que mudam o resumo (pastas da vez, perfil de erro, modelo/esforço quando a sugestão diferir), de uma vez só.
2. **No meio, quando surgir:** tipo de export indefinido, parte faltando, regra mudou ou divergência que muda o que se ensina.
3. **Entrega**, que encerra a execução.

O plano é mostrado e a execução segue, sem pausa de aprovação. Comandos de manutenção de pastas: §5.3.

**Gatilhos do `SKILL.md`** **[construtor: redação final]**: "resumo-questoes-erradas", "resumo das questões erradas", "revisão dos erros", "resumo do caderno de erradas", "questões que errei", "questões com dúvida", export do TEC enviado com pedido de resumo/revisão. **Não usar** para resolver questões, livro didático, resumo de PDF de aula ou videoaula.

## 13. Quem decidiu o quê

**Usuário**
- Layout do `resumo-material-pdf` como base, melhorado; mesmas ferramentas.
- Pipeline de agentes (coleta, criação, verificação) com orquestrador e revisor de qualidade; quebrar em mais agentes quando o arquivo for grande; últimos assuntos com a mesma qualidade dos primeiros.
- Recursos do `livro-didatico-erros`: buscar e criar conteúdo, sem banca/órgão, foco em aprender.
- Nada de aula em texto corrido; "na medida".
- **Modelo A "Do erro à regra"**, **por assunto, consolidando** várias questões.
- Bulletpoints matadores em cada bloco.
- Marcas: trecho trocado **riscado** com o correto **entre parênteses ao lado**; "não"/"nunca" em **vermelho**; exceção com **grifo e sublinhado**; "Por quê" com destaque (azul aprovado).
- Véspera da prova com os matadores em checklist.
- Sem limite mínimo ou máximo de tamanho; qualidade acima de tudo.
- Pastas: fixas + da vez; aviso antes de iniciar; caminho colado; só leitura; vault Obsidian fixo.
- **Sempre prosseguir (2026-10-28):** a execução vai até o resumo final sem pausa para pedir licença entre etapas; perguntas só no início ou no meio, para o que mudar a estrutura (§12). Substitui a pausa de aprovação do plano.
- **Fontes da pesquisa (2026-10-28):** vault Obsidian + conhecimento verificado + web quando o vault não tiver o conteúdo, como regra fixa, sem perguntar a cada execução (§5.3).
- **Divergências apontadas (2026-10-29):** "o que não encontrar no Vault você segue o padrão de pesquisa e criação por conta própria e aponte as divergências. Deixe isso como regra na skill"; perguntado onde, respondeu "incluir junto do html gerado". Virou o anexo "Divergências apontadas" no fim do resumo (§5.1, §6.7). A forma (anexo depois da véspera, tabela Onde/Diz/Vale/Fonte, cor violeta, fora das checagens de termos, número da questão no caderno e no TEC) é escolha do construtor.
- **Sugestões para a extensão (2026-10-29):** "deixe essa informação no projeto para poder dar sugestões de melhorias nas minhas revisões e melhorias na extensão". O caminho da extensão (`C:\Claude-Code\extensao-tec`) e as sugestões por prioridade ficam em `docs/sugestoes-extensao.md`; a entrega diz o que no export limitou o diagnóstico. A extensão continua só de leitura a partir deste projeto. O vault também continua só de leitura: o usuário não quer que as notas apontadas no anexo sejam corrigidas pela skill.
- **Ficha de dados por questão e imagens locais no export (2026-10-29):** pedido do usuário, a partir de `docs/sugestoes-extensao.md` (itens 3, 6 e 8 e o caminho completo do assunto). Desenho na extensão: `C:\Claude-Code\extensao-tec\docs\superpowers\specs\2026-10-29-tipo-do-erro-e-ficha-do-export-design.md`; o usuário autorizou que o leitor desta skill mude junto com qualquer mudança de formato. Aqui só o **leitor** mudou (§4.1.1, §4.1.2, §8): usar os campos novos no plano, nos prompts e na rubrica (pesar a reincidência, por exemplo) ficou para depois, também por decisão do usuário.
- **Campos da ficha declarados ao diagnóstico (2026-10-29):** pedido do usuário. O prompt do diagnóstico (`prompts-agentes.md`) lista `resposta_ultima`, `historico`, `assunto_caminho` e `comentario_situacao`, diz o que cada um significa e que `resposta_aluno` continua sendo a resposta que vale (o lote já levava esses campos, e o agente via `resposta_ultima: "C (acertou)"` ao lado de `resposta_aluno: "B"` sem saber qual valia). Só declara; o uso deles no plano e na rubrica continua em aberto (§14).
- **Ordem de procura e pasta de leis (2026-10-30):** "ordem de procura de conteúdo para o resumo das questões: comentário do professor na questão, que está no html ou no markdown; vault do Obsidian; pasta indicada pelo usuário; conhecimento do Claude; para leis pode consultar as leis na pasta `D:\Google Drive\03-Inteligência Artificial (IA)\04-Leis Seca`, dê preferência para os arquivos em markdown; pesquisa web caso precise de complemento ou confirmação". Confirmou que é ordem de procura, não de autoridade, e que as divergências continuam reportadas; aceitou que o texto do `.md` vá entre aspas sem passar pela web (que entra só quando a norma não está na pasta ou mudou depois do arquivo, e o arquivo desatualizado vira divergência). Lembrou que o resumo não diz de onde tirou as informações e escolheu que a coluna Fonte do anexo mostre só a norma e o dispositivo (§5.1, §6.6, §6.7). A pasta de leis como fixa com `"papel": "leis"`, o campo `{LEIS}` dos prompts, o `.md` antes do PDF, a checagem `FONTE COM ENDEREÇO` do comando 3.3 e o diagnóstico sem vault (que fica com a pesquisa) são escolhas do construtor.
- Só export do TEC (extensão própria), em **HTML e Markdown** (os dois formatos suportados).
- **Um resumo por arquivo**: erros e dúvidas sempre separados, nunca juntar arquivos.
- Execução da construção com **subagentes**.
- Documento inteiro (capa, mapa por temas, véspera) aprovado.
- **Imagens SVG (2026-10-25):** o diagnóstico tem de ver também as imagens em SVG (fórmulas, esquemas); antes o agente as descartava como "não é imagem". Correção: `scripts\baixar_imagem.py`, usado nas remotas e nas embutidas `.svg`.

**Designer (aceitas na conversa, revisáveis)**
- Ordem dos componentes do bloco; escala por peso e regra do peso (●●● ≥3 itens).
- Ordem didática dos blocos; agrupamento por temas; numeração `tema.assunto`.
- "Por quê" no lugar de "O certo"; legenda das marcas só na capa.
- Etiqueta "Dúvida" em âmbar; títulos do cartão conforme o tipo.
- ME: itens das alternativas erradas tentadoras.
- Gabarito desatualizado: ensina a regra atual + "Ponto de atenção".
- Disciplinas como partes.
- Arquivo único; nome e local do arquivo; título "Revisão dos Erros".
- Véspera gerada automaticamente; `.neg` aplicado pelo script.
- Tamanhos de lote; diretório de trabalho em `%TEMP%`; skill no projeto com junção.

**Construtor** — tudo marcado **[construtor]** acima, mais: implementação dos scripts, ajuste do JS do template para a véspera agrupada (vários grupos, numeração contínua, um único progresso) e para o sumário por temas, paleta de partes, ferramentas de leitura de PDF nas pastas, forma da busca rápida da etapa 2.

**Rulings da construção** — decisões do controlador da construção (2026-10-24/25 e, no fim da lista, 2026-10-29), marcadas **[ruling da construção]** acima; nenhuma foi pedido do usuário, e todas podem ser revistas por ele:
- **Exemplos da skill:** o `bloco-referencia.html` mantém literalmente os textos e o markup do mockup aprovado; o `plano-exemplo.json` é um recorte com um tema só (o 2), com `a2-1` e `a2-2`.
- **Itens do cartão:** o número de itens é igual ao `itens` do plano (o plano define os itens; o redator escreve esses); um item pode cobrir duas questões (`data-q="E3 E7"`).
- **Montagem:** a negação vermelha fica fora de `h2`, `h3`, `h4`, `caption`, `thead`, `.chip`, `.box-t`, `.tema-titulo`, `.vgrupo`, `s.trocado`, `.certo` e `.neg` (§6.4); título de tema com espaço entre o número e o nome; `MARCA_SUB` = "{disciplina(s)} · {config.marca_sub}"; o `montar.py` reescreve o contador (`div.tag`) e o título do cartão a partir do plano e do tipo; bloco sem matadores não gera grupo na véspera (a checagem de mínimos já exige matadores).
- **Checagens:** termos proibidos procurados só no texto visível (não no CSS: `.chip.ok` tem `#b9dfcc`, que contém "fcc"); `<script>`/`<style>` (e as demais marcações proibidas) dentro dos blocos são falha; o aviso de parágrafo longo não vale dentro de `.box-regra`; a exceção da lei literal para as palavras de origem e "comentário" como aviso (§6.6); chip do outro tipo no cartão é falha.
- **Entradas:** o mesmo caderno em `.html` e `.md` é um export só; as partes de um export Markdown são um export só (§4.2).
- **Fontes:** PDFs das pastas pelo `ler_pdf.py` (pypdf vira dependência de runtime, com `cryptography` para AES); PDF não lido, inteiro ou em parte, é registrado no dossiê e na entrega; o texto legal literal sai da cópia crua do `baixar_texto.py` (ou, desde 2026-10-30, do arquivo da pasta de leis, §5.1), nunca de leitura resumida.
- **Agentes:** recebem `effort` igual ao esforço da conversa (§11); `model` continua omitido.
- **Leitor do schema 2 (2026-10-29):** (1) os campos que já existiam mantêm fonte e significado: `disciplina` e `assunto_tec` são a matéria e a **folha** do assunto nos dois formatos (no `.md` v2, o último trecho de `assunto`), e `resposta_aluno`/`resposta_origem` seguem das etiquetas (nas erradas, o erro marcado); a ficha traz a **última** resolução e entra só nos campos novos. (2) Nomes dos campos novos: `resposta_ultima`, `historico`, `assunto_caminho`, `comentario_situacao` e, internamente, `imagens_arquivo`. (3) Imagem salva que não está ao lado do `.md` → `AVISO:` no stderr, fica fora de `imagens_locais` e não vira `imagens_remotas` (não há URL). (4) `historico` fora dos formatos conhecidos e `tec-export-schema` diferente de 2 falham com mensagem clara, como a etiqueta desconhecida. (5) `reincidente` = `erros >= 2`.

## 14. Riscos e pontos em aberto

- **Formato do export em evolução:** a extensão do usuário mudou o export três vezes em 2026-10-24 (a última às 22:52: filtro manual/automático, escopo sempre do tipo de caderno, nomes "… - Erradas|Dúvidas - Filtro …", etiqueta de acerto com dúvida). As amostras do formato atual são geradas com o renderizador da própria extensão, e o `test_amostras_extensao.py` as regenera a cada execução da suíte; validar também com um export real atual assim que o usuário gerar um (de preferência no modo "Todas as assertivas", com C/E e ME).
- **Imagens remotas:** questões que dependem de imagem que não foi embutida podem ficar incompletas; o diagnóstico usa o comentário e o plano sinaliza.
- **Verificação online indisponível:** sem conferir o texto oficial, nada vai entre aspas como literal; o resumo parafraseia e o plano/entrega avisam.
- **Consumo:** com 100+ questões, a execução usa dezenas de agentes. É intencional (qualidade acima de custo), mas a estimativa deve aparecer nas premissas.
- **Junção de diretório:** se o Claude Code não carregar a skill pela junção, copiar a pasta e documentar no `CLAUDE.md` como sincronizar.
- **Dúvidas sem situação do aluno — resolvido na extensão (2026-10-24 22:52):** a correta acertada recebe "sua resposta — acertou, mas ficou em dúvida entre as outras", e o escopo diz o tipo do caderno. Questão de dúvidas sem nenhuma etiqueta = favorita ainda não respondida. Só os exports de dúvidas anteriores não distinguem; a skill trata todas como "Dúvida" de qualquer forma.
- **Imagens omitidas:** dependem do link continuar no ar; sem a imagem, o diagnóstico usa o comentário e registra a lacuna. Os links do TEC servem PNG, JPEG, GIF e também SVG (achado em 2026-10-25 num export real de Estatística: esquema de assimetria × box plot no comentário); o `baixar_imagem.py` cobre os cinco.
- **Calibração:** os tamanhos de lote e o limiar anti-degradação são estimativas; ajustar após o primeiro uso real com a amostra de 14 questões e, depois, com um export grande.
- **Primeiro uso real (2026-10-28):** export de erradas de TI, 10 questões C/E de Engenharia de Software (HTML legado, resposta inferida em todas). Plano com 7 assuntos em 4 temas e 11 itens. Agentes: 1 diagnóstico, 2 pesquisas, 2 redações e 1 revisor, em grupos de 3 e 4 assuntos (6 e 5 itens). A primeira montagem já saiu do `verificar.py` com 0 falhas. O revisor não reprovou nada e pediu 5 ajustes. Resultado: 19 páginas A4 e 42 matadores, cerca de 2,7 páginas e 6 matadores por bloco. Os lotes e grupos atuais bastaram nesse tamanho; falta testar com um export grande.
- **Achados do primeiro uso:**
  - Nesta máquina, o Read não renderiza o `_verif\resumo.pdf`, porque falta o `pdftoppm` (poppler). Para ver de perto, recortei o `resumo.html` por bloco com o Playwright, a 1100 px.
  - O `baixar_texto.py` não lê PDF. Nas fontes oficiais em PDF (Guia do Scrum, Roteiro de Métricas do SISP 3.0, syllabus CTFL 4.0), os agentes baixaram o arquivo e o leram com o `ler_pdf.py`.
  - Os prompts não têm campo para o perfil de erro do aluno, que ele informou na Etapa 0 ("não sabia o conteúdo"). Na execução, esse perfil entrou como a seção "Ênfase deste aluno" no `plano.md`. Ponto em aberto: virar um campo formal dos prompts?
- **Segundo uso real (2026-10-28):** erradas de TI, 8 questões C/E de Segurança da Informação (ISO/IEC 27001, 27005, keylogger, eavesdropping). 5 assuntos em 3 temas, 8 itens, num grupo só: 1 diagnóstico, 1 pesquisa, 1 redação e 1 revisor. A primeira montagem saiu com 0 falhas. O revisor não reprovou nada e pediu 2 ajustes. Resultado: 14 páginas A4 e 24 matadores.
- **Achados do segundo uso:**
  - As normas ISO/ABNT são pagas e o site da ISO devolve 403: nenhum texto delas pôde ir entre aspas. A fonte oficial em português que serviu para citar literalmente foi o Glossário de Segurança da Informação (Portaria GSI/PR nº 93/2021), que usa a terminologia antiga da 27005 (estimativa; reduzir/transferir). Por isso, os blocos de norma técnica ensinam por paráfrase e põem a diferença de edição num "Ponto de atenção".
  - O vault quase não cobre Segurança da Informação (1 nota em 5 assuntos). O usuário pediu, como regra, que a pesquisa use o vault, o conhecimento verificado e a web quando o vault não tiver o conteúdo. O prompt já permitia a web para conferir; a regra ficou escrita na skill (§5.3, `SKILL.md` seção "Pastas" e prompt de pesquisa, "O que as pastas não cobrem").
- **Contrato com a extensão atualizado (2026-10-28):** a versão de 2026-10-25 (`f1fa95d`) mudou etiquetas e alternativas (§4.1.1). O `extrair_tec.py` passou a dar, nas erradas, preferência ao erro sobre o acerto com dúvida (§4.2), o prompt do diagnóstico explica a etiqueta nas erradas e as amostras foram regeneradas. A versão de 2026-10-28 acrescentou o caderno de **questões discursivas** (`discursiva.js`), que a skill ainda não trata (sem amostra nem teste): ponto em aberto.
- **Terceiro uso real (2026-10-28):** erradas de TI, 11 questões de Redes (7 C/E, 4 ME). 6 assuntos em 4 temas, 11 itens, 2 grupos: 1 diagnóstico, 2 pesquisas, 2 redações e 1 revisor. 0 falhas na primeira montagem; o revisor pediu 4 ajustes. 17 páginas A4, 33 matadores.
- **Primeiro export grande (2026-10-28):** erradas de TI, 73 questões de Ciência de Dados e IA (61 C/E, 12 ME). 32 assuntos em 9 temas, 77 itens, 7 grupos de 3 a 5 assuntos (7 a 12 itens). Agentes: 5 diagnósticos, 7 pesquisas, 7 redações e 4 revisores, todos em paralelo por etapa. As 7 redações saíram com 0 falhas na conferência, a montagem com 0 falhas e sem aviso de queda de densidade no último terço; os revisores não reprovaram nada e pediram 24 ajustes (2 aplicados à mão: um trecho de várias linhas e um "apagar"). 80 páginas A4, 163 matadores, nenhum repetido entre blocos. Calibração: lotes de ~15 questões, grupos de até 5 assuntos e ~12 itens e revisor a cada ~10 blocos bastaram nessa escala; não foi preciso mudar a tabela de escala.
- **Achado do export grande:** o relatório do revisor às vezes traz o "Trecho atual" em várias linhas ou o "Trocar por" vazio; o orquestrador aplica esses à mão. Ponto em aberto: fixar no prompt do revisor um formato de uma linha para esses casos.
- **Quinto uso real (2026-10-28):** erradas de TI, 8 questões de Informática (7 de Excel, 1 de nuvem pública; 5 C/E, 3 ME), HTML legado com 5 imagens omitidas (planilhas), baixadas e transcritas pelo diagnóstico. 6 assuntos em 2 temas, 9 itens, 2 grupos: 1 diagnóstico, 2 pesquisas, 2 redações e 1 revisor, mais 1 reescrita e 1 revisor na rodada 2. O vault não tinha Excel: toda a base veio da documentação oficial de suporte da Microsoft. Perfil do aluno pedido na Etapa 0 ("não conhecia a função") e levado ao plano.md como "Ênfase deste aluno" (ficha de cada função e comparativa com as vizinhas). 0 falhas na primeira montagem; o revisor reprovou 1 bloco e pediu 3 ajustes; a rodada 2 aprovou. 15 páginas A4, 34 matadores.
- **Achados do quinto uso:** (1) a reprovação foi por aspas fora da "Regra que decide": um "Não confunda" punha entre aspas uma descrição oficial que não estava no "Texto legal verificado"; o revisor pegou, as checagens automáticas não. (2) As páginas da Microsoft em português trazem nomes em inglês ou de Portugal (#VALUE!, SE.S, SE.ERRO), a vírgula como separador e, na MÉDIAA, uma frase que contradiz o próprio exemplo: a pesquisa conferiu e o resumo usa os nomes e o ";" do Excel em português do Brasil. (3) Nesta máquina a ferramenta Read não renderiza PDF (falta o pdftoppm): a Etapa 5 manda ler o `_verif\resumo.pdf` com Read, e a conferência de perto foi feita com capturas por bloco no Chromium (Playwright). Ponto em aberto: pôr na skill um script de capturas por bloco como alternativa.
- **Sexto uso real (2026-10-29), primeiro com o anexo de divergências:** erradas de Economia e Finanças Públicas, 35 questões (28 C/E, 7 ME), HTML legado, 4 imagens omitidas (gráficos de oferta e demanda) baixadas e examinadas. 15 assuntos em 7 temas, 38 itens, 4 grupos (7 a 12 itens). Agentes: 3 diagnósticos, 4 pesquisas, 4 redações e 2 revisores. Perfil do aluno na Etapa 0: "não conhecia o conteúdo" (levado ao `plano.md` como "Ênfase deste aluno"). As 4 redações e a primeira montagem saíram com 0 falhas; os revisores não reprovaram nada e pediram 9 ajustes. 47 páginas A4, 93 matadores, 35 divergências no anexo (18 de notas do vault, em 16 notas; 13 de comentários; 3 de respostas oficiais; 1 regra mudou: IRPF da Lei 15.270/2025).
- **Achados do sexto uso:**
  - As notas do vault de Economia nasceram destas mesmas questões e várias têm erro: sinal trocado (NFSP −350, primário como despesas − receitas), mnemônico que inverte a cruzada, "literal" inventado da LC 214, CF art. 165, § 2º na redação anterior à EC 109. Conferir cada nota contra a fonte (regra nova) mostrou valor já no primeiro uso.
  - O Planalto recusou todas as conexões (WinError 10054) durante a execução inteira. Os pesquisadores copiaram o texto legal da compilação oficial atualizada da Câmara (Legin, "norma atualizada"), conferindo as notas de alteração. Ponto em aberto: escrever na skill essa fonte oficial alternativa.
  - O diagnóstico marcou como "regra_mudou" uma resposta oficial contrária à doutrina (E24, equidade horizontal × vertical), só para acionar o alerta; o chip "Regra mudou" diria algo falso. O orquestrador trocou para "armadilha" com "Ponto de atenção" e a divergência foi para o anexo. Ponto em aberto: dizer no prompt do diagnóstico que gabarito × doutrina é `alerta_gabarito` "divergente" com item "armadilha".
  - Um `__pycache__` de 2026-10-28 em `skill/scripts` (alguém importou o `checagens` sem `dont_write_bytecode`) fez falhar 2 testes; apagado.
  - A ferramenta Bash colapsou `\` em `\` num heredoc; o comando 3.3 usa `chr(92)` para a barra invertida.
  - De novo sem `pdftoppm`: a conferência de perto foi feita com capturas por elemento no Chromium (capa, bloco ●●●, véspera, anexo, a 1440 e 375 px).
  - Fica de fora, por não ter resultado conferido: o julgamento no STF das alíquotas progressivas dos servidores (Tema 1.226), pautado para 28–29/10/2026.
- **Sétimo uso real (2026-10-29):** erradas de Direito Tributário, 28 questões (19 C/E, 9 ME), HTML legado, 4 imagens omitidas (tabela de anterioridades, classificações, evasão × elisão × elusão), todas examinadas. 18 assuntos em 8 temas, 28 itens, 4 grupos (6 a 8 itens). Agentes: 2 diagnósticos, 4 pesquisas, 4 redações e 2 revisores. Perfil do aluno na Etapa 0: "confundiu regras parecidas" (no `plano.md`, "Ênfase deste aluno": pares lado a lado no "Não confunda" e nas comparativas). O plano juntou assuntos vizinhos que se trocam (proporcional × progressivo × seletivo; art. 106 × arts. 143 e 144; compensação × restituição × consignação). As 4 redações e a primeira montagem saíram com 0 falhas; os revisores não reprovaram nada e pediram 11 ajustes. 52 páginas A4, 98 matadores, 49 divergências no anexo (37 de notas do vault, em 22 notas; 7 de comentários; 4 de regra que mudou; 1 de resposta oficial).
- **Achados do sétimo uso:**
  - A LC 236, de 4/9/2026, mudou o CTN depois das provas (arts. 107, 113-A, 127-A, 138, 142, 146, 151, 156, 165-A, 168, 171-A a 171-C, 174, 194, 196 e outros). Só a compilação da Câmara a trazia (o Planalto seguiu recusando a conexão). O diagnóstico que leu essa compilação viu a mudança; o outro lote, sem ela, citou a redação antiga. O orquestrador avisou no `plano.md` ("Fontes oficiais já baixadas") e os pesquisadores reaproveitaram as cópias de `entradaontes`. Ponto em aberto: a Etapa 0 baixar uma vez a CF e o CTN atualizados para todos os agentes.
  - Divergência registrada errada pelo pesquisador: disse que a LC 236 incluiu no art. 146 a decisão administrativa ou judicial e o "mesmo sujeito passivo", quando só acrescentou a sentença arbitral. O orquestrador corrigiu no dossiê antes do anexo. Conferir as linhas de "regra mudou" contra a redação anterior.
  - O comando 3.3 marca como `FORA DO FORMATO` a linha `- Nenhuma.` (o prompt pede `Nenhuma.` sem marcador, mas dois pesquisadores puseram o hífen). Ponto em aberto: o comando aceitar `- Nenhuma.` em silêncio.
  - A resposta oficial de uma C/E ("a CF autoriza criar contribuições sociais para a educação" = Errado) contraria o art. 212, § 5º. O bloco ensinou o ponto seguro (competência residual só da seguridade) com "Ponto de atenção" e a divergência no anexo, sem perguntar ao aluno: as duas leituras cabem no bloco.
- **Oitavo uso real (2026-10-29):** erradas de Direito Constitucional, 13 questões (12 C/E, 1 ME), HTML legado, sem imagens. 10 assuntos em 6 temas, 15 itens, 2 grupos (7 e 8 itens). Agentes: 1 diagnóstico, 2 pesquisas, 2 redações e 1 revisor, todos Opus · high (o usuário manteve o esforço da conversa). Perfil do aluno na Etapa 0: letra da CF, institutos parecidos e jurisprudência do STF. O plano juntou E5 (reclamação × súmula vinculante) e E9 (repercussão geral × controle concentrado) num só bloco, pelo par "esgota ou não esgota as instâncias". As redações e a primeira montagem saíram com 0 falhas; o revisor não reprovou nada e pediu 7 ajustes. 25 páginas A4, 49 matadores, 14 divergências no anexo (8 de notas do vault, em 5 notas; 2 de comentários; 4 de regra que mudou).
- **Achados do oitavo uso:**
  - Três mudanças posteriores às provas, todas vistas só porque a pesquisa leu o texto atualizado (Planalto de novo recusando a conexão; Câmara e STF como fonte): EC 139/2026 (art. 31, § 1º, e art. 75), Lei 15.371/2026 (licença-paternidade a partir de 2027) e Lei 15.484/2026 (CPC, art. 988, § 5º: "será liminarmente indeferida" e a exigência de desacordo manifesto com o precedente). Nenhuma mudou a resposta; os blocos ensinam a redação atual com "Ponto de atenção". Reforça o ponto em aberto de baixar a CF atualizada uma vez na Etapa 0.
  - De novo `FORA DO FORMATO` para `- Nenhuma.` no comando 3.3 (cinco dossiês).
  - Sem `pdftoppm`: conferência visual por capturas de elemento no Chromium (bloco ●●●, bloco ●●, véspera, 375 px).
- **Nono uso real (2026-10-29):** erradas de Direito Administrativo 01 (a amostra de 14 questões da raiz), 14 C/E, HTML legado, resposta deduzida em todas, 1 imagem só por link (Q13, não necessária). 10 assuntos em 8 temas, 15 itens, 2 grupos (7 e 8 itens). Agentes: 1 diagnóstico, 2 pesquisas, 2 redações e 1 revisor, todos Opus · high (o usuário manteve o esforço da conversa). Perfil do aluno na Etapa 0: lei seca/literalidade e pegadinha de redação. O plano juntou E7 + E8 (controle) e E9 + E10 (improbidade) em blocos ●●. Redações e primeira montagem com 0 falhas; o revisor não reprovou nada e pediu 4 ajustes. 25 páginas A4, 41 matadores, 9 divergências no anexo (5 de notas do vault, em 3 notas; 2 de comentários/resposta oficial; 2 de regra que mudou com a Lei 14.230/2021).
- **Achados do nono uso:**
  - Vault raso em Direito Administrativo (8 notas): 6 dos 10 assuntos saíram só da web, com texto oficial (Câmara, STF, STJ; Planalto recusando a conexão de novo; Lei 14.133 atualizada só em PDF da Câmara).
  - Pela terceira vez, `FORA DO FORMATO` para `- Nenhuma.` no comando 3.3 (cinco dossiês). Vale ajustar o comando para ignorar essa linha.
- **Décimo uso real (2026-10-29):** erradas de Contabilidade Geral 01, 16 questões (8 C/E, 8 ME), HTML legado (o usuário preferiu seguir a re-exportar no schema 2), resposta deduzida nas C/E e desconhecida nas ME, 5 sem comentário, 2 imagens só por link (1 examinada). 11 assuntos em 6 temas, 19 itens, 3 grupos (5 a 7 itens). Agentes: 2 diagnósticos, 3 pesquisas, 3 redações e 2 revisores, todos Opus · high (o usuário manteve o esforço da conversa). Ênfase escolhida na Etapa 0: Lei 6.404 + CPCs. Redações e primeira montagem com 0 falhas; os revisores não reprovaram nada e pediram 6 ajustes. 32 páginas A4, 59 matadores, 22 divergências no anexo (11 de notas do vault; 6 de comentários; 1 de resposta oficial; 4 de regra que mudou).
- **Achados do décimo uso:**
  - Normas contábeis mudaram depois das provas, e só a leitura dos PDFs oficiais (CPC e resoluções da CVM) mostrou: CPC 18 (R2) → (R3) em 2025; CPC 12 → (R1) em 2023; CPC 26 → CPC 51 (IFRS 18) a partir de 2027 (Resolução CVM 237/2025, item C8). Também a EC 132/2023 (IPI com alíquota zero em 2027; ICMS extinto em 2033). Nenhuma mudou a resposta hoje; os blocos têm "Ponto de atenção".
  - Uma divergência do vault ("a DRA pode ser apresentada dentro da DMPL") foi conferida pelo orquestrador no CPC 26 rev. 23: o Apêndice A diz que é vedado apresentar a DRA apenas na DMPL.
  - Pela quarta vez, `FORA DO FORMATO` para `- Nenhuma.` no comando 3.3 (três dossiês).
  - A Firecrawl ficou sem créditos no meio da pesquisa; os agentes seguiram com a busca nativa e o curl, sem perda.
  - Sem `pdftoppm`, de novo: conferência visual por capturas de elemento no Chromium.
- **Contrato com a extensão atualizado (2026-10-29): schema 2.** A extensão passou a escrever a ficha de dados por questão (HTML e Markdown), o caminho completo do assunto, o histórico do aluno, as imagens do `.md` salvas em `imagens/` e o aviso de comentário cortado (§4.1.1, §4.1.2). O `extrair_tec.py` lê os dois schemas e os exports anteriores, e dá a cada questão `resposta_ultima`, `historico`, `assunto_caminho` e `comentario_situacao` (§8). `ferramentas/gerar_amostras.mjs` gera as amostras com histórico, caminho de 3 níveis, comentário cortado e a imagem salva (o `.md` de erradas passou para a subpasta `{base}\` com `imagens\`); os testes cobrem as duas pontas.
  - **Como foi validado:** só com `python -m pytest testes -q` e com as amostras regeneradas pela extensão real. A skill completa **não** foi rodada (decisão do usuário, nesta mudança): ficam para o próximo uso real conferir com um export do schema 2 gerado de verdade (HTML e Markdown, com imagem do CDN) e se a leitura do `extrair_tec.py` bate com o que a extensão escreve fora da amostra.
  - **Em aberto:** (1) o plano, os prompts e a rubrica ainda não usam os campos novos; o prompt do diagnóstico só os declara, dizendo que `resposta_aluno` vale (2026-10-29, §13) (pesar o assunto pela reincidência, destacar na véspera o que ele erra sempre, avisar ao diagnóstico que o comentário está cortado); (2) as discursivas seguem sem tratamento; (3) um `historico` fora do formato conhecido derruba a leitura do export: se a extensão mudar o texto, o erro aparece na hora e é preciso atualizar `_HISTORICO`.
- **Décimo primeiro uso real (2026-10-30):** erradas de AFO 01, 24 questões C/E, HTML atual de 28/10, anterior ao schema 2 (sem ficha; o usuário preferiu seguir a re-exportar). Resposta real (etiqueta) nas 24; 4 imagens só por link, todas baixadas e examinadas (E9 era só a folha de respostas preliminares). 13 assuntos em 6 temas, 28 itens, 3 grupos (8 a 11 itens). Agentes: 2 diagnósticos, 3 pesquisas, 3 redações e 2 revisores, todos Opus · Extra (`xhigh`), o esforço da conversa. Só o vault como pasta. Redações e primeira montagem com 0 falhas; os revisores não reprovaram nada e pediram 12 ajustes. 38 páginas A4, 66 matadores, 22 divergências no anexo (11 de notas do vault, em 8 notas; 8 de comentários; 3 de regra que mudou: EC 109/2021 na LDO, codificação da dívida ativa na natureza da receita e Lei 15.169/2025 nos royalties).
- **Achados do décimo primeiro uso:**
  - Quatro dos 12 ajustes foram o mesmo: bloco com divergência registrada sem "Ponto de atenção" (a2-1, a3-1, a5-3, a6-2). As checagens não pegam isso; só o revisor. Ponto em aberto: a conferência do fragmento avisar quando um assunto com linha em `divergencias.json` não tem `box-atencao` (aviso, não falha: o box só vale quando a prova pode cobrar as duas posições).
  - Uma divergência saiu com a história errada: o pesquisador disse que a "exceção autônoma para receitas próprias" era a redação da EC 3/1993, mas a redação antiga do art. 167, § 4º, já restringia a vinculação à garantia e aos débitos com a União. O revisor pegou; o orquestrador corrigiu o fragmento e a linha do `divergencias.json`. Segunda vez (ver o sétimo uso) que uma linha de "regra mudou" precisa de conferência contra a redação anterior.
  - Planalto recusando a conexão pela quinta execução seguida; a compilação da Câmara (até a EC 141/2026) serviu de novo. MCASP 11ª edição e MTO 2026 lidos inteiros em PDF oficial com o `ler_pdf.py`; a Portaria 42/1999 saiu do `.odt` do gov.br. Firecrawl sem créditos de novo, sem perda (busca nativa).
  - Nenhum `FORA DO FORMATO` no comando 3.3 desta vez: os pesquisadores escreveram `Nenhuma.` sem hífen.
  - Sem `pdftoppm`: conferência visual por capturas de elemento no Chromium (capa, bloco ●●●, véspera, anexo, a 1440 e 375 px).
- **Ordem de procura e pasta de leis (2026-10-30, pedido do usuário, §5.1 e §13):** responde em parte ao ponto em aberto da fonte oficial alternativa ao Planalto (sexto uso): a lei sai primeiro dos `.md` da `04-Leis Seca` (a CF até a EC 141/2026 e o CTN com a LC 236/2026, conferidos em 2026-10-30; a Lei 4.320 e a LRF de junho de 2026). **Validado só com o `pytest`**: a skill completa ainda não rodou com a mudança. No próximo uso real, conferir se os agentes acham o dispositivo na pasta, se tratam o trecho riscado (`~~`) como revogado e se a coluna Fonte do anexo sai só com norma e dispositivo.
