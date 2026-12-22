# Rubrica do revisor

Aplicada pelo revisor de qualidade (Etapa 6) e, depois, pelo orquestrador ao decidir o que fazer com cada relatório.

Réguas de profundidade: `exemplos/bloco-referencia.html` (o bloco de 3 itens aprovado pelo aluno) e o bloco de referência do próprio documento. O objetivo é qualidade uniforme: o último bloco com a mesma profundidade e precisão do primeiro.

## Reprovação — o bloco volta ao redator

1. **Item do cartão que não corresponde ao erro real da questão, ou questão sem item.**
   O erro real: na C/E com gabarito Errado, o trecho que tornava a afirmação falsa; na C/E com gabarito Certo, a versão falsa plausível em que o aluno acreditou; na ME, a alternativa que ele marcou (ou as erradas tentadoras, quando a resposta é desconhecida); nas dúvidas, a ideia que fazia a afirmação parecer duvidosa. Item que ensina outro ponto do assunto, ainda que certo, não serve.
2. **Erro técnico:** afirmação incorreta de lei, doutrina ou jurisprudência; regra revogada ensinada como atual; posição cobrada (a da resposta oficial) trocada pela divergente sem que a norma tenha mudado. Não é erro técnico a resposta oficial discutível ensinada como posição cobrada, com a divergência em "Ponto de atenção" (regra do usuário, 2026-11-12).
3. **Texto entre aspas que não é literal**, ou norma, súmula ou julgado inexistente. Literal é o que está no dossiê como "Texto legal verificado", igual letra por letra; paráfrase entre aspas reprova, mesmo que o sentido esteja certo.
4. **Bloco abaixo do mínimo do peso ou visivelmente mais raso que o bloco de referência.**
   Mais raso: faltam componentes que o conteúdo pedia, as tabelas têm linhas que não ensinam, o "Por quê" repete a afirmação em vez de explicar, faltam os conexos sem os quais o aluno erra de novo, ficou de fora o que o comentário das questões ensina e ajuda a acertar (o raciocínio, distinção, exceção, lista, exemplo), ou o que o dossiê sugere em "Acréscimos para o bloco" e "Das pastas" (vault, pastas, web) e ajuda a acertar.
5. **Texto corrido ou conteúdo desnecessário em escala** — um padrão, não uma ocorrência isolada: parágrafos longos em sequência, explicação em prosa onde cabia tabela ou bullet, partes inteiras que não ajudam a acertar a questão.
6. **Buraco revelado pelo estudante:** questão que o estudante, lendo o resumo sem os cartões, não decidiu, errou ou acertou sem apoio no trecho que citou, e cuja regra decisiva não está no bloco fora do cartão. Só vale se, olhando a questão, o comentário e o dossiê, o bloco de fato não traz o que decide. Na ME, basta o bloco permitir achar a alternativa certa pela regra. Não é buraco: o estudante que leu mal o que o bloco ensina, nem a resposta oficial discutível ensinada como posição cobrada, com "Ponto de atenção".
7. **Conteúdo útil do bloco anterior que sumiu sem justificativa** (só em bloco melhorado): regra, distinção, exceção, linha de tabela ou exemplo que ajudava a acertar, não está no bloco novo e não tem motivo aceitável no `anterior\saiu-{id}.md`. Aceitável: ficou errado, estava repetido, foi coberto por algo melhor ou não ajudava a acertar.

## Ajuste — o orquestrador corrige por localizar e substituir

- Termo proibido (banca, órgão, ano, número de questão, cursinho ou plataforma, "professor", "comentário", "gabarito", "enunciado", "julgue o item", autor como fonte, dado pessoal). Exceções que o `verificar.py` só avisa e você julga: "professor", "gabarito" e "enunciado" dentro da transcrição literal entre aspas da "Regra que decide" (é o texto da lei: fica) e "comentário" usado como conteúdo, como o comentário de código em TI (fica). Quando o aviso aponta a origem da informação, é ajuste.
- Código da questão renomeado ou adaptado (tabela, coluna, função ou comando diferente do que a questão traz): ajuste, devolvendo o nome original em `<code>`. Palavra proibida dentro de `<code>` não é termo proibido.
- Exceção ou ressalva sem `<span class="excecao">`.
- "Por quê" ausente ou longo (mais de duas frases).
- Matador que é pergunta ou tem mais de uma linha.
- Tabela comparativa com menos de 3 linhas de dados.
- Informação repetida entre blocos (fica no de maior impacto).
- Preâmbulo ("como vimos", "é importante ressaltar", "vale destacar", "cabe lembrar", "vale lembrar").
- Conexo que não ajuda a acertar a questão.
- Ponto do comentário das questões, ou dos "Acréscimos para o bloco" do dossiê, que ajuda a acertar, faltou no bloco e cabe em uma ou duas frases.
- Buraco revelado pelo estudante, ou conteúdo do bloco anterior que se perdeu, que cabe em uma ou duas frases.
- "Ponto de atenção" faltando onde houve alerta de gabarito ou divergência da posição cobrada (linha "Ponto de atenção" dos "Acréscimos para o bloco" do dossiê).

Ajuste que exige reescrever mais que uma ou duas frases vira reprovação.

Cada ajuste traz o arquivo do fragmento, o trecho atual exato (copiado do fragmento, único no arquivo) e o trecho novo. O orquestrador aplica com a ferramenta Edit, que só aceita trecho único (o equivalente a `assert s.count(antigo) == 1`); trecho que não se acha ou se repete é localizado no bloco e ajustado à mão, com o mesmo cuidado.

## Rodadas

- **Rodada 1:** os revisores leem todos os blocos atingidos nesta atualização, em lotes de ~10 (dois grupos). Os ajustes são aplicados nos fragmentos. Cada reprovação volta ao redator do grupo com o mesmo prompt, só os blocos reprovados e o texto exato da reprovação. Depois, montagem e verificação de novo.
- **Rodada 2:** só os blocos reescritos são revistos, contra a reprovação da rodada 1. Os ajustes são aplicados; o que ainda for reprovado volta ao redator uma última vez.
- **Sem terceira rodada de reescrita.** Depois da reescrita da rodada 2, o orquestrador remonta, verifica e confere ele mesmo os blocos reescritos contra a reprovação. Bloco que continua reprovado não vai para o banco: fica o anterior (ou o assunto novo não entra), e as questões dele ficam pendentes para a próxima atualização (`banco.py reverter`).

## Depois das rodadas: a passada entre blocos

Só o orquestrador vê o documento inteiro. Antes de publicar, ele lê a Véspera da prova (todos os matadores) e a regra que decide de cada bloco, procurando:
- informação repetida em vários blocos: fica no de maior impacto, sai dos outros;
- contradições entre blocos: vale a regra atual verificada; o bloco errado é corrigido.

Num bloco que esta atualização não atingiu, só cabe retoque de uma ou duas frases (`publicar --retocado`). Mudança maior espera o assunto receber questão.
