# Banco de resumos — plano de construção

> Execução: superpowers:executing-plans (nativa, na própria sessão), com um revisor independente no fim. O usuário autorizou construir em 2026-12-22.

**Goal:** cada disciplina tem um resumo de Erros e um de Dúvidas, permanentes, que melhoram a cada caderno sem mexer nos assuntos não atingidos.

**Architecture:** o `banco.py` abre uma pasta de trabalho com a base do resumo mais o caderno novo e, no fim, publica tudo de uma vez. Entre os dois, os scripts e agentes de hoje trabalham sobre a mesma pasta, limitados aos assuntos atingidos. O estudante lê uma pasta à parte.

**Tech Stack:** Python 3.15, BeautifulSoup, Playwright, pytest.

**Spec:** `docs/superpowers/specs/2026-12-22-banco-de-resumos-design.md`

## Global Constraints

- Pastas: `00-resumos-finais\{Disciplina}\{Disciplina} - Erros.html` | `- Dúvidas.html`; base em `00-resumos-finais\_base\{Disciplina} - Erros\`; versões em `_base\_versoes\{resumo}\{data-hora}\`, só as 5 últimas.
- Cópia: `D:\Google Drive\03-Inteligência Artificial (IA)\00.3-Banco de Resumos (cópia)`, sem `_versoes`; Drive fora do ar é aviso, não erro.
- O banco e os cadernos nunca entram no Git (repositório público).
- Ids de questão e de assunto são permanentes e nunca reaproveitados. Assunto intacto tem `grupo: 0` no plano.
- Sem contagem de erros ou dúvidas visível. Mínimos por número de itens continuam por dentro; "Não confunda" em todo bloco; mais de 8 itens num bloco é erro do plano.
- Estudante: `sonnet`, `medium`, agente `estudante-resumo` só com `Read` e `Write`; texto de abertura literal da §8 da spec.
- Testes sempre em pasta temporária; o banco real fica vazio.

## Review Focus

- Mesmo caderno enviado duas vezes: nada muda, e a skill avisa (`test_caderno_repetido_nao_muda_nada`).
- Queda no meio da troca: a abertura seguinte restaura a versão anterior (`test_troca_interrompida_e_desfeita_na_abertura_seguinte`).
- Duas atualizações abertas do mesmo resumo: a segunda publicação é recusada (`test_publicar_recusa_se_o_banco_mudou`).
- Nome de disciplina com acento, espaço ou caractere proibido no Windows (`test_nome_de_disciplina`).
- Questões do mesmo export sem número do TEC: não se fundem (`test_questao_sem_numero_do_tec_e_identificada_pelo_texto`).

## Tarefas

### 1. `skill/scripts/banco.py` e `skill/banco.json`

Testes: `testes/test_banco.py`. `skill/banco.json` = `{"banco": …, "cadernos": …, "copia": …}`; `--config <arquivo>` troca o arquivo nos testes e no ensaio.

- [ ] `listar <config>`: exports da pasta de cadernos (partes agrupadas, índice fora), com "novo" ou os resumos em que já entrou (hash do conteúdo).
- [ ] `abrir <trab> "<Disciplina>" erros|duvidas <caderno.json> <arquivos…>`: grava `questoes.json`, `plano.json`, `config.json`, `divergencias.json`, `diagnostico/base.json`, `dossies/`, `base/` (cópia intacta) e `atualizacao.json` (`novas`, `reabertas`, `repetidas`, `retomadas`, `diagnosticar`, `versao_base`). Tipo do caderno diferente do pedido, ou disciplina parecida com outra existente (sem `--nova`): erro com a mensagem para a pergunta.
- [ ] `plano <trab>`: lê `plano.json` (cada assunto com `itens_lista: [{"q": [...], "texto": "…"}]`; assunto novo com `id: null`), calcula ids, números, itens, peso e atingidos, confere e grava `plano.json`, `plano.md`, `diagnostico/grupo-N.json`, `entrada/grupo-N.json`, `anterior/{id}.html` e os fragmentos dos intactos.
- [ ] `notas <trab>`: divergências de assuntos intactos cujo arquivo mudou depois de `visto_em`.
- [ ] `reverter <trab> <ids> --motivo`: §7.1 da spec. `publicar <trab> [--retocado ids]`: §7.10.

### 2. Montagem, layout e checagens

- [ ] `montar.py`: `h2` reescrito pelo plano, sem `div.tag`, `.peso` e `.arm`; `nome_arquivo_final` sai. `template.html`: textos e CSS sem peso; checklist salvo pelo texto do item.
- [ ] `checagens.py`: `box_nc` no peso 1; contador e peso escritos no fragmento viram falha; tipo só por parâmetro. `verificar.py`: tipo do `config.json` ao lado do plano; grava `_verif/resultado.json` (`sha256`, `falhas`). `conferir.py`: ignora o grupo 0.
- [ ] Exemplos, guia e testes acompanham.

### 3. Estudante

- [ ] `aluno.py`: pasta `estudante-<aleatório>` ao lado da de trabalho; só os temas e as questões dos atingidos; formato por questão; `preparar --reteste ids`; `corrigir` exige o trecho no resumo e grava `acertos.json`; `acertos_do_lote`.
- [ ] `gerar_prompt.py`: `{DIR_PROVA}` e `{ACERTOS_DO_ALUNO}`; o prompt do estudante é gravado na pasta dele. Agente em `skill/agentes/estudante-resumo.md`, copiado para `~/.claude/agents/`.

### 4. Prompts, SKILL.md, limpeza e documentos

- [ ] `limpar.py` poupa pasta com `atualizacao.json` ainda não publicada.
- [ ] Prompts de Diagnóstico (reaberta), Pesquisa (dossiê existente), Redação (bloco anterior e `saiu-{id}.md`), Revisor (critério 7 e acertos) e Aluno; rubrica; `SKILL.md`; design principal; `CLAUDE.md`; histórico; modelo visual novo.

### 5. Ensaio e revisão

- [ ] Suíte inteira; ensaio com a amostra de 14 questões em dois cadernos, num banco temporário; telas conferidas; revisor independente do código.
