# Sugestões para a extensão e para as revisões

A extensão que gera os exports fica em `C:\Claude-Code\extensao-tec` (projeto próprio do usuário; daqui só se lê, nunca se edita). Este arquivo junta o que, no export, limita o resumo e o que mudar para as revisões renderem mais. **Atualize a cada uso real** (Etapa 7 do `SKILL.md`): o que faltou, em que questão, e a sugestão.

Base da primeira versão (2026-10-29): o export de Economia (35 questões, HTML legado de 24/10), os usos anteriores (design §14) e o inventário de dados do TEC em `extensao-tec\docs\ENDPOINTS.md` e `extensao-chrome\src\lib\normalize.js`.

## 0. Já resolvido: usar sempre a versão atual, em `.md`

O export de Economia era do formato legado. Nele a resposta do aluno veio **deduzida** em 28 C/E (o oposto do gabarito) e **desconhecida** nas 7 ME. O formato atual (etiquetas de 2026-10-25) já traz a resposta real. Exportar sempre com a extensão atualizada, de preferência em `.md`.

Direito Tributário (2026-10-29, também HTML legado): resposta deduzida em 19 C/E e desconhecida em 9 ME (Q2, Q10, Q14, Q15, Q17, Q20, Q24, Q25, Q26), cada uma com só uma alternativa errada no export. Em 6 C/E com resposta Certo (Q4, Q6, Q8, Q9, Q19, Q21) o trecho que pareceu falso foi suposto pelo diagnóstico. Sem o ano da prova, a regra que mudou depois dela (LC 236/2026 no CTN, Q15 e Q20) só apareceu porque a pesquisa leu o texto atualizado. Os itens 1, 2 e 4 abaixo resolvem esses três pontos.

Direito Constitucional (2026-10-29, HTML legado de 24/10, 13 questões): resposta deduzida em 12 C/E e desconhecida na única ME (Q5), que veio só com as alternativas B e D (as outras três apareceram apenas citadas no comentário). Em 8 C/E com resposta Certo (Q2, Q3, Q6, Q7, Q8, Q11, Q12, Q13) o trecho que pareceu falso foi suposto pelo diagnóstico. Sem o ano da prova, três mudanças posteriores só apareceram porque a pesquisa leu o texto atualizado: EC 139/2026 (CF, art. 31, § 1º, e art. 75; Q3), Lei 15.371/2026 (licença-paternidade; Q4) e Lei 15.484/2026 (CPC, art. 988, § 5º; Q5 e Q9). Mesmos itens 1, 2 e 4.

Direito Administrativo 01 (2026-10-29, HTML legado, 14 C/E, a amostra de 14 questões): resposta deduzida nas 14. Em 9 com resposta Certo (Q1, Q3, Q4, Q5, Q6, Q8, Q9, Q12, Q13) o trecho que pareceu falso foi suposto pelo diagnóstico. A Q13 trouxe imagem só por link (não fez falta: decide pelo art. 54 da Lei 9.784/1999). Nenhuma regra mudou depois das provas, mas duas questões (Q9 e Q10) dependem da Lei 14.230/2021, e só o ano da prova diria se a resposta oficial seguiu a redação antiga ou a nova. Mesmos itens 1, 2 e 4.

AFO 01 (2026-10-30, HTML atual de 28/10, anterior ao schema 2, 24 C/E): resposta real (etiqueta) nas 24, sem dedução. O que limitou: (a) sem a ficha do schema 2, nada de histórico, então o peso dos assuntos não pôde contar a reincidência (item 3); (b) 4 imagens só por link (E4, E7, E9, E18), todas no ar e examinadas, mas dependentes do link (item 6, já resolvido no schema 2); (c) em 8 C/E com resposta Certo (Q2, Q3, Q6, Q11, Q17, Q18, Q22, Q24), o trecho que pareceu falso foi suposto pelo diagnóstico; na Q11, sem saber qual das duas partes levou ao erro, saíram dois itens (item 1); (d) a Q9 mudou de resposta entre o preliminar (Certo) e o definitivo (Errado) por causa da EC 109/2021, e isso só apareceu porque a imagem do comentário era a folha de respostas preliminares (item 2: com o ano, a regra que mudou é vista direto). Exportar de novo com a extensão atual resolve (a) e (b).

Contabilidade Geral 01 (2026-10-29, HTML legado de 24/10, 16 questões: 8 C/E e 8 ME): resposta deduzida nas 8 C/E e desconhecida nas 8 ME (Q1, Q2, Q3, Q4, Q6, Q7, Q11, Q12), cada uma com só uma alternativa errada no export. Na Q6 as alternativas B a D só apareceram citadas no comentário. Em 4 C/E com resposta Certo (Q8, Q13, Q14, Q15), o diagnóstico supôs o trecho que pareceu falso. 5 questões sem comentário (Q9, Q11, Q14, Q15, Q16): o diagnóstico saiu só da fonte oficial (CPC 26, Lei 6.404, Decreto 6.022/2007, manuais da ECD e da ECF). 2 imagens só por link (Q1 baixada e examinada; Q2 não necessária). Sem o ano da prova, a pesquisa não pôde dizer se a Q6 seguiu o CPC 18 (R2) ou o (R3), nem o CPC 12 antes ou depois da revisão (R1). Mesmos itens 1, 2 e 4.

## 1. Prioridade alta: mudam a qualidade do diagnóstico

| # | O que exportar | Já existe na extensão? | Para que serve no resumo |
|---|---|---|---|
| 1 | **Anotação pessoal "por que errei"**, uma linha escrita no TEC ao errar (opcional: um motivo padronizado, ex.: `#nãosabia`, `#confundi`, `#lierrado`, `#conta`, `#chute`) | A lista do gabarito traz `anotada: true/false`; o texto da anotação não é buscado. Endpoint de leitura a confirmar num HAR (`/api/favoritas/{id}/anotacao` é o de salvar) | É o maior ganho. Hoje o diagnóstico **adivinha** onde o aluno caiu quando a questão C/E é Certo ou envolve conta (em Economia: Q1, Q17, Q18, Q22, Q31). Com a anotação, o riscado do cartão sai do erro real. |
| 2 | **Banca, órgão e ano** de cada questão | Sim: `meta.banca`, `meta.orgao`, `meta.ano` (`normalize.js`, de `bancaSigla`, `orgaoNome`, `concursoAno`). Só não vão para o `.md` nem para o HTML | Detectar regra que mudou depois da prova (Q28 e a EC 103/2019; o IRPF de 2026); calibrar a posição da banca em divergência doutrinária (Q24, equidade horizontal × vertical); dar a referência no anexo de divergências. Nunca aparecem nos blocos (regra impessoal). |
| 3 | **Histórico do aluno na questão**: quantos erros e acertos, data de cada resolução | **Feito na extensão em 2026-10-29 (schema 2):** o campo `historico` da ficha (`3 erros, 1 acerto; última resolução em 23/10/2026 — ⚠ errou 2 vezes ou mais`). Sai a data da última resolução, não a de cada uma. O `extrair_tec.py` o lê em `historico` (`erros`, `acertos`, `ultima_resolucao`, `reincidente`) | Pesar o assunto pelo erro reincidente (errou 3 vezes pesa mais que 1) e destacar na véspera o que ele erra sempre. **Falta usar:** o plano, os prompts e a rubrica ainda não leem `historico.reincidente`. |
| 4 | **Todas as alternativas nas ME** (uma opção no export) | Não: o export usa o modo `ultima-resolucao` (gabarito + o erro mais recente) | As outras alternativas são as variações que a prova repete. Em Economia (Q2, Q30, Q35), elas só apareceram como pista no comentário; com o texto real, o "Não confunda" e os matadores cobrem cada distrator. Custo: arquivo maior (mais partes no `.md`), sem problema para a skill. |

## 2. Prioridade média

| # | O que exportar | Já existe? | Para que serve |
|---|---|---|---|
| 5 | **Dificuldade e % de acerto geral** (`desempenho.dificuldade`, `desempenhoGeral.acertos/erros`) e **% de marcação de cada alternativa** | Sim: `Alternativa.percentual` é calculado (usado para escolher a "mais marcada"); dificuldade e totais não são exportados | Erro em questão "fácil", que quase todos acertam, é lacuna de base: prioridade na véspera. A alternativa errada mais marcada por todos vira "Não confunda". |
| 6 | **Imagens no `.md`** salvas numa subpasta ao lado do arquivo, com caminho relativo | **Feito na extensão em 2026-10-29 (schema 2):** o `.md` salva as figuras em `imagens/` ao lado do arquivo (que passa a ir numa pasta `{base}/`) e cita `![descrição](imagens/Q6-comentario-1.png)`; a que não baixar continua `[imagem omitida](URL)`. O HTML também passou a embutir as do CDN do TEC, que antes saíam sempre com `data-inline-failed`. O `extrair_tec.py` copia as salvas para `entrada/imagens/` e as lista em `imagens_locais` | Antes o diagnóstico baixava cada imagem pelo link (Economia: Q3 a Q6) e perdia a que saía do ar. Agora o arquivo local não depende do link. Imagem salva que não esteja ao lado do `.md` (arquivo movido sem a pasta) dá `AVISO:` e fica de fora. |
| 7 | **Questão anulada** | Sim: `anulada` vem na lista do gabarito; não é exportado | A skill pode pular ou marcar a questão em vez de ensinar a partir de um gabarito anulado. |
| 8 | **Aviso de comentário incompleto** | **Feito na extensão em 2026-10-29 (schema 2):** conferido, o corte é do TEC (o `textoComentario` da #3041622 termina em `<p>Por&nbsp;</p>`), não da extensão nem do `extrair_tec.py`. Todo comentário do professor passa por uma checagem (último bloco com texto sem pontuação de fim); a ficha diz `comentario: possivelmente incompleto` e o comentário ganha o aviso "⚠ Comentário possivelmente incompleto: o texto do TEC termina em “…”". O `extrair_tec.py` tira o aviso do texto e dá `comentario_situacao` | Na Q6 de Economia (TEC 3041622) o comentário termina em "…Vejamos: [imagem] Por", e logo depois começa a Q7. Com o campo, o diagnóstico sabe que a explicação do professor foi cortada. **Falta usar:** os prompts ainda não leem `comentario_situacao` (o diagnóstico deveria pesquisar a regra por conta própria quando for `possivelmente incompleto`). |

## 3. Prioridade baixa

- **Tempo gasto × tempo médio** (`resolucoes[].tempoResolucao`, `desempenhoGeral.tempoMedio`): muito rápido e errado sugere leitura apressada.
- **Caminho completo do assunto** na árvore do TEC, não só "disciplina › assunto": ajuda a agrupar os temas do plano. **Feito na extensão em 2026-10-29 (schema 2):** o campo `assunto` da ficha (`Matéria › … › assunto`, de uma requisição a mais por caderno; sem o índice cai em `Matéria › assunto`). O `extrair_tec.py` o dá em `assunto_caminho`; `assunto_tec` continua a folha. **Falta usar:** o plano ainda agrupa os temas sem ele.

## 4. Estrutura do arquivo

- O `.md` atual funciona bem para a skill e não precisa mudar de forma: frontmatter com contagens e completude, uma seção autocontida por questão, o "Como ler", partes de até 80 mil caracteres, etiquetas da resposta, aviso de conteúdo incompleto. Manter tudo isso.
- **Ajuste sugerido — feito na extensão em 2026-10-29 (schema 2):** os dados de cada questão numa lista fixa de chaves, logo abaixo do título da questão, em vez da frase "A Questão 1 (Certo/Errado), de …, tem gabarito C e corresponde a …" (no HTML, o `dl.ec-ficha` com `data-campo`). Lista é mais robusta de ler do que frase. As chaves que saíram, na mesma ordem nos dois formatos:

```markdown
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

  **Fora desta rodada** (não-metas do design da extensão de 2026-10-29): `banca_orgao_ano` (item 2), `dificuldade` (5), `anulada` (7), `anotacao` (1) e o tempo de resolução. **Itens 1, 2, 4, 5 e 7 seguem em aberto.** O `extrair_tec.py` lê a ficha por chave, então um campo novo na ficha não derruba a leitura; só entra no `questoes.json` quando o leitor o aprender.

- Qualquer mudança de formato é contrato entre os dois projetos: subir o `schema_version` na extensão e, aqui, atualizar juntos o `skill/scripts/extrair_tec.py`, as amostras (`node ferramentas/gerar_amostras.mjs`) e o design §4.

## 5. Para as revisões (hábito do aluno, sem depender da extensão)

- **Escrever a anotação de uma linha ao errar** (item 1) é o que mais melhora o resumo, mesmo antes de a extensão exportá-la: o hábito já obriga a nomear o erro.
- Exportar logo depois de resolver o caderno: o histórico, as imagens e os comentários estão completos e os links ainda no ar.
