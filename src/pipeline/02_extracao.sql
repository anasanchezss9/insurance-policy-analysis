-- Etapa 2: classificacao + extracao estruturada com ai_query (independente do layout)
CREATE OR REPLACE TABLE documentos_extraidos
COMMENT 'Campos estruturados extraidos de cada documento via ai_query (GPT-5.5) com schema JSON'
AS
SELECT
  path,
  arquivo,
  ramo_pasta,
  paginas,
  ai_query(
    'databricks-gpt-5-5',
    concat(
      'Voce e um analista senior de seguros corporativos de uma empresa segurada. Leia o documento abaixo e extraia os campos pedidos. ',
      'Regras: datas no formato YYYY-MM-DD; valores numericos em reais (ou na moeda indicada) sem separador de milhar e com ponto decimal; ',
      'use null quando o campo nao existir no documento. Nao invente valores. ',
      'tipo_documento: apolice | boleto | email | certificado | proposta | condicoes_gerais. ',
      'Em parcelas, liste todas as parcelas/boletos com vencimento e valor total. ',
      'Em coberturas, liste as coberturas principais com LMI/sublimite e franquia como aparecem. ',
      'Em clausulas, liste as clausulas particulares/especiais pelo codigo ou titulo, com um resumo de uma linha. ',
      'Em observacoes_relevantes, cite fatos importantes para auditoria (ex.: prazos de pagamento combinados, pedidos de prorrogacao, mudanca de corretora, reducao de premio, paises cobertos).',
      '\n\nARQUIVO: ', arquivo,
      '\n\nDOCUMENTO:\n', substr(texto, 1, 240000)
    ),
    responseFormat => '{
      "type": "json_schema",
      "json_schema": {
        "name": "extracao_seguro",
        "strict": true,
        "schema": {
          "type": "object",
          "properties": {
            "tipo_documento": {"type": "string"},
            "ramo": {"type": "string"},
            "numero_apolice": {"type": ["string", "null"]},
            "apolice_anterior": {"type": ["string", "null"]},
            "seguradora": {"type": ["string", "null"]},
            "cnpj_seguradora": {"type": ["string", "null"]},
            "corretora": {"type": ["string", "null"]},
            "segurado": {"type": ["string", "null"]},
            "data_emissao": {"type": ["string", "null"]},
            "vigencia_inicio": {"type": ["string", "null"]},
            "vigencia_fim": {"type": ["string", "null"]},
            "moeda": {"type": ["string", "null"]},
            "premio_liquido": {"type": ["number", "null"]},
            "iof": {"type": ["number", "null"]},
            "premio_total": {"type": ["number", "null"]},
            "limite_maximo_garantia": {"type": ["number", "null"]},
            "franquia_principal": {"type": ["string", "null"]},
            "qtd_itens_segurados": {"type": ["integer", "null"]},
            "paises_cobertos": {"type": "array", "items": {"type": "string"}},
            "parcelas": {
              "type": "array",
              "items": {
                "type": "object",
                "properties": {
                  "numero": {"type": ["integer", "null"]},
                  "vencimento": {"type": ["string", "null"]},
                  "valor": {"type": ["number", "null"]}
                },
                "required": ["numero", "vencimento", "valor"],
                "additionalProperties": false
              }
            },
            "coberturas": {
              "type": "array",
              "items": {
                "type": "object",
                "properties": {
                  "nome": {"type": "string"},
                  "limite": {"type": ["string", "null"]},
                  "franquia": {"type": ["string", "null"]}
                },
                "required": ["nome", "limite", "franquia"],
                "additionalProperties": false
              }
            },
            "clausulas": {
              "type": "array",
              "items": {
                "type": "object",
                "properties": {
                  "codigo_ou_titulo": {"type": "string"},
                  "resumo": {"type": "string"}
                },
                "required": ["codigo_ou_titulo", "resumo"],
                "additionalProperties": false
              }
            },
            "observacoes_relevantes": {"type": "array", "items": {"type": "string"}},
            "resumo_documento": {"type": "string"}
          },
          "required": ["tipo_documento", "ramo", "numero_apolice", "apolice_anterior", "seguradora", "cnpj_seguradora",
                       "corretora", "segurado", "data_emissao", "vigencia_inicio", "vigencia_fim", "moeda",
                       "premio_liquido", "iof", "premio_total", "limite_maximo_garantia", "franquia_principal",
                       "qtd_itens_segurados", "paises_cobertos", "parcelas", "coberturas", "clausulas",
                       "observacoes_relevantes", "resumo_documento"],
          "additionalProperties": false
        }
      }
    }',
    failOnError => false
  ) AS extracao
FROM documentos_texto;

CREATE OR REPLACE TABLE documentos_campos
COMMENT 'Campos extraidos de cada documento, ja tipados (uma linha por documento)'
AS
WITH j AS (
  SELECT path, arquivo, ramo_pasta, paginas, extracao.errorMessage AS erro, parse_json(extracao.result) AS v
  FROM documentos_extraidos
)
SELECT
  path, arquivo, ramo_pasta, paginas, erro,
  v:tipo_documento::string AS tipo_documento,
  v:ramo::string AS ramo,
  v:numero_apolice::string AS numero_apolice,
  v:apolice_anterior::string AS apolice_anterior,
  v:seguradora::string AS seguradora,
  v:cnpj_seguradora::string AS cnpj_seguradora,
  v:corretora::string AS corretora,
  v:segurado::string AS segurado,
  try_cast(v:data_emissao::string AS DATE) AS data_emissao,
  try_cast(v:vigencia_inicio::string AS DATE) AS vigencia_inicio,
  try_cast(v:vigencia_fim::string AS DATE) AS vigencia_fim,
  v:moeda::string AS moeda,
  v:premio_liquido::double AS premio_liquido,
  v:iof::double AS iof,
  v:premio_total::double AS premio_total,
  v:limite_maximo_garantia::double AS limite_maximo_garantia,
  v:franquia_principal::string AS franquia_principal,
  v:qtd_itens_segurados::int AS qtd_itens_segurados,
  v:paises_cobertos::array<string> AS paises_cobertos,
  v:parcelas::array<struct<numero:int, vencimento:string, valor:double>> AS parcelas,
  v:coberturas::array<struct<nome:string, limite:string, franquia:string>> AS coberturas,
  v:clausulas::array<struct<codigo_ou_titulo:string, resumo:string>> AS clausulas,
  v:observacoes_relevantes::array<string> AS observacoes_relevantes,
  v:resumo_documento::string AS resumo_documento
FROM j;

SELECT arquivo, tipo_documento, numero_apolice, apolice_anterior, seguradora, corretora, data_emissao, vigencia_inicio, vigencia_fim, premio_liquido, premio_total, limite_maximo_garantia, size(parcelas) AS n_parc, size(coberturas) AS n_cob, size(clausulas) AS n_cla, erro
FROM documentos_campos ORDER BY arquivo;
