# Árvore de matérias e assuntos do TEC Concursos

Os nomes oficiais de matéria, assunto e subassunto do TEC (<https://www.tecconcursos.com.br/materias/>), colhidos em 2026-12-27. É com eles que o plano de cada resumo dá nome aos temas e aos assuntos (`SKILL.md`, 2.2), para o mapa do resumo falar a mesma língua do site.

- São 44 das 145 matérias, uma por arquivo: as que caem em concurso fiscal. O recuo mostra o nível; o número entre parênteses é a quantidade de questões no site, somadas todas as bancas (não é incidência).
- O caminho se escreve `Matéria › Assunto › Subassunto`, sem o número: é o mesmo texto do campo `assunto_caminho` das questões exportadas.
- Abra só o arquivo de que precisar. Os maiores (`legislacao-tributaria-dos-estados-…`, `direito-administrativo-estadual-e-do-df`) se consultam com Grep.

## Mapa: disciplina do banco → ramos da árvore

As disciplinas são as pastas que o usuário criou no banco, e continuam com os nomes dele: várias dividem uma matéria do TEC, outras juntam duas ou três. A divisão abaixo saiu dos cadernos que ele já exportou. Ela serve para achar o ramo, não para recusar questão: **quem diz em que disciplina o caderno entra é o usuário**. Sem ramo entre crases, vale a matéria inteira.

| Disciplina do banco | Arquivo e ramos |
|---|---|
| AFO | [AFO](afo-direito-financeiro-e-contabilidade-publica.md): `Introdução à Administração Financeira e Orçamentária`, `Orçamento Público`, `Fundos Especiais`, `Ciclo Orçamentário`, `Créditos Adicionais`, `Receita Pública (AFO e CPU)`, `Despesa Pública (AFO e CPU)`, `Programação e Descentralização Orçamentária e Financeira`, `Conta Única e GRU`, `Lei de Responsabilidade Fiscal - LRF (Lei Complementar nº 101/2000)`, `Manual de Demonstrativos Fiscais`, `Precatórios` |
| Contabilidade Pública | [AFO](afo-direito-financeiro-e-contabilidade-publica.md): `Introdução à Contabilidade Aplicada ao Setor Público`, `Aspectos Patrimoniais da Contabilidade Pública`, `Plano de Contas (PCASP)`, `Escrituração Contábil Pública`, `Demonstrações Contábeis Aplicadas ao Setor Público`, `Custos no Setor Público`, `Procedimentos Contábeis Específicos (RPPS, FUNDEB, etc.)`, `Índices e Análise de Demonstração no Setor Público` |
| Auditoria | [Auditoria Privada](auditoria-privada.md); [Auditoria Governamental](auditoria-governamental-e-controle.md); documentos fiscais eletrônicos e EFD em [Legislação dos Estados](legislacao-tributaria-dos-estados-e-do-distrito-federal.md): `Normas Tributárias de Interesse Geral dos Estados e do Distrito Federal`; ECD em [Contabilidade Geral](contabilidade-geral.md): `Escrituração Contábil Digital (ECD)` |
| Ciência de Dados | [Ciência de Dados e IA](ti-ciencia-de-dados-e-inteligencia-artificial.md): `Fundamentos e Princípios da Ciência de Dados`, `Bancos de Dados Dimensionais`, `Linguagens de Programação para Ciência de Dados`; [Banco de Dados](ti-banco-de-dados.md); planilhas em [Informática](informatica.md): `Suítes de Escritório` |
| Inteligência Artificial | [Ciência de Dados e IA](ti-ciencia-de-dados-e-inteligencia-artificial.md): `Inteligência Artificial (IA)` |
| Contabilidade Geral | [Contabilidade Geral](contabilidade-geral.md) |
| Contabilidade de Custos | [Contabilidade de Custos](contabilidade-de-custos.md) |
| Desenvolvimento de Sistemas | [Desenvolvimento](ti-desenvolvimento-de-sistemas.md); [Engenharia de Software](ti-engenharia-de-software.md); processos em [Administração](administracao-geral-e-publica.md): `Gestão por Processos (BPM CBOK, Ciclo PDCA, 6 Sigma etc.)` |
| Infraestrutura de TI | [Redes](ti-redes-de-computadores.md) (nuvem em `Armazenamento e Processamento em Redes`); [Sistemas Operacionais](ti-sistemas-operacionais.md); [Arquitetura de Computadores](ti-organizacao-e-arquitetura-dos-computadores.md); [Governança de TI](ti-gestao-e-governanca-de-ti.md); [Projetos](gestao-de-projetos-pmbok.md) |
| Segurança da Informação | [Segurança da Informação](ti-seguranca-da-informacao.md); LGPD e Marco Civil em [Direito Digital](direito-digital.md) |
| Direito Administrativo | [Direito Administrativo](direito-administrativo-doutrina-e-leis-federais.md) |
| Direito Civil | [Direito Civil](direito-civil.md) |
| Direito Constitucional | [Direito Constitucional](direito-constitucional-cf1988-e-doutrina.md) |
| Direito Empresarial | [Direito Empresarial](direito-empresarial-comercial.md) |
| Direito Penal | [Direito Penal](direito-penal.md); leis especiais em [Legislação Penal](legislacao-penal-e-processual-penal-especial.md) |
| Direito Tributário | [Direito Tributário](direito-tributario.md); tributos federais em [Legislação Federal](legislacao-tributaria-federal.md) |
| Reforma Tributária | [Direito Tributário](direito-tributario.md): `Reforma Tributária`; LC 214 e LC 227 em [Legislação Federal](legislacao-tributaria-federal.md): `Leis Complementares Federais Tributárias`; [Direito Constitucional](direito-constitucional-cf1988-e-doutrina.md): `Tributação e Orçamento (arts. 145 a 169 da CF/1988)` |
| Estatística Descritiva | [Estatística](estatistica.md): `Estatística Descritiva`, `Probabilidade`, `Amostragem`; [Matemática](matematica.md) (análise combinatória) |
| Estatística Inferencial | [Estatística](estatistica.md): `Variáveis Aleatórias`, `Principais Distribuições Discretas`, `Principais Distribuições Contínuas`, `Momentos`, `Variáveis Aleatórias Multidimensionais`, `Estimadores Pontuais e Distribuições Amostrais`, `Característica dos Estimadores`, `Intervalos de Confiança`, `Testes de Hipóteses`, `Análise de Variância (ANOVA)`, `Regressão`, `Análise de Séries Temporais`, `Análise Multivariada` |
| Finanças Públicas | [Economia](economia-e-financas-publicas.md): `Finanças Públicas` |
| Macroeconomia | [Economia](economia-e-financas-publicas.md): `Macroeconomia`, `Economia Internacional`, `Economia Brasileira` |
| Microeconomia | [Economia](economia-e-financas-publicas.md): `Microeconomia` |
| Matemática Financeira | [Matemática Financeira](matematica-financeira.md) |

Cadernos que ele já exportou e que ainda não têm pasta no banco:

| Caderno | Arquivo e ramos |
|---|---|
| LTE-AL | [Legislação dos Estados](legislacao-tributaria-dos-estados-e-do-distrito-federal.md): `Legislação Tributária do Estado da Alagoas (AL)` |
| Conhecimentos Bancários | [Finanças e Conhecimentos Bancários](financas-e-conhecimentos-bancarios.md): `Sistema Financeiro Nacional`, `Mercados Financeiros` |

## Atualizar ou incluir outra matéria

O usuário abre o TEC no navegador do Claude, com a conta dele, e pede: fora do navegador o site recusa a leitura. A página `/materias/<nome>` traz a árvore inteira da matéria (`.subassunto-nome`; o nível é a profundidade do elemento). Grave um arquivo por matéria, no mesmo formato, e rode os testes. Nunca peça nem digite a senha dele. O projeto `site-simulados` tem uma cópia própria em `docs/arvore-tec`.
