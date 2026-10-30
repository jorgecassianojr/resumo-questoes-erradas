# CLAUDE.md — projeto `resumo-questoes-erradas`

Orientações para qualquer sessão do Claude Code que for construir, usar ou atualizar este projeto.

## O que é

Uma skill do Claude Code que transforma **exports do TEC Concursos** (questões erradas e, em export separado, questões com dúvida) em **um HTML de revisão consolidado por assunto**: cada bloco vai "do erro à regra", com tabelas, "Não confunda", conexos e bulletpoints matadores, e o documento termina numa "Véspera da prova" em checklist. O layout e as ferramentas (% lido, busca, marcador, retomada, PDF A4) vêm da skill `resumo-material-pdf`. A complementação de conteúdo (vault Obsidian + conhecimento verificado) vem da `livro-didatico-erros`.

**A especificação completa é `docs/2026-10-24-resumo-questoes-erradas-design.md`.** Ela manda. Este arquivo só resume e orienta a manutenção.

## Estado atual

- 2026-10-24: design aprovado em conversa com o usuário; modelos visuais aprovados em `docs/mockups/`.
- 2026-10-24/25: skill construída (plano `docs/superpowers/plans/2026-10-24-resumo-questoes-erradas.md`, 7 tarefas + revisão final + onda de correção). Suíte: `python -m pytest testes -q` (inclui os testes `lento`, no Chromium).
- 2026-10-28: primeira execução real: erradas de TI, 10 questões C/E de Engenharia de Software, de ponta a ponta. A verificação saiu sem falhas e a revisão sem reprovações. Números e achados no design §14.
- 2026-10-28: segunda execução real: erradas de TI, 8 questões C/E de Segurança da Informação (ISO/IEC 27001 e 27005, keylogger, eavesdropping). Também saiu sem falhas e sem reprovações. Achados no design §14 (normas ISO/ABNT sem texto oficial acessível; regra do usuário de pesquisar na web quando o vault não tiver).
- 2026-10-28: regra de pesquisa escrita na skill; contrato com a extensão de 2026-10-25 atualizado (etiquetas e alternativas; nas erradas o erro vence o acerto com dúvida) e amostras regeneradas; projeto versionado em `github.com/jorgecassianojr/resumo-questoes-erradas` (privado; `.gitattributes` guarda os arquivos byte a byte). Questões discursivas da extensão: ainda não tratadas.
- 2026-10-28: regra do usuário escrita na skill: sempre prosseguir até o resumo final, sem pausa para pedir licença entre etapas; perguntas só no início ou no meio, para o que mudar a estrutura (design §12).
- 2026-10-28: primeiro export grande (73 questões de Ciência de Dados e IA, 32 assuntos, 23 agentes): 0 falhas, 0 reprovações, 80 páginas. A tabela de escala bastou (design §14).
- 2026-10-29: regra do usuário: o que o vault não cobre é pesquisado e criado, e **toda divergência é apontada** (nota do vault, comentário ou resposta oficial × fonte). Ela vai para o anexo "Divergências apontadas" no fim do resumo, gerado pelo `montar.py` a partir do `divergencias.json` (Etapa 3.3; design §5.1 e §6.7). Primeiro uso: erradas de Economia, 35 questões, 15 assuntos, 0 falhas, 0 reprovações, 47 páginas, 35 divergências (design §14).
- 2026-10-29: erradas de Direito Tributário, 28 questões, 18 assuntos, 0 falhas, 0 reprovações, 52 páginas, 49 divergências. A LC 236/2026 mudou o CTN depois das provas; o texto atualizado só veio da compilação da Câmara (design §14).
- 2026-10-29: erradas de Direito Constitucional, 13 questões, 10 assuntos, 0 falhas, 0 reprovações, 25 páginas, 14 divergências. Três mudanças posteriores às provas (EC 139/2026, Lei 15.371/2026, Lei 15.484/2026 no CPC, art. 988) só vieram do texto atualizado (design §14).
- 2026-10-29: erradas de Direito Administrativo 01 (a amostra de 14 questões), 10 assuntos, 0 falhas, 0 reprovações, 25 páginas, 9 divergências. Vault raso na disciplina: 6 assuntos só da web (design §14).
- 2026-10-29: contrato com a extensão atualizado para o **schema 2** (pedido do usuário a partir de `docs/sugestoes-extensao.md`): ficha de dados por questão (histórico do aluno, caminho completo do assunto, situação do comentário), imagens do `.md` salvas em `imagens/` e aviso de comentário cortado. O `extrair_tec.py` lê os dois schemas e dá a cada questão `resposta_ultima`, `historico`, `assunto_caminho` e `comentario_situacao`; os campos antigos não mudam. Testado só com o pytest e as amostras regeneradas (a skill completa não rodou, por decisão do usuário); os prompts ainda não usam os campos novos (design §4.1, §8 e §14).
- 2026-10-29: erradas de Contabilidade Geral 01, 16 questões (HTML legado), 11 assuntos, 0 falhas, 0 reprovações, 32 páginas, 22 divergências. Normas mudaram depois das provas (CPC 18 R3, CPC 12 R1, CPC 51 substituindo o CPC 26 em 2027) e só apareceram nos PDFs oficiais (design §14).
- 2026-10-30: erradas de AFO 01, 24 questões C/E (HTML atual de 28/10, sem a ficha do schema 2; resposta real em todas), 13 assuntos, 0 falhas, 0 reprovações, 38 páginas, 22 divergências. O revisor teve de pedir "Ponto de atenção" em 4 blocos com divergência (design §14).
- 2026-10-30: pedido do usuário: ordem de procura do conteúdo (comentário → vault → pasta indicada → conhecimento → pasta de leis `04-Leis Seca`, `.md` primeiro → web) e, no anexo, a coluna Fonte só com norma e dispositivo. Testado só com o pytest; a skill completa ainda não rodou com a mudança (design §5.1, §13 e §14).
- **Próximo passo:** testar com um export atual da extensão (schema 2: Markdown com ficha e imagens em `imagens/`, em partes e inteiro, e HTML com ficha), rodando a skill completa, e decidir o que fazer com o caderno de questões discursivas e com o uso dos campos novos (design §14).
- Atualize esta seção a cada marco (primeiro uso real, calibração).

## Onde está cada coisa

| Caminho | O quê |
|---|---|
| `docs/2026-10-24-resumo-questoes-erradas-design.md` | Especificação (fonte da verdade) |
| `docs/mockups/*.html` | Modelos aprovados: bloco do assunto, documento inteiro, orquestração. Abrir no navegador. |
| `skill/` | Fonte da skill: `SKILL.md`, `pastas-fixas.json`, `referencia/` (template, guia, prompts, rubrica, exemplos) e `scripts/` (`extrair_tec.py`, `montar.py`, `checagens.py`, `verificar.py`, `ler_pdf.py`, `baixar_texto.py`, `baixar_imagem.py`, `modelo_esforco.py`) |
| `C:\Users\Jorge\.claude\skills\resumo-questoes-erradas` | Instalação: **junção** para `skill/` (`mklink /J "C:\Users\Jorge\.claude\skills\resumo-questoes-erradas" "C:\Claude-Code\resumo-questoes-erradas\skill"`). Edite sempre em `skill/`. |
| `testes/` | Suíte pytest (`python -m pytest testes -q`); `requirements.txt` com as dependências |
| `amostras/` | Exports de teste: `legado/` e `ti/` (cópias de exports reais do usuário; não apagar), `sinteticas/` e `partes/` (gerados pela extensão via `ferramentas/gerar_amostras.mjs`; regenere, não edite à mão; o `.md` com imagem salva fica na subpasta `{nome}/`, ao lado de `imagens/`) |
| `ferramentas/gerar_amostras.mjs` | Gera `amostras/sinteticas/` e `amostras/partes/` com os renderizadores da extensão (`node ferramentas/gerar_amostras.mjs`) |
| `Revisão Erradas Direito Administrativo 01_ ... .html` (raiz) | Export de exemplo do usuário: 14 questões C/E de Direito Administrativo, todas com comentário. Não mover nem apagar; copiar para `amostras/` se precisar. |
| `docs/sugestoes-extensao.md` | O que no export limita o resumo e o que pedir à extensão ou mudar nas revisões, por prioridade. Atualizar a cada uso real. |
| `.superpowers/` | Rascunhos da sessão de brainstorming (descartáveis) |

**Contrato com a extensão do usuário.** O "export do TEC" é gerado pela extensão de Chrome do próprio usuário, em `C:\Claude-Code\extensao-tec` (em `extensao-chrome\src\`: renderizadores `render\html.js` e `render\markdown.js`; etiquetas da resposta do aluno em `lib\resposta-aluno.js`; marcas de gabarito e "Como ler" em `lib\como-ler.js`; tipo erradas/dúvidas e frase de escopo em `lib\questao-status.js`; alternativas por modo em `lib\select-alternativas.js`; nomes dos arquivos, título "{caderno} - Erradas|Dúvidas - Filtro …" e partes do Markdown em `lib\plano-gravacao.js` e `lib\filename.js`; imagens embutidas no HTML em `lib\images.js`; schema 2: ficha de dados em `lib\ficha-questao.js`, imagens salvas ao lado do `.md` em `lib\imagens-md.js`, aviso de comentário cortado em `lib\comentario-completo.js` e caminho do assunto em `lib\assunto-caminho.js`). Mudou algum desses arquivos → rodar a suíte (o `testes/test_amostras_extensao.py` regenera as amostras com a extensão atual e as lê), conferir `skill/scripts/extrair_tec.py`, regenerar as amostras (`node ferramentas/gerar_amostras.mjs`) e atualizar o design §4. Nunca editar a extensão a partir deste projeto. **Sugestões para a extensão e para as revisões** (pedido do usuário, 2026-10-29): leia `C:\Claude-Code\extensao-tec` (código e `docs\ENDPOINTS.md`, o inventário do que o TEC devolve) para propor melhorias, e registre-as em `docs/sugestoes-extensao.md`; a entrega de cada resumo diz o que no export limitou o diagnóstico.

Referências externas (somente leitura):
- `resumo-material-pdf`: `C:\Users\Jorge\.claude\skills\synced\b416ddc5-bcce-4f63-bf90-b6a411668895_2bd8c9c7-7623-4e8f-8da2-37593ede928b\resumo-material-pdf\` — template, `montar.py`, `verificar.py`, prompts, rubrica. Escrita para o claude.ai: os caminhos `/home/claude` e `/mnt/user-data` não existem aqui.
- `livro-didatico-erros`: `C:\Users\Jorge\.claude\skills\livro-didatico-erros\` — regras de complementação e honestidade técnica.
- Vault Obsidian (pasta fixa da skill): `D:\Google Drive\03-Inteligência Artificial (IA)\Obsidian - Material Concursos`.
- Pasta de leis (pasta fixa com `"papel": "leis"`): `D:\Google Drive\03-Inteligência Artificial (IA)\04-Leis Seca`, normas por disciplina em `.md` (preferidos) e PDF.
- Ordem de procura do conteúdo (pedido do usuário, 2026-10-30; design §5.1): comentário da questão → vault → pastas indicadas pelo usuário → conhecimento do Claude → pasta de leis → web (completar ou confirmar). É ordem de procura; num conflito vale a regra vigente, e a divergência vai para o anexo.

## Regras do produto que não podem quebrar

1. **Um bloco por assunto**, consolidando todas as questões dele, no Modelo A ("Do erro à regra"). Nunca questão a questão.
1. **Um resumo por arquivo.** Erros e dúvidas sempre em resumos separados; nunca juntar dois exports. Entrada em HTML (legado ou atual) ou Markdown (`schema_version: 1` ou `2`).
2. **Nada de texto corrido.** Bullets, tabelas e boxes; parágrafo de até 3 linhas e só como exceção. "Na medida": nada que não ajude a acertar a questão.
3. **Marcas de leitura** (design §6.4): trecho trocado `<s class="trocado">` + correto `<span class="certo">(…)</span>` ao lado; "não/nunca/jamais/nem/nenhum" em vermelho (aplicado pelo `montar.py`); exceção com grifo + sublinhado (`.excecao`); "Por quê" em azul.
4. **Sem limite de páginas.** Qualidade acima de tudo.
5. **Qualidade uniforme:** o último bloco com a mesma profundidade e precisão do primeiro. Arquivo grande = mais agentes em paralelo, nunca agentes escrevendo mais.
6. **Honestidade técnica:** texto entre aspas como lei só se for literal e verificado no arquivo da pasta de leis (conferida a redação vigente) ou na fonte oficial; nunca inventar artigo, súmula, julgado ou número. Regra mudou → ensina a atual + "Ponto de atenção".
7. **Impessoal:** sem banca, órgão, ano, número de questão, cursinho/plataforma, "professor", "gabarito", "enunciado", autores como fonte, dados pessoais. O texto não revela a origem de nenhuma informação. Única exceção: o anexo "Divergências apontadas" (pedido do usuário, 2026-10-29; design §6.7), que nomeia a nota, a questão e a fonte para o usuário corrigir o material.
8. **Pastas consultadas são somente leitura.** Nada é criado, alterado ou apagado nelas (inclusive o vault e a pasta de leis).
9. **Modelo e esforço:** os agentes usam os da conversa: omitir `model` no `Agent` (herda o modelo) e passar `effort` com o esforço da conversa (sem ele, o subagente roda no esforço padrão da definição). Trocar só com aprovação do usuário.
10. **Template fixo durante uma execução.** Agentes escrevem só fragmentos HTML com o vocabulário do `guia-componentes.md`; nunca CSS ou JS. Mudou o visual? É mudança na skill, não no resumo.

## Como atualizar o projeto

**Antes de mudar qualquer coisa**, leia a seção do design correspondente. Toda mudança de comportamento ou visual também atualiza o design (e a seção 13, "Quem decidiu o quê", dizendo se foi pedido do usuário).

| Tipo de mudança | Arquivos que mudam juntos |
|---|---|
| Visual (cor, componente, marca) | `skill/referencia/template.html` → `guia-componentes.md` → checagens de `scripts/checagens.py` (o `verificar.py` as roda) → `prompts-agentes.md` (se os redatores precisam saber) → design §6 → mockup em `docs/mockups/` (novo arquivo, não sobrescrever o aprovado sem pedido) |
| Novo componente no bloco | Os mesmos acima + tabela de escala por peso (design §6.3) + rubrica do revisor |
| Regra de conteúdo ou escrita | `prompts-agentes.md`, `rubrica-revisor.md`, `guia-componentes.md` §6, listas de termos de `scripts/checagens.py`, design §6.6 |
| Orquestração (etapas, tamanho de lote) | `skill/SKILL.md`, design §7 (tabela de escala) |
| Formato do export do TEC mudou / chegou ME | `scripts/extrair_tec.py` + `ferramentas/gerar_amostras.mjs` (regenerar `amostras/`) + teste com o export novo em `amostras/` + design §4.1 |
| Pastas fixas | Só `skill/pastas-fixas.json` (o usuário pode pedir em qualquer conversa) |

**Teste obrigatório após qualquer mudança:** `python -m pytest testes -q` sem falhas (inclui os testes `lento`, que abrem o Chromium; o da extensão é pulado sem `node`). Depois, rodar a skill completa sobre `amostras/` (no mínimo a amostra de 14 questões), `verificar.py` sem FALHAS, **abrir e olhar** os screenshots em `_verif/` e conferir a véspera e as marcas de leitura. Para mudanças de escala, testar também com um export grande.

**Calibração:** os tamanhos de lote (~15 questões por diagnóstico, ~5 assuntos por redator, ~10 blocos por revisor) e o limiar anti-degradação são estimativas. Registre o que for aprendido em uso real no design §14 e ajuste a tabela de escala.

## Convenções

- Tudo em português brasileiro: textos da skill, prompts, mensagens ao usuário, comentários.
- Windows: caminhos com acento e espaço são comuns (sempre entre aspas); scripts Python abrem arquivos com `encoding="utf-8"` explícito.
- Python 3.15 no sistema. Dependências de runtime: `beautifulsoup4`, `playwright`, `pypdf` e `cryptography` (PDF com AES); a Etapa 0.2 do `SKILL.md` confere e instala com `pip`. O `verificar.py` só instala o Chromium do Playwright, no primeiro uso (`python -m playwright install chromium`).
- Prompts dos agentes são copiados **literalmente** de `prompts-agentes.md`, preenchendo só os campos entre chaves.
- Edições pontuais em fragmentos: find/replace com `assert s.count(antigo) == 1`.
