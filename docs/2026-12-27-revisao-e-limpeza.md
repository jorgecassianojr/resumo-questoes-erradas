# Revisão e limpeza de 2026-12-27

Registro completo do que mudou nesta data, para poder rever, desfazer ou refazer. O pedido foi do usuário: aplicar as correções apontadas na auditoria das instruções do Claude, registrar tudo, limpar a pasta e subir para o GitHub.

Nada mudou no que a skill faz nem na aparência dos resumos. As mudanças são de texto de instrução, de um caminho de pasta e de amostras de teste.

## 1. O que foi modificado

| Nº | Arquivo | Antes | Depois | Por quê |
|---|---|---|---|---|
| 1 | `CLAUDE.md`, "Estado atual" | "Skill em uso real desde 2026-10-28 (40+ resumos avulsos). Desde 2026-12-22, banco definitivo por disciplina, que começou do zero." | "Skill em uso real. O banco por disciplina começou do zero: os resumos avulsos não estão nele." | Datas e contagens são história e já estão no `historico.md`. O arquivo pesa em toda sessão. |
| 2 | `CLAUDE.md`, "Estado atual" | A linha do diário terminava com "Os usos de 2026-11-26 a 2026-12-12 ainda não estão no §14." | Frase retirada | O `historico.md` já diz isso no começo. |
| 3 | `CLAUDE.md`, "Referências externas" | "Skills de origem: `livro-didatico-erros` (…) e `resumo-material-pdf` (em `C:\Users\Jorge\.claude\skills\synced\…\resumo-material-pdf\`, escrita para o claude.ai: os caminhos `/home/claude` e `/mnt/user-data` não existem aqui)." | "Skill de origem: `livro-didatico-erros` (…)." | A `resumo-material-pdf` não está mais nessa pasta; só há cópia na lixeira das skills. |
| 4 | `CLAUDE.md`, "Como atualizar o projeto" | "**Teste obrigatório após qualquer mudança:** `python -m pytest testes -q` sem falhas (…)" | "**Testes, na medida da mudança:** troca de texto ou rótulo pede só o teste afetado (…). Mudança de comportamento ou de várias partes pede `python -m pytest testes -q` sem falhas (…)" | Contrariava as instruções globais do usuário ("Verifique na medida da mudança"). A auditoria deixou a escolha para ele; **quem escolheu foi o Claude**, seguindo a regra global. |
| 5 | `skill/SKILL.md`, linha 3 (descrição) | "citar um caderno em 01-cadernos-erros-duvidas-tec" | "citar um caderno na pasta 01-… do projeto" | A pasta tem outro nome hoje (`01-questoes`), e o usuário pode renomeá-la. |
| 6 | `skill/banco.json` | `…\\01-cadernos-erros-duvidas-tec` | `…\\01-questoes` | Mesmo motivo. O `banco.py` já achava a pasta pelo prefixo `01-`, mas só enquanto houvesse uma única. |
| 7 | `docs/superpowers/specs/2026-12-22-banco-de-resumos-design.md`, desenho das pastas | `01-cadernos-erros-duvidas-tec\` | `01-…\` (hoje `01-questoes\`) | Mesmo motivo. |
| 8 | `docs/2026-10-24-resumo-questoes-erradas-design.md`, referência de origem (antes da §4) | Caminho da `resumo-material-pdf` como se existisse | Acrescentado o aviso de que a pasta não existe mais ali | O caminho fica como história. |
| 9 | `amostras/sinteticas/`: os dois arquivos `.html` | Gerados pela extensão antiga | Gerados de novo pela atual; cada um ganhou uma linha de estilo (`.ec-doc-periodo`) | A extensão mudou em 2026-12-26 e o teste que compara as amostras falhava. |

## 2. O que foi incluído

- **Design §4.1.1:** a frase "Período de resolução das questões: …", que a extensão passou a escrever no começo do export (commit `e3354a2` dela).
- **Este documento** e a linha de 2026-12-27 no `historico.md`.

## 3. O que foi retirado da pasta

Nenhum arquivo do GitHub foi excluído. Tudo abaixo só existia no computador.

| Item | O que era | Para onde foi |
|---|---|---|
| `.superpowers/` (62 MB) | Rascunhos da construção da skill, de outubro: relatórios de tarefas, telas e PDFs de teste, um ambiente Python temporário e um repositório de rascunho cujos arquivos já estão no histórico do projeto | Lixeira do Windows |
| `HANDOFF.md` | Resumo de passagem da construção do banco (2026-12-22), já terminada; dizia "nada commitado", o que deixou de valer | Lixeira do Windows |
| `.pytest_cache/` e `testes/__pycache__/` | Arquivos temporários dos testes, que se recriam sozinhos | Apagados |

Do `HANDOFF.md`, uma lição ainda útil: comando do Bash com texto embutido (heredoc) que contenha a palavra `EOF` no meio quebra; use outro marcador de fim.

## 4. O que ficou de propósito

- `00-resumos-finais/` (as pastas das disciplinas), `01-questoes/` e `amostras/`: são do usuário ou dos testes.
- `docs/mockups/`: modelos visuais aprovados.
- `docs/superpowers/plans/`: planos já executados; ajudam a entender como cada parte foi feita.
- `.claude/`: configuração e controle do próprio Claude Code.
- `.superpowers/` no `.gitignore` e na tabela do `CLAUDE.md`: a pasta pode ser criada de novo por um plugin.

## 5. Como foi feito e conferido

1. Suíte inteira antes de mexer: 591 testes passaram e 1 falhou (`test_amostras_do_projeto_iguais_as_regeneradas`, o do item 9).
2. Os textos foram trocados por um script que só grava se o trecho antigo aparecer exatamente uma vez no arquivo.
3. As amostras foram geradas primeiro numa pasta temporária e comparadas com as antigas; depois, no lugar, com `node ferramentas/gerar_amostras.mjs`. A extensão só foi lida.
4. As amostras não trazem a frase do período. Por isso ela foi posta em cópias temporárias das 5 amostras de `amostras/sinteticas/` (HTML e Markdown): o leitor devolveu o mesmo resultado com e sem ela.
5. Suíte inteira depois das mudanças: 592 testes passaram e nenhum falhou.

A skill completa não foi executada, porque nenhum comportamento mudou.

## 6. Como desfazer

- **Um item da tabela 1:** troque o texto de "Depois" pelo de "Antes", ou peça ao Claude: "desfaça o item N de `docs/2026-12-27-revisao-e-limpeza.md`".
- **Tudo de uma vez:** peça ao Claude para reverter o commit que criou este arquivo. Em comandos: `git log --oneline -- docs/2026-12-27-revisao-e-limpeza.md` mostra o código do commit, e `git revert <código>` o desfaz sem apagar o histórico.
- **Rascunhos e `HANDOFF.md`:** abra a Lixeira do Windows, clique com o botão direito no item e escolha "Restaurar". Vale até a Lixeira ser esvaziada.
- **Amostras:** se desfizer o item 9, o teste das amostras volta a falhar com a extensão atual.
