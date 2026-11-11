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
1. **Comentário do professor** no export (HTML ou Markdown): explicação principal de cada questão. Transcrições de lei que ele traz são conferidas antes de irem entre aspas. Desde 2026-11-11 (pedido do usuário) ele chega inteiro a três agentes: o diagnóstico o condensa (o `apoio` leva tudo o que ele ensina e ajuda a acertar), a pesquisa o confere e o redator o lê junto com o diagnóstico e o dossiê; o revisor confere se o que ele ensina chegou ao bloco.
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
| 4 · Redação | 1 agente a cada ~5 assuntos, em paralelo | Diagnóstico + comentário das questões + dossiês + guia | `fragmentos\grupo-N.html` |
| 5 · Montagem | `montar.py` + `verificar.py` | Fragmentos + plano | `resumo.html` + relatório |
| 6 · Revisão | 1 revisor a cada ~10 blocos, em paralelo | HTML + questões com o comentário + diagnóstico + dossiês + bloco de referência | `revisao\lote-N.md` |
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
- Fontes do redator: o diagnóstico, os dossiês e o **comentário inteiro** das questões do grupo (`entrada\grupo-N.json`, pedido do usuário, 2026-11-11). O item e a regra vêm do diagnóstico e do dossiê, que valem num conflito; do comentário entra o que ensina e ajuda a acertar a questão e o diagnóstico não trouxe, sem nomes de autores ou bancas.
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
4. Bloco **abaixo do mínimo do peso** ou visivelmente mais raso que o bloco de referência, inclusive quando deixa de fora o que o comentário das questões ensina, ou o que o dossiê sugere nos "Acréscimos para o bloco" e em "Das pastas" (vault, pastas, web), e ajuda a acertar (desde 2026-11-11; o que cabe em uma ou duas frases é ajuste).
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
- **Comentário do professor como fonte direta (2026-11-11):** "nos arquivos que você cria os resumos, há os comentários do professor; quero que eles também sejam utilizados para criar os resumos". Até então só o diagnóstico (que o condensava em poucos campos) e a pesquisa liam o comentário; o redator o via de segunda mão. Agora o `apoio` do diagnóstico leva tudo o que o comentário ensina e ajuda a acertar, o redator lê o comentário inteiro (`entrada\grupo-N.json`) e o revisor confere se ele chegou ao bloco (§5.1, §7, §10). O resumo continua impessoal: o conteúdo entra, a origem não aparece. A forma (diagnóstico e dossiê valem num conflito; falta que pesa é critério 4, falta curta é ajuste) é escolha do construtor. No mesmo dia, a pedido do usuário, o revisor passou a conferir do mesmo jeito os "Acréscimos para o bloco" e "Das pastas" do dossiê (o que a pesquisa trouxe do vault, das pastas e da web), que antes o redator podia deixar de fora sem ninguém ver.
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
- **Décimo segundo uso real (2026-10-30), primeiro com a pasta de leis e a ordem de procura:** erradas de CASP 01, 26 questões (22 C/E, 4 ME), HTML atual de 28/10, anterior ao schema 2 (sem ficha). Resposta real (etiqueta) nas 26; 4 imagens só por link (E19 baixada e examinada, a tabela das classes do PCASP; E3, E10 e E22 não necessárias); E25 sem comentário (decidida pela Lei 14.113/2020 e pelo MCASP). 16 assuntos em 6 temas, 28 itens, 4 grupos (5 a 8 itens). Agentes: 2 diagnósticos, 4 pesquisas, 4 redações e 2 revisores, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas (vault e leis). Redações e primeira montagem com 0 falhas; os revisores não reprovaram nada e pediram 9 ajustes. 45 páginas A4, 77 matadores, 43 divergências no anexo (24 de notas do vault, em 19 notas; 10 de comentários; 1 de resposta oficial; 4 de arquivos da pasta de leis; 4 de regra que mudou).
- **Achados do décimo segundo uso:**
  - A pasta de leis funcionou: o MCASP 11ª ed. (`.md`), a Lei 4.320 e a CF saíram dela, e a coluna Fonte do anexo veio só com norma e dispositivo (nenhum `FONTE COM ENDEREÇO`). Trecho riscado (`~~`) não apareceu nos dispositivos usados, então esse ponto segue sem teste real. As NBC TSP não estão na pasta: os agentes baixaram os PDFs oficiais do CFC e leram com o `ler_pdf.py`. As 4 divergências da pasta de leis: erro de conversão na CF (art. 212-A, II, c), CPC 26 em PDF anterior à Revisão CPC 23, e dois pontos do próprio MCASP (base normativa revogada no quadro da Parte I, 3.4; exceção da concessão na Parte III, 2.4.2, contrária à NBC TSP 05).
  - O CFC aprovou em nov.–dez./2025 as NBC TSP EC, 03, 05, 08, 10, 11, 14, 16 e 18 (R1) e a NBC TSP 37 (revoga a 07), todas para exercícios a partir de 1º/1/2027. Os comentários do TEC já transcrevem a R1 como se valesse (E1, E6). O resumo ensinou a regra vigente e pôs "Ponto de atenção" onde a R1 muda algo cobrável (mantido para alienação na depreciação; alínea (b) das demonstrações separadas). Ponto em aberto: a partir de 2027, revisar os resumos de CASP já gerados.
  - De novo um "Ponto de atenção" faltando em bloco com divergência registrada (a4-3), pego só pelo revisor (ver o décimo primeiro uso).
  - Dois `FORA DO FORMATO` no comando 3.3 (`- Nenhuma.` com hífen), corrigidos no dossiê.
  - Planalto recusando a conexão de novo; a Lei 14.113 saiu de cópia baixada com `curl` e passada ao `baixar_texto.py` por `file://`, e a CF da compilação da Câmara. Firecrawl sem créditos (busca nativa). Sem `pdftoppm`: conferência visual por capturas de elemento no Chromium.
- **Décimo terceiro uso real (2026-10-30):** erradas de Auditoria NFe 01, 30 questões (26 C/E, 4 ME), HTML legado. Resposta deduzida nas 26 C/E e desconhecida nas 4 ME; 8 questões com imagem só por link (12 imagens baixadas e examinadas: tabelas do Anexo I da NF-e e dos Blocos E e H da EFD). 14 assuntos em 5 temas, 35 itens (36 no diagnóstico: os dois itens da E25, sobre a mesma tag, viraram um), 3 grupos (11 a 12 itens). Agentes: 2 diagnósticos, 3 pesquisas, 3 redações e 2 revisores, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas. Redações e montagem com 0 falhas; os revisores não reprovaram nada e pediram 8 ajustes. 42 páginas A4, 74 matadores, 30 divergências no anexo (11 de notas do vault, em 9 notas; 11 de arquivos da pasta de leis; 4 de comentários; 1 de resposta oficial; 3 de regra que mudou).
- **Achados do décimo terceiro uso:**
  - A pasta de leis cobriu só parte da disciplina. Estavam lá o Ajuste SINIEF 07/05 e o 21/10, o MOC NF-e 7.0, o Guia Prático da EFD 3.2.2 e as Perguntas Frequentes da NF-e. O MOC CT-e 4.00, o MOC MDF-e 3.00b, o Anexo I (leiaute) da NF-e e os Ajustes 02/09, 09/07, 36/19 e 26/26 vieram dos PDFs e páginas do CONFAZ e do portal SVRS. Os arquivos da pasta estão atrás da norma: o 07/05 e o 21/10 sem as alterações de 2026; o MOC 7.0 e as Perguntas Frequentes ainda com a denegação de uso (revogada em 01/08/2024) e com software emissor do fisco; o Guia na 3.2.2 (vigente: 3.2.4, de 30/7/2026, sem mudança nos trechos usados).
  - Regras que mudaram depois da prova: o EPEC do CT-e foi revogado a partir de 05/10/2026 (Ajuste SINIEF 26/26), com a contingência off-line no CT-e e no CT-e OS, e o FS-DA já tinha saído; o N01 da NF-e passou a 0-1 pela NT 2025.002-RTC (a resposta não muda). O resumo ensinou as regras atuais, com "Ponto de atenção".
  - Pela terceira vez seguida, um "Ponto de atenção" faltando em bloco com divergência registrada (a3-2), pego só pelo revisor (ver o décimo primeiro e o décimo segundo uso). Candidato a checagem automática na conferência do redator.
  - O comando 3.3 deixou passar dois casos, corrigidos à mão no `divergencias.json`: fonte com domínio sem `http` nem `www` ("gov.br/sped") e id interno (E19, E4) nas colunas "Diz" e "Vale" (a troca pelo número da questão só é feita em "Onde"). Um `FORA DO FORMATO` (`- Nenhuma. (…)`, com comentário depois).
  - O Planalto recusou o `baixar_texto.py` (Decreto 6.022/2007): o texto saiu do manual da ECD na pasta de leis, conferido o artigo na página. O Firecrawl avisou que os créditos estão acabando. Sem PIL nem `pdftoppm`: conferência visual por capturas de seção no Chromium.
- **Décimo quarto uso real (2026-10-30):** erradas de Auditoria 01, 9 C/E de Auditoria Privada, HTML legado; resposta deduzida nas 9; a Q9 sem comentário. 8 assuntos em 5 temas, 10 itens, 2 grupos. Agentes: 1 diagnóstico, 2 pesquisas, 2 redações e 1 revisor, todos Opus · `high`, o esforço da conversa (o usuário manteve o da conversa em vez da sugestão `xhigh`). Pastas: as duas fixas. Redações com 0 falha e 0 aviso; montagem 0 falha, 0 aviso, 19 páginas A4, 31 matadores, 12 divergências. Revisor: aprovado com 2 ajustes (um "Ponto de atenção" faltando no bloco de papéis de trabalho, com divergência; uma célula imprecisa na tabela da omissão de receita), aplicados; sem rodada 2.
- **Achados do décimo quarto uso:**
  - A pasta de leis não tem as NBC, as resoluções do CFC, a IN Conjunta MP/CGU 1/2016 nem o RIR/2018 e as leis do IRPJ: tudo veio dos PDFs oficiais do CFC, da wiki da CGU e dos textos compilados da Câmara e do Senado (o Planalto recusou a conexão de novo). A NBC TA 505 deu 404 no site do CFC.
  - O PDF consolidado da NBC TA 500 (R1) traz os itens antigos tachados ao lado dos novos, e a extração não mostra o tachado: o número vigente de cada item saiu da nota "(Alterado pela Revisão NBC 3)".
  - Resposta oficial contrária à lei (Q4: "omissão de despesas"; a lei presume omissão de receita) tratada como item "Regra mudou", com "Ponto de atenção" que não fala em mudança de lei. A pesquisa observou que o rótulo "Regra mudou" é impreciso para esse caso; fica como está, porque o contrato do diagnóstico usa `regra_mudou` para os dois.
  - Pela quarta vez seguida, o revisor pediu "Ponto de atenção" em bloco com divergência registrada.
- **Décimo quinto uso real (2026-11-06), o primeiro de dúvidas:** caderno "Revisão Dúvidas TI - SOF 01", 12 C/E de Engenharia de Software (Scrum, Kanban, TDD/BDD, DDD), Markdown schema 1 de 25/10 (sem ficha). O arquivo veio como "Erradas" (escopo `erros`, filtro manual), mas as 12 questões traziam só a etiqueta "acertou, mas ficou em dúvida", sem nenhuma marca de erro. Perguntado, o usuário escolheu tratar como dúvidas: extração de novo com `--tipo duvidas` (ids D1..D12, resposta real nas 12). 6 imagens só por link (5 baixadas e examinadas; a de D2 não era necessária). 5 assuntos em 3 temas, 13 itens (a D1 virou dois), 2 grupos (7 e 6 itens). Agentes: 1 diagnóstico, 2 pesquisas, 2 redações e 1 revisor, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas. Redações e montagem com 0 falha e 0 aviso; 20 páginas A4, 31 matadores, 24 divergências (13 de notas do vault, em 7 notas; 6 de comentários; 5 de regra que mudou, Guia do Scrum 2017 × 2020). Revisor: aprovado com 3 ajustes (exceções sem `.excecao`), aplicados; sem rodada 2.
- **Achados do décimo quinto uso:**
  - Escopo × etiquetas: na extensão, o filtro manual confia no tipo que o aluno escolhe (`lib/questao-status.js`), e o `extrair_tec.py` decide pelo escopo antes das etiquetas. Lido como erradas, o arquivo deu `resposta_origem` null nas 12 questões, sem nenhum aviso; o conflito só foi visto no retrato da Etapa 0.4. Candidato a `AVISO:` no `extrair_tec.py` quando o escopo contradiz todas as etiquetas, e sugestão à extensão (`docs/sugestoes-extensao.md`, item 9).
  - Primeiro uso completo depois da ordem de procura (2026-10-30). Ela foi seguida: comentário, vault, conhecimento, pasta de leis (sem nada de TI) e web. O Guia do Scrum 2020 oficial em português (PDF do scrumguides.org, lido com o `ler_pdf.py`) foi a única fonte entre aspas, conferida letra por letra (62 trechos no grupo 1). Para o DDD, o DDD Reference de 2015 e a documentação da Microsoft serviram só de paráfrase.
  - A sequência de "Ponto de atenção" faltando (do décimo primeiro ao décimo quarto uso) não se repetiu: os redatores puseram o box onde havia divergência cobrável (Guia 2017 × 2020; camadas estritas no DDD).
  - Um `FORA DO FORMATO` no comando 3.3 (`Diz (citando …):`) e uma fonte que citava um livro técnico, trocada por "conhecimento consolidado" para seguir a regra da coluna Fonte. Os dois foram corrigidos no dossiê.
  - Sem `pdftoppm`: conferência visual por capturas de elemento no Chromium.
- **Décimo sexto uso real (2026-11-06), segundo de dúvidas:** caderno "Revisão Dúvidas TI - SEG 01", 9 C/E de Segurança da Informação (ISO/IEC 27001, 27002 e 27005; XSS refletido e CSRF), Markdown schema 1 de 25/10 (sem ficha). Desta vez o arquivo se declarava de dúvidas e as 9 etiquetas eram "acertou, mas ficou em dúvida": sem conflito, sem `--tipo`. 4 imagens só por link (D2, D3 e D5 baixadas e examinadas; a de D9 não era necessária); D4 e D8 sem comentário. 5 assuntos em 3 temas, 9 itens, 1 grupo. Agentes: 1 diagnóstico, 1 pesquisa, 1 redação e 1 revisor, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas. Redação e montagem com 0 falha e 0 aviso; 16 páginas A4, 29 matadores, 13 divergências (9 de comentários; 2 de uma nota do vault; 2 de regra que mudou). Revisor: aprovado com 2 ajustes, aplicados; sem rodada 2.
- **Achados do décimo sexto uso:**
  - Normas ISO/ABNT não têm texto oficial aberto e não estão na pasta de leis. Os únicos trechos entre aspas são da redação em inglês, tirados das amostras oficiais de distribuidores (iTeh, prévia da VDE), na "Regra que decide" de três blocos (27001:2005, 0.2; 27005:2018, seção 6; 27001:2022, 6.1.2). A redação em português ficou parafraseada. Ponto em aberto: decidir se o aluno prefere o literal em inglês ou só a paráfrase em português nas normas ISO.
  - Os comentários fundamentam-se em edições superadas (27001:2006, 27002:2013, 27005:2011 e 2018, figura de 2008). Nenhuma resposta mudou, mas o resumo ensinou a edição vigente com "Ponto de atenção": a 27001 sem PDCA desde 2013; a 27002:2022 com o controle 5.1; a 27005:2022 com a aceitação dentro do tratamento e "remover a fonte de risco" entre as ações. Sem o ano da prova (`docs/sugestoes-extensao.md`, item 2), não se sabe qual edição cada questão seguiu.
  - Todos os blocos com divergência saíram com "Ponto de atenção" (segunda execução seguida sem o problema do décimo primeiro ao décimo quarto uso). Nenhum `FORA DO FORMATO` nem `FONTE COM ENDEREÇO` no comando 3.3.
  - A permissão bloqueou uma tentativa da pesquisa de ler uma cópia não autorizada da 27005:2011. Ela seguiu só com as amostras oficiais. Firecrawl sem créditos (busca nativa).
  - Sem `pdftoppm` nem PIL: conferência visual por capturas em faixas no Chromium (1100 e 375 px).
- **Décimo sétimo uso real (2026-11-06), terceiro de dúvidas e primeiro export em partes:** caderno "Revisão Dúvidas TI - IA 01", 48 questões de Ciência de Dados e IA (45 C/E, 3 ME), Markdown schema 1 de 25/10 em 4 partes (sem ficha). As 4 partes foram passadas juntas ao `extrair_tec.py`, sem o índice: 4 de 4, ids D1..D48 sobre o todo, nome final com o nome-base, na subpasta das partes, sem `AVISO:`. Tipo declarado e etiquetas coincidindo (48 "acertou, mas ficou em dúvida"). 18 questões com imagem só por link (10 imagens de D7, D10, D11, D24 e D44 baixadas e examinadas; as demais não eram necessárias); 8 sem comentário; 3 ME com só duas alternativas. 25 assuntos em 10 temas, 54 itens, 5 grupos de 4 a 5 assuntos (8 a 12 itens). A D19 (assunto de Big Data no site) foi para o bloco de overfitting, e a D42 ficou com um item em cada assunto (backpropagation no 8.2, CNN no 8.3). Agentes: 4 diagnósticos, 5 pesquisas, 5 redações e 3 revisores, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas. Redações e montagem com 0 falha e 0 aviso; 66 páginas A4, 129 matadores, 42 divergências (28 de comentários, 11 de notas do vault, 3 de respostas oficiais: D14, D38 e D39). Revisores: os 3 aprovaram com ajustes (15 sugeridos, 14 aplicados), sem reprovação e sem rodada 2.
- **Achados do décimo sétimo uso:**
  - O export em partes funcionou como o §4.2 prevê. Falta o mesmo teste com o schema 2 (próximo passo do `CLAUDE.md`).
  - Questão em dois assuntos (D42): o 2.8 aceita e grava o registro duas vezes no diagnóstico do grupo; a montagem e as checagens não reclamaram.
  - Na coluna Fonte do anexo, as pesquisas puseram autores e livros: o modelo dos 3 Vs com o nome do autor, um manual clássico de banco de dados, o catálogo de modelagem dimensional pelo nome do autor e três livros-texto. O comando 3.3 só barra URL e caminho. Corrigido à mão no `divergencias.json` (12 linhas), como no décimo quinto uso: nome de autor fora, livro → "conhecimento consolidado (…)", documento oficial e artigo original mantidos. Candidato: o prompt da pesquisa dizer isso na linha do formato.
  - Os cinco dossiês sem divergência escreveram "- Nenhuma." com traço, e o 3.3 os acusou como `FORA DO FORMATO`: ruído, sem efeito no anexo. Candidato: o 3.3 ignorar "- Nenhuma.".
  - A passada entre blocos (6.5) achou uma informação repetida (camadas sem ativação não linear equivalem a uma transformação linear, no 8.1 e no 8.3); ficou no 8.1. Um revisor sugeriu acrescentar ao 2.2 o par stemming × lematização, que o 9.1 ensina; o ajuste não foi aplicado. O revisor não lê o `plano.md` e não vê o que outro bloco já cobre.
  - Firecrawl sem créditos desde o diagnóstico; os agentes usaram a busca nativa, sem perda. Um `cd` falho na pesquisa criou dois arquivos temporários em `skill/scripts`, que o próprio agente apagou (o `git status` voltou ao do início).
  - Sem `pdftoppm`: conferência visual por capturas de elemento no Chromium (1440 e 375 px). O `python -I` esconde os pacotes do usuário (sem `playwright`); o script de captura, do próprio orquestrador, rodou sem ele.
- **Décimo oitavo uso real (2026-11-06), quarto de dúvidas e segundo export em partes:** caderno "Revisão Dúvidas TI - BD 01", 44 questões de Banco de Dados (39 C/E, 5 ME), Markdown schema 1 de 25/10 em 4 partes (sem ficha). As 4 partes foram passadas juntas ao `extrair_tec.py`: 4 de 4, ids D1..D44, sem `AVISO:`. Tipo declarado e etiquetas coincidindo (44 "acertou, mas ficou em dúvida"). 12 questões com imagem só por link (9 imagens de D10, D11, D27, D29 e D31 baixadas e examinadas; as demais não eram necessárias); 6 sem comentário (D4, D18, D21, D28, D29, D37); 5 ME com só duas alternativas. 23 assuntos em 7 temas, 50 itens, 5 grupos de 4 a 5 assuntos (9 a 12 itens). Agentes: 3 diagnósticos, 5 pesquisas, 5 redações e 3 revisores, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas (a pasta de leis não tem TI, e nenhuma questão dependia de lei). Redações e montagem com 0 falha e 0 aviso; 59 páginas A4, 130 matadores, 45 divergências (24 de comentários, 19 de notas do vault, 2 de respostas oficiais: D4 e D40). Revisores: os 3 aprovaram com ajustes (16 sugeridos, 16 aplicados), sem reprovação e sem rodada 2.
- **Achados do décimo oitavo uso:**
  - Os 3 revisores pararam no limite de uso de 5 horas do plano (HTTP 429), cerca de 1h10 depois do início. Retomados com `SendMessage` depois do reset, terminaram do ponto em que estavam, sem perda. Num export grande, a revisão é a etapa mais exposta a isso, por ser a última.
  - Citação literal em inglês: 14 trechos da documentação oficial (PostgreSQL 18, Oracle, SQL Server, Microsoft Learn) entre aspas na "Regra que decide" dos grupos 3 a 5; os grupos 1 e 2 só parafrasearam. É o mesmo ponto em aberto do décimo sexto uso (ISO em inglês): citar ou só parafrasear.
  - A coluna Fonte do anexo saiu sem autor nem livro ("conhecimento consolidado" ou documentação oficial), sem correção à mão, ao contrário do décimo sétimo uso.
  - A mesma divergência (a nota que dá "uma linha por ocorrência" como correção da 1FN) veio em dois assuntos; ficou no 5.1, retirada à mão do `divergencias.json`. Dois dossiês escreveram "- Nenhuma." com traço (`FORA DO FORMATO`), como no décimo sétimo uso.
  - Dois ajustes do revisor vieram fora do formato de uma linha (um trecho de duas linhas em bloco de código; um "Trocar por" vazio seguido de "(apagar o item)"). Foram aplicados à mão. O texto de um "Ponto de atenção" sugerido começava por "Há explicação que põe o erro…", o que revela a origem; foi reescrito. Candidato: a rubrica lembrar que o texto novo de um ajuste segue as regras de escrita.
  - A passada entre blocos (6.5) achou um matador quase repetido (multivalorado vira tabela própria, no 3.1 e no 5.1); o do 3.1 passou a dizer só o ponto da D4 (o multivalorado tem representação no lógico).
  - Firecrawl sem créditos de novo; os agentes usaram a busca nativa. Sem `pdftoppm`: conferência visual por capturas de elemento no Chromium (1440 e 375 px).
- **Décimo nono uso real (2026-11-06), quinto de dúvidas:** caderno "Revisão Dúvidas TI - RED 01", 8 questões de Redes de Computadores (7 C/E, 1 ME), Markdown schema 1 de 25/10 (sem ficha). Tipo declarado e etiquetas coincidindo (8 "acertou, mas ficou em dúvida"). 2 questões com imagem só por link (4 imagens de D5 e D8 baixadas e examinadas); D2 sem comentário; a ME (D6) com só duas alternativas. 7 assuntos em 5 temas, 9 itens (a D7 virou dois: o MX não faz a reversa, e a reversa vai de IP para nome), 2 grupos (5 assuntos e 7 itens; 2 assuntos e 2 itens), mantendo os três assuntos de DNS no mesmo grupo. Agentes: 1 diagnóstico, 2 pesquisas, 2 redações e 1 revisor, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas (a pasta de leis não tem TI nem o Decreto 4.829/2003). Redações e montagem com 0 falha e 0 aviso; 18 páginas A4, 33 matadores, 14 divergências (8 de comentários, 4 de notas do vault, 1 de resposta oficial: D5, e 1 de regra que mudou: D4, RFC 7766). Revisor: aprovou com ajustes (3 sugeridos, 3 aplicados), sem reprovação e sem rodada 2.
- **Achados do décimo nono uso:**
  - Sem bloco ●●●, o bloco de referência do revisor foi o primeiro ●● (a3-1), como o `SKILL.md` prevê.
  - O `baixar_texto.py` teve a conexão recusada pelo Planalto (Decreto 4.829/2003). O diagnóstico copiou o texto da cópia oficial no site do CGI.br; a pesquisa baixou a página do Planalto com `curl` e a passou pelo `baixar_texto.py` como arquivo local, e o texto bateu letra por letra. Candidato: o script aceitar arquivo local de forma documentada, ou tentar de novo com outro cabeçalho.
  - Citação literal em inglês: RFCs (1034, 1035, 7766) e NIST SP 800-77 Rev. 1 entre aspas na "Regra que decide" de 4 blocos. É o mesmo ponto em aberto do décimo sexto e do décimo oitavo uso.
  - Um ajuste do revisor ("Ponto de atenção" da sigla do DNS) dizia que a expansão errada "já apareceu em afirmação mantida como certa", o que sugere a origem; foi reescrito, como no décimo oitavo uso. Os dois ajustes que inserem box vieram de novo em bloco de código de várias linhas e foram aplicados com o Edit.
  - Um dossiê escreveu "- Nenhuma. (…)" com traço (`FORA DO FORMATO`), pela terceira execução seguida; acertado à mão.
  - Firecrawl sem créditos; os agentes usaram a busca nativa. Sem `pdftoppm` nem PIL: conferência visual por capturas de elemento no Chromium (1100 px).
- **Vigésimo uso real (2026-11-06), sexto de dúvidas:** caderno "Revisão Dúvidas TI - GOV TI 01", 8 C/E de ITIL 4 (SVS e quatro dimensões, incidentes × problemas, CMDB e federação, liberação × implantação, segurança da informação × acesso), Markdown schema 1 de 25/10 (sem ficha). Tipo declarado e etiquetas coincidindo (8 "acertou, mas ficou em dúvida"). 3 questões com imagem só por link (D1, D3 e D8, baixadas e examinadas; só a de D8 sustentava a explicação); D7 sem comentário. 5 assuntos em 2 temas, 12 itens, 1 grupo (5 assuntos, no limite). Agentes: 1 diagnóstico, 1 pesquisa, 1 redação e 1 revisor, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas (a pasta de leis não tem TI). Redação e montagem com 0 falha e 0 aviso; 16 páginas A4, 25 matadores, 9 divergências (8 de comentários: D2 ×2, D4, D5, D6 ×3 e D8; 1 de nota do vault, a do escopo do gerenciamento de incidentes, que omite a revisão periódica). Revisor: aprovou com ajustes (1 sugerido, 1 aplicado), sem reprovação e sem rodada 2.
- **Achados do vigésimo uso:**
  - O ITIL é publicação proprietária, sem texto oficial aberto: nada foi entre aspas, e todos os blocos parafrasearam (diferente das ISO, RFCs e documentações em inglês dos usos 16, 18 e 19). O escopo do gerenciamento de incidentes veio de uma cópia não oficial do guia da prática, só como base de paráfrase.
  - A pesquisa achou, na FAQ oficial do certificador, a versão seguinte do ITIL: mantém o sistema de valor e os princípios, reparte as 34 práticas em dois grupos, e o ITIL 4 segue em paralelo até 31/12/2027. O redator a pôs num "Ponto de atenção" com "lançada em 2026", data que a FAQ não traz; o orquestrador conferiu a página e tirou o ano. As questões dizem "ITIL v4", e nenhuma resposta mudou. Para provas futuras, o edital dirá qual versão vale.
  - Na D5, o comentário justifica o "Errado" por um motivo falso (a prática não diagnosticaria nem investigaria); o item ensina o motivo certo (a exclusão da revisão de incidentes) e a divergência foi ao anexo.
  - Um dossiê escreveu "- Nenhuma. (…)" com traço (`FORA DO FORMATO`), pela quarta execução seguida; acertado à mão.
  - Três heredocs num só comando do Bash deram "unexpected EOF"; `config.json`, `plano.json` e `plano.md` foram gravados com a ferramenta Write e o 2.8 rodou à parte.
  - Firecrawl sem créditos (a conferência da FAQ usou o WebFetch). Sem `pdftoppm`: conferência visual por capturas de elemento no Chromium (1100 px).
- **Vigésimo primeiro uso real (2026-11-06), sétimo de dúvidas e terceiro export em partes:** caderno "Revisão Dúvidas Economia 01", 32 questões de Economia e Finanças Públicas (13 C/E, 19 ME), Markdown schema 1 de 25/10 em 3 partes (sem ficha). As 3 partes foram passadas juntas ao `extrair_tec.py`: 3 de 3, ids D1..D32, sem `AVISO:`. Tipo declarado e etiquetas coincidindo (32 "acertou, mas ficou em dúvida"; na D1, a alternativa errada trazia também "errou_depois_acertou"). 9 questões com imagem só por link (D3, D5 e D31 baixadas e examinadas; as demais não eram necessárias); D21 sem comentário; as 19 ME com só duas alternativas. 17 assuntos em 7 temas, 36 itens, 4 grupos (5, 5, 3 e 4 assuntos; 11, 9, 7 e 9 itens). Agentes: 3 diagnósticos, 4 pesquisas, 4 redações e 2 revisores, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas (a pasta de leis não tem Economia; serviu ao 4.2, com CF e CTN, e ao 7.4, com o ADCT). Redações e montagem com 0 falha e 0 aviso; 49 páginas A4, 107 matadores, 48 divergências (22 de notas: 21 do vault e 1 da pasta de leis; 21 de comentários; 3 de respostas oficiais: D7, D15 e D29; 2 de regra que mudou: D18 e D31). Revisores: os 2 aprovaram com ajustes (12 sugeridos, 12 aplicados), sem reprovação e sem rodada 2.
- **Achados do vigésimo primeiro uso:**
  - Primeira vez que uma questão foi repartida entre dois assuntos: a D6 (rendimentos de escala no 1.3; determinantes da elasticidade no 2.2) e a D8 (preço máximo no 2.1; cálculo da elasticidade no 2.2), cada uma com um item em cada bloco, no mesmo grupo. O 2.8 aceitou, e o `diagnostico\grupo-1.json` levou o registro duas vezes, uma por assunto; os redatores usaram só o item de cada bloco.
  - Citação literal de documento oficial que não é lei: o Manual de Estatísticas Fiscais do Banco Central e os metadados do BCB e do Tesouro (7.1 a 7.3), a exposição de motivos da PEC 241/2016 (7.4) e o glossário das contas nacionais do IBGE (5.1 e 5.2).
  - O Planalto recusou de novo a conexão do `baixar_texto.py` (EC 126/2022, LC 200/2023), e o `curl` expirou; o texto veio da Legislação Informatizada da Câmara. Mesmo ponto do décimo nono uso.
  - O arquivo da CF na pasta de leis traz os arts. 106 a 114 do ADCT sem marca de revogação (revogados pela EC 126/2022, art. 9º, com a sanção da LC 200/2023); foi ao anexo como divergência de arquivo desatualizado.
  - Na D15, a regra da resposta oficial (tarifa justificada por elasticidade-preço cruzada baixa e positiva) não tem base técnica consolidada; o bloco a ensina como a regra cobrada, com "Ponto de atenção", e a divergência foi ao anexo.
  - A coluna Fonte de uma divergência trouxe observação de uso interno ("Achado lateral…"); limpa à mão no dossiê. Um dossiê escreveu "- Nenhuma. (…)" com traço (`FORA DO FORMATO`), pela quinta execução seguida.
  - Um ajuste do revisor tirou de um "Ponto de atenção" o "já foi dada como errada", que revela a origem (mesmo ponto dos usos 18 e 19). O script que grava o plano quebrou no heredoc ("unexpected EOF") e rodou como arquivo no scratchpad.
  - Firecrawl sem créditos; os agentes usaram a busca nativa. Sem `pdftoppm` nem PIL: conferência visual por capturas de elemento no Chromium (1440 e 375 px).
- **Vigésimo segundo uso real (2026-11-07), oitavo de dúvidas, quarto export em partes e o maior até aqui:** caderno "Revisão Dúvidas Reforma Tributária 01", 83 questões de IBS, CBS, Comitê Gestor e ITCMD (68 C/E, 15 ME), Markdown schema 1 de 25/10 em 9 partes (sem ficha). As 9 partes foram passadas juntas ao `extrair_tec.py`: 9 de 9, ids D1..D83, sem `AVISO:`. Tipo declarado e etiquetas coincidindo (83 "acertou, mas ficou em dúvida"; nas D27, D30 e D31, a alternativa errada trazia também "errou_depois_acertou"). Nenhuma imagem; D75 sem comentário; as 15 ME com só duas alternativas. 35 assuntos em 11 temas, 94 itens, 9 grupos (4, 4, 3, 4, 4, 4, 3, 5 e 4 assuntos; 10, 13, 10, 12, 12, 8, 9, 10 e 10 itens). Agentes: 6 diagnósticos, 9 pesquisas, 9 redações e 5 revisores, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas (a pasta de leis serviu com a LC 214/2025, a LC 227/2026, a CF e o CTN). Redações e montagem com 0 falha e 0 aviso; 115 páginas A4, 205 matadores, 71 divergências (37 de notas do vault, 20 de comentários, 11 de regra que mudou e 3 de arquivo desatualizado da pasta de leis). 90 itens "Dúvida" e 4 "Regra mudou" (D4, D15 item 2, D20 e D45 item 1, todos pela LC 227/2026). Revisores: os 5 aprovaram com ajustes (27 sugeridos nos fragmentos, 27 aplicados, mais 1 no `divergencias.json`), sem reprovação e sem rodada 2.
- **Achados do vigésimo segundo uso:**
  - Escala: 83 questões em 9 grupos de até 5 assuntos, sem queda de densidade no último terço (o `verificar.py` não avisou). A tabela do §7 segue valendo para 80+ questões: ⌈83 ÷ 15⌉ = 6 diagnósticos, 9 pesquisas e redações, ⌈9 ÷ 2⌉ = 5 revisores.
  - A LC 227/2026 reescreveu trechos da LC 214/2025 usados nas questões. Três itens que o diagnóstico marcou como "Dúvida" viraram "Regra mudou" depois da pesquisa (D15 item 2, D20 e D45 item 1), com o `diagnostico\lote-N.json` e o `plano.md` acertados antes da redação. As mudanças do CTN pela LC 236/2026 entraram só como "Ponto de atenção" (o prazo de 10 dias da uniformização do IBS não mudou).
  - O revisor achou um bloco com item "Regra mudou" sem "Ponto de atenção" (7.1), que o `checagens.py` não confere. Candidato: checagem de que todo bloco com `chip regra` tem `box-atencao`.
  - Três matadores não se sustentavam sozinhos na Véspera ("dessa lei", "Fora da compensação", "Sem como combinar 2 critérios"), embora o guia §3.12 o exija; outros dois, com ressalva sem `.excecao`, e um com paráfrase entre aspas (a redação revogada do art. 22, II, da LC 214/2025). Tudo resolvido por ajuste.
  - O `divergencias.json` saiu com 74 linhas, com repetições entre dossiês e linhas com "mesma nota" (referência relativa, que no anexo não se entende); foi limpo à mão para 71. Um dossiê escreveu "- Nenhuma. (…)" com traço (`FORA DO FORMATO`), pela sexta execução seguida, e outro com uma linha de subtítulo na seção; acertados à mão.
  - O Planalto recusou parte das conexões do `baixar_texto.py` (WinError 10054). As cópias da LC 214 e da LC 227 baixadas por um agente ficaram em `entrada\fontes` e serviram aos outros. Textos sem verificação online, só parafraseados: DL 37/1966, arts. 1º, § 4º, e 23; ADCT, art. 126; Lei 14.754/2023, art. 12; e o Tema 1.124 do STF, ainda sem tese.
  - Firecrawl sem créditos; os agentes usaram a busca nativa. Um heredoc que gravava arquivo quebrou ("unexpected EOF"), e os scripts foram gravados com a ferramenta Write. Sem PIL: conferência visual por capturas de elemento no Chromium (1440 e 375 px).
- **Vigésimo terceiro uso real (2026-11-07), nono de dúvidas:** caderno "Revisão Dúvidas TI - DES 01", 5 C/E de Desenvolvimento de Sistemas (SOA, microsserviços e arquitetura orientada a eventos), Markdown schema 1 de 25/10 (sem ficha). Tipo declarado e etiquetas coincidindo (5 "acertou, mas ficou em dúvida"). 1 questão com imagem só por link (D3, o triângulo publica-busca-invoca, baixada e examinada; só confirmava a explicação); todas com comentário. 4 assuntos em 2 temas, 5 itens, 1 grupo. Agentes: 1 diagnóstico, 1 pesquisa, 1 redação e 1 revisor, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas (a pasta de leis não tem TI). Redação e montagem com 0 falha e 0 aviso; 11 páginas A4, 20 matadores, 4 divergências (2 de comentários: D1 e D5; 1 de resposta oficial: D1; 1 de nota do vault, que troca os nomes dos tipos de acoplamento lógica-contrato e contrato-lógica). Revisor: aprovou com ajustes (2 sugeridos, 2 aplicados), sem reprovação e sem rodada 2.
- **Achados do vigésimo terceiro uso:**
  - Sem bloco ●●●, o bloco de referência do revisor foi o ●● (a1-1), como no décimo nono uso.
  - Na D1, a resposta oficial (Certo para "acoplamento forte na camada de contrato") contraria o enunciado do princípio do baixo acoplamento. O bloco ensina o sentido em que ela se sustenta (dependência rígida e exclusiva do consumidor em relação ao contrato) com "Ponto de atenção"; o redator escreveu "é essa a leitura aceita", que sugere a origem, e o orquestrador o reescreveu (mesmo ponto dos usos 18, 19 e 21).
  - Citação literal em inglês de especificações oficiais na "Regra que decide" (W3C Web Services Architecture, SOAP 1.2, WS-BPEL 2.0, WSDL 2.0, UDDI 3.0.2 e OASIS SOA-RM 1.0); a cópia do UDDI é o Committee Draft de 2004, não comparada com o OASIS Standard. Os princípios de projeto de serviços só existem em fonte técnica não oficial e foram parafraseados. Mesmo ponto em aberto dos usos 16, 18 e 19.
  - O revisor tirou o absoluto de "Nas N camadas, todos os módulos usam uma base única" ("em regra"); o orquestrador estendeu a ressalva ao matador equivalente, que o ajuste não cobria.
  - Um dossiê escreveu "- Nenhuma." com traço (`FORA DO FORMATO`), dois dos quatro nesta execução e pela sétima execução seguida; acertado à mão. Candidato: o comando 3.3 ignorar "- Nenhuma." em vez de acusá-lo.
  - Firecrawl sem créditos; os agentes usaram a busca nativa e o WebFetch. Conferência visual por capturas de região (de um h2 ao seguinte) no Chromium, a 1100 e 375 px.
- **Vigésimo quarto uso real (2026-11-07), décimo de dúvidas e quinto export em partes:** caderno "Revisão Dúvidas AFO e CASP 01", 48 questões de AFO, Direito Financeiro e Contabilidade Pública (46 C/E, 2 ME), Markdown schema 1 de 25/10 em 4 partes (sem ficha). As 4 partes foram passadas juntas ao `extrair_tec.py`: 4 de 4, ids D1..D48, sem `AVISO:`. Tipo declarado e etiquetas coincidindo (48 "acertou, mas ficou em dúvida"). 9 questões com imagem só por link (D27 e D42 baixadas e examinadas; as demais não eram necessárias); D25 sem comentário; as 2 ME (D37, D41) com só duas alternativas. 26 assuntos em 8 temas e 2 partes (AFO e Direito Financeiro; Contabilidade Pública), 54 itens (56 do diagnóstico, menos 2 fusões: D3 com D7 e D29 com o segundo item da D30), 6 grupos. Agentes: 4 diagnósticos, 6 pesquisas, 6 redações e 3 revisores, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas. Redação e montagem com 0 falha e 0 aviso; 74 páginas A4, 138 matadores, 63 divergências (39 de notas do vault, 11 de comentários, 7 de arquivos da pasta de leis, 1 de resposta oficial e 5 de norma que muda em 2027). Revisores: os 3 aprovaram com ajustes (17 sugeridos, 17 aplicados), sem reprovação e sem rodada 2.
- **Achados do vigésimo quarto uso:**
  - Primeira vez que o plano repartiu uma disciplina do TEC em duas partes com cor própria (AFO e Direito Financeiro, temas 1 a 4; CASP, temas 5 a 8), porque o caderno mistura as duas matérias. O `montar.py` aceitou sem mudança (capa, mapa e sumário por parte); o grupo 3 atravessou as duas partes, sem efeito.
  - Normas do CFC aprovadas em 2025 e vigentes a partir de 1º/1/2027 (NBC TSP 37 no lugar da 07; 03, 04, 08, 11, 13, 23, 31 e Estrutura Conceitual em versão R1): nenhuma resposta muda hoje. Entraram como "Ponto de atenção", sem chip "Regra mudou", e no anexo como "regra mudou" com a data. O diagnóstico disse que a EC (R1) não tinha sido localizada e errou o efeito da NBC TSP 08 (R1) sobre o patrimônio cultural; a pesquisa corrigiu os dois no texto oficial.
  - O MCASP 11ª ed. da pasta de leis diverge das NBC TSP em quatro pontos (reclassificação de ativo financeiro, 24.7.6 × NBC TSP 31, item 98; afastamento de requisito, 1.5.1 × NBC TSP 11; "incentiva" a análise das VPD, 5.3; coligadas em partes relacionadas, 10.1 × NBC TSP 22) e cita a Res. CFC 1.282/2010, revogada. Foram ao anexo como arquivo da pasta de leis, e os dois de maior impacto viraram "Ponto de atenção".
  - O Planalto recusou de novo a conexão do `baixar_texto.py`, e o `curl` com outro user-agent foi negado pelo controle de permissões; o texto veio da Legislação Informatizada da Câmara (Lei 4.320, LRF, LC 200/2023, Lei 10.180, DL 200, CF). As NBC TSP não estão na pasta de leis: os PDFs oficiais do CFC foram baixados para `dossies\fontes` e lidos com o `ler_pdf.py`. O portal do TCU deu 503, e o acórdão citado na D8 ficou sem verificação (não foi citado).
  - O `divergencias.json` saiu com 67 linhas; 3 notas do vault repetidas entre 5.3 e 8.3 e a EC (R1) repetida entre 5.1 e 5.2 foram juntadas à mão (63). Dois dossiês escreveram "- Nenhuma. (…)" com traço (`FORA DO FORMATO`), pela oitava execução seguida, sem efeito no arquivo.
  - Um ajuste do revisor mandava apagar um matador repetido ("Trocar por: (apagar o trecho; nada no lugar)", sem crases), formato que o localizar-e-substituir não cobre; apagado à parte. Candidato: a rubrica prever "Trocar por: ``" para remoção.
  - O script que grava o plano quebrou no heredoc ("unexpected EOF") e rodou como arquivo no scratchpad, como nos usos 20 a 22. Firecrawl sem créditos; os agentes usaram a busca nativa e o WebFetch. Sem `pdftoppm`: conferência visual por capturas de região no Chromium (1440 e 375 px).
- **Vigésimo quinto uso real (2026-11-07), décimo primeiro de dúvidas:** caderno "Revisão Dúvidas Estatística 01", 6 questões de Estatística descritiva (5 C/E, 1 ME), Markdown schema 1 de 25/10 (sem ficha). Tipo declarado e etiquetas coincidindo (6 "acertou, mas ficou em dúvida"). 3 questões com imagem só por link (D1, o histograma; D2, o gráfico de linhas por décimos de renda; D6, o boxplot): 4 imagens, todas baixadas, examinadas e necessárias. Todas com comentário; a ME (D2) com só duas alternativas, sem falta, porque as afirmações I a IV estavam no texto. 4 assuntos em 2 temas, 8 itens, 1 grupo. Agentes: 1 diagnóstico, 1 pesquisa, 1 redação e 1 revisor, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas (a pasta de leis não tem Estatística; o vault tem uma nota da disciplina, e as de TI sobre histograma, outliers e boxplot serviram). Redação e montagem com 0 falha e 0 aviso; 13 páginas A4, 26 matadores, 6 divergências (4 de comentários: D1, D2, D3 e D6; 2 de notas do vault). Revisor: aprovou com ajustes (3 sugeridos, 3 aplicados), sem reprovação e sem rodada 2.
- **Achados do vigésimo quinto uso:**
  - Primeira disciplina sem norma: `base_legal` vazia nas 6 questões e nada entre aspas. As regras foram conferidas em fonte técnica (NIST/SEMATECH e-Handbook, para as cercas do boxplot e o cálculo de quartis; IBGE, Síntese de Indicadores Sociais 2018, para o gráfico da D2), e as contas, refeitas pelo diagnóstico, pela pesquisa e pelo orquestrador.
  - Métodos de quartil: o redator escreveu, num matador e num "Não confunda", que todos os métodos coincidem quando os termos vizinhos à posição são iguais. O revisor derrubou o matador com um contraexemplo ({1, 1, 5, 6, 7, 8}: Q1 = 1 pelas metades e por (n + 1)/4, 2 pela posição das planilhas), e o orquestrador estendeu a correção ao "Não confunda", que o ajuste não cobria (mesmo padrão do uso 23).
  - Divergências que não mudam a resposta, só a justificativa do comentário (D3: média "seguramente" acima de 18 pela largura das classes; D6: 30 e 50 chamados de "limites"): o revisor pediu "Ponto de atenção" nos dois blocos, porque a prova pode cobrar a outra leitura (média agrupada × média dos dados brutos; limite como cerca × ponta do bigode).
  - Um dossiê escreveu "- Nenhuma." com traço (`FORA DO FORMATO`), pela nona execução seguida; acertado à mão, sem efeito no arquivo.
  - Sem `pdftoppm`: conferência visual por capturas de região no Chromium (1100 px); as telas inteiras do `verificar.py` (1440 e 375 px) saem reduzidas demais para ler.
- **Vigésimo sexto uso real (2026-11-07):** caderno "Revisão Erradas Estatística 01", 5 C/E de Estatística descritiva, HTML legado (resposta deduzida nas 5). Mesmo dia e mesma disciplina do uso 25 (as dúvidas), em execução separada, como manda a regra de um export por resumo; a Q5 repete o cenário dos 1.000 processos (quartis 12, 18 e 24) das D1 e D3 das dúvidas. 1 imagem só por link (E4, o gráfico de pontos com 16 observações, baixada, examinada e necessária); todas com comentário; a tabela da E3 veio desalinhada no texto do HTML e foi reconstruída pelos acumulados. 3 assuntos em 2 temas, 5 itens, 1 grupo, sem bloco ●●●. Agentes: 1 diagnóstico, 1 pesquisa, 1 redação e 1 revisor, todos Opus · Extra (`xhigh`). Pastas: as duas fixas. Redação e montagem com 0 falha e 0 aviso; 10 páginas A4, 17 matadores, 6 divergências (3 de comentários: E1 e duas na E5; 3 de notas do vault). Revisor: aprovou com ajustes (3 sugeridos, 3 aplicados), sem reprovação e sem rodada 2.
- **Achados do vigésimo sexto uso:**
  - A pesquisa aproveitou a nota do vault "Classificação de variáveis por nível de mensuração" sem apontar nela o mesmo exagero do comentário da E1 ("não se calcula média de faixas"), que no uso 25 tinha ido ao anexo. O orquestrador acrescentou a linha ao `divergencias.json`, para os dois resumos ficarem coerentes. A conferência da nota depende do assunto em que ela é usada; a mesma nota, em dois resumos, pode sair conferida num e não no outro.
  - "Valor adjacente" tem dois usos (todas as observações dentro dos limites, ou só as extremas, onde terminam os bigodes). A pesquisa corrigiu o diagnóstico, e o bloco ensina com "Ponto de atenção"; o item da E5 vale nos dois sentidos.
  - O revisor tirou dois absolutos que vão sozinhos para a Véspera ("nunca até o limite calculado", e a taxa média como "média geométrica dos fatores", sem o "menos 1"). O orquestrador apertou o bullet sobre critérios de quartil, que repetia a generalização derrubada no uso 25.
  - Um dossiê escreveu "- Nenhuma." com traço; acertado à mão antes do comando 3.3 (décima execução seguida).
- **Vigésimo sétimo uso real (2026-11-07), décimo segundo de dúvidas e sexto export em partes:** caderno "Revisão Dúvidas Direito Tributário 01", 24 questões (17 C/E, 7 ME), Markdown schema 1 de 25/10 em 3 partes (sem ficha). As 3 partes foram passadas juntas ao `extrair_tec.py`: 3 de 3, ids D1..D24, sem `AVISO:`. Tipo declarado e etiquetas coincidindo (24 "acertou, mas ficou em dúvida"; D14 e D21 também com "errou_depois_acertou"). 6 questões com imagem só por link (D5, D11, D12, D21 e D24 baixadas e examinadas, nenhuma decisiva sozinha; D18 não necessária); D17 sem comentário; as 7 ME com só duas alternativas. 15 assuntos em 9 temas, 30 itens (31 do diagnóstico, menos 1 fusão: as cinco espécies, D1 e D2), 3 grupos. Agentes: 2 diagnósticos, 3 pesquisas, 3 redações e 2 revisores, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas. Redação e montagem com 0 falha e 0 aviso; 45 páginas A4, 87 matadores, 45 divergências (28 de notas do vault, 8 de comentários, 6 de arquivos da pasta de leis e 3 de regra mudou). Revisores: os 2 aprovaram com ajustes (7 sugeridos, 7 aplicados), sem reprovação e sem rodada 2.
- **Achados do vigésimo sétimo uso:**
  - Arquivos da pasta de leis com defeito: a CF (`.md` e `.pdf`) traz o art. 155 trocado (o § 1º, II com a redação anterior à EC 132/2023 e o texto novo no lugar do caput, II, que é o ICMS), o art. 156, IV e § 4º (revogados pela EC 3/1993) como vigentes e, só no `.md`, o caput do art. 156-B cortado; o CTN `.md` marca o art. 131, I como "(Suprimido pelo DL 28/1966)", mas o inciso vigora (o decreto-lei suprimiu só o trecho final). A redação vigente veio do arquivo da EC 132/2023 e do PDF da CF. Somado ao ADCT do uso 21, o arquivo da CF da pasta pede revisão pelo usuário.
  - As notas do vault de Reforma Tributária concentraram as divergências (28 de 45), várias com texto apresentado como literal que não existe: um art. 149-B com "nos termos de lei complementar", o art. 153, § 6º, com incisos trocados ("poderá integrar" a própria base), um "§ 1º-A" do art. 155 e um "art. 10" da LC 214/2025 sobre o Imposto Seletivo. Nenhuma entrou no resumo; todas foram ao anexo.
  - A LC 236/2026 (CTN: arts. 165-A e 199-A, §§ 2º e 3º do art. 168, art. 196) não mudou nenhuma regra cobrada; o veto ao novo texto do art. 124, I, ainda não apreciado, entrou como "Ponto de atenção" no 4.1. As 3 linhas de "regra mudou" (ITCMD da herança de móveis pelo domicílio do falecido; casos com exterior na LC 227/2026; FPM com parcela do Imposto Seletivo) não mudaram nenhum item: a questão já cobrava a regra atual, e elas viraram "Ponto de atenção" e conexos, sem chip.
  - O revisor do grupo 3 tirou de três matadores de ITCMD a generalização do móvel para o imóvel ("ITCMD de imóvel", "Doador no exterior", "ITCMD na doação"), que só aparecia quando o matador ia sozinho para a Véspera (mesmo padrão dos usos 23, 25 e 26). No ajuste do 1.1 (impostos por lei complementar), o orquestrador acrescentou o Imposto Seletivo à lista do revisor, para o bloco não contradizer o 8.2.
  - Duas divergências repetidas entre assuntos (a nota do art. 149-B em 2.3 e 8.1; o Imposto Seletivo "sem anterioridade" em 2.1 e 8.2) foram tiradas dos dossiês antes de rodar o 3.3 de novo (47 → 45). Um dossiê escreveu "- Nenhuma. (…)" e, depois de limpo, "- Nenhuma." com traço ainda deu `FORA DO FORMATO` (décima primeira execução seguida); só "Nenhuma." sem traço passa.
  - O Planalto recusou de novo a conexão (WinError 10054), e o `curl` foi negado pelo controle de permissões; o portal do STJ deu 403 (a Súmula 431 foi parafraseada) e uma página do STF deu 404 (a ACO 571 AgR, parafraseada). O script que grava o plano quebrou no heredoc ("unexpected EOF") e rodou como arquivo no scratchpad, como nos usos 20 a 24. Sem `pdftoppm`: conferência visual por capturas de região no Chromium (1440 e 375 px).
- **Vigésimo oitavo uso real (2026-11-07), décimo terceiro de dúvidas:** caderno "Revisão Dúvidas Direito Administrativo 01", 7 questões (6 C/E, 1 ME), Markdown schema 1 de 25/10 (sem ficha), arquivo único. Tipo declarado e etiquetas coincidindo (7 "acertou, mas ficou em dúvida"; D2 também com erro anterior). As 6 C/E com resposta Errado: nenhum trecho suposto pelo diagnóstico. 3 questões com imagem só por link (D2, D4, D7; 5 imagens, todas no ar e examinadas); todas com comentário; a única ME (D4) com só as alternativas B e E. 7 assuntos em 5 temas (organização, atos, processo federal, licitações, improbidade), 8 itens, 2 grupos. Agentes: 1 diagnóstico, 2 pesquisas, 2 redações e 1 revisor, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas. Redação e montagem com 0 falha e 0 aviso; 20 páginas A4, 37 matadores, 10 divergências (4 de notas do vault, 2 de comentários, 2 do arquivo da Lei 8.429 da pasta de leis e 2 de regra mudou). Revisor: aprovou com ajustes (4 sugeridos, 4 aplicados), sem reprovação e sem rodada 2.
- **Achados do vigésimo oitavo uso:**
  - O diagnóstico parou no meio (fim da sessão anterior), com as imagens e as fontes já baixadas e sem o `lote-1.json`; retomado com `SendMessage`, reaproveitou os arquivos e terminou sem refazer nada.
  - O STF concluiu em 1º/7/2026 as ADIs 7156 e 7236 (Informativo 1225) e declarou inconstitucionais, entre outros, o art. 17-B, § 3º (oitiva do Tribunal de Contas no acordo de não persecução civil), o art. 12, § 10, o art. 17, §§ 10-C, 10-D e 10-F, I, e os "benefícios diretos" do art. 3º, § 1º. O arquivo da Lei 8.429 da pasta de leis (de 5/6/2026) traz esses dispositivos só com "Vide ADI", sem o resultado: duas divergências no anexo. A regra mudou só num conexo do 5.1 (o item cobrava as ADIs 7042 e 7043), e o resumo ensina a atual sem pausa para perguntar.
  - A Lei 9.784/1999 e a Lei 8.112/1990 não estão na pasta de leis. O Planalto recusou de novo a conexão do `baixar_texto.py`, e o texto literal veio da norma atualizada do portal da Câmara (fonte oficial). O Firecrawl estava sem créditos; a pesquisa usou o WebSearch e o WebFetch.
  - A "regra mudou" da D6 (25% de margem de preferência, teto da Lei 8.666/1993) foi tirada do anexo pelo orquestrador, porque a resposta oficial já seguia a Lei 14.133, e voltou depois que o revisor pediu o "Ponto de atenção" no 4.2: bloco e anexo ficam coerentes. Regra mudou que só explica a origem da pegadinha também leva "Ponto de atenção".
  - O revisor tirou dois matadores que, sozinhos na Véspera, generalizavam: "a nulidade só é apreciada se arguida" (contradiz a autotutela; virou "o juiz só aprecia…") e "o órgão pode ir a juízo" (a personalidade judiciária é de alguns órgãos, Súmula 525 do STJ). Mesmo padrão dos usos 23 a 27.
  - Dois dossiês escreveram "- Nenhuma." com traço; acertados antes do comando 3.3 (décima segunda execução seguida). O 3.3 escreve "(questão Q6 (TEC …))" com parênteses duplos na linha de regra mudou; acertado à mão no `divergencias.json`. Sem `pdftoppm` nem Pillow: conferência visual por capturas de região no Chromium (1440 px).
- **Vigésimo nono uso real (2026-11-07), décimo quarto de dúvidas:** caderno "Revisão Dúvidas Direito Constitucional 01", 15 C/E, Markdown schema 1 de 25/10 (sem ficha), arquivo único. Tipo declarado e etiquetas coincidindo (15 "acertou, mas ficou em dúvida"; Q4 e Q5 também com erro anterior). Todas com comentário; nenhuma imagem. 12 assuntos em 6 temas (nacionalidade, organização do Estado, Administração Pública, Poder Legislativo, Sistema Tributário, controle de constitucionalidade), 18 itens (Q1, Q8 e Q9 com dois pontos cada), 3 grupos (6, 4 e 8 itens). Agentes: 1 diagnóstico, 3 pesquisas, 3 redações e 2 revisores, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas. Redações com 0 falha e 0 aviso; montagem final com 0 falha e 1 aviso (queda de densidade); 33 páginas A4, 67 matadores, 19 divergências (10 de notas do vault, em 4 notas; 4 de comentários; 1 do arquivo da CF da pasta de leis; 4 de regra mudou). Revisores: os dois aprovaram com ajustes (12 sugeridos, 12 aplicados), sem reprovação e sem rodada 2.
- **Achados do vigésimo nono uso:**
  - O aviso de queda de densidade (74%, limiar 75%) veio sem bloco raso: a medida é por item, e o primeiro terço tinha blocos ● (1 item) e o último, os dois ●●● (3 itens cada). Por bloco, os finais são os maiores (o 6.2 tem 6,7 mil caracteres e 3 tabelas, contra 2,5 a 4,5 mil nos ● do início), e o revisor confirmou a profundidade; nenhum redator foi refeito. Candidato a ajuste no `verificar.py`: comparar blocos de mesmo peso, ou caracteres por bloco.
  - Três regras mudaram depois das provas sem mudar nenhuma resposta, e as três viraram "Ponto de atenção": a expulsão hoje é decidida pelo Ministro da Justiça e Segurança Pública (Lei 13.445/2017 e Decreto 9.199/2017; o julgado é da época da Lei 6.815/1980), a cessão da dívida ativa hoje cabe por lei (art. 39-A da Lei 4.320/1964, LC 208/2024) e o art. 75 da CF ganhou a redação da EC 139/2026 (5/5/2026), que o diagnóstico não conseguiu conferir e a pesquisa confirmou.
  - A nota do vault "Disposições preliminares do IBS e CBS" concentrou 6 divergências, com textos "literais" da LC 214/2025 que não existem (uma lista de princípios no art. 3º, uma definição de fornecedor), o mesmo padrão das notas de Reforma Tributária do uso 27. O arquivo da CF da pasta de leis corta o art. 156-A, § 6º, VI (falta "V a VIII.").
  - O revisor tirou a generalização de um matador ("Parlamentar federal: só pode ser preso em flagrante…" virou "antes da condenação definitiva, só…"), que sozinho na Véspera contradizia a prisão para cumprir a pena; o orquestrador o tinha anotado na passada entre blocos. Mesmo padrão dos usos 23 a 28. Um ajuste do revisor no "Ponto de atenção" do 6.2 passou do limite de parágrafo (354 > 330) e foi dividido.
  - O redator do grupo 2 foi interrompido pelo fim da sessão anterior depois de gravar o fragmento completo; a conferência do orquestrador deu 0 falha, e o fragmento seguiu sem retomar o agente.
  - Três dossiês escreveram "- Nenhuma." com traço (décima terceira execução seguida; só gerou `FORA DO FORMATO`, sem efeito). O 3.3 de novo com parênteses duplos nas 4 linhas de regra mudou, acertados à mão no `divergencias.json`. O Planalto recusou a conexão do `baixar_texto.py` (10054); a pesquisa usou `curl` com o script sobre o arquivo local, o portal da Câmara (Leis 9.868 e 9.882) e a base de jurisprudência do STF. O Firecrawl estava sem créditos. Conferência visual por capturas de região no Chromium (1440 e 375 px).

- **Trigésimo uso real (2026-11-08), décimo quinto de dúvidas e sétimo export em partes:** caderno "Revisão Dúvidas Contabilidade Geral 01", 28 questões (12 C/E e 16 ME), Markdown schema 1 de 25/10 (sem ficha) em 3 partes, passadas juntas ao `extrair_tec.py`. Tipo declarado e etiquetas coincidindo (28 "acertou, mas ficou em dúvida"; Q17, Q20 e Q21 também com erro anterior). Q18, Q20 e Q27 sem comentário; 1 imagem só por link (Q2), examinada. 14 assuntos em 5 temas (fundamentos e escrituração, demonstrações contábeis (CPC 26), mensuração, investimentos e PL, SPED e escrituração fiscal), 34 itens (D13 e D12 repartidas entre dois assuntos), 3 grupos (10, 10 e 14 itens). Agentes: 2 diagnósticos, 3 pesquisas, 3 redações e 2 revisores, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas. Redações com 0 falha e 0 aviso; montagem final com 0 falha e 1 aviso (queda de densidade); 46 páginas A4, 81 matadores, 33 divergências (11 de notas do vault, em 9 notas; 10 de comentários; 10 de arquivos da pasta de leis; 2 de regra mudou). Revisores: o do lote 1 aprovou com 1 ajuste; o do lote 2 reprovou 1 bloco (5.3) e pediu 4 ajustes.
- **Achados do trigésimo uso:**
  - A reprovação do 5.3 era uma frase só ("a venda 5.102 pode sair com ICMS retido por substituição"; com substituição tributária o CFOP é 5.403 ou 5.405), e o revisor deu o texto de troca e disse que o resto do bloco estava certo. O orquestrador a aplicou com find/replace, depois de conferir na tabela nacional do CFOP do CONFAZ, em vez de refazer o redator; por isso não houve rodada 2. O erro veio de uma nota do vault ("CFOP verdadeiro ou falso") que o dossiê tinha dado como "conferida: correta", e a divergência foi acrescentada ao anexo à mão. Ponto em aberto: a Etapa 6.3 admitir que o orquestrador aplique a reprovação pontual que já vem com o texto de troca.
  - Os arquivos de CPC da pasta de leis estão atrás das revisões vigentes: o CPC 26 (R1) na rev. 20, sem a Revisão CPC 23 (item 69, d, ainda com "direito incondicional"; faltam 72A, 72B e 76ZA; remissão trocada no 106A), em `.md` e PDF; o CPC 48 sem a Revisão de Pronunciamentos Técnicos nº 29 (Resolução CVM 242/2026, item 5.1.3), em `.md` e PDF; o `.md` do CPC 48 troca "desreconhecido" por "desconhecido" no 5.7.10. O manual da ECD (leiaute 9) troca datas dos Decretos 8.683/2016 e 9.555/2018. O CPC 51 (Resolução CVM 237/2025) substitui o CPC 26 (R1) a partir de 1º/1/2027, conferido no texto oficial, e entrou como "Ponto de atenção" nos blocos 2.1 e 2.2.
  - O aviso de queda de densidade (70%, limiar 75%) veio de novo sem bloco raso, como no uso 29: os quatro blocos finais têm de 4,1 a 7,4 mil caracteres, contra 4,0 a 6,0 mil nos do início, e a queda por item vem do 5.1, que divide uma regra e duas tabelas entre 5 itens. O revisor do lote 2 confirmou a profundidade; nenhum redator foi refeito. Segunda ocorrência: reforça o ajuste no `verificar.py` (comparar caracteres por bloco, ou blocos de mesmo peso).
  - O Planalto e o DOU recusaram o `baixar_texto.py`. A pesquisa do grupo 1 usou `curl` com o script sobre o arquivo local, como nos usos anteriores. A do grupo 3 baixou as INs RFB 2.003 e 2.004/2021 do DOU com `curl` e user agent de navegador; ao repetir no Planalto, o classificador de permissões barrou como contorno de bloqueio, e o agente apagou todas as cópias obtidas assim, sem usá-las: as INs ficaram em paráfrase, com as aspas tiradas das transcrições dos manuais oficiais da ECD e da ECF da pasta de leis. Candidato: o prompt de pesquisa proibir expressamente disfarçar o cliente (user agent) para passar por bloqueio.
  - Um dossiê escreveu "- Nenhuma." com traço (décima quarta execução seguida), acertado antes do 3.3. O 3.3 de novo com parênteses duplos nas 2 linhas de regra mudou, acertados à mão. A divergência do CPC 26 desatualizado veio em dois dossiês e ficou no 2.3. O Firecrawl estava sem créditos. Sem `pdftoppm` nem Pillow: conferência visual por capturas de região no Chromium (1440 e 375 px).

- **Trigésimo primeiro uso real (2026-11-08), décimo sexto de dúvidas e oitavo export em partes:** caderno "Revisão Dúvidas LTE-AL 01", 50 questões (45 C/E e 5 ME), Markdown schema 1 de 25/10 (sem ficha) em 5 partes, passadas juntas ao `extrair_tec.py`. Legislação tributária de Alagoas: ICMS na Lei 5.900/1996 (29), IPVA na Lei 6.555/2004 (14) e LC 87/1996 (7). Tipo declarado e etiquetas coincidindo (50 "acertou, mas ficou em dúvida"; Q3, Q45 e Q48 também com erro anterior). Todas com comentário; 1 imagem só por link (Q1), examinada. 19 assuntos em 8 temas e 2 partes com cor própria (ICMS, com LC 87 e Lei 5.900 juntas por assunto; IPVA), 56 itens (54 dúvidas e 2 "Regra mudou"; D38 e D39 num item só), 5 grupos (14, 9, 12, 10 e 11 itens). Agentes: 4 diagnósticos, 5 pesquisas, 5 redações e 3 revisores, todos Opus · Extra (`xhigh`), o esforço da conversa. Pastas: as duas fixas. Redações com 0 falha; montagem final com 0 falha e 1 aviso ("denunciado" dentro do art. 40 literal), sem queda de densidade; 64 páginas A4, 119 matadores, 37 divergências (depois de tirar 5 repetidas). Revisores: lotes 1 e 3 aprovados com ajustes; o lote 2 reprovou 1 bloco (4.2) e pediu 4 ajustes. Ajustes aplicados: 10, mais 2 exclusões de informação repetida entre blocos.
- **Achados do trigésimo primeiro uso:**
  - Duas decisões do aluno no meio da execução, ambas sobre o que o bloco ensina quando a resposta oficial segue a letra da lei e outra fonte diz o contrário. **D42:** o CTN, art. 138, na redação da LC 236/2026 (vigente desde 4/9/2026), exclui na denúncia espontânea também a multa de mora, e a Lei 6.555, art. 41, ainda exige os acréscimos moratórios (resposta oficial: Errado; pela regra atual, a afirmação vira verdadeira). Decisão: "Regra mudou" com a regra do CTN e "Ponto de atenção" sobre a letra estadual; o diagnóstico (lote 4) e o plano foram corrigidos à mão antes da redação. **D8:** o STF, no Tema 689, deu ao Estado de destino o ICMS da energia fornecida a consumidor final para uso no processo industrial; a lei não mudou. Decisão: o item segue a letra da lei, com "Ponto de atenção" sobre o tema. Critério que se depreende: lei nova muda o item; interpretação de tribunal sobre lei inalterada fica no "Ponto de atenção".
  - A pasta de leis tinha as leis de Alagoas em "Vade Mecum LTE-AL - Tudo.md" (texto limpo do site da SEFAZ-AL, de 8/10), e as premissas disseram, errado, que elas não estavam lá: a busca procurou o número da lei no nome do arquivo. Durante a execução apareceram três arquivos novos por tema ("… - ICMS.md", "… - IPVA ITCMD.md", "… - PAT e Arretado.md"), que os agentes viram ser renomeados duas vezes. São material de curso com notas dentro do texto da lei e erros ("desembarque" por "desembaraço" no art. 3º, IV, a, da Lei 6.555; "o6" no art. 24; "fiscais" faltando no art. 27). Os agentes usaram o "Tudo" para as aspas, conferido na compilação oficial da SEFAZ-AL, e os erros dos outros viraram divergência. Candidato: o comando 0.5/2.6 procurar o conteúdo (Grep do número da lei), não só o nome.
  - O site da SEFAZ-AL exige JavaScript: o `baixar_texto.py` grava só "You must enable javascript". A pesquisa do grupo 4 baixou a compilação pela API pública que a própria página chama e passou o HTML pelo `baixar_texto.py` (file://); a do grupo 5 tentou o mesmo e foi barrada pelo classificador de permissões, e usou o arquivo do primeiro só para conferir. O Planalto recusou de novo a conexão (LC 87, CF, CTN e LC 192 saíram da pasta de leis). Candidato: o `baixar_texto.py` saber ler o visualizador da SEFAZ-AL, ou a pasta de leis guardar as compilações oficiais de Alagoas.
  - A reprovação do 4.2 (o bloco dizia que o leiloeiro não é responsável subsidiário; ele só responde se o arrematante não pagar, o que é subsidiariedade na substância) veio com o texto de troca dos três pontos, e o orquestrador a aplicou com find/replace, como no uso 30; sem rodada 2. Segunda ocorrência: reforça o ponto em aberto da Etapa 6.3.
  - Mudanças de 2025 e 2026 nas leis de Alagoas, conferidas na compilação oficial, que não mudaram respostas: na Lei 6.555, o teto da isenção da pessoa com deficiência (R$ 70 mil integral, R$ 120 mil parcial, desde 30/3/2026), a isenção por idade (15 anos de fabricação), a revogação do art. 7º, § 3º (impugnação da base), o pagamento anual em até 10 parcelas (art. 17, desde 13/4/2026). Na Lei 5.900, o art. 4º-F (redução de até 80% no transporte intermunicipal de pessoas, desde 1º/4/2026). O projeto de lei que revogaria o devedor contumaz do art. 60-A não foi aprovado.
  - O heredoc do Bash quebrou num script longo de geração do plano ("unexpected EOF while looking for matching `''"); o orquestrador passou a gravar os scripts no scratchpad e rodá-los de lá. Dois dossiês com "- Nenhuma." com traço (décima quinta execução seguida). O 3.3 de novo com parênteses duplos nas 7 linhas de regra mudou, acertados à mão. Sem `pdftoppm`: conferência visual por capturas de região no Chromium (1440 e 375 px; 375 sem rolagem lateral).
- **Trigésimo segundo uso real (2026-11-10), erradas, nono export em partes e primeiro uso real do schema 2:** caderno "Revisão Erradas LTE-AL 01", 47 questões (45 C/E e 2 ME), Markdown **schema 2** de 8/11 (com ficha) em 6 partes, passadas juntas ao `extrair_tec.py`, que as leu sem aviso. Legislação tributária de Alagoas: ICMS (Lei 5.900/1996 e LC 87/1996, 28) e IPVA (Lei 6.555/2004, 19). Tipo declarado (erradas, filtro manual) e etiquetas coincidindo (47 "sua resposta — errou"); todas com comentário (`comentario_situacao: sim` nas 47), nenhuma imagem. 25 assuntos em 11 temas e 2 partes com cor própria (ICMS, temas 1 a 7; IPVA, temas 8 a 11), 50 itens (49 armadilhas e 1 "Regra mudou"; E45 e E18, e E28 e E44, num item só), 6 grupos (9, 10, 8, 9, 9 e 7 itens). Agentes: 4 diagnósticos, 6 pesquisas, 6 redações e 3 revisores, todos Opus · `high`, o esforço da conversa (o aluno manteve o `high` em vez da sugestão `xhigh`). Pastas: as duas fixas. Redações com 0 falha e 0 aviso; montagem final com 0 falha e 0 aviso, sem queda de densidade; 66 páginas A4, 124 matadores, 36 divergências (19 de notas do vault, 6 de arquivos da pasta de leis, 5 de comentários, 3 de regra mudou, 2 de resposta oficial e 1 da publicação original da Lei 9.780/2025). Revisores: os três lotes aprovados com ajustes, sem reprovação; 7 ajustes aplicados, mais 1 matador completado na passada entre blocos.
- **Achados do trigésimo segundo uso:**
  - Schema 2 na prática: a ficha chegou inteira. `historico` mostrou três reincidentes (E9: 2 erros e 1 acerto; E45: 3 e 5; E46: 2 e 0), que o diagnóstico registrou, e duas vezes escreveu no `por_que` "ele já errou esta questão duas/três vezes", dado pessoal que a pesquisa mandou tirar e o redator tirou. Os campos novos seguem sem uso no plano (peso por reincidência) e na véspera; candidato: o prompt do diagnóstico dizer que o histórico vai para `observacoes`, nunca para o texto do item. `assunto_caminho` ajudou a ver duas questões classificadas fora do lugar no site (E22, compensação do CTN em "Compensação do Imposto"; E11, local da prestação em "base de cálculo").
  - Decisão do aluno no meio da execução (E29): a Lei 6.555 tem as duas regras para o alienante que não comunica a venda, subsidiária no art. 38, § 4º, e solidária no art. 10, XIII (incluído pela Lei 9.780/2025, sem revogar o § 4º). A questão cobrou "subsidiária" (Certo) e o diagnóstico riscara "solidária" como erro. Decisão: o item ensina as duas, sem riscar nenhuma (o riscado passou a ser "fica livre do IPVA posterior"), com "Ponto de atenção" e o Tema 1.118 do STJ. A pesquisa do grupo 4 viu o mesmo inciso de fora do grupo e avisou. As E28 e E44 (denúncia espontânea e acréscimos moratórios) seguiram a decisão da D42 do uso 31, sem nova pergunta.
  - Mudanças e julgados que não mudaram respostas, levados a "Ponto de atenção": EC 137/2025 (imunidade do IPVA para veículos de passageiros, picapes e mistos com 20 anos ou mais; a isenção estadual de 15 anos continua); ADI 4.376/SP (Informativo 1226/2026), que derrubou dispositivos paulistas idênticos aos da Lei 6.555 sobre locadoras e leasing (art. 3º-A, § 1º, II, b e c, e § 7º; art. 3º, VII, b, e § 2º; art. 10, X a XII); ADI 1.600 (transporte aéreo de passageiros, E19); fim do ICMS em 2033 (E47). A publicação original da Lei 9.780/2025 dizia "trinta" anos no art. 6º, V, corrigido para 15 na republicação de 16/1/2026.
  - O Vade Mecum de Alagoas da pasta de leis não traz as notas "Redação dada pela…"; a vigência foi conferida em compilações não oficiais (Legisweb, normasbrasil). O site da SEFAZ-AL continua exigindo JavaScript, e o Planalto recusou a conexão para a LC 87, o CTN e o CTB. O `.md` do CTN tem "dête artigo" no art. 170, parágrafo único. As notas do vault de ICMS ("Local da operação…", "TI/Lei Kandir.md") concentraram as divergências de dispositivo (alíneas e parágrafos da LC 87 trocados, "regra geral dos serviços" no início da prestação).
  - O heredoc do Bash quebrou de novo no script de geração do plano (mesmo erro do uso 31); o script foi gravado no scratchpad e rodado de lá. As linhas "- Nenhuma." com traço em 9 dossiês viraram "FORA DO FORMATO" no 3.3, sem efeito (décima sexta execução seguida). O rótulo "regra mudou" da E29 no anexo foi trocado à mão por "resposta oficial", porque não é regra que mudou, e sim duas regras na mesma lei. Sem `pdftoppm` nem Pillow: conferência visual por capturas de região no Chromium (1440 e 375 px; 375 sem rolagem lateral).
