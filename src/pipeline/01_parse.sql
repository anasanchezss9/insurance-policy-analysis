-- Etapa 1: leitura dos PDFs do Volume e parse com ai_parse_document (OCR + layout)

CREATE OR REPLACE TABLE documentos_parseados
COMMENT 'Saida bruta do ai_parse_document para cada PDF do Volume documentos'
AS
SELECT
  path,
  regexp_extract(path, '/documentos/([^/]+)/', 1) AS ramo_pasta,
  regexp_extract(path, '([^/]+)$', 1) AS arquivo,
  length AS tamanho_bytes,
  modificationTime AS data_upload,
  ai_parse_document(content, map('version', '2.0')) AS parsed
FROM READ_FILES(
  '/Volumes/{{CATALOG}}/{{SCHEMA}}/documentos/',
  format => 'binaryFile',
  recursiveFileLookup => true
)
WHERE path ILIKE '%.pdf'
  -- uploads da tela "Processar ao vivo" não entram no lote
  AND path NOT ILIKE '%/ao_vivo/%';

CREATE OR REPLACE TABLE documentos_texto
COMMENT 'Texto corrido de cada documento (concatenacao dos elementos do ai_parse_document)'
AS
SELECT
  path,
  ramo_pasta,
  arquivo,
  tamanho_bytes,
  data_upload,
  size(try_cast(parsed:document:pages AS ARRAY<VARIANT>)) AS paginas,
  concat_ws('\n', transform(
    try_cast(parsed:document:elements AS ARRAY<VARIANT>),
    e -> coalesce(try_cast(e:content AS STRING), '')
  )) AS texto
FROM documentos_parseados;

SELECT arquivo, paginas, length(texto) AS caracteres FROM documentos_texto ORDER BY arquivo;
