-- Etapa 0: schema e Volume que recebem os PDFs
CREATE SCHEMA IF NOT EXISTS {{CATALOG}}.{{SCHEMA}}
COMMENT 'Demo Análise de Apólices de Seguros (BricksCare S.A., empresa fictícia): documentos, extrações, regras e comparações';

CREATE VOLUME IF NOT EXISTS {{CATALOG}}.{{SCHEMA}}.documentos
COMMENT 'PDFs de apólices, boletos, e-mails e propostas, um subdiretório por ramo (frota/, cyber/)';
