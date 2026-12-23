# Análise de Apólices de Seguros

> Do PDF da seguradora ao parecer de compliance em minutos: lê qualquer layout, compara a renovação com a apólice anterior e aponta o boleto fora da norma.

Demo Databricks · agnóstica de indústria · v0

**Idioma:** [English](README.md) (principal) · Português. O app tem o seletor EN | PT na barra lateral e aceita `?lang=pt` ou `?lang=en`.

## O que é

Qualquer empresa com uma área que cuida dos seguros corporativos (frota, cyber, patrimonial, responsabilidade civil) tem a mesma rotina: centenas de apólices, boletos e e-mails de corretora por mês, cada seguradora com um layout próprio, e um layout que muda a cada renovação. As perguntas não mudam: o que mudou da apólice anterior para esta, o boleto bate com o contrato, o prazo de pagamento está dentro da norma, o que vence nos próximos dias.

Esta demo roda com uma empresa **fictícia**, a BricksCare S.A., no papel de segurada. As apólices são da Aurora Seguros (cyber) e da Meridiano Seguros (frota), intermediadas pelas corretoras Lumen e Vega. Os 13 PDFs são gerados por script e reproduzem os problemas vistos em documentos reais:

- um limite local LATAM que trocou de USD para R$ numa linha de tabela;
- um boleto com 20 dias de prazo quando a norma pede 60;
- um boleto escaneado sem número de apólice e com vencimento divergente do contrato;
- uma troca de corretora e uma apólice vencida sem renovação carregada.

O app mostra o caminho completo em oito telas: os documentos lidos com os campos ao lado do PDF; um PDF novo processado ao vivo; a comparação da renovação com resumo gerado pela IA; a linha do tempo de vigências com os achados de compliance; o relatório executivo com minuta para a corretora; um agente que cita apólice e arquivo; o Genie; e a arquitetura com simulador de ganho de tempo. O botão **Demo guiada** conduz os passos sozinho.

> Nomes de empresas, números de apólice e valores são fictícios. Todo PDF traz o rodapé "DOCUMENTO FICTÍCIO".

## Como funciona

Os PDFs ficam num Volume do Unity Catalog e o pipeline é SQL puro, rodado num SQL warehouse serverless.

- **Leitura:** `ai_parse_document` lê qualquer layout, inclusive imagem escaneada, e devolve texto, tabelas e figuras.
- **Extração:** `ai_query` com JSON Schema (GPT-5.5) extrai os mesmos campos de toda apólice, boleto e e-mail, sem template por seguradora.
- **Regras:** N01 a N08 (prazo do 1º vencimento, emissão tardia, variação de prêmio, limite, seguradoras e corretoras homologadas, troca de corretora, vigência e boleto contra a apólice) são SQL determinístico sobre tabelas Delta, com os parâmetros numa tabela de normas.
- **Comparação:** a renovação é pareada com a apólice anterior; os números são comparados em SQL, e o LLM compara as cláusulas e devolve as diferenças estruturadas, com impacto.
- **App:** FastAPI + React (Vite) no Databricks Apps. Ele só lê as tabelas. Três funções chamam modelo em uso: o processamento ao vivo, o relatório executivo em streaming e o agente (tool calling com Claude Sonnet 5.5, que escolhe entre SQL nas tabelas e busca no texto dos PDFs).

| Componente | Tecnologia | Papel |
|---|---|---|
| Documentos | Unity Catalog Volume | PDFs de origem |
| Leitura | `ai_parse_document` | OCR, tabelas e layout de qualquer PDF |
| Extração e comparação | `ai_query` + JSON Schema (GPT-5.5) | Campos padronizados e diferenças entre renovações |
| Regras | SQL sobre Delta | Guia de Normas N01–N08 (`normas_seguros`) |
| App | FastAPI + React, Databricks Apps | Oito telas, processamento ao vivo, relatório em streaming |
| Agente | Claude Sonnet 5.5, tool calling | Perguntas livres com SQL e citação |
| Self-service | Genie | Sala sobre as mesmas tabelas |

## Estrutura do repositório

| Caminho | Conteúdo |
|---|---|
| `src/dados/gerar_documentos.py` | Gera os 13 PDFs fictícios |
| `src/dados/documentos/` | Os PDFs gerados, em `frota/` e `cyber/` |
| `src/pipeline/` | `00_setup.sql` a `04_comparacao_ia.sql`, `run_sql.py`, `05_genie.py` (cria a sala do Genie), `06_grants_app.py` (grants do app) |
| `src/app/` | O Databricks App: `app.py`, `server/` (SQL, agente, ao vivo) e `frontend/` |
| `docs/` | Roteiro de apresentação e arquitetura |

## Como rodar

Pré-requisitos: Databricks CLI com um perfil, um SQL warehouse serverless e acesso aos endpoints `databricks-gpt-5-5` e `databricks-claude-sonnet-5-5`. O `run_sql.py` lê `DATABRICKS_PROFILE`, `WAREHOUSE_ID`, `CATALOG`, `SCHEMA` e `DATA_REFERENCIA` do ambiente.

```bash
cd src/pipeline

# 1. Schema e Volume
python3 run_sql.py 00_setup.sql

# 2. Documentos no Volume (ou regenere com python3 ../dados/gerar_documentos.py)
databricks fs cp -r ../dados/documentos/frota dbfs:/Volumes/<catalogo>/<schema>/documentos/frota --profile <perfil>
databricks fs cp -r ../dados/documentos/cyber dbfs:/Volumes/<catalogo>/<schema>/documentos/cyber --profile <perfil>

# 3. Leitura, extração, regras e comparação (de 5 a 10 min no total)
for f in 01_parse.sql 02_extracao.sql 03_regras.sql 04_comparacao_ia.sql; do python3 run_sql.py $f; done

# 4. Sala do Genie (imprime o space_id; ponha em app.yaml)
python3 05_genie.py

# 5. Depois que o app existe: grants de UC e CAN_RUN na sala do Genie para o service principal
python3 06_grants_app.py <nome-do-app>
```

App local:

```bash
cd src/app/frontend && npm install && npm run build
cd .. && pip install -r requirements.txt && uvicorn app:app --port 8000
```

Ajuste catálogo, schema, warehouse, sala do Genie e `DATA_REFERENCIA` em `src/app/app.yaml` (ou no ambiente). Fora do Databricks Apps, o app usa o perfil do CLI indicado em `DATABRICKS_PROFILE` (padrão `field-toolbox`).

## Adaptação para o seu cliente

O pipeline, o app e o agente não dependem de seguradora nem de layout. O conteúdo de domínio está nos prompts de extração e comparação (`02_extracao.sql`, `04_comparacao_ia.sql`, `server/live.py`), no Guia de Normas e nas tabelas de referência (`03_regras.sql`) e nos textos das telas. Para outra empresa segurada, em geral basta trocar os documentos e os parâmetros das normas. Para uma seguradora ou corretora, as regras mudam de lado.

## Armadilhas

- **O app não recebe permissão de Genie nem de Unity Catalog automaticamente.** Declarar o warehouse e os endpoints como recursos do app não basta: o service principal precisa de `USE CATALOG`, `USE SCHEMA`, `SELECT`, `MODIFY` e `CREATE TABLE` no schema, `READ/WRITE VOLUME` no Volume (o ao vivo grava o PDF lá) e `CAN_RUN` na sala do Genie. Sem isso o app sobe e as telas vêm vazias. Rode `06_grants_app.py` para cada app novo.
- **Data de referência fixa.** As regras de vigência usam `DATA_REFERENCIA` (2026-11-06) em vez de `current_date()`, para "vence em 15 dias" não virar "vencida há 200 dias". O valor precisa ser o mesmo no pipeline (`run_sql.py`) e no app (`app.yaml`).
- **Claude não aceita `responseFormat` no `ai_query`.** Extração e comparação usam GPT-5.5 com JSON Schema; o Claude fica com o agente e o relatório, que são texto.
- **Boleto sem número de apólice.** Um boleto escaneado não traz a apólice; a norma N08 casa pelo valor da parcela. Ele aparece só no fluxo ao vivo, porque o pipeline em lote não tenta esse casamento.
- **Apólice longa é truncada.** A extração manda ao `ai_query` os primeiros 240 mil caracteres do texto; a comparação, os primeiros 60 mil de cada apólice. Confira antes de confiar na comparação de um documento longo.

## Limites

- Empresa, seguradoras, corretoras, CNPJs, números de apólice e valores são fictícios.
- É v0. O Guia de Normas foi montado para a demo, não é uma norma oficial, e a acurácia não foi medida contra um gabarito. Meça com documentos reais antes de qualquer uso em produção.
- O app roda com o service principal (sem on-behalf-of-user) e sem segurança em nível de linha por país.
- Os dados armazenados (a comparação de cláusulas gerada e o relatório executivo armazenado) estão em português, como foram produzidos para documentos de negócio brasileiros. O relatório ao vivo e a resposta do agente seguem o idioma escolhido.
