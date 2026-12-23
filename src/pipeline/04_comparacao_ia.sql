-- Etapa 4: comparacao semantica de coberturas/clausulas e relatorio executivo (IA generativa)
CREATE OR REPLACE TABLE comparacao_clausulas_raw
COMMENT 'Resposta bruta do ai_query com as diferencas de coberturas e clausulas entre apolice anterior e atual'
AS
SELECT
  c.ramo, c.apolice_anterior, c.apolice_atual, c.tipo_movimento,
  ai_query(
    'databricks-gpt-5-5',
    concat(
      'Voce e um auditor senior de seguros corporativos. Compare a APOLICE ANTERIOR com a APOLICE ATUAL do ramo ', c.ramo,
      ' e liste TODAS as diferencas relevantes de coberturas, sublimites, franquias, clausulas particulares, segurados/paises, ',
      'retroatividade, condicoes de pagamento e estrutura do documento. Inclua tambem os itens identicos mais importantes (status Idêntica) para dar seguranca ao analista. ',
      'Os layouts dos documentos podem ter mudado de um ano para o outro: compare pelo significado, nao pela posicao no texto. ',
      'status: Idêntica | Alterada | Incluída | Excluída. severidade: Alta | Média | Baixa | Informativa. Responda em portugues.',
      '\n\n=== APOLICE ANTERIOR (', a.apolice_id, ') - campos extraidos ===\n',
      to_json(named_struct('seguradora', a.seguradora, 'corretora', a.corretora, 'vigencia', concat(a.vigencia_inicio, ' a ', a.vigencia_fim),
              'premio_liquido', a.premio_liquido, 'limite', a.limite_maximo_garantia, 'franquia', a.franquia_principal,
              'parcelas', a.qtd_parcelas, 'paises', a.paises_cobertos, 'coberturas', a.coberturas, 'clausulas', a.clausulas)),
      '\n=== APOLICE ANTERIOR - texto (inicio) ===\n', substr(ta.texto, 1, 60000),
      '\n\n=== APOLICE ATUAL (', n.apolice_id, ') - campos extraidos ===\n',
      to_json(named_struct('seguradora', n.seguradora, 'corretora', n.corretora, 'vigencia', concat(n.vigencia_inicio, ' a ', n.vigencia_fim),
              'premio_liquido', n.premio_liquido, 'limite', n.limite_maximo_garantia, 'franquia', n.franquia_principal,
              'parcelas', n.qtd_parcelas, 'paises', n.paises_cobertos, 'coberturas', n.coberturas, 'clausulas', n.clausulas)),
      '\n=== APOLICE ATUAL - texto (inicio) ===\n', substr(tn.texto, 1, 60000)
    ),
    responseFormat => '{
      "type": "json_schema",
      "json_schema": {
        "name": "diferencas",
        "strict": true,
        "schema": {
          "type": "object",
          "properties": {
            "resumo": {"type": "string"},
            "itens": {
              "type": "array",
              "items": {
                "type": "object",
                "properties": {
                  "categoria": {"type": "string"},
                  "item": {"type": "string"},
                  "status": {"type": "string"},
                  "anterior": {"type": "string"},
                  "atual": {"type": "string"},
                  "impacto": {"type": "string"},
                  "severidade": {"type": "string"}
                },
                "required": ["categoria", "item", "status", "anterior", "atual", "impacto", "severidade"],
                "additionalProperties": false
              }
            }
          },
          "required": ["resumo", "itens"],
          "additionalProperties": false
        }
      }
    }',
    failOnError => false
  ) AS resposta
FROM comparacao_renovacao c
JOIN apolices a ON a.apolice_id = c.apolice_anterior
JOIN apolices n ON n.apolice_id = c.apolice_atual
JOIN documentos_texto ta ON ta.path = a.path
JOIN documentos_texto tn ON tn.path = n.path;

CREATE OR REPLACE TABLE diferencas_renovacao
COMMENT 'Diferencas item a item (coberturas, clausulas, condicoes) entre apolice anterior e atual, classificadas por IA'
AS
SELECT ramo, apolice_anterior, apolice_atual, tipo_movimento,
       parse_json(resposta.result):resumo::string AS resumo_comparacao,
       i.categoria, i.item, i.status, i.anterior, i.atual, i.impacto, i.severidade
FROM comparacao_clausulas_raw
LATERAL VIEW explode(parse_json(resposta.result):itens::array<struct<categoria:string,item:string,status:string,anterior:string,atual:string,impacto:string,severidade:string>>) t AS i;

CREATE OR REPLACE TABLE relatorios_executivos
COMMENT 'Relatorio executivo de auditoria e validacao (markdown) por par de apolices, gerado por IA no formato do prompt Insurance Policy Validator'
AS
WITH ctx AS (
  SELECT c.*,
         (SELECT to_json(collect_list(named_struct('norma', x.norma, 'titulo', x.norma_titulo, 'status', x.status, 'evidencia', x.evidencia, 'acao', x.acao)))
            FROM achados_compliance x WHERE x.apolice_id IN (c.apolice_atual, c.apolice_anterior)) AS achados,
         (SELECT to_json(collect_list(named_struct('categoria', d.categoria, 'item', d.item, 'status', d.status, 'anterior', d.anterior, 'atual', d.atual, 'impacto', d.impacto, 'severidade', d.severidade)))
            FROM diferencas_renovacao d WHERE d.apolice_atual = c.apolice_atual) AS diferencas
  FROM comparacao_renovacao c
)
SELECT
  ramo, apolice_anterior, apolice_atual, tipo_movimento, current_timestamp() AS gerado_em,
  ai_query(
    'databricks-claude-sonnet-5-5',
    concat(
      'Role: You are an expert Senior Risk, Insurance, and Compliance Specialist, acting exclusively as the Insurance Policy Validator for BricksCare S.A.. ',
      'Escreva em portugues do Brasil, tom corporativo, objetivo e consultivo, em Markdown. ',
      'Estrutura obrigatoria, nesta ordem: "## 1. Resumo Executivo" (parecer geral: Aprovado / Aprovado com Ressalvas / Reprovado, com uma tabela de indicadores anterior x atual x variacao), ',
      '"## 2. Pontos de Atenção / Não Conformidades" (tabela com Prioridade usando 🚨 Crítica, ⚠️ Média, ℹ️ Informativa; Norma violada; Impacto; Ação corretiva), ',
      '"## 3. Análise Detalhada" (comparacao de clausulas e coberturas, validacao de valores, gestao de vigencia com 🚨 para vencimentos em 90/60/30 dias), ',
      '"## 4. Minuta para a Corretora" (texto curto de e-mail pronto para enviar a corretora pedindo os ajustes). ',
      'Use SOMENTE os dados fornecidos abaixo; nao invente numeros. Data de referencia: ', date_format(DATE'{{DATA_REFERENCIA}}', 'dd/MM/yyyy'), '.',
      '\n\nDADOS DA COMPARACAO:\n', to_json(named_struct(
        'ramo', ramo, 'tipo_movimento', tipo_movimento, 'apolice_anterior', apolice_anterior, 'apolice_atual', apolice_atual,
        'vigencia_anterior', concat(anterior_inicio, ' a ', anterior_fim), 'vigencia_atual', concat(atual_inicio, ' a ', atual_fim),
        'seguradora', concat(anterior_seguradora, ' -> ', atual_seguradora), 'corretora', concat(anterior_corretora, ' -> ', atual_corretora),
        'premio_liquido', concat(anterior_premio_liquido, ' -> ', atual_premio_liquido, ' (', var_premio_liquido_pct, '%)'),
        'premio_total', concat(anterior_premio_total, ' -> ', atual_premio_total, ' (', var_premio_total_pct, '%)'),
        'limite', concat(anterior_lmg, ' -> ', atual_lmg, ' (', var_lmg_pct, '%)'),
        'parcelas', concat(anterior_parcelas, ' -> ', atual_parcelas),
        'prazo_pagamento_dias', concat(anterior_prazo_pagamento, ' -> ', atual_prazo_pagamento),
        'paginas_documento', concat(anterior_paginas, ' -> ', atual_paginas))),
      '\n\nACHADOS DE COMPLIANCE (regras do Guia de Normas):\n', coalesce(achados, '[]'),
      '\n\nDIFERENCAS DE COBERTURAS E CLAUSULAS (comparacao por IA):\n', coalesce(diferencas, '[]')
    ),
    failOnError => false
  ).result AS relatorio_markdown
FROM ctx;

SELECT apolice_atual, status, count(*) FROM diferencas_renovacao GROUP BY ALL ORDER BY 1, 2;
SELECT apolice_atual, length(relatorio_markdown), substr(relatorio_markdown, 1, 300) FROM relatorios_executivos;
