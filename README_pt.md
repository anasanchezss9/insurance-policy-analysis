# BricksCare · Leitura de apólices, comparação de renovação e compliance

> **Português.** Versão principal em inglês: [README.md](README.md). O app abre em inglês; o seletor **EN | PT** na barra lateral troca o idioma no mesmo endereço (ou use `?lang=pt`).

Qualquer empresa cuja equipe cuida de seguros corporativos (frota, cyber, patrimonial, responsabilidade civil) lê centenas de apólices, boletos e e-mails de corretora por mês. Cada seguradora tem o seu layout, e o layout muda a cada renovação. Um prazo de pagamento abaixo da norma, ou um limite que muda de moeda em uma linha de uma tabela, é fácil de deixar passar numa revisão manual, e um boleto que não bate com o contrato costuma aparecer tarde.

Este build lê todo PDF, inclusive boletos escaneados, com `ai_parse_document`, e extrai os mesmos campos de qualquer layout com `ai_query` e um JSON Schema. Cada renovação é comparada com a apólice que ela substitui: os valores em SQL, as cláusulas por um LLM que devolve cada diferença com o impacto. Prazos de pagamento, datas de emissão, limites e boletos são conferidos contra um guia de normas que fica numa tabela, então o time muda uma regra sem mexer em código. O app, o relatório executivo, o agente e a sala do Genie respondem todos pelas mesmas tabelas validadas.

O que o build troca: as regras e os números são SQL determinístico, mas a comparação de cláusulas e o texto escrito vêm de um modelo. A redação pode mudar entre execuções, então uma pessoa revisa os achados antes de qualquer coisa ir para a corretora.

Tudo roda com dados sintéticos: a BricksCare S.A., as seguradoras (Aurora, Meridiano), as corretoras (Lumen, Vega), as apólices e os valores são fictícios.

> **Idiomas.** O app abre em inglês. O seletor **EN | PT** na barra lateral troca o idioma no mesmo endereço (ou use `?lang=pt`). Os documentos de seguro ficam em português, como as seguradoras emitiram. O que o app mostra sobre eles em inglês é traduzido uma vez para a tabela `textos_en`, e a sala do Genie em inglês responde em inglês. Nomes de tabelas, colunas e código são os mesmos nos dois idiomas. O README em inglês é o [README.md](README.md).

Dois minutos e meio do app ([vídeo, MP4](docs/media/analise-de-apolices-seguros-en.mp4), em inglês): os documentos e o boleto escaneado, a renovação Cyber contra a apólice anterior, os achados de compliance, o relatório executivo, o agente de seguros e uma pergunta ao Genie.

## Resultados

Medidas dos dados de demonstração, como o app mostra depois de uma execução do pipeline:

| Medida | Resultado |
|---|---|
| Documentos lidos | 13 PDFs (41 páginas): 4 apólices e 3 boletos, um deles escaneado, sem camada de texto |
| Renovação Cyber, 2024-25 para 2025-26 | Prêmio líquido −9,63% (R$ 2.840.000,00 para R$ 2.566.508,00); o limite de R$ 100 milhões é mantido |
| Itens da renovação | 16 alterados, 14 incluídos, nenhum excluído, 38 idênticos |
| Parcelas | 4 parcelas passaram a 2, e o prazo do 1º vencimento foi de 60 para 90 dias após a emissão |
| Checagens de compliance | 21 checagens: 9 em aberto (2 críticas, 1 não conforme, 6 de atenção) e 12 conformes |
| Boleto contra a norma | 1º vencimento 20 dias após a emissão, contra o mínimo de 60 dias (N01) |
| Prêmios LATAM | Caíram nos 7 países, de −5,19% a −21,78% |

## Arquitetura

![Arquitetura: PDFs num Volume do Unity Catalog, AI Functions em SQL, tabelas Delta e regras, a tabela de textos em inglês, o Databricks App, o agente de seguros, o Genie e o warehouse SQL](docs/img/arquitetura.svg)

- Os PDFs ficam num Volume do Unity Catalog. O `ai_parse_document` lê cada arquivo, boletos escaneados inclusive, em texto, tabelas e layout.
- O `ai_query` com JSON Schema (GPT-5.5) extrai os mesmos campos do layout de cada seguradora. A comparação de renovação lista cada item com o impacto e a severidade.
- As normas N01 a N08 são SQL sobre tabelas Delta, com os parâmetros na tabela de normas.
- `textos_en` guarda uma tradução para inglês de cada texto português armazenado; o app a lê no modo EN.
- O Databricks App (FastAPI + React) lê as tabelas por um SQL warehouse serverless. O agente (Claude Sonnet 5.5) escolhe entre SQL sobre as tabelas e busca no texto dos PDFs. O Genie tem uma sala em inglês e outra em português sobre as mesmas tabelas.

## O app

**Renovação × apólice anterior.** O resumo gerado pela IA e as diferenças item a item; a troca de corretora fica destacada.

![Tela de renovação: apólices Cyber anterior e atual, a variação do prêmio e o resumo gerado pela IA](docs/img/app-renovacao.png)

**Compliance e alertas.** A linha do tempo das vigências com os alertas de vencimento, e os achados contra o guia de normas.

![Tela de compliance: linha do tempo das vigências, contagem de achados e o guia de normas](docs/img/app-compliance.png)

**Genie (self-service).** Uma pergunta em linguagem simples, a resposta, a tabela de resultado e o SQL por trás dela.

![Tela do Genie: pergunta sobre apólices que vencem em 90 dias, a resposta, a tabela e o SQL gerado](docs/img/app-genie.png)

## Como rodar

Requisitos: a CLI do Databricks com um profile, um SQL warehouse serverless, acesso aos endpoints `databricks-gpt-5-5` e `databricks-claude-sonnet-5-5`, e Node.js para gerar o front-end. O `run_sql.py` lê `DATABRICKS_PROFILE`, `WAREHOUSE_ID`, `CATALOG`, `SCHEMA` e `DATA_REFERENCIA` do ambiente.

```bash
cd src/pipeline

# 1. Schema e Volume
python3 run_sql.py 00_setup.sql

# 2. Subir os documentos (ou gerar de novo com python3 ../dados/gerar_documentos.py)
databricks fs cp -r ../dados/documentos/frota dbfs:/Volumes/<catalog>/<schema>/documentos/frota --profile <profile>
databricks fs cp -r ../dados/documentos/cyber dbfs:/Volumes/<catalog>/<schema>/documentos/cyber --profile <profile>

# 3. Leitura, extração, regras e comparação (5 a 10 min no total)
for f in 01_parse.sql 02_extracao.sql 03_regras.sql 04_comparacao_ia.sql; do python3 run_sql.py $f; done

# 4. Tabela de textos em inglês: inventário e depois a tradução em lotes (sem ela, o app mostra o texto armazenado)
python3 run_sql.py 07_textos_pt.sql
python3 07_traducao_en.py

# 5. Salas do Genie: PT e EN. Cada uma imprime um space_id para o app.yaml (GENIE_SPACE_ID e GENIE_SPACE_ID_EN)
python3 05_genie.py
python3 05b_genie_en.py

# 6. Depois que o app existe: grants do UC e CAN_RUN nas duas salas para o service principal do app
python3 06_grants_app.py <app-name>

# 7. Build do front-end, upload e deploy do app
cd ../app/frontend && npm ci && npm run build && cd ../..
databricks workspace import-dir app /Workspace/Users/<you>/apps/analise-apolices --overwrite --profile <profile>
databricks apps deploy <app-name> --source-code-path /Workspace/Users/<you>/apps/analise-apolices --profile <profile>
```

## Como foi construído

Decisões e armadilhas que apareceram no build:

- **A tradução mantém datas e nomes.** A primeira tabela em inglês saiu do `ai_translate`, que transformou `LUMEN CORRETORA DE SEGUROS LTDA` num nome de corretora em inglês. Um prompt para o LLM, por sua vez, às vezes reescrevia `27/12/2024` como `12/27/2024`. O passo final troca cada data por um marcador antes da chamada, restaura a data depois e recusa qualquer tradução cujas datas não batam com o original.
- **Traduzir uma vez, não a cada requisição.** Os textos armazenados pelo pipeline são traduzidos para `textos_en` uma vez. O app só consulta, então mostrar o texto em inglês não gera chamadas extras de modelo.
- **O processamento ao vivo já escreve em inglês.** PDFs novos processados no app pedem a saída em inglês no próprio prompt, então não precisam do passo de tradução.
- **Os números não dependem do modelo.** Prêmio, limite, vigência e parcelas são comparados em SQL. Só o texto de coberturas e cláusulas vai para o LLM.
- **As regras são uma tabela.** As normas N01 a N08 são SQL sobre Delta, com os parâmetros em `normas_seguros`. Mudar um prazo de pagamento é uma atualização de tabela, não uma mudança de código.
- **Duas salas do Genie, não uma.** A sala em inglês tem instruções próprias (responder em inglês, traduzir os rótulos de status, manter os nomes) e SQL de exemplo testado. A sala em português continua como estava, para o modo PT.
- **Armadilha do endpoint de modelo.** O endpoint do Claude Sonnet 5.5 recusa o parâmetro `temperature`. Não o envie na requisição.

## Ressalvas

- Dados sintéticos. Os problemas dos documentos (o limite LATAM que muda de moeda, o boleto com 20 dias, o boleto escaneado sem número de apólice) foram colocados de propósito pelo gerador. Uma carteira real precisa de um PoC próprio.
- A aba de texto-fonte em Documentos mostra o texto do PDF como recebido, em português, de propósito. As tabelas mantêm em português as palavras de status e as categorias; o app traduz os rótulos que mostra.
- As tabelas de resultado do Genie mostram os valores armazenados, que estão em português (por exemplo, `Não Conforme`), enquanto as respostas dele saem em inglês.
- A comparação de cláusulas e o relatório executivo vêm de um LLM e mudam um pouco entre execuções. Os números acima vêm de uma execução.
- O vídeo não mostra o processamento ao vivo, que grava um arquivo no Volume e cria uma tabela temporária no workspace.
- Os números de tempo economizado na página de Arquitetura são uma estimativa definida no app, não uma medição.
