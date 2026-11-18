# Guia de componentes — o vocabulário dos fragmentos

Este guia é o contrato entre o conteúdo e o template. O redator escreve **só HTML de conteúdo**, com as classes daqui; o visual (CSS) e as ferramentas (JS) já estão em `referencia/template.html`, e o `montar.py` encaixa tudo. Classe que não está neste guia não tem estilo: não invente.

Exemplos completos, prontos para imitar:
- `referencia/exemplos/bloco-referencia.html`: bloco ●●● com todos os componentes (é a régua de profundidade);
- `referencia/exemplos/bloco-simples.html`: bloco ● com os mínimos do peso 1.

## 1. O fragmento

- Um arquivo `fragmentos/grupo-{N}.html` com **só os blocos do grupo**, na ordem do plano.
- Cada bloco começa por `<h2 id="…">` com o `id` do assunto no plano (`a{tema}-{n}`, ex.: `a2-1`). Tudo o que é do bloco vem depois do `h2`, até o próximo `h2`.
- Todos os elementos do bloco são **irmãos diretos** do `h2`: nada de `<section>`, `<article>` ou `<div>` envolvendo o bloco (o marcador de leitura e a busca dependem disso).
- Proibido: `<style>`, `<script>`, `<html>`, `<head>`, `<body>`, atributo `style`, atributos de evento (`onclick=` e outros `on…=`), endereços `javascript:`, `<iframe>`, `<object>`, `<form>`, `<h1>`, `<h3>`, imagens (`<img>`) e links externos. A verificação falha com qualquer um deles dentro de um bloco.
- Não escreva título de parte, título de tema, capa, mapa, sumário nem véspera: o `montar.py` gera tudo isso (anexo no fim).
- Cada `li` do cartão "Onde você errou" leva `data-q` com o id interno da questão (ex.: `data-q="E3"`). Se duas questões caíram exatamente no mesmo ponto, um só item pode levar os dois ids, separados por espaço: `data-q="E3 E7"`. Toda questão do grupo precisa aparecer em algum `data-q`; o `montar.py` confere e depois remove esses atributos.

## 2. Tipo do resumo: títulos e etiquetas

O tipo vem do `config.json` (`"tipo"`). Um resumo nunca mistura os dois.

| | Erradas (`"tipo": "erradas"`) | Dúvidas (`"tipo": "duvidas"`) |
|---|---|---|
| Título do cartão | `Onde você errou` | `Onde você hesitou` |
| Etiqueta do item | `<span class="chip erro">Armadilha</span>` | `<span class="chip duvida">Dúvida</span>` |
| Regra mudou (lei nova, entendimento superado) | `<span class="chip regra">Regra mudou</span>` | `<span class="chip regra">Regra mudou</span>` |
| Contador (`div.tag`) | `3 armadilhas neste assunto` / `1 armadilha neste assunto` | `2 dúvidas neste assunto` / `1 dúvida neste assunto` |

O número do contador é o total de itens do cartão (os de "Regra mudou" contam junto) e é **igual** ao `itens` do plano. Na montagem, o `montar.py` reescreve o texto do contador e o título do cartão a partir do `itens` e do tipo do resumo; escreva-os certo de qualquer forma. A etiqueta de item do outro tipo no cartão (`chip duvida` num resumo de erradas, `chip erro` num de dúvidas) é falha na verificação; o `chip erro` "Não" das tabelas não conta.

## 3. O bloco, componente por componente

A ordem é fixa. Os componentes 8 e 9 só entram quando o conteúdo pede; o que é obrigatório depende do peso (seção 4).

### 1 · Título

```html
<h2 id="a2-1">2.1 Ato administrativo: o que é, o que não é e o que não se revoga <span class="peso p3">●●●</span></h2>
```

- Número e título exatamente como no plano (`num` e `titulo`).
- Peso pelo número de itens: `<span class="peso p3">●●●</span>` (3 ou mais), `<span class="peso p2">●●</span>` (2), `<span class="peso">●</span>` (1).

### 2 · Contador

```html
<div class="tag">3 armadilhas neste assunto</div>
```

### 3 · Definição

```html
<p class="definicao"><strong>Ato administrativo</strong> é a declaração do Estado que <span class="destaque">produz efeitos jurídicos imediatos</span>, sob regime de direito público.</p>
```

Uma frase: o que é o assunto.

### 4 · Onde você errou (cartão de itens)

```html
<div class="erro-card"><div class="t">Onde você errou</div>
  <ol>
    <li data-q="E3"><p><span class="chip erro">Armadilha</span>A certidão <s class="trocado">pode ser revogada</s> <span class="certo">(não pode ser revogada)</span> por conveniência e oportunidade.</p>
        <p class="porque"><b>Por quê</b>É ato enunciativo: seus efeitos vêm da lei, e não da vontade da Administração.</p></li>
  </ol>
</div>
```

- Um `li` por item, cada um com **dois** `p`: a afirmação (etiqueta + texto) e o `p.porque`.
- A afirmação é reescrita de forma direta, nunca copiada da questão. O trecho errado vai riscado e o correto vem logo ao lado, entre parênteses: `<s class="trocado">…</s> <span class="certo">(…)</span>` — exatamente um espaço entre os dois e nada no meio.
- Afirmação que estava certa e em que você não acreditou: monte a versão falsa em que você acreditou e risque o trecho que a fazia parecer falsa.
- "Regra mudou": a regra antiga vai em `s.trocado`, a atual em `.certo`, e o "Por quê" diz o que mudou.
- O "Por quê" tem uma ou duas frases. Ao lado do riscado não se escreve "O certo": a correção já está entre parênteses.

### 5 · Regra que decide

```html
<div class="box box-regra"><div class="box-t">★ Regra que decide</div>
  <p>Lei 9.784/1999, art. 54: “O direito da Administração de anular os atos administrativos de que decorram efeitos favoráveis para os destinatários decai em <mark>cinco anos</mark>, contados da data em que foram praticados, <span class="excecao">salvo comprovada má-fé</span>.”</p></div>
```

O critério que resolve as questões do bloco. Quando o assunto é lei, o texto **literal e verificado** vem entre aspas, com `<mark>` nas palavras decisivas. Sem lei a citar, o critério vai em uma ou duas frases, sem aspas.

### 6 · Tabela explicativa

```html
<div class="tabela-scroll">
<table class="tab tab-exp">
  <caption>Explicativa: é ato administrativo propriamente dito?</caption>
  <thead><tr><th>Tipo</th><th>Exemplos</th><th>É?</th><th>Por quê</th></tr></thead>
  <tbody>
    <tr><th scope="row">Ato material</th><td>Reforma de prédio, limpeza de ruas</td><td><span class="chip erro">Não</span></td><td>Só executa</td></tr>
    <tr><th scope="row">Ato que decide</th><td>Licença, autorização, multa</td><td><span class="chip ok">Sim</span></td><td>Cria, modifica ou extingue direitos</td></tr>
  </tbody>
</table>
</div>
```

- Toda tabela fica dentro de `<div class="tabela-scroll">`, aberta logo antes do `<table>` (tabela fora dela é falha na verificação).
- A legenda começa por "Explicativa:". A primeira célula de cada linha é `<th scope="row">`.
- Sim/Não numa célula: `<span class="chip ok">Sim</span>` e `<span class="chip erro">Não</span>`.

### 7 · Tabela comparativa

```html
<div class="tabela-scroll">
<table class="tab tab-comp">
  <caption>Comparativa: ato administrativo × ato político (de governo)</caption>
  <thead><tr><th></th><th>Ato administrativo</th><th>Ato político</th></tr></thead>
  <tbody>
    <tr><th scope="row">Função</th><td>Administrativa (executar a lei)</td><td>Política (dirigir o Estado)</td></tr>
    <tr><th scope="row">Quem pratica</th><td>Qualquer agente com competência</td><td>Em regra o chefe do Executivo, <span class="excecao">mas também o Legislativo</span></td></tr>
    <tr><th scope="row">Exemplos</th><td>Anulação, revogação, licença</td><td>Sanção, veto, declaração de guerra</td></tr>
  </tbody>
</table>
</div>
```

X × Y lado a lado, com **3 linhas de dados ou mais**. A legenda começa por "Comparativa:" e a primeira célula do cabeçalho fica vazia.

### 8 · Ponto de atenção (só quando a regra mudou ou há divergência)

```html
<div class="box box-atencao"><div class="box-t">◉ Ponto de atenção</div>
  <p>Desde a Lei 14.230/2021, a sentença de improbidade não se sujeita ao reexame necessário. Questões antigas cobram a regra anterior.</p></div>
```

Sem citar banca, órgão nem ano de prova.

### 9 · Números que caem (só quando há prazos ou números relevantes)

```html
<div class="box box-numeros"><div class="box-t"># Números que caem</div>
  <ul class="bullets">
    <li><strong>5 anos</strong>: prazo para anular ato favorável ao destinatário.</li>
  </ul></div>
```

### 10 · Não confunda

```html
<div class="box box-nc"><div class="box-t">⚠ Não confunda</div>
  <p><strong>Ato de controle</strong> (anulação, revogação): a Administração revendo os próprios atos. <strong>Ato político</strong> (sanção, veto): o chefe do Executivo atuando junto ao Legislativo.</p></div>
```

Pares que se confundem. O par trocado → correto também pode aparecer aqui, se ajudar.

### 11 · Para fechar o assunto

```html
<h4 class="fechar">Para fechar o assunto: atos que não se revogam</h4>
<ul class="bullets">
  <li><strong>Vinculados</strong>: não há juízo de conveniência a refazer.</li>
  <li><strong>Consumados</strong>: já esgotaram seus efeitos.</li>
</ul>
```

Só os assuntos conexos **necessários** para acertar as questões, curtos. Uma linha de abertura em `<p>` antes da lista é permitida.

### 12 · ⚡ Bulletpoints matadores

```html
<div class="matadores"><div class="t">⚡ Bulletpoints matadores</div>
  <ul>
    <li><strong>Sanção e veto</strong>: atos políticos, nunca atos administrativos de controle.</li>
    <li><strong>Revogação</strong>: cabe em ato discricionário, <span class="excecao">salvo se consumado ou se gerou direito adquirido</span>.</li>
  </ul>
</div>
```

- `<strong>Conceito</strong>: afirmação`, em uma linha.
- Só afirmações completas: nunca pergunta, nunca terminar em "?".
- Os matadores viram, sozinhos, a **Véspera da prova** (o `montar.py` copia cada `li`). Por isso cada um precisa fazer sentido fora do bloco: nada de "este", "acima", "o item anterior".

## 4. Mínimos por peso

Peso = número de itens do cartão: ●●● = 3 ou mais, ●● = 2, ● = 1. Bloco abaixo do mínimo é falha na verificação.

| Peso | Mínimo obrigatório |
|---|---|
| ● | Componentes 1 a 5 (título, contador, definição, cartão, regra que decide) + pelo menos uma tabela (explicativa ou comparativa) + matadores (2 ou mais). Os demais só se houver confusão real ou conexo necessário. |
| ●● | Tudo do ● + "Não confunda" + "Para fechar o assunto"; matadores (3 ou mais). |
| ●●● | Componentes 1 a 7, 10 e 11 (as duas tabelas, "Não confunda" e "Para fechar"); matadores (4 ou mais). |

Os componentes 8 e 9 entram em qualquer peso quando o conteúdo pede. O número de itens do cartão é **igual** ao `itens` do plano: o plano define os itens e o redator escreve esses, nem mais, nem menos.

## 5. Marcas de leitura

| Marca | HTML | Quando |
|---|---|---|
| Trocado → correto | `<s class="trocado">…</s> <span class="certo">(…)</span>` | No cartão (e em "Não confunda", se ajudar). O riscado sempre seguido do correto. |
| Negação | `<span class="neg">não</span>` | **Automática: não escreva a marca, mas escreva a palavra.** "Não", "nunca" e "nem" entram normalmente no texto; nunca troque o "não" por "deixa de" ou outro rodeio, que muda o sentido. O `montar.py` marca toda palavra inteira não, nunca, jamais, nem, nenhum e nenhuma (qualquer caixa) nos nós de texto dos blocos e da véspera. Ficam de fora `h2`, `h3`, `h4`, legenda (`caption`), cabeçalho de tabela (`thead`), etiquetas (`.chip`), títulos de caixa (`.box-t`), `.tema-titulo`, `.vgrupo`, `s.trocado`, `.certo`, `code` e o que já é `.neg`. Capa, mapa e sumário não recebem a marca. |
| Exceção | `<span class="excecao">…</span>` | Toda exceção ou ressalva: "salvo…", "exceto…", "ressalvado…", "a não ser que…", "mas também…", listas de exceções. Quem marca é o redator. |
| Por quê | `<p class="porque"><b>Por quê</b>…</p>` | Um por item do cartão, logo abaixo da afirmação. |
| Destaque | `<span class="destaque">…</span>` | A ideia-chave (com moderação: uma ou duas por bloco). |
| Palavra decisiva em texto literal | `<mark>…</mark>` | Só dentro de transcrição de lei ou súmula. |
| Código da questão | `<code>…</code>` | Nome que vem do código ou do comando da questão (tabela, coluna, função, parâmetro, comando): escrito **exatamente como na questão**, nunca renomeado. Dentro de `<code>` a verificação não procura termo proibido (`cod_professor` é conteúdo) e a negação não é marcada. Só para código: prosa nunca vai em `<code>`. |

Fora isso, use só `<strong>` para os termos que puxam a linha. Não use `<em>`, `<u>`, `<b>` (exceto no "Por quê") nem cores próprias.

## 6. Regras de escrita

- Português brasileiro. Frases curtas. Bullets, tabelas e boxes; parágrafo de até 3 linhas, e só como exceção. Nada de texto corrido.
- Fale direto com o aluno ("você"), sem revelar de onde veio a informação.
- **Proibido no texto:** banca, órgão, ano, número de questão, cursinho ou plataforma (inclusive TEC Concursos), "professor", "comentário", "gabarito", "enunciado", "julgue o item", autores como fonte ("segundo Fulano"), dados pessoais. O verificador procura, entre outros: Cebraspe, CESPE, FCC, FGV, VUNESP, FADESP, Estratégia Concursos, Gran Cursos, Di Pietro, Hely Lopes, Carvalho Filho, Rafael Oliveira, Rezende Oliveira, Ricardo Alexandre, Odete Medauar, Sommerville, Thomas Erl. Súmulas, temas de repercussão geral e dispositivos legais **podem** ser citados: são conteúdo.
- **Exceção da lei literal:** dentro do texto entre aspas da "Regra que decide" (`box-regra`), "professor", "gabarito" e "enunciado" ficam como a lei os escreve (ex.: CF, art. 37, XVI: "dois cargos de professor"); a verificação só avisa, e o revisor confere. "Comentário" sozinho também é só aviso em todo o documento, porque em TI "comentário de código" é conteúdo; "comentário do professor" é falha. Bancas, autores, plataformas e dados pessoais são falha em qualquer lugar, inclusive entre aspas.
- Proibido preâmbulo: "como vimos", "é importante ressaltar", "vale destacar", "cabe lembrar", "vale lembrar".
- Cada informação aparece **uma vez**, no lugar de maior impacto (vale também entre blocos).
- Texto entre aspas apresentado como lei é literal e verificado no arquivo da pasta de leis (conferida a redação vigente) ou na fonte oficial. Paráfrase nunca vai entre aspas.
- Nunca invente artigo, súmula, julgado, número ou atribuição. Na dúvida, omita.

## 7. Antes de entregar o fragmento

- [ ] Um `h2` por assunto do grupo, com o `id` e o número do plano, na ordem do plano.
- [ ] Nenhum invólucro em volta dos blocos; nenhum `<style>`, `<script>` ou `style=`.
- [ ] Contador e título do cartão do tipo certo; um `li` com `data-q` por item; toda questão do grupo em algum `data-q`.
- [ ] Todo `li` do cartão com `p.porque`; todo `s.trocado` seguido de `span.certo` entre parênteses.
- [ ] Mínimos do peso cumpridos; comparativa com 3 linhas ou mais; toda tabela em `div.tabela-scroll`.
- [ ] Exceções em `.excecao`; nenhum `.neg` escrito à mão.
- [ ] Nenhum termo proibido, nenhum preâmbulo; matadores em uma linha, sem "?".

---

## Anexo — o que o `montar.py` gera (o redator não escreve)

Referência para quem mantém o `montar.py`. Tudo é inserido como **filho direto** de `main.conteudo`, exceto os cartões da capa e o sumário. Textos vindos do plano ou do `config.json` entram com escape de HTML. Em cada bloco, o `montar.py` também reescreve o `div.tag` (a partir do `itens` e do tipo) e o `div.t` do `erro-card` ("Onde você errou" / "Onde você hesitou", a partir do tipo).

| Campo do template | Valor |
|---|---|
| `TITULO` | `config.titulo` ("Revisão dos Erros" / "Revisão das Dúvidas"); aparece no título da página, na barra, na capa e no rodapé |
| `SUBTITULO`, `DISCIPLINA`, `DOC_ID` | `config.subtitulo`, `config.disciplina`, `config.doc_id` |
| `MARCA_SUB` | os nomes das disciplinas do `plano.json` separados por ` · `, depois ` · ` e `config.marca_sub` (ex.: `Direito Administrativo · Atos · Controle · Processo`); aparece sob o título na barra superior |
| `CAPA_CARTOES`, `MAPA`, `TOC`, `ASSUNTOS`, `VESPERA`, `DIVERGENCIAS` | o HTML abaixo (`DIVERGENCIAS` fica vazio quando não há divergência) |
| `N_MATADORES` | total de itens da véspera |

**Cores das partes.** A disciplina i (na ordem do documento) usa `cor-i`, de 1 a 6; a véspera usa `vespera`. A classe põe a cor no próprio elemento; só no título de parte ela vale também para tudo o que vem depois dele. Por isso as cores precisam seguir a ordem das partes.

**Cartões da capa** (um por disciplina, mais o da véspera):

```html
<a class="cor-1" href="#parte-d1"><b>Assuntos · 2 blocos</b><span>Do erro à regra: armadilhas, tabelas, “Não confunda”, conexos e matadores.</span></a>
<a class="vespera" href="#parte-vespera"><b>Véspera da prova · 8 matadores</b><span>Todos os bulletpoints matadores num checklist marcável.</span></a>
```

Com várias disciplinas, o `<b>` de cada cartão traz o nome da disciplina no lugar de "Assuntos". Nas dúvidas, o texto é "Da dúvida à regra: dúvidas, tabelas, “Não confunda”, conexos e matadores."

**Mapa** (por tema, na ordem do plano):

```html
<div class="mapa-tema">Atos administrativos</div>
<div class="mapa cor-1">
  <a href="#a2-1"><span class="n">2.1</span><span><b>Ato administrativo: o que é, o que não é e o que não se revoga <span class="peso p3">●●●</span></b><small>Ato propriamente dito, ato político e atos irrevogáveis.</small><br><span class="arm e">3 armadilhas</span></span></a>
  <a href="#a2-2"><span class="n">2.2</span><span><b>Prazo para anular: cinco anos e o primeiro pagamento <span class="peso">●</span></b><small>Decadência de cinco anos e o termo inicial nos efeitos contínuos.</small><br><span class="arm e">1 armadilha</span></span></a>
</div>
```

- Etiqueta: `<span class="arm e">N armadilhas</span>` nas erradas; `<span class="arm d">N dúvidas</span>` nas dúvidas (singular com 1). O N é o `itens` do plano.
- Com várias disciplinas, antes dos temas de cada uma: `<div class="mapa-disciplina cor-2">Direito Constitucional</div>`, e a grade usa a cor dela (`<div class="mapa cor-2">`).

**Sumário lateral:**

```html
<div class="toc-grupo cor-1">
  <div class="parte">Assuntos</div>
  <div class="toc-tema">2 · Atos administrativos</div>
  <ul>
    <li><a href="#a2-1">2.1 Ato administrativo: o que é, o que não é e o que não se revoga</a></li>
    <li><a href="#a2-2">2.2 Prazo para anular: cinco anos e o primeiro pagamento</a></li>
  </ul>
</div>
<div class="toc-grupo vespera">
  <div class="parte">Véspera da prova</div>
  <ul><li><a href="#parte-vespera">Todos os matadores</a></li></ul>
</div>
```

Com várias disciplinas, um grupo por disciplina, com o nome dela no `div.parte`.

**Assuntos** (por disciplina: título de parte; por tema: título de tema; depois os blocos dos fragmentos, na ordem do plano):

```html
<div class="parte-titulo cor-1" id="parte-d1" data-escopo="assuntos"><span class="num">Assuntos</span><span class="nome">Do erro à regra</span><span class="desc">Os 2 blocos, cada um do ponto em que você errou até a regra que decide a questão.</span></div>
<div class="tema-titulo" id="tema-2"><span class="num">2</span> Atos administrativos</div>
<h2 id="a2-1">…</h2>
```

Com várias disciplinas, `span.num` traz o nome da disciplina. Nas dúvidas, o nome é "Da dúvida à regra" e a descrição diz "hesitou" no lugar de "errou".

**Véspera da prova** (um grupo por assunto, na ordem do plano; assunto sem matadores não gera grupo; cada `li` é o HTML interno de um matador, já com `.neg`):

```html
<div class="parte-titulo vespera" id="parte-vespera" data-escopo="vespera"><span class="num">Fechamento</span><span class="nome">Véspera da prova</span><span class="desc">Todos os matadores, agrupados por assunto. Clique para marcar o que você já domina; o progresso fica salvo.</span></div>
<div class="vgrupo">2.1 · Ato administrativo: o que é, o que não é e o que não se revoga</div>
<ul class="checklist">
  <li><strong>Sanção e veto</strong>: atos políticos, <span class="neg">nunca</span> atos administrativos de controle.</li>
</ul>
<div class="vgrupo">2.2 · Prazo para anular: cinco anos e o primeiro pagamento</div>
<ul class="checklist">
  <li><strong>Decadência</strong>: cinco anos para anular ato que favoreceu o destinatário, <span class="excecao">salvo comprovada má-fé</span>.</li>
</ul>
```

O template numera os itens de 1 a N sem reiniciar entre os grupos, salva o progresso de cada item pelo índice e mostra "X de N dominados" no rodapé, que já vem logo depois do campo da véspera. A busca classifica cada trecho pelo `data-escopo` do título de parte anterior (filtros Tudo, Assuntos e Véspera).

**Anexo · Divergências apontadas** (campo `DIVERGENCIAS`, depois do rodapé da véspera; só quando o `divergencias.json` do diretório de trabalho tem itens; um grupo por assunto, na ordem do plano). Pedido do aluno: é a única parte que nomeia a origem (nota das pastas, número da questão, fonte), para ele corrigir o material; as checagens de termos não a percorrem. O sumário ganha o grupo `<div class="toc-grupo anexo">` com o link `#parte-divergencias`. Na busca, o anexo aparece só no filtro Tudo.

```html
<div class="parte-titulo anexo" id="parte-divergencias" data-escopo="anexo"><span class="num">Anexo</span><span class="nome">Divergências apontadas</span><span class="desc">Onde o seu material ou a explicação de uma questão diz algo diferente da fonte. Vale sempre o que os blocos ensinam; corrija o material por esta lista.</span></div>
<div class="vgrupo">2.2 · Prazo para anular: cinco anos e o primeiro pagamento</div>
<div class="tabela-scroll">
<table class="tab tab-div">
  <thead><tr><th>Onde</th><th>O que diz</th><th>O que vale</th><th>Fonte</th></tr></thead>
  <tbody>
    <tr><th scope="row">Obsidian · Direito Administrativo/Prazo de anulação.md</th><td>O prazo é de 10 anos.</td><td>Cinco anos, salvo má-fé.</td><td class="fonte">https://www.planalto.gov.br/ccivil_03/leis/l9784.htm</td></tr>
  </tbody>
</table>
</div>
```

A fonte vai como texto, nunca como link.

**Modo "Só o essencial"** (botão da barra e tecla `E`; o redator não escreve nada para ele). O template esconde, nos blocos, a definição (`p.definicao`), as tabelas (`.tabela-scroll`), "Não confunda" (`.box-nc`), "Números que caem" (`.box-numeros`) e "Para fechar o assunto" (`h4.fechar` com o `<p>` e a `ul.bullets` que o seguem). Ficam o título, o contador, o cartão, a "Regra que decide", o "Ponto de atenção" e os matadores; o mapa, a véspera e o anexo não mudam. Nada é apagado: outro clique mostra tudo. Consequência para o redator: o cartão, a regra e os matadores precisam fazer sentido sozinhos, sem depender de uma tabela ("como na tabela acima" não serve).
