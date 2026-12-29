-- Inventário dos textos em português que o app mostra em EN (um por valor distinto).
-- Depois: 07_traducao_en.py gera textos_en.
CREATE OR REPLACE TABLE {{CATALOG}}.{{SCHEMA}}.textos_pt AS
WITH src AS (
  SELECT resumo_documento AS t FROM {{CATALOG}}.{{SCHEMA}}.documentos_campos
  UNION ALL SELECT resumo_comparacao FROM {{CATALOG}}.{{SCHEMA}}.diferencas_renovacao
  UNION ALL SELECT categoria FROM {{CATALOG}}.{{SCHEMA}}.diferencas_renovacao
  UNION ALL SELECT item FROM {{CATALOG}}.{{SCHEMA}}.diferencas_renovacao
  UNION ALL SELECT anterior FROM {{CATALOG}}.{{SCHEMA}}.diferencas_renovacao
  UNION ALL SELECT atual FROM {{CATALOG}}.{{SCHEMA}}.diferencas_renovacao
  UNION ALL SELECT impacto FROM {{CATALOG}}.{{SCHEMA}}.diferencas_renovacao
  UNION ALL SELECT norma_titulo FROM {{CATALOG}}.{{SCHEMA}}.achados_compliance
  UNION ALL SELECT evidencia FROM {{CATALOG}}.{{SCHEMA}}.achados_compliance
  UNION ALL SELECT acao FROM {{CATALOG}}.{{SCHEMA}}.achados_compliance
  UNION ALL SELECT norma FROM {{CATALOG}}.{{SCHEMA}}.normas_seguros
  UNION ALL SELECT descricao FROM {{CATALOG}}.{{SCHEMA}}.normas_seguros
  UNION ALL SELECT parametro FROM {{CATALOG}}.{{SCHEMA}}.normas_seguros
  UNION ALL SELECT resumo_riscos FROM {{CATALOG}}.{{SCHEMA}}.painel_apolices
  UNION ALL SELECT get_json_object(extracao.result, '$.resumo_documento') FROM {{CATALOG}}.{{SCHEMA}}.documentos_extraidos
  UNION ALL SELECT explode(from_json(get_json_object(extracao.result, '$.observacoes_relevantes'), 'array<string>')) FROM {{CATALOG}}.{{SCHEMA}}.documentos_extraidos
  UNION ALL SELECT c.nome FROM (SELECT explode(from_json(get_json_object(extracao.result, '$.coberturas'), 'array<struct<nome:string,limite:string,franquia:string>>')) AS c FROM {{CATALOG}}.{{SCHEMA}}.documentos_extraidos)
  UNION ALL SELECT c.limite FROM (SELECT explode(from_json(get_json_object(extracao.result, '$.coberturas'), 'array<struct<nome:string,limite:string,franquia:string>>')) AS c FROM {{CATALOG}}.{{SCHEMA}}.documentos_extraidos)
  UNION ALL SELECT c.franquia FROM (SELECT explode(from_json(get_json_object(extracao.result, '$.coberturas'), 'array<struct<nome:string,limite:string,franquia:string>>')) AS c FROM {{CATALOG}}.{{SCHEMA}}.documentos_extraidos)
  UNION ALL SELECT get_json_object(extracao.result, '$.franquia_principal') FROM {{CATALOG}}.{{SCHEMA}}.documentos_extraidos
)
SELECT DISTINCT trim(t) AS texto_pt FROM src
WHERE t IS NOT NULL AND trim(t) <> ''
  AND t RLIKE '[A-Za-zÀ-ÿ]{3,}';
