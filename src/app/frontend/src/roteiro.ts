import type { Passo } from './components/Roteiro'

// Guided demo: the 9 sections of docs/roteiro.md, in the same order. `aba` is the app page;
// the targets are the data-tour values (set through the `tour` prop of the Cards).
export const PASSOS: Passo[] = [
  {
    aba: 'inicio', alvos: ['kpis'], tipo: 'leitura', tempo: '1 min', titulo: { en: 'Opening and context', pt: 'Abertura e contexto' },
    fala: {
      en: 'Whoever runs corporate insurance checks hundreds of documents a month, and every insurer has its own layout that changes at each renewal. I will show the path from the PDF to the compliance report, running end to end on Databricks.',
      pt: 'Quem cuida de seguros corporativos confere centenas de documentos por mês, cada seguradora com seu layout, e o layout muda a cada renovação. Vou mostrar o caminho do PDF ao parecer de compliance rodando inteiro no Databricks.',
    },
  },
  {
    aba: 'inicio', alvos: ['destaques'], tipo: 'leitura', tempo: '1 min', titulo: { en: 'What the agent found', pt: 'O que o agente encontrou' },
    fala: {
      en: 'These four highlights are the hook of the demo. Let us see where each one comes from.',
      pt: 'Esses quatro destaques são o gancho da demo: vamos ver de onde cada um veio.',
    },
  },
  {
    aba: 'documentos', alvos: ['doc-aberto', 'lista-docs'], tipo: 'escrita', tempo: '2 min', titulo: { en: 'Reading the documents', pt: 'Leitura dos documentos' },
    fala: {
      en: 'The PDF is on the left and the extracted fields on the right: installments, coverages, and audit notes. There is no template per insurer; it is SQL with AI.',
      pt: 'O PDF à esquerda e os campos extraídos à direita: parcelas, coberturas e observações para auditoria. Não é template por seguradora, é SQL com IA.',
    },
    acao: {
      en: 'Open the Cyber 2025-26 policy and the “Inside ai_parse_document” tab; then open the scanned invoice.',
      pt: 'Abra a apólice Cyber 2025-26 e a aba “Por dentro do ai_parse_document”; depois abra o boleto escaneado.',
    },
  },
  {
    aba: 'aovivo', alvos: ['ao-vivo'], tipo: 'escrita', tempo: '3 min', titulo: { en: 'Processing live', pt: 'Processar ao vivo' },
    fala: {
      en: 'Unity Catalog Volume, ai_parse_document, ai_query with a JSON Schema, and the rules. The invoice has no policy number, and the agent still finds the policy by its amount and flags a due date that is off the contract.',
      pt: 'Volume no Unity Catalog, ai_parse_document, ai_query com JSON Schema e as regras. O boleto não traz número de apólice, e mesmo assim o agente acha a apólice pelo valor e aponta o vencimento fora do contrato.',
    },
    acao: {
      en: 'Drop a PDF, or click the scanned invoice example (30 to 45 s).',
      pt: 'Arraste um PDF ou clique no exemplo do boleto escaneado (30 a 45 s).',
    },
  },
  {
    aba: 'renovacao', alvos: ['renovacao-par'], tipo: 'leitura', tempo: '1 min', titulo: { en: 'Renewal comparison', pt: 'Comparação de renovação' },
    fala: {
      en: 'Cyber 2024-25 against 2025-26: the net premium fell 9.63%, the R$ 100 million limit stayed, the broker changed from Lumen to Vega, and installments went from 4 to 2.',
      pt: 'Cyber 2024-25 contra 2025-26: o prêmio líquido caiu 9,63%, o LMG de R$ 100 milhões ficou, a corretora mudou de Lumen para Vega e as parcelas foram de 4 para 2.',
    },
  },
  {
    aba: 'renovacao', alvos: ['resumo-ia'], tipo: 'leitura', tempo: '45 s', titulo: { en: 'AI-generated summary', pt: 'Resumo gerado pela IA' },
    fala: {
      en: 'The AI summarizes what changed between the two versions, in business language, based on the clause-by-clause comparison.',
      pt: 'A IA resume o que mudou entre as duas versões, em linguagem de negócio, a partir da comparação cláusula a cláusula.',
    },
  },
  {
    aba: 'renovacao', alvos: ['filtro-status'], tipo: 'escrita', tempo: '1 min 30 s', titulo: { en: 'What changed', pt: 'O que foi alterado' },
    fala: {
      en: 'The LATAM local limits moved from USD to reais: USD 2 million became R$ 2 million. The currency changed in one table row. Plain text reading misses that; ai_parse_document catches it.',
      pt: 'Os limites locais da LATAM passaram de USD para reais: USD 2 milhões viraram R$ 2 milhões. A moeda mudou numa linha de tabela; leitura simples de texto não pega isso, o ai_parse_document pegou.',
    },
    acao: {
      en: 'Keep only “Changed” selected and show the LATAM local limits row.',
      pt: 'Deixe só “Alterada” ligada e mostre a linha dos limites locais da LATAM.',
    },
  },
  {
    aba: 'renovacao', alvos: ['latam'], tipo: 'leitura', tempo: '1 min', titulo: { en: 'Premium by LATAM country', pt: 'Prêmio por país da LATAM' },
    fala: {
      en: 'The international program by country, and right below it, each country’s payment term against the policy.',
      pt: 'O programa internacional por país, e logo abaixo o prazo de pagamento de cada um contra a norma.',
    },
  },
  {
    aba: 'compliance', alvos: ['vigencias'], tipo: 'leitura', tempo: '1 min', titulo: { en: 'Term timeline', pt: 'Linha do tempo de vigências' },
    fala: {
      en: 'The Cyber policy expires in 15 days and the Fleet policy expired 129 days ago with no renewal on file. Both are critical.',
      pt: 'O Cyber vence em 15 dias e a Frota está vencida há 129 dias, sem renovação carregada: os dois são críticos.',
    },
  },
  {
    aba: 'compliance', alvos: ['achados'], tipo: 'leitura', tempo: '1 min 30 s', titulo: { en: 'Findings against the compliance guide', pt: 'Achados contra o Guia de Normas' },
    fala: {
      en: 'The Fleet invoice gives 20 days to pay when the rule requires 60, and the broker’s own email suggests asking for an extension. Issuance after the start of the term and the change of broker also show up.',
      pt: 'O boleto da Frota tem 20 dias de prazo quando a norma pede 60, e o próprio e-mail do corretor sugere pedir prorrogação. A emissão depois do início de vigência e a troca de corretora também aparecem.',
    },
  },
  {
    aba: 'compliance', alvos: ['normas'], tipo: 'escrita', tempo: '45 s', titulo: { en: 'The rules are a table', pt: 'As normas são uma tabela' },
    fala: {
      en: 'Rules N01 to N08 are a table. The team adjusts the parameters without writing code.',
      pt: 'As normas N01 a N08 são uma tabela. O time ajusta os parâmetros sem código.',
    },
    acao: {
      en: 'Click the rules on the right to filter the findings.',
      pt: 'Clique nas normas à direita para filtrar os achados.',
    },
  },
  {
    aba: 'relatorio', alvos: ['relatorio'], tipo: 'escrita', tempo: '3 min', titulo: { en: 'Executive report', pt: 'Relatório executivo' },
    fala: {
      en: 'Executive summary, points of attention, detailed analysis, and the note to the broker, ready to send. The AI receives data that is already validated, not the raw PDF: less hallucination, and every statement can be traced.',
      pt: 'Resumo executivo, pontos de atenção, análise detalhada e a minuta para a corretora, pronta para enviar. A IA recebe dados já validados, não o PDF cru: menos alucinação, e cada afirmação é rastreável.',
    },
    acao: {
      en: 'Click “Generate live”: the text starts in about 15 s.',
      pt: 'Clique em “Gerar ao vivo”: o texto começa em cerca de 15 s.',
    },
  },
  {
    aba: 'agente', alvos: ['agente'], tipo: 'escrita', tempo: '3 min', titulo: { en: 'Insurance agent', pt: 'Agente de seguros' },
    fala: {
      en: 'The agent cites both policies and finds the same pattern in the other countries. The dark blocks show the SQL and the text search it ran.',
      pt: 'O agente cita as duas apólices e acha o mesmo padrão nos outros países. Os blocos escuros mostram o SQL e a busca que ele fez.',
    },
    acao: {
      en: 'Ask: “In the Cyber renewal, what changed in the local limits for Argentina and Mexico? Quote the passage.” Then invite a question from the audience.',
      pt: 'Pergunte: “Na renovação do Cyber, o que mudou nos limites locais da Argentina e do México? Cite o trecho.” Depois peça uma pergunta livre à plateia.',
    },
  },
  {
    aba: 'genie', alvos: ['genie-sugestoes'], tipo: 'escrita', tempo: '2 min', titulo: { en: 'Genie for management and audit', pt: 'Genie para gestão e auditoria' },
    fala: {
      en: 'The same room serves management and audit, with the SQL in plain view and Unity Catalog permissions.',
      pt: 'A mesma sala serve gestão e auditoria, com o SQL à vista e as permissões do Unity Catalog.',
    },
    acao: {
      en: 'Click “Which policies expire in the next 30 days?”, show the SQL, and then “Open in Databricks”.',
      pt: 'Clique em “Quais apólices vencem nos próximos 30 dias?”, mostre o SQL e “Abrir no Databricks”.',
    },
  },
  {
    aba: 'arquitetura', alvos: ['arquitetura'], tipo: 'leitura', tempo: '1 min', titulo: { en: 'Architecture', pt: 'Arquitetura' },
    fala: {
      en: 'Google Drive through Lakeflow Connect, a Volume, AI in SQL and Delta; on the consumption side, the app, the agent, Genie, and the alerts.',
      pt: 'Google Drive pelo Lakeflow Connect, Volume, IA no SQL e Delta; no consumo, o app, o agente, o Genie e os alertas.',
    },
  },
  {
    aba: 'arquitetura', alvos: ['simulador'], tipo: 'escrita', tempo: '1 min', titulo: { en: 'Time-saving simulator', pt: 'Simulador de ganho de tempo' },
    fala: {
      en: 'The starting values are hypotheses: 300 documents, 40 minutes each, and 70% automation. Let us put in your numbers.',
      pt: 'Os valores iniciais são hipótese: 300 documentos, 40 minutos cada e 70% de ganho. Vamos colocar os números de vocês.',
    },
    acao: {
      en: 'Ask the customer how many minutes each document takes today and enter it.',
      pt: 'Preencha com o cliente quantos minutos leva cada documento hoje.',
    },
  },
  {
    aba: 'arquitetura', alvos: ['roadmap'], tipo: 'leitura', tempo: '1 min', titulo: { en: 'Roadmap', pt: 'Roadmap' },
    fala: {
      en: 'A two-week pilot with the real documents, assisted operation with a daily job and alerts, then scale-out across LATAM.',
      pt: 'Piloto em duas semanas com os documentos reais, operação assistida com job diário e alertas, depois escala na LATAM.',
    },
  },
]
