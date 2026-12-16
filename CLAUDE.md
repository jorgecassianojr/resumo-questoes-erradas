# CLAUDE.md — projeto `resumo-questoes-erradas`

Skill do Claude Code que transforma **um export do TEC Concursos** (questões erradas ou, em export separado, com dúvida) num **HTML de revisão consolidado por assunto**: cada bloco vai "do erro à regra" e o documento fecha com a "Véspera da prova" em checklist.

**A especificação é `docs/2026-10-24-resumo-questoes-erradas-design.md` e ela manda.** Antes de mudar qualquer coisa, leia a seção correspondente. Toda mudança de comportamento ou visual também atualiza o design (e a §13, "Quem decidiu o quê", dizendo se foi pedido do usuário).

## Estado atual

- Skill pronta e em uso real desde 2026-10-28 (40+ resumos, todos com 0 falhas). Última mudança: aluno simulado (Etapa 5.5, `aluno.py`) e `conferir.py`, em 2026-12-12; primeiro uso só na amostra de 14 questões.
- **Diário de usos e mudanças:** `docs/historico.md`. A cada uso real ou mudança, acrescente uma linha lá (não aqui) e registre os números e achados no design §14. Os usos de 2026-11-26 a 2026-12-12 ainda não estão no §14.
- **Próximo passo:** medir o aluno simulado num export grande (90+ questões): falhas × buracos, custo e tempo. Depois: ver o `FONTE COM QUESTÃO` pegar um caso real; testar o schema 2 em HTML com ficha; decidir o uso dos campos novos (histórico no peso e na véspera); decidir o que fazer com o caderno de questões discursivas.
- **Pendências vistas em uso real e ainda abertas:**
  - O Planalto recusa a conexão do `baixar_texto.py` (fonte oficial alternativa: portal da Câmara); o script quebra com PDF (`RecursionError`) e o `ler_pdf.py` não roda com `python -I`.
  - O comando 7.2 segura defeitos novos como `ARQUIVO JÁ NA MEMÓRIA` (o orquestrador acrescenta à mão); a pesquisa às vezes acrescenta "(defeito já registrado na memória; continua)" ao "diz".
  - Falsos positivos: `FONTE A CONFERIR` em "NBC TSP Estrutura Conceitual (2016)"; "enunciado" dentro de "denunciado" no `checagens.py`.
  - Expoentes: o guia não diz se é `^` ou `<sup>` (candidato a regra).

## Onde está cada coisa

| Caminho | O quê |
|---|---|
| `docs/2026-10-24-resumo-questoes-erradas-design.md` | Especificação (fonte da verdade) |
| `docs/historico.md` | Diário de usos e mudanças |
| `docs/mockups/*.html` | Modelos visuais aprovados (não sobrescrever sem pedido; modelo novo = arquivo novo) |
| `docs/sugestoes-extensao.md` | O que no export limita o resumo e o que pedir à extensão. Atualizar a cada uso real. |
| `skill/` | Fonte da skill (`SKILL.md`, `referencia/`, `scripts/`). **Edite sempre aqui.** |
| `C:\Users\Jorge\.claude\skills\resumo-questoes-erradas` | Instalação: junção para `skill/` (`mklink /J "C:\Users\Jorge\.claude\skills\resumo-questoes-erradas" "C:\Claude-Code\resumo-questoes-erradas\skill"`) |
| `skill/preferencias.json` | Modelo e esforço de cada agente no último resumo; `"conversa"` = herdar |
| `skill/memoria.json` | Memória entre execuções (defeitos das pastas, decisões do aluno). Commit de tempos em tempos. |
| `amostras/legado/` e `amostras/ti/` | Cópias de exports reais do usuário. **Não mover nem apagar.** |
| `amostras/sinteticas/` e `amostras/partes/` | Gerados pela extensão: regenere com `node ferramentas/gerar_amostras.mjs`, nunca edite à mão |
| `.superpowers/` | Rascunhos descartáveis |

**Contrato com a extensão do usuário** (`C:\Claude-Code\extensao-tec`, código em `extensao-chrome\src\`; **nunca editar a extensão a partir daqui**). Os arquivos que definem o export: `render\html.js`, `render\markdown.js`, `lib\resposta-aluno.js`, `lib\como-ler.js`, `lib\questao-status.js`, `lib\select-alternativas.js`, `lib\plano-gravacao.js`, `lib\filename.js`, `lib\images.js` e, no schema 2, `lib\ficha-questao.js`, `lib\imagens-md.js`, `lib\comentario-completo.js`, `lib\assunto-caminho.js`. Mudou algum → rodar a suíte, conferir `skill/scripts/extrair_tec.py`, regenerar as amostras e atualizar o design §4. Para propor melhorias, leia o código e `docs\ENDPOINTS.md` da extensão e registre em `docs/sugestoes-extensao.md`.

**Referências externas (somente leitura):**
- Vault Obsidian: `D:\Google Drive\03-Inteligência Artificial (IA)\Obsidian - Material Concursos`.
- Pasta de leis: `D:\Google Drive\03-Inteligência Artificial (IA)\04-Leis Seca` (`.md` preferidos, depois PDF).
- Skills de origem: `livro-didatico-erros` (`C:\Users\Jorge\.claude\skills\livro-didatico-erros\`) e `resumo-material-pdf` (em `C:\Users\Jorge\.claude\skills\synced\…\resumo-material-pdf\`, escrita para o claude.ai: os caminhos `/home/claude` e `/mnt/user-data` não existem aqui).

## Regras do produto que não podem quebrar

1. **Um bloco por assunto** (Modelo A, "Do erro à regra"), nunca questão a questão. **Um resumo por arquivo:** erradas e dúvidas nunca juntas.
2. **Nada de texto corrido:** bullets, tabelas e boxes; nada que não ajude a acertar a questão.
3. **Marcas de leitura** (design §6.4): `<s class="trocado">` + `<span class="certo">(…)</span>`; negações em vermelho (pelo `montar.py`); exceção com `.excecao`; "Por quê" em azul.
4. **Sem limite de páginas e qualidade uniforme:** o último bloco tão fundo quanto o primeiro. Arquivo grande = mais agentes em paralelo, nunca agentes escrevendo mais.
5. **Honestidade técnica:** entre aspas como lei só o texto literal conferido na pasta de leis (redação vigente) ou na fonte oficial; nunca inventar artigo, súmula, julgado ou número. Regra mudou → ensina a atual + "Ponto de atenção".
6. **Posição cobrada:** o bloco ensina a resposta oficial, explicada pelo comentário e pelas notas do vault; divergência vira "Ponto de atenção" e vai para o anexo, sem pergunta. Limites: norma que mudou e erro factual puro (o bloco traz o certo; o erro vai só para o anexo).
7. **Impessoal:** sem banca, órgão, ano, número de questão, plataforma, "professor", "gabarito", "enunciado", autores como fonte ou dados pessoais. Única exceção: o anexo "Divergências apontadas" (design §6.7).
8. **Pastas consultadas são somente leitura** (vault e pasta de leis inclusive).
9. **Modelo e esforço:** o usuário escolhe os de cada agente no início. "Da conversa" = omitir `model` no `Agent` e passar `effort` com o esforço da conversa. Fora do escolhido, só com nova aprovação.
10. **Template fixo durante a execução:** agentes escrevem só fragmentos HTML com o vocabulário do `guia-componentes.md`, nunca CSS ou JS.

## Como atualizar o projeto

| Tipo de mudança | Arquivos que mudam juntos |
|---|---|
| Visual (cor, componente, marca) | `skill/referencia/template.html` → `guia-componentes.md` → `scripts/checagens.py` → `prompts-agentes.md` (se os redatores precisam saber) → design §6 → mockup novo em `docs/mockups/` |
| Novo componente no bloco | Os acima + escala por peso (design §6.3) + `rubrica-revisor.md` |
| Regra de conteúdo ou escrita | `prompts-agentes.md`, `rubrica-revisor.md`, `guia-componentes.md` §6, termos de `scripts/checagens.py`, design §6.6 |
| Orquestração (etapas, lotes) | `skill/SKILL.md`, design §7 |
| Campo novo num prompt | `prompts-agentes.md` + tabela "Campos dos prompts" do `SKILL.md` + `scripts/gerar_prompt.py` + `testes/test_gerar_prompt.py` |
| Formato do export mudou | `scripts/extrair_tec.py` + regenerar `amostras/` + teste com o export novo + design §4.1 |
| Pastas fixas | Só `skill/pastas-fixas.json` |

**Teste obrigatório após qualquer mudança:** `python -m pytest testes -q` sem falhas (inclui os testes `lento`, no Chromium; o da extensão é pulado sem `node`). Mudança de comportamento: rodar a skill completa sobre `amostras/` (no mínimo a amostra de 14 questões), `verificar.py` sem FALHAS e **olhar** os screenshots em `_verif/`. Mudança de escala: testar também com um export grande. Tamanhos de lote e limiares são estimativas: o aprendido vai para o design §14.

## Convenções

- Windows: caminhos com acento e espaço (sempre entre aspas); Python abre arquivos com `encoding="utf-8"` explícito. Python 3.15; dependências em `testes/requirements.txt` (a Etapa 0.2 do `SKILL.md` instala).
- Prompts dos agentes saem literais de `prompts-agentes.md` pelo `scripts/gerar_prompt.py`; nunca redigitados.
- Edições pontuais em fragmentos: find/replace com `assert s.count(antigo) == 1`.
