# Design — banco de resumos por disciplina

- **Data:** 2026-12-22
- **Status:** lido por um revisor independente em 2026-12-22, com os apontamentos resolvidos no texto; aprovado pelo usuário em 2026-12-22, com a cópia no Google Drive.
- **Base:** evolui a skill `resumo-questoes-erradas`. O que este documento não muda continua valendo como está em `docs/2026-10-24-resumo-questoes-erradas-design.md` ("design principal").
- **Autoria:** **[usuário]** = pedido ou decisão dele. **[proposta]** = decisão minha, que ele pode trocar ao aprovar. **[construtor]** = quem implementar decide.

## 1. Intenção

Hoje cada caderno exportado do TEC gera um resumo novo e avulso. O usuário quer um **banco definitivo**, que o acompanhe de um concurso para o outro: por disciplina, um resumo de erros e um de dúvidas, que melhoram a cada caderno enviado. **[usuário]**

O foco continua sendo o erro ou a dúvida: ensinar o que o assunto cobrou, a regra que decide e o que pode confundir. **[usuário]**

**Teste de sucesso:** depois de vários cadernos da mesma disciplina, o arquivo continua sendo um só, cada assunto aparece uma vez, o texto ainda se lê até o fim, e um estudante que só tem o resumo resolve as questões antigas e as novas.

## 2. Metas, não-metas e anti-metas

**Metas**
- Dois resumos por disciplina, Erros e Dúvidas, nunca misturados. **[usuário]**
- O usuário diz em qual resumo o caderno entra; a skill melhora o que já existe. **[usuário]**
- Só os assuntos atingidos pelas questões novas são reescritos. **[usuário]**
- Sem contagem de erros ou dúvidas no documento. **[usuário]**
- Um subagente estudante, no Sonnet médio, resolve questões só com o resumo, sem consulta externa e sem conhecimento próprio. **[usuário]**

**Não-metas**
- Não importar os resumos da Sefaz-AL: o banco começa vazio. **[usuário]**
- Não rever sozinha a lei dos assuntos que o caderno não atingiu. Um assunto só é conferido de novo quando recebe questão. **[proposta]**
- Não editar o resumo a pedido sem caderno (aprofundar um bloco, juntar dois): fica para depois. Por isso o `banco.py plano` recusa o plano em que um assunto do resumo some ou muda de tema, e dois assuntos com o mesmo título. **[proposta]**
- Pasta de disciplina renomeada: a `abrir` para e pergunta, em vez de começar um resumo do zero. **[proposta]**

**Anti-metas** (se acontecer, falhou)
- O mesmo assunto em dois lugares, ou um bloco que é só a soma dos cadernos.
- Perder numa reescrita algo que o bloco já ensinava bem.
- Uma execução cortada no meio deixar o banco estragado ou pela metade.
- Um bloco não atingido mudar de texto.

## 3. Abordagens consideradas

1. **Reescrever só os assuntos atingidos — escolhida pelo usuário.** O custo acompanha o caderno, não o banco, e o que ele já estudou não muda. Risco: perder conteúdo bom na reescrita. Resposta: comparação antigo × novo na revisão e estudante com as questões antigas (§7 e §8).
2. **Refazer o resumo inteiro a cada caderno.** Texto mais uniforme, mas o custo cresce sempre e todo o texto muda a cada vez.
3. **Acrescentar os erros novos no fim.** Descartada: vira colcha de retalhos.

## 4. Pastas e arquivos

```
00-resumos-finais\
  Direito Tributário\
    Direito Tributário - Erros.html       ← o que o usuário lê
    Direito Tributário - Dúvidas.html
  _base\                                  ← material da skill, o usuário não mexe
    Direito Tributário - Erros\
      banco.json          disciplina, tipo, doc_id, próximo id, cadernos já usados, atualizações,
                          questões pendentes (§7.1)
      questoes.json       todas as questões já incorporadas, com id permanente
      diagnostico.json    o diagnóstico de cada uma
      plano.json          temas, assuntos, questões e a lista dos itens de cada assunto
      config.json         título, subtítulo e demais textos da capa
      divergencias.json
      dossies\{id}.md     a pesquisa de cada assunto
      blocos\{id}.html    o bloco de cada assunto, como o redator escreveu
      imagens\            as imagens de questões que a prova do estudante usa
01-…\                                     ← o usuário põe os exports aqui (hoje `01-questoes\`)
```

- `_base` é o que torna o banco possível: hoje esse material fica numa pasta temporária que a execução seguinte apaga. **[proposta]**
- Os cadernos ficam onde estão; a skill só lê. Quem sabe o que já entrou é o `banco.json`. Um caderno fora dessa pasta também serve, se o usuário indicar o caminho. **[proposta]**
- O nome da disciplina é o que o usuário disser. Se não existir, a skill cria; se for parecido com um existente ("Tributário" × "Direito Tributário"), pergunta. **[proposta]**
- Legislação estadual é disciplina própria (ex.: "LTE-AL"), para não misturar Estados. **[proposta]**
- Se o caderno trouxer várias matérias do TEC, todas entram no resumo indicado, como partes com cor própria, do jeito que já funciona hoje. Matéria que parece não pertencer ao resumo (Português num caderno de Tributário): a skill pergunta. **[proposta]**

### 4.1 Cópia de segurança

- O repositório do projeto no GitHub é **público**. O banco guarda questões e comentários do TEC, então **não entra no Git**: as duas pastas já são ignoradas pelo `.gitignore` e assim continuam; um teste garante isso. **[proposta]**
- Antes de cada atualização, a versão anterior daquele resumo (HTML e base) vai para `_base\_versoes\{resumo}\{data-hora}\`; ficam as 5 últimas. **[proposta]**
- Depois de cada atualização, o banco é copiado para `D:\Google Drive\03-Inteligência Artificial (IA)\00.3-Banco de Resumos (cópia)`. Vão os HTML e a `_base` sem `_versoes`: o suficiente para restaurar o banco. Só o resumo atualizado é copiado, por cima da cópia anterior dele; nada mais é alterado ou apagado lá. Drive fora do ar: a skill avisa e segue. **[proposta, precisa do sim do usuário]**

## 5. Como o usuário usa

Ele põe o caderno na pasta e diz, por exemplo, "melhora o resumo de Erros de Direito Tributário".

- A skill lista os exports da pasta que ainda não entraram naquele resumo. Havendo um só, usa; havendo vários, pergunta qual. As partes de um mesmo `.md` contam como um export.
- **Um caderno por execução**, como hoje.
- O tipo (Erros ou Dúvidas) é o que ele disser. Se o arquivo se declarar do outro tipo, a skill mostra o conflito e pergunta.
- Faltando disciplina ou tipo no pedido, a skill pergunta; nunca adivinha.
- O início continua igual: pastas extras, modelo e esforço de cada agente.
- O modo antigo, de resumo avulso, **sai da skill**; o banco passa a ser o único modo. Os resumos avulsos já entregues não são tocados. **[proposta]**

## 6. O que muda no documento

- **Saem as contagens:** o contador "3 armadilhas neste assunto", as bolinhas ●●● e o "N armadilhas" do mapa, além da frase que explica os pesos. **[usuário]** O número de itens continua existindo por dentro, só para cobrar profundidade mínima do bloco. "N blocos", "N matadores" e "X de N dominados" ficam: não contam erros. **[proposta]**
- **"Não confunda" passa a ser obrigatório em todo bloco** (hoje os blocos de um item podem não ter), porque "o que ele pode confundir" é o foco pedido. **[proposta]**
- O resto do bloco não muda: definição, "Onde você errou"/"Onde você hesitou", regra que decide, tabelas, ponto de atenção, números, conexos e matadores.
- **Título e nome:** a capa mostra a disciplina e "Revisão dos Erros" ou "Revisão das Dúvidas"; o arquivo é `{Disciplina} - Erros.html` ou `{Disciplina} - Dúvidas.html`.
- **As marcações da Véspera sobrevivem à atualização.** Hoje são salvas pela posição do item, e um assunto novo no meio as embaralharia. Passam a ser salvas pelo texto do item: matador igual continua marcado; matador novo ou reescrito aparece desmarcado. O `doc_id` de cada resumo nunca muda. **[proposta]**
- Nada no documento indica o que é novo; isso vai na mensagem de entrega. **[proposta]**
- No anexo de divergências, a questão é identificada só pelo número do TEC, porque o número no caderno se repete entre cadernos. **[proposta]**

## 7. Como uma atualização funciona

Tudo acontece numa pasta de trabalho temporária. O banco só é tocado no último passo.

1. **Abrir.** Copia a base do resumo para a pasta de trabalho e junta o caderno novo. Resumo inexistente: começa vazio, e o fluxo equivale ao atual.
2. **Separar as questões** pelo número do TEC, que identifica a questão em qualquer caderno:
   - inédita: recebe o próximo id (`E15`, `E16`…; ids nunca são reaproveitados);
   - já incorporada: não entra de novo, mas reabre o assunto quando há sinal de que o bloco não bastou:
     - o gabarito mudou;
     - no resumo de Erros, a ficha do export mostra mais erros do que da última vez;
     - no resumo de Dúvidas, a ficha mostra uma resolução mais recente do que a da última vez, e a questão continua no caderno de dúvidas; **[proposta]**
   - sem ficha (HTML e Markdown schema 1), só a mudança de gabarito é percebida. Questão que entrou sem ficha e volta com ela não reabre nada: os números viram o ponto de partida;
   - sem número do TEC: a identidade é o enunciado, normalizado;
   - nada inédito e nada a reabrir: a skill avisa e encerra sem gastar agentes.
3. **Diagnóstico** das inéditas e das que reabriram um assunto. Numa reaberta, vale a resposta de agora: se ele marcou outra alternativa, o erro é outro. O diagnóstico anterior vai junto, e o redator é avisado de que o bloco não bastou naquele ponto.
4. **Plano.** O orquestrador encaixa cada questão num assunto existente ou cria um novo, na posição didática certa. Assunto **atingido** é o que recebeu questão ou foi reaberto. Os números visíveis (2.1, 2.2) são recalculados; os ids internos dos assuntos são permanentes.
   - **Nomes do TEC:** tema e título de assunto seguem a árvore de matérias do site (design principal, §7, Etapa 2). **[usuário, 2026-12-27]**
   - **Um item por confusão, não por questão:** questões que pegam o mesmo ponto viram um item só. Quem une é o plano; o redator escreve exatamente os itens que o plano traz. É o que evita que o bloco inche.
   - **Bloco com mais de 8 itens distintos** é dividido em dois assuntos. **[proposta; número a calibrar]**
5. **Pesquisa** só dos assuntos atingidos. O agente recebe o dossiê que já existe, confere se os textos de lei citados continuam vigentes e acrescenta o que falta.
6. **Redação** só dos assuntos atingidos. O agente recebe o bloco atual, os diagnósticos antigos e novos e o dossiê. Ele melhora o bloco: reescreve os itens conforme o plano, completa a regra e mantém o que já ensinava bem. Em `saiu-{id}.md` lista o que retirou do bloco antigo e por quê.
7. **Montagem e verificação** do documento inteiro, com os blocos intactos vindos da base.
8. **Estudante** (§8).
9. **Revisão** só dos assuntos atingidos, com um critério novo de reprovação: **conteúdo útil do bloco antigo que sumiu sem justificativa**. A passada final do orquestrador procura repetição e contradição entre blocos novos e antigos; num bloco intacto ela só pode trocar uma ou duas frases, sem repetir pesquisa, estudante ou revisão. O bloco vai para a lista de retoques, que a entrega mostra. Mudança maior fica anotada para quando o assunto receber questão. **[proposta]**
10. **Publicar.** Um script confere que o resumo tem 0 falhas, que toda questão está em algum bloco ou nas pendentes e que os blocos não atingidos, fora os retocados, estão idênticos aos da base. Então guarda a versão anterior, troca base e HTML e faz a cópia no Drive. Se a troca falhar no meio, a versão anterior volta.

### 7.1 Bloco que não passa na revisão

No banco, um bloco pior não pode tomar o lugar de um bom. Depois das duas rodadas de revisão: **[proposta]**
- **bloco que já existia** e continua reprovado, ou em que o estudante deixou de resolver uma questão antiga por buraco do texto: fica o bloco anterior;
- **assunto novo** que continua reprovado: não entra no documento;
- nos dois casos, as questões novas dele ficam **pendentes** no `banco.json`, com o motivo. A entrega avisa, e a próxima atualização daquele resumo tenta de novo. O resto é publicado normalmente.

### 7.2 Anexo de divergências dos assuntos parados

O usuário corrige as notas dele pelo anexo, então a lista não pode envelhecer. A cada atualização, um script procura as notas citadas cujo arquivo mudou desde o registro; o orquestrador abre só essas e tira do anexo o que foi corrigido. Os blocos não mudam. **[proposta]**

### 7.3 Interrupção e entrega

**Execução cortada:** o banco fica como estava. O `HANDOFF.md` permite retomar, e a limpeza não pode apagar pasta de trabalho de atualização ainda não publicada (hoje a execução seguinte apaga todas). Se o banco mudou desde que a pasta de trabalho foi aberta, o publicar recusa.

**Entrega:** mensagem curta com o arquivo, os assuntos novos e os melhorados, os retocados, as questões repetidas e as pendentes, o resultado do estudante e as divergências.

## 8. O subagente estudante

A skill já tem um "aluno simulado", que lê o resumo sem os cartões "Onde você errou" e faz a prova. Ele é aproveitado e endurecido.

**Regra central [usuário]: quem está sendo testado é o conteúdo do resumo, não o estudante.** Ele não pode trapacear, consultar nada de fora nem usar o que já sabe: o nível dele é o nível do resumo. Este texto abre o prompt dele, literal:

> Você não está sendo avaliado. Quem está em teste é o resumo. Seu trabalho é mostrar o que ele permite resolver e o que não permite.
> - Você só sabe o que está escrito no resumo. Tudo o que conhece de fora não existe nesta prova, mesmo que tenha certeza.
> - É proibido consultar qualquer coisa além do resumo e da prova.
> - Se o resumo não decide a questão, responda "o resumo não decide" e diga o que faltou. Não chute.
> - Se o resumo diz uma coisa e você sabe outra, responda pelo resumo.
> - Acertar com o que você já sabia é o pior resultado: esconde um defeito do resumo. Dizer "o resumo não decide" é um resultado útil.

- **Modelo:** Sonnet, esforço médio, como padrão (hoje é Sonnet alto). **[usuário]**
- **Prova:** todas as questões, antigas e novas, dos assuntos atingidos. As antigas mostram se a reescrita perdeu algo. **[proposta]**
- **O que ele lê:** os blocos dos temas atingidos, sem os cartões e sem os riscados, porque o cartão entrega a resposta. Não o documento inteiro: num banco grande seria caro e não muda o teste. **[proposta]**
- **Sem consulta externa:** agente próprio, `estudante-resumo`, que só tem as ferramentas de ler e gravar arquivo: sem internet, sem busca e sem comandos. O material dele fica numa pasta à parte, só com o resumo e a prova, e o prompt não cita onde estão gabaritos e comentários. A fonte fica em `skill\agentes\` e é copiada para `C:\Users\Jorge\.claude\agents\`. **[proposta]**
- **Sem conhecimento próprio:** não há como apagar o que um modelo sabe, então a resposta precisa de prova: **[proposta]**
  - toda resposta cita o trecho do resumo que a decide e diz, em uma frase, como ele leva à resposta;
  - sem trecho, não há resposta: "o resumo não decide" substitui o palpite que o prompt atual pede;
  - o script confere se o trecho existe mesmo no resumo; se não existir, a resposta conta como falha, ainda que certa. O trecho tem pelo menos quatro palavras, e os pedaços separados por reticências vêm do mesmo bloco, na ordem;
  - o revisor confere, nas respostas certas, se o trecho citado de fato decide a questão. Acerto sem apoio é tratado como buraco.
- **Resultado:** a entrega fala do resumo, não do estudante: quantas questões o resumo decide, quantas não decide e o que faltava. **[proposta]**
- **O que acontece com a falha:** como hoje, o revisor decide se é buraco do resumo, leitura errada do estudante ou caso esperado. Buraco volta para correção (§7.1 se não fechar).
- **Reteste:** depois das correções, um estudante novo refaz, uma vez só, as questões que eram buraco. O que ainda falhar vai para a entrega como pendência. **[proposta]**

## 9. Partes do projeto que mudam

| Parte | Mudança |
|---|---|
| `skill/scripts/banco.py` (novo) | `listar`, `abrir` (junta base e caderno, separa as questões) e `publicar` (confere, guarda versão, troca, copia) |
| `extrair_tec.py` | nenhuma regra nova; o `banco.py` dá os ids permanentes, renomeia as imagens de acordo e guarda em cada questão o formato do export de origem |
| `montar.py` | título e número do bloco vindos do plano; sem contagens; nome de arquivo novo |
| `template.html` | sem pesos; marcações da véspera pelo texto |
| `checagens.py`, `conferir.py`, `verificar.py` | sem contador; tipo do resumo vindo do `config.json` (hoje sai da etiqueta "N armadilhas" do mapa); "Não confunda" sempre; conferência só dos grupos atingidos e do documento inteiro no fim |
| `aluno.py` | prova dos assuntos atingidos; formato do export por questão, e não por arquivo; pasta à parte; conferência do trecho; reteste |
| `limpar.py` | não apaga pasta de atualização não publicada |
| `prompts-agentes.md`, `gerar_prompt.py`, `guia-componentes.md`, `rubrica-revisor.md` | redação e pesquisa a partir do que já existe; critério do conteúdo perdido; conferência dos acertos |
| `SKILL.md`, design principal, `CLAUDE.md`, `docs/historico.md` | fluxo do banco; regras que mudaram; novo modelo visual em `docs/mockups/` |

As regras do produto continuam: um bloco por assunto, nada de texto corrido, honestidade técnica, posição cobrada, texto impessoal e pastas consultadas só para leitura. A regra "um resumo por arquivo" passa a ser "um caderno por execução; erros e dúvidas nunca juntos".

## 10. Como saber que ficou pronto

Tudo é testado num banco temporário; o banco real continua vazio até o primeiro caderno do usuário.

1. A suíte de testes passa, com casos novos: questão repetida, gabarito que mudou, erro que se repetiu, assunto novo no meio, bloco intacto idêntico, bloco reprovado que mantém o anterior, questão pendente que volta, troca que falha e volta, marcação da véspera preservada, trecho citado inexistente, resposta certa sem trecho contada como falha e banco fora do Git.
2. **Ensaio completo em duas etapas** com a amostra de 14 questões de Direito Administrativo: um primeiro caderno com parte delas cria o resumo; o segundo, com as demais e uma repetida, o melhora.
3. No ensaio: 0 falhas no verificador, blocos não atingidos idênticos, nenhum assunto duplicado e as telas conferidas a olho.

## 11. Riscos

- **Deriva:** um bloco reescrito muitas vezes pode perder precisão aos poucos. Defesas: lista do que saiu, revisor comparando com o anterior, estudante com as questões antigas e 5 versões guardadas.
- **Lei que muda em assunto parado:** o bloco pode envelhecer sem aviso (não-meta, §2). O `banco.json` guarda a data da última conferência de cada assunto, o que permite criar uma revisão periódica depois.
- **Estudante com conhecimento próprio:** o risco diminui, mas não some (§8).
- **Tamanho do arquivo:** o documento cresce com o banco. O maior avulso medido tem 576 KB; acima disso, o comportamento no celular ainda não foi testado.
