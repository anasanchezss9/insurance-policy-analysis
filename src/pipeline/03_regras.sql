-- Etapa 3: tabelas de referencia (normas), modelo analitico e regras de compliance
-- As regras de vigencia usam a data de referencia {{DATA_REFERENCIA}} para a demo contar sempre a mesma historia.
CREATE OR REPLACE TABLE normas_seguros (
  codigo STRING, norma STRING, descricao STRING, parametro STRING, severidade_padrao STRING, fonte STRING
)
COMMENT 'Guia de Normas de Seguros da BricksCare (empresa ficticia) - versao de demonstracao';

INSERT INTO normas_seguros VALUES
  ('N01', 'Prazo mínimo de pagamento', 'O primeiro vencimento deve ocorrer no mínimo 60 dias após a emissão da apólice (Brasil).', '60', 'Não conforme', 'Guia de Normas de Seguros, item 4.2 – condições de pagamento'),
  ('N02', 'Prazo de pagamento LATAM', 'Países LATAM seguem o prazo negociado por país (60 ou 90 dias).', 'tabela prazos_pagamento_latam', 'Não conforme', 'E-mail Vega Corretores "Apresentação Proposta Cyber" (fev/2026)'),
  ('N03', 'Emissão tempestiva', 'A apólice deve ser emitida até 30 dias após o início de vigência; emissões tardias deixam o período sem documento formal.', '30', 'Atenção', 'Boas práticas de gestão de seguros'),
  ('N04', 'Variação de prêmio na renovação', 'Aumentos de prêmio acima de 10% exigem justificativa técnica da corretora; reduções devem ser registradas.', '10', 'Não conforme', 'Insurance Policy Validator (Value Validation)'),
  ('N05', 'Manutenção de limites', 'Redução do Limite Máximo de Garantia/LMI na renovação exige aprovação formal de Riscos.', '0', 'Não conforme', 'Insurance Policy Validator (Value Validation)'),
  ('N06', 'Seguradoras e corretoras homologadas', 'Somente seguradoras e corretoras da lista homologada; mudança de corretora exige carta de nomeação.', 'tabela parceiros_homologados', 'Atenção', 'Insurance Policy Validator (Compliance Audit)'),
  ('N07', 'Gestão de vigência', 'Alertas de vencimento em 90, 60 e 30 dias; apólice vencida sem renovação é crítica.', '90,60,30', 'Crítico', 'Insurance Policy Validator (Validity Management)'),
  ('N08', 'Aderência do boleto', 'Valor e vencimento do boleto devem conferir com a parcela prevista na apólice vigente.', '0', 'Atenção', 'Guia de Normas de Seguros, item 4.5 – conferência de cobrança');

CREATE OR REPLACE TABLE parceiros_homologados (tipo STRING, nome STRING, padrao_busca STRING, status STRING)
COMMENT 'Lista de seguradoras e corretoras homologadas (empresas ficticias)';
INSERT INTO parceiros_homologados VALUES
  ('Seguradora', 'Aurora Seguros Corporativos S.A.', 'aurora', 'Homologada'),
  ('Seguradora', 'Meridiano Seguros S.A.', 'meridiano', 'Homologada'),
  ('Seguradora', 'Atlântica Re Seguros', 'atlântica', 'Homologada'),
  ('Seguradora', 'Cordilheira Seguros', 'cordilheira', 'Homologada'),
  ('Seguradora', 'Pampa Seguros', 'pampa', 'Homologada'),
  ('Corretora', 'Vega Corretores de Seguros', 'vega', 'Corretora oficial do programa 2025-26'),
  ('Corretora', 'Lumen Corretora de Seguros', 'lumen', 'Homologada (programa anterior)');

CREATE OR REPLACE TABLE prazos_pagamento_latam (pais STRING, prazo_dias INT, observacao STRING)
COMMENT 'Prazos de pagamento negociados por pais no programa Cyber LATAM (e-mail Vega Corretores, fev/2026)';
INSERT INTO prazos_pagamento_latam VALUES
  ('Brasil', 60, 'Norma interna'),
  ('Argentina', 60, 'Conforme legislacao local'),
  ('Chile', 90, 'Cancelamento automatico em caso de atraso'),
  ('Uruguai', 90, 'Cancelamento automatico em caso de atraso'),
  ('Peru', 60, 'Seguradora nao emite invoice com 60 dias, mas concedeu pagamento em 60 dias'),
  ('Mexico', 60, NULL),
  ('Colombia', 90, 'Cancelamento automatico em caso de atraso'),
  ('Equador', 60, NULL);

CREATE OR REPLACE TABLE premios_cyber_latam (pais STRING, lmg_usd DOUBLE, premio_liquido_2024_2025_usd DOUBLE, premio_liquido_2025_2026_usd DOUBLE)
COMMENT 'Premio liquido por pais (sem impostos locais) - Cyber LATAM 2024-25 vs 2025-26 (e-mail de renovacao, dez/2025)';
INSERT INTO premios_cyber_latam VALUES
  ('Argentina', 2000000, 8200.00, 7380.00),
  ('Chile', 1200000, 10100.00, 7900.00),
  ('Uruguai', 1200000, 9800.00, 8700.00),
  ('Peru', 1200000, 7600.00, 6850.00),
  ('Mexico', 2000000, 8900.00, 7950.00),
  ('Colombia', 1200000, 5400.00, 5120.00),
  ('Equador', 1200000, 9900.00, 7800.00);

-- Modelo analitico: apolices e parcelas
CREATE OR REPLACE TABLE apolices
COMMENT 'Uma linha por apolice extraida (Frota e Cyber), com dias para vencer calculados e situacao (Vigente/Vencida/Substituida)'
AS
WITH base AS (
SELECT
  ltrim('0', numero_apolice) AS apolice_id,
  numero_apolice,
  ltrim('0', apolice_anterior) AS apolice_anterior_id,
  CASE WHEN ramo_pasta = 'cyber' THEN 'Riscos Cibernéticos' ELSE 'Automóvel - Frota' END AS ramo,
  seguradora, corretora, segurado,
  data_emissao, vigencia_inicio, vigencia_fim,
  datediff(vigencia_fim, DATE'{{DATA_REFERENCIA}}') AS dias_para_vencer,
  datediff(data_emissao, vigencia_inicio) AS dias_emissao_apos_inicio,
  premio_liquido, iof, premio_total, limite_maximo_garantia, franquia_principal,
  size(parcelas) AS qtd_parcelas,
  try_cast(parcelas[0].vencimento AS DATE) AS primeiro_vencimento,
  datediff(try_cast(parcelas[0].vencimento AS DATE), data_emissao) AS prazo_pagamento_dias,
  paises_cobertos, coberturas, clausulas, observacoes_relevantes, resumo_documento,
  arquivo, path, paginas
FROM documentos_campos
WHERE tipo_documento = 'apolice'
)
SELECT
  b.*,
  CASE WHEN s.substituta IS NOT NULL THEN 'Substituída'
       WHEN b.dias_para_vencer < 0 THEN 'Vencida'
       ELSE 'Vigente' END AS situacao,
  s.substituta AS substituida_por
FROM base b
LEFT JOIN (SELECT apolice_anterior_id, max(apolice_id) AS substituta FROM base GROUP BY 1) s
  ON endswith(b.apolice_id, s.apolice_anterior_id);

CREATE OR REPLACE TABLE parcelas
COMMENT 'Parcelas previstas nas apolices e boletos recebidos, com chave da apolice normalizada'
AS
SELECT
  CASE WHEN tipo_documento = 'boleto'
       THEN ltrim('0', regexp_extract(numero_apolice, '(\\d{8,13})', 1))
       ELSE ltrim('0', numero_apolice) END AS apolice_id,
  tipo_documento AS origem,
  arquivo,
  data_emissao AS data_documento,
  p.numero AS parcela,
  try_cast(p.vencimento AS DATE) AS vencimento,
  p.valor
FROM documentos_campos LATERAL VIEW explode(parcelas) t AS p
WHERE tipo_documento IN ('apolice', 'boleto');

-- Comparacao renovacao: apolice nova x apolice anterior
CREATE OR REPLACE TABLE comparacao_renovacao
COMMENT 'Pares apolice atual x anterior com variacoes de premio, limite, corretora e condicoes de pagamento'
AS
SELECT
  n.ramo,
  CASE WHEN n.vigencia_inicio >= a.vigencia_fim THEN 'Renovação' ELSE 'Reemissão / troca de corretora' END AS tipo_movimento,
  a.apolice_id AS apolice_anterior, n.apolice_id AS apolice_atual,
  a.vigencia_inicio AS anterior_inicio, a.vigencia_fim AS anterior_fim,
  n.vigencia_inicio AS atual_inicio, n.vigencia_fim AS atual_fim,
  a.seguradora AS anterior_seguradora, n.seguradora AS atual_seguradora,
  a.corretora AS anterior_corretora, n.corretora AS atual_corretora,
  a.premio_liquido AS anterior_premio_liquido, n.premio_liquido AS atual_premio_liquido,
  round(n.premio_liquido - a.premio_liquido, 2) AS var_premio_liquido,
  round(100 * (n.premio_liquido - a.premio_liquido) / a.premio_liquido, 2) AS var_premio_liquido_pct,
  a.premio_total AS anterior_premio_total, n.premio_total AS atual_premio_total,
  round(100 * (n.premio_total - a.premio_total) / a.premio_total, 2) AS var_premio_total_pct,
  a.limite_maximo_garantia AS anterior_lmg, n.limite_maximo_garantia AS atual_lmg,
  round(100 * (n.limite_maximo_garantia - a.limite_maximo_garantia) / a.limite_maximo_garantia, 2) AS var_lmg_pct,
  a.qtd_parcelas AS anterior_parcelas, n.qtd_parcelas AS atual_parcelas,
  a.prazo_pagamento_dias AS anterior_prazo_pagamento, n.prazo_pagamento_dias AS atual_prazo_pagamento,
  a.paginas AS anterior_paginas, n.paginas AS atual_paginas,
  size(a.coberturas) AS anterior_qtd_coberturas, size(n.coberturas) AS atual_qtd_coberturas,
  size(a.clausulas) AS anterior_qtd_clausulas, size(n.clausulas) AS atual_qtd_clausulas
FROM apolices n
JOIN apolices a ON endswith(a.apolice_id, n.apolice_anterior_id) AND a.apolice_id <> n.apolice_id;

-- Regras de compliance
CREATE OR REPLACE TABLE achados_compliance
COMMENT 'Achados de compliance por apolice/boleto, com norma violada e acao recomendada'
AS
WITH regras AS (
  -- N01 prazo de pagamento
  SELECT apolice_id, ramo, 'N01' AS norma,
         CASE WHEN prazo_pagamento_dias < 60 THEN 'Não conforme' ELSE 'Conforme' END AS status,
         concat('1º vencimento ', date_format(primeiro_vencimento, 'dd/MM/yyyy'), ' ocorre ', prazo_pagamento_dias,
                ' dias após a emissão (', date_format(data_emissao, 'dd/MM/yyyy'), '). Mínimo exigido: 60 dias.') AS evidencia,
         CASE WHEN prazo_pagamento_dias < 60 THEN 'Solicitar à corretora a reemissão do boleto com vencimento mínimo de 60 dias após a emissão, sem encargos.' END AS acao,
         arquivo
  FROM apolices
  UNION ALL
  -- N03 emissao tempestiva
  SELECT apolice_id, ramo, 'N03',
         CASE WHEN dias_emissao_apos_inicio > 30 THEN 'Atenção' WHEN dias_emissao_apos_inicio > 0 THEN 'Atenção' ELSE 'Conforme' END,
         concat('Apólice emitida em ', date_format(data_emissao, 'dd/MM/yyyy'), ', ', dias_emissao_apos_inicio,
                ' dias após o início de vigência (', date_format(vigencia_inicio, 'dd/MM/yyyy'), ').'),
         CASE WHEN dias_emissao_apos_inicio > 0 THEN 'Registrar o período sem documento formal e cobrar da corretora emissão até o início da vigência na próxima renovação.' END,
         arquivo
  FROM apolices
  UNION ALL
  -- N07 vigencia
  SELECT apolice_id, ramo, 'N07',
         CASE WHEN dias_para_vencer < 0 THEN 'Crítico'
              WHEN dias_para_vencer <= 30 THEN 'Crítico'
              WHEN dias_para_vencer <= 90 THEN 'Atenção'
              ELSE 'Conforme' END,
         CASE WHEN dias_para_vencer < 0
              THEN concat('Vigência encerrada em ', date_format(vigencia_fim, 'dd/MM/yyyy'), ' (há ', -dias_para_vencer, ' dias). Não há apólice de renovação na base.')
              ELSE concat('Vigência até ', date_format(vigencia_fim, 'dd/MM/yyyy'), ': faltam ', dias_para_vencer, ' dias.') END,
         CASE WHEN dias_para_vencer < 0 THEN 'Confirmar se a renovação foi emitida e carregar a nova apólice; caso contrário, o risco está descoberto.'
              WHEN dias_para_vencer <= 90 THEN 'Iniciar/acelerar o processo de renovação com a corretora (questionários, cotações e aprovação de orçamento).' END,
         arquivo
  FROM apolices
  WHERE situacao <> 'Substituída'
  UNION ALL
  -- N06 parceiros homologados
  SELECT a.apolice_id, a.ramo, 'N06',
         CASE WHEN s.nome IS NULL OR c.nome IS NULL THEN 'Não conforme' ELSE 'Conforme' END,
         concat('Seguradora: ', a.seguradora, ' (', coalesce(s.status, 'NÃO homologada'), '); corretora: ', a.corretora, ' (', coalesce(c.status, 'NÃO homologada'), ').'),
         CASE WHEN s.nome IS NULL OR c.nome IS NULL THEN 'Validar homologação do parceiro com Riscos antes do pagamento.' END,
         a.arquivo
  FROM apolices a
  LEFT JOIN parceiros_homologados s ON s.tipo = 'Seguradora' AND lower(a.seguradora) LIKE concat('%', s.padrao_busca, '%')
  LEFT JOIN parceiros_homologados c ON c.tipo = 'Corretora' AND lower(a.corretora) LIKE concat('%', c.padrao_busca, '%')
  UNION ALL
  -- N04 / N05 / N06 na renovacao
  SELECT apolice_atual, ramo, 'N04',
         CASE WHEN var_premio_liquido_pct > 10 THEN 'Não conforme' WHEN var_premio_liquido_pct < 0 THEN 'Conforme' ELSE 'Conforme' END,
         concat('Prêmio líquido ', format_number(anterior_premio_liquido, 2), ' → ', format_number(atual_premio_liquido, 2),
                ' (', CASE WHEN var_premio_liquido_pct > 0 THEN '+' ELSE '' END, var_premio_liquido_pct, '%).'),
         CASE WHEN var_premio_liquido_pct > 10 THEN 'Solicitar justificativa técnica do aumento à corretora.' END,
         NULL
  FROM comparacao_renovacao WHERE tipo_movimento = 'Renovação'
  UNION ALL
  SELECT apolice_atual, ramo, 'N05',
         CASE WHEN var_lmg_pct < 0 THEN 'Não conforme' ELSE 'Conforme' END,
         concat('Limite máximo de garantia ', format_number(anterior_lmg, 0), ' → ', format_number(atual_lmg, 0), ' (', var_lmg_pct, '%).'),
         CASE WHEN var_lmg_pct < 0 THEN 'Obter aprovação formal de Riscos para a redução de limite.' END,
         NULL
  FROM comparacao_renovacao
  UNION ALL
  SELECT apolice_atual, ramo, 'N06',
         CASE WHEN lower(split(anterior_corretora, ' ')[0]) <> lower(split(atual_corretora, ' ')[0]) THEN 'Atenção' ELSE 'Conforme' END,
         concat('Corretora anterior: ', anterior_corretora, ' | atual: ', atual_corretora, '.'),
         CASE WHEN lower(split(anterior_corretora, ' ')[0]) <> lower(split(atual_corretora, ' ')[0]) THEN 'Arquivar a carta de nomeação da nova corretora e confirmar transferência de sinistros em aberto.' END,
         NULL
  FROM comparacao_renovacao
  UNION ALL
  -- N08 aderencia do boleto x apolice
  SELECT b.apolice_id, ap.ramo, 'N08',
         CASE WHEN p.vencimento IS NULL THEN 'Atenção'
              WHEN b.vencimento <> p.vencimento OR abs(b.valor - p.valor) > 0.01 THEN 'Atenção'
              ELSE 'Conforme' END,
         concat('Boleto ', b.arquivo, ': vencimento ', date_format(b.vencimento, 'dd/MM/yyyy'), ', valor ', format_number(b.valor, 2),
                ' | Apólice prevê: ', coalesce(date_format(p.vencimento, 'dd/MM/yyyy'), 'sem parcela'), ', ', coalesce(format_number(p.valor, 2), '-'), '.'),
         CASE WHEN b.vencimento <> p.vencimento OR abs(b.valor - p.valor) > 0.01
              THEN 'Boleto diverge da apólice: confirmar se houve prorrogação formal (endosso) antes de pagar.' END,
         b.arquivo
  FROM parcelas b
  JOIN apolices ap ON ap.apolice_id = b.apolice_id
  LEFT JOIN parcelas p ON p.origem = 'apolice' AND p.apolice_id = b.apolice_id AND p.parcela = b.parcela
  WHERE b.origem = 'boleto'
)
SELECT r.*, n.norma AS norma_titulo, n.descricao AS norma_descricao,
       CASE r.status WHEN 'Crítico' THEN 1 WHEN 'Não conforme' THEN 2 WHEN 'Atenção' THEN 3 ELSE 4 END AS prioridade
FROM regras r JOIN normas_seguros n ON n.codigo = r.norma;

CREATE OR REPLACE VIEW painel_apolices
COMMENT 'Visao consolidada para dashboard/Genie: uma linha por apolice com status de compliance (formato do Insurance Policy Validator)'
AS
SELECT
  a.seguradora AS nome_seguradora,
  a.ramo AS ramo_seguro,
  a.apolice_id,
  a.corretora,
  a.vigencia_inicio AS data_inicio,
  a.vigencia_fim AS data_vencimento,
  a.dias_para_vencer,
  a.situacao,
  a.substituida_por,
  CASE WHEN a.situacao = 'Substituída' THEN 'Substituída'
       WHEN a.dias_para_vencer < 0 THEN 'Vencida'
       WHEN a.dias_para_vencer <= 30 THEN '🚨 30 dias'
       WHEN a.dias_para_vencer <= 60 THEN '🚨 60 dias'
       WHEN a.dias_para_vencer <= 90 THEN '🚨 90 dias'
       ELSE 'Vigente' END AS alerta_vencimento,
  a.premio_liquido AS valor_premio_liquido,
  a.premio_total AS valor_premio_total,
  a.limite_maximo_garantia AS limite_cobertura,
  CASE WHEN max(CASE WHEN c.status IN ('Não conforme', 'Crítico') THEN 1 ELSE 0 END) = 1 THEN 'Não Conforme' ELSE 'Conforme' END AS status_compliance,
  concat_ws(' | ', collect_list(CASE WHEN c.status <> 'Conforme' THEN concat(c.norma, ': ', c.evidencia) END)) AS resumo_riscos
FROM apolices a
LEFT JOIN achados_compliance c ON c.apolice_id = a.apolice_id
GROUP BY ALL;

SELECT apolice_id, norma, status, evidencia FROM achados_compliance ORDER BY prioridade, apolice_id;
SELECT * FROM comparacao_renovacao;
