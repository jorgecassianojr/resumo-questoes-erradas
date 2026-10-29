// Gera as amostras sintéticas com os renderizadores da própria extensão do usuário
// (HTML e Markdown), para que o formato exercitado nos testes seja o que a extensão
// escreve de verdade (schema 2: ficha de dados por questão):
//   - `sinteticas/`: exports de erradas e de dúvidas (ME e C/E, com todas as etiquetas, o
//     histórico do aluno, o caminho do assunto e um comentário possivelmente incompleto)
//     e um caderno sem pista de tipo. O .md com imagem salva vai para a subpasta `{base}/`
//     com `imagens/` ao lado, como a extensão grava (`planejarGravacao` com `imagens`);
//   - `partes/`: um export Markdown grande, partido em 3 partes + índice, gravado na
//     subpasta com os nomes que a extensão usa (`renderMarkdownDocuments` + `planejarGravacao`).
//
// Uso:  node ferramentas/gerar_amostras.mjs [pasta_de_saida]
// Sem argumento, grava em `amostras/` do projeto (o teste de regeneração passa uma
// pasta temporária). A variável EXTENSAO_TEC (opcional) aponta para a raiz do projeto
// da extensão; o padrão é C:/Claude-Code/extensao-tec. A extensão é só lida, nunca alterada.
//
// O conteúdo é fixo aqui: não depende de nenhuma amostra real. Ids 9000001..9000005
// (ME1, ME2, CE1, CE2, CE3) e 9000101..9000106 (as do export em partes) não existem
// no TEC e servem só para os testes.
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const RAIZ = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SAIDA = path.resolve(process.argv[2] || path.join(RAIZ, "amostras"));
const EXTENSAO = process.env.EXTENSAO_TEC || "C:/Claude-Code/extensao-tec";
const SRC = path.join(EXTENSAO, "extensao-chrome", "src");

const DATA_EXPORT = "2026-10-24";
const DISCIPLINA = "Direito Administrativo";

// Imagem do comentário do ME1: no HTML a extensão a embute como data: (src/lib/images.js);
// no Markdown ela é salva em `imagens/` ao lado do .md e o texto cita o caminho relativo
// (src/lib/imagens-md.js).
const URL_IMAGEM = "https://exemplo.invalido/figuras/modalidades.png";
const PNG_1X1_BASE64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==";
const PNG_1X1 = `data:image/png;base64,${PNG_1X1_BASE64}`;

const alt = (letra, texto, correta, percentual = null) => ({
  letra, textoHtml: `<p>${texto}</p>`, correta, percentual, marcadaPorMim: false,
});

/** Certo/Errado: C e E, com a correta indicada pelo gabarito. */
const altsCE = (gabarito, percentualErrada) => [
  alt("C", "Certo", gabarito === "C", gabarito === "C" ? null : percentualErrada),
  alt("E", "Errado", gabarito === "E", gabarito === "E" ? null : percentualErrada),
];

// ME1: o aluno marcou E; gabarito C. Todas as alternativas (modo "original"). Dois erros e um
// acerto no histórico (reincidente), caminho do assunto com 3 níveis e comentário cortado: o
// texto termina em "Por", como a #3041622 do TEC, sem pontuação final.
const ME1 = {
  id: 9000001, numero: 1,
  meta: {
    disciplina: DISCIPLINA, assunto: "Licitações: Modalidades",
    assuntoCaminho: [DISCIPLINA, "Licitações e Contratos", "Licitações: Modalidades"],
  },
  enunciadoHtml: "<p>São modalidades de licitação previstas na Lei 14.133/2021, EXCETO:</p>",
  alternativas: [
    alt("A", "pregão", false, 10), alt("B", "concorrência", false, 12),
    alt("C", "tomada de preços", true), alt("D", "leilão", false, 8),
    alt("E", "diálogo competitivo", false, 30),
  ],
  gabarito: "C", minhaResposta: "E", acertouUltima: false, errosMarcados: ["E"],
  historico: { erros: 2, acertos: 1, ultimaResolucao: "23/10/2026" },
  possuiComentario: true,
  comentarioHtml: "<p>Art. 28. São modalidades de licitação: I - pregão; II - concorrência; "
    + "III - concurso; IV - leilão; V - diálogo competitivo.</p>"
    + `<p><img src="${URL_IMAGEM}" alt="esquema das modalidades"></p>`
    + "<p>A tomada de preços, da lei anterior, não consta mais do rol. Por</p>",
};

// ME2: dois erros no histórico (A mais recente, D anterior); modo "meus-erros"
// mostra o gabarito e os dois, e deixa C e E de fora.
const ME2 = {
  id: 9000002, numero: 2, meta: { disciplina: DISCIPLINA, assunto: "Improbidade Administrativa: Prescrição" },
  enunciadoHtml: "<p>Segundo a Lei 8.429/1992, na redação da Lei 14.230/2021, "
    + "a ação para a aplicação das sanções prescreve em:</p>",
  alternativas: [
    alt("A", "5 anos, contados do término do mandato", false, 25),
    alt("B", "8 anos, contados a partir da ocorrência do fato", true),
    alt("C", "10 anos, contados da ciência do fato", false, 9),
    alt("D", "a ação é imprescritível", false, 14),
    alt("E", "5 anos, contados da ciência do fato", false, 18),
  ],
  gabarito: "B", minhaResposta: "A", acertouUltima: false, errosMarcados: ["A", "D"],
  historico: { erros: 1, acertos: 0, ultimaResolucao: "20/10/2026" },
  possuiComentario: true,
  modoSelecao: "meus-erros",
  comentarioHtml: "<p>Art. 23. A ação para a aplicação das sanções previstas nesta lei prescreve em "
    + "8 (oito) anos, contados a partir da ocorrência do fato ou, no caso de infrações permanentes, "
    + "do dia em que cessou a permanência.</p>",
};

// CE1: errou e depois acertou. Gabarito E; a resposta mais recente (E) é certa e
// o erro do histórico é C.
const CE1 = {
  id: 9000003, numero: 3, meta: { disciplina: DISCIPLINA, assunto: "Atos Administrativos: Extinção" },
  enunciadoHtml: "<p>Julgue o item a seguir, a respeito de atos administrativos.</p>"
    + "<p>Os atos administrativos vinculados podem ser revogados por razões de conveniência e oportunidade.</p>",
  alternativas: altsCE("E", 40),
  gabarito: "E", minhaResposta: "E", acertouUltima: true, errosMarcados: ["C"],
  historico: { erros: 1, acertos: 2, ultimaResolucao: "22/10/2026" },
  possuiComentario: true,
  comentarioHtml: "<p>A revogação é juízo de conveniência e oportunidade, próprio do poder discricionário. "
    + "O ato vinculado não admite revogação por esse motivo.</p>",
};

// CE2: acertou, sem comentário. Em dúvida: a favorita já respondida (no arquivo de
// dúvidas, a correta recebe "sua resposta — acertou, mas ficou em dúvida entre as outras").
const CE2 = {
  id: 9000004, numero: 1, meta: { disciplina: DISCIPLINA, assunto: "Poderes da Administração: Autotutela" },
  enunciadoHtml: "<p>A Administração pode anular seus próprios atos ilegais, "
    + "independentemente de provocação do Judiciário.</p>",
  alternativas: altsCE("C", 35),
  gabarito: "C", minhaResposta: "C", acertouUltima: true, errosMarcados: [],
  historico: { erros: 0, acertos: 1, ultimaResolucao: "21/10/2026" },
  possuiComentario: false,
};

// CE3: favorita ainda não respondida (sem resposta e sem resultado).
const CE3 = {
  id: 9000005, numero: 2, meta: { disciplina: DISCIPLINA, assunto: "Responsabilidade Civil do Estado" },
  enunciadoHtml: "<p>A responsabilidade civil do Estado por ato comissivo de seus agentes é, em regra, objetiva.</p>",
  alternativas: altsCE("C", 22),
  gabarito: "C", minhaResposta: null, acertouUltima: null, errosMarcados: [],
  historico: { erros: 0, acertos: 0, ultimaResolucao: null },   // nunca resolvida
  possuiComentario: true,
  comentarioHtml: "<p>Art. 37, § 6º, da Constituição: as pessoas jurídicas de direito público respondem "
    + "pelos danos que seus agentes, nessa qualidade, causarem a terceiros.</p>",
};

// `html: false` => só o arquivo .md (o caderno sem pista é usado só na leitura do Markdown;
// "filtrado" é o escopo das versões anteriores da extensão, que não dizia o tipo).
const ARQUIVOS = [
  { nome: "Revisão Erradas Sintética (Erros)", escopo: "erros", filtro: "automatico", modo: "original",
    cadernoId: 9990001, questoes: [ME1, ME2, CE1] },
  { nome: "Revisão Dúvidas Sintética (Dúvidas)", escopo: "duvidas", filtro: "manual", modo: "tudo",
    cadernoId: 9990002, questoes: [CE2, CE3] },
  { nome: "Caderno Sem Pista (Caderno filtrado)", escopo: "filtrado", modo: "tudo", cadernoId: 9990003,
    questoes: [CE2], html: false },
];

// Export em partes: 6 questões C/E de tamanho parecido (e de tamanho real, ~3 mil
// caracteres, para o cabeçalho comum não decidir a divisão), 2 por parte.
const PARTES_ESPERADAS = 3;
const FRASE_LONGA = "Texto de apoio repetido para dar à questão o tamanho de uma questão real do caderno. ";
const QUESTOES_PARTES = [1, 2, 3, 4, 5, 6].map((n) => {
  const gabarito = n % 2 ? "C" : "E";
  const errada = gabarito === "C" ? "E" : "C";
  return {
    id: 9000100 + n, numero: n, meta: { disciplina: DISCIPLINA, assunto: `Agentes Públicos: Tema ${n}` },
    enunciadoHtml: `<p>Afirmação sintética número ${n} sobre agentes públicos, para o export em partes.</p>`
      + `<p>${FRASE_LONGA.repeat(12)}</p>`,
    alternativas: altsCE(gabarito, 30),
    gabarito, minhaResposta: errada, acertouUltima: false, errosMarcados: [errada],
    possuiComentario: true,   // sem `historico`: a ficha diz "não disponível" (o desempenho não veio)
    comentarioHtml: `<p>Explicação sintética da afirmação número ${n}.</p><p>${FRASE_LONGA.repeat(16)}</p>`,
  };
});

/** O que a extensão faz antes do HTML (inject.js): embute as imagens como data:. */
const comImagensEmbutidas = (q) => ({
  ...q, comentarioHtml: q.comentarioHtml && q.comentarioHtml.replaceAll(URL_IMAGEM, PNG_1X1),
});

/** A figura do comentário salva ao lado do .md: `imagens/Q{n}-comentario-1.png` (imagens-md.js). */
const nomeImagemSalva = (q) => `Q${q.numero}-comentario-1.png`;
const temImagem = (q) => Boolean(q.comentarioHtml?.includes(URL_IMAGEM));

/** O que a extensão faz antes do .md (inject.js): o src da figura baixada vira o caminho em imagens/. */
const comImagensSalvas = (q) => (temImagem(q)
  ? { ...q, comentarioHtml: q.comentarioHtml.replaceAll(URL_IMAGEM, `imagens/${nomeImagemSalva(q)}`) }
  : q);

/** As figuras que o coletor teria guardado (`criarColetorImagens().arquivos()`): um PNG de 1×1. */
const imagensSalvas = (questoes) => questoes.filter(temImagem).map((q) => ({
  nome: nomeImagemSalva(q), blob: new Blob([Buffer.from(PNG_1X1_BASE64, "base64")], { type: "image/png" }),
}));

const importar = (relativo) => import(pathToFileURL(path.join(SRC, relativo)).href);

function gravar(arquivo, conteudo) {
  fs.mkdirSync(path.dirname(arquivo), { recursive: true });
  fs.writeFileSync(arquivo, conteudo);   // texto sai em UTF-8; as imagens, em bytes
  console.log(`gerado: ${path.relative(SAIDA, arquivo)}`);
}

/** Grava o plano de `planejarGravacao` como o worker da extensão: subpasta, e `pasta` (imagens/) dentro dela. */
async function gravarPlano(pasta, plano) {
  for (const a of plano.arquivos) {
    const conteudo = a.blob ? Buffer.from(await a.blob.arrayBuffer()) : a.texto;
    gravar(path.join(pasta, plano.subpasta ?? "", a.pasta ?? "", a.nome), conteudo);
  }
}

async function main() {
  const { renderHtmlDocument } = await importar("render/html.js");
  const { renderMarkdownDocument, renderMarkdownDocuments, renderMarkdownIndex } = await importar("render/markdown.js");
  const { planejarGravacao, tituloExportacao } = await importar("lib/plano-gravacao.js");
  const { limitarNomeBase, sanitizeFilename } = await importar("lib/filename.js");

  const pastaSinteticas = path.join(SAIDA, "sinteticas");
  for (const { nome, questoes, html = true, ...resto } of ARQUIVOS) {
    const info = { ...resto, titulo: nome, dataExport: DATA_EXPORT, comentariosSolicitados: true };
    const base = limitarNomeBase(sanitizeFilename(nome));
    const documentos = renderMarkdownDocuments(questoes.map(comImagensSalvas), info);
    await gravarPlano(pastaSinteticas, planejarGravacao("md", base, { documentos, imagens: imagensSalvas(questoes) }));
    if (html) {
      const documentoHtml = renderHtmlDocument(questoes.map(comImagensEmbutidas), info);
      await gravarPlano(pastaSinteticas, planejarGravacao("html", base, { html: documentoHtml }));
    }
  }

  // Como em inject.js: título = tituloExportacao, base = limitarNomeBase(sanitizeFilename(título)).
  const info = {
    titulo: tituloExportacao({ nome: "Caderno Sintético Grande", tipo: "erros", filtro: "automatico" }),
    dataExport: DATA_EXPORT, modo: "tudo", escopo: "erros", filtro: "automatico", cadernoId: 9990004,
    questoesNoCaderno: 40, questoesExportadas: QUESTOES_PARTES.length, questoesComFalha: 0,
    comentariosSolicitados: true, interrompido: false,
  };
  const umaQuestao = Math.max(...QUESTOES_PARTES.map((q) => renderMarkdownDocument([q], info).length));
  const documentos = renderMarkdownDocuments(QUESTOES_PARTES, info, 2 * umaQuestao + 1);
  if (documentos.length !== PARTES_ESPERADAS) {
    throw new Error(`o export em partes saiu com ${documentos.length} partes; esperado ${PARTES_ESPERADAS}`);
  }
  const base = limitarNomeBase(sanitizeFilename(info.titulo));
  const plano = planejarGravacao("md", base, { documentos, indice: (arquivos) => renderMarkdownIndex(arquivos, info) });
  await gravarPlano(path.join(SAIDA, "partes"), plano);
}

main().catch((erro) => {
  console.error(`falha ao gerar as amostras (EXTENSAO_TEC=${EXTENSAO}): ${erro.message}`);
  process.exit(1);
});
