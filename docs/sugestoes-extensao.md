# Sugestões para a extensão e para as revisões

A extensão que gera os exports fica em `C:\Claude-Code\extensao-tec` (projeto próprio do usuário; daqui só se lê, nunca se edita). Este arquivo junta o que, no export, limita o resumo e o que mudar para as revisões renderem mais. **Atualize a cada uso real** (Etapa 7 do `SKILL.md`): o que faltou, em que questão, e a sugestão.

Base da primeira versão (2026-10-29): o export de Economia (35 questões, HTML legado de 24/10), os usos anteriores (design §14) e o inventário de dados do TEC em `extensao-tec\docs\ENDPOINTS.md` e `extensao-chrome\src\lib\normalize.js`.

## 0. Já resolvido: usar sempre a versão atual, em `.md`

O export de Economia era do formato legado. Nele a resposta do aluno veio **deduzida** em 28 C/E (o oposto do gabarito) e **desconhecida** nas 7 ME. O formato atual (etiquetas de 2026-10-25) já traz a resposta real. Exportar sempre com a extensão atualizada, de preferência em `.md`.

## 1. Prioridade alta: mudam a qualidade do diagnóstico

| # | O que exportar | Já existe na extensão? | Para que serve no resumo |
|---|---|---|---|
| 1 | **Anotação pessoal "por que errei"**, uma linha escrita no TEC ao errar (opcional: um motivo padronizado, ex.: `#nãosabia`, `#confundi`, `#lierrado`, `#conta`, `#chute`) | A lista do gabarito traz `anotada: true/false`; o texto da anotação não é buscado. Endpoint de leitura a confirmar num HAR (`/api/favoritas/{id}/anotacao` é o de salvar) | É o maior ganho. Hoje o diagnóstico **adivinha** onde o aluno caiu quando a questão C/E é Certo ou envolve conta (em Economia: Q1, Q17, Q18, Q22, Q31). Com a anotação, o riscado do cartão sai do erro real. |
| 2 | **Banca, órgão e ano** de cada questão | Sim: `meta.banca`, `meta.orgao`, `meta.ano` (`normalize.js`, de `bancaSigla`, `orgaoNome`, `concursoAno`). Só não vão para o `.md` nem para o HTML | Detectar regra que mudou depois da prova (Q28 e a EC 103/2019; o IRPF de 2026); calibrar a posição da banca em divergência doutrinária (Q24, equidade horizontal × vertical); dar a referência no anexo de divergências. Nunca aparecem nos blocos (regra impessoal). |
| 3 | **Histórico do aluno na questão**: quantos erros e acertos, data de cada resolução | Sim: `desempenhoAluno.quantidadeErros/quantidadeAcertos` e `resolucoes[].data` já são buscados (o export usa só a última resolução e `errosMarcados`) | Pesar o assunto pelo erro reincidente (errou 3 vezes pesa mais que 1) e destacar na véspera o que ele erra sempre. |
| 4 | **Todas as alternativas nas ME** (uma opção no export) | Não: o export usa o modo `ultima-resolucao` (gabarito + o erro mais recente) | As outras alternativas são as variações que a prova repete. Em Economia (Q2, Q30, Q35), elas só apareceram como pista no comentário; com o texto real, o "Não confunda" e os matadores cobrem cada distrator. Custo: arquivo maior (mais partes no `.md`), sem problema para a skill. |

## 2. Prioridade média

| # | O que exportar | Já existe? | Para que serve |
|---|---|---|---|
| 5 | **Dificuldade e % de acerto geral** (`desempenho.dificuldade`, `desempenhoGeral.acertos/erros`) e **% de marcação de cada alternativa** | Sim: `Alternativa.percentual` é calculado (usado para escolher a "mais marcada"); dificuldade e totais não são exportados | Erro em questão "fácil", que quase todos acertam, é lacuna de base: prioridade na véspera. A alternativa errada mais marcada por todos vira "Não confunda". |
| 6 | **Imagens no `.md`** salvas numa subpasta ao lado do arquivo, com caminho relativo | Não: no `.md` a imagem é só link (o HTML atual já embute) | Hoje o diagnóstico baixa cada imagem pelo link (Economia: Q3 a Q6) e perde a que saiu do ar. Com arquivo local, o `extrair_tec.py` as lê como `imagens_locais`. |
| 7 | **Questão anulada** | Sim: `anulada` vem na lista do gabarito; não é exportado | A skill pode pular ou marcar a questão em vez de ensinar a partir de um gabarito anulado. |
| 8 | **Aviso de comentário incompleto** | — | Na Q6 de Economia (TEC 3041622) o comentário termina, **no próprio export**, em "…Vejamos: [imagem] Por", e logo depois começa a Q7: o corte não é do `extrair_tec.py`. **A conferir** na extensão: comparar com o comentário no site e com um export atual da mesma questão. Se for da extensão, corrigir; se vier do TEC, avisar no export ("comentário possivelmente incompleto"). |

## 3. Prioridade baixa

- **Tempo gasto × tempo médio** (`resolucoes[].tempoResolucao`, `desempenhoGeral.tempoMedio`): muito rápido e errado sugere leitura apressada.
- **Caminho completo do assunto** na árvore do TEC, não só "disciplina › assunto": ajuda a agrupar os temas do plano.

## 4. Estrutura do arquivo

- O `.md` atual funciona bem para a skill e não precisa mudar de forma: frontmatter com contagens e completude, uma seção autocontida por questão, o "Como ler", partes de até 80 mil caracteres, etiquetas da resposta, aviso de conteúdo incompleto. Manter tudo isso.
- **Ajuste sugerido:** os dados de cada questão numa lista fixa de chaves, logo abaixo do título da questão, em vez da frase "A Questão 1 (Certo/Errado), de …, tem gabarito C e corresponde a …". Lista é mais robusta de ler do que frase. Exemplo:

```markdown
- id_tec: 1510075
- tipo: CE
- gabarito: C
- sua_resposta: E (errou)
- historico: 2 erros, 1 acerto; última resolução em 23/10/2026
- banca_orgao_ano: …
- dificuldade: Média · acerto geral 58%
- anulada: não
- anotacao: "confundi positiva com normativa"
```

- Qualquer mudança de formato é contrato entre os dois projetos: subir o `schema_version` na extensão e, aqui, atualizar juntos o `skill/scripts/extrair_tec.py`, as amostras (`node ferramentas/gerar_amostras.mjs`) e o design §4.

## 5. Para as revisões (hábito do aluno, sem depender da extensão)

- **Escrever a anotação de uma linha ao errar** (item 1) é o que mais melhora o resumo, mesmo antes de a extensão exportá-la: o hábito já obriga a nomear o erro.
- Exportar logo depois de resolver o caderno: o histórico, as imagens e os comentários estão completos e os links ainda no ar.
