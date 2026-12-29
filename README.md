# BricksCare · Insurance policy reading, renewal comparison, and compliance

Any company whose team manages its corporate insurance (fleet, cyber, property, liability) reads hundreds of policies, invoices, and broker emails a month. Each insurer uses its own layout, and the layout changes at every renewal. A payment term that falls short of the rule, or a limit that quietly changes currency in one row of a table, is easy to miss in a manual review, and an invoice that does not match its contract is usually found late.

This build reads every PDF, including scanned invoices, with `ai_parse_document`, and extracts the same fields from every layout with `ai_query` and a JSON Schema. Each renewal is compared with the policy it replaces: the amounts in SQL, the clauses by an LLM that returns each difference with its impact. Payment terms, issue dates, limits, and invoices are checked against a compliance guide that lives in a table, so the team can change a rule without touching code. The app, the executive report, the agent, and the Genie room all answer from the same validated tables.

What it trades: the rules and the numbers are deterministic SQL, but the clause comparison and the written text come from a model. Its wording can change between runs, so a person reviews the findings before anything goes to the broker.

Everything runs on synthetic data: BricksCare S.A., the insurers (Aurora, Meridiano), the brokers (Lumen, Vega), the policies, and the amounts are fictitious.

> **Languages.** The app opens in English. The **EN | PT** switch in the sidebar changes the language at the same address (or use `?lang=pt`). The Portuguese README is [README_pt.md](README_pt.md). The insurance documents stay in Portuguese, as the insurers issued them. What the app shows about them in English is translated once into the `textos_en` table, and the English Genie room answers in English. Table, column, and code names are the same in both languages.

Two and a half minutes of the app ([video, MP4](docs/media/analise-de-apolices-seguros-en.mp4)): the documents and the scanned invoice, the Cyber renewal against the prior policy, the compliance findings, the executive report, the insurance agent, and a question to Genie.

## Results

Measures from the demo data, as the app shows them after one run of the pipeline:

| Measure | Result |
|---|---|
| Documents read | 13 PDFs (41 pages): 4 policies and 3 invoices, one of them scanned with no text layer |
| Cyber renewal, 2024-25 to 2025-26 | Net premium −9.63% (R$ 2,840,000.00 to R$ 2,566,508.00); the R$ 100 million limit is kept |
| Renewal items | 16 changed, 14 added, none removed, 38 identical |
| Installments | 4 installments became 2, and the first due date moved from 60 to 90 days after issue |
| Compliance checks | 21 checks: 9 open (2 critical, 1 non-compliant, 6 attention) and 12 compliant |
| Invoice against the rule | First due date 20 days after issue, against the 60-day minimum (N01) |
| LATAM premiums | Down in all 7 countries, from −5.19% to −21.78% |

## Architecture

![Architecture: PDFs in a Unity Catalog Volume, AI Functions in SQL, Delta tables and rules, the English text table, the Databricks App, the insurance agent, Genie, and the SQL warehouse](docs/img/arquitetura.svg)

- The PDFs sit in a Unity Catalog Volume. `ai_parse_document` reads each file, scanned invoices included, into text, tables, and layout.
- `ai_query` with a JSON Schema (GPT-5.5) extracts the same fields from every insurer's layout. The renewal comparison lists each item with its impact and severity.
- The compliance rules N01 to N08 are SQL over Delta tables, with their parameters in the rules table.
- `textos_en` holds one English translation of each stored Portuguese text; the app reads it in EN mode.
- The Databricks App (FastAPI + React) reads the tables through a serverless SQL warehouse. The agent (Claude Sonnet 5.5) chooses between SQL over the tables and a text search over the PDFs. Genie has an English room and a Portuguese room over the same tables.

## The app

**Renewal × prior policy.** The AI-generated summary and the item-by-item differences; the broker change is highlighted.

![Renewal screen: prior and current Cyber policies, the premium change, and the AI-generated summary](docs/img/app-renovacao.png)

**Compliance & alerts.** The term timeline with the expiry alerts, and the findings against the guide.

![Compliance screen: term timeline, finding counts, and the compliance guide](docs/img/app-compliance.png)

**Genie (self-service).** A question in plain English, the answer, the result table, and the SQL behind it.

![Genie screen: a question about policies expiring in 90 days, the answer, the table, and the generated SQL](docs/img/app-genie.png)

## How to run

Requirements: the Databricks CLI with a profile, a serverless SQL warehouse, access to the `databricks-gpt-5-5` and `databricks-claude-sonnet-5-5` endpoints, and Node.js to build the front end. `run_sql.py` reads `DATABRICKS_PROFILE`, `WAREHOUSE_ID`, `CATALOG`, `SCHEMA`, and `DATA_REFERENCIA` from the environment.

```bash
cd src/pipeline

# 1. Schema and Volume
python3 run_sql.py 00_setup.sql

# 2. Upload the documents (or regenerate them with python3 ../dados/gerar_documentos.py)
databricks fs cp -r ../dados/documentos/frota dbfs:/Volumes/<catalog>/<schema>/documentos/frota --profile <profile>
databricks fs cp -r ../dados/documentos/cyber dbfs:/Volumes/<catalog>/<schema>/documentos/cyber --profile <profile>

# 3. Reading, extraction, rules, and comparison (5 to 10 min in total)
for f in 01_parse.sql 02_extracao.sql 03_regras.sql 04_comparacao_ia.sql; do python3 run_sql.py $f; done

# 4. English text table: inventory, then translation in batches (the app shows the stored text where there is none)
python3 run_sql.py 07_textos_pt.sql
python3 07_traducao_en.py

# 5. Genie rooms: PT and EN. Each prints a space_id for app.yaml (GENIE_SPACE_ID and GENIE_SPACE_ID_EN)
python3 05_genie.py
python3 05b_genie_en.py

# 6. After the app exists: UC grants and CAN_RUN on both rooms for the app's service principal
python3 06_grants_app.py <app-name>

# 7. Front end build, upload, and deploy of the app
cd ../app/frontend && npm ci && npm run build && cd ../..
databricks workspace import-dir app /Workspace/Users/<you>/apps/analise-apolices --overwrite --profile <profile>
databricks apps deploy <app-name> --source-code-path /Workspace/Users/<you>/apps/analise-apolices --profile <profile>
```

## How it was built

Decisions and pitfalls that came up in the build:

- **Translation keeps dates and names.** The first English table came from `ai_translate`, which turned `LUMEN CORRETORA DE SEGUROS LTDA` into an English broker name. An LLM prompt, in turn, sometimes rewrote `27/12/2024` as `12/27/2024`. The final step masks every date as a token before the call, restores it afterwards, and rejects any translation whose dates do not match the original.
- **Translate once, not per request.** The pipeline's stored texts are translated into `textos_en` once. The app only looks them up, so showing the text in English adds no model calls.
- **Live processing writes English directly.** New PDFs processed in the app ask the model for English output in the same prompt, so they need no translation step.
- **Numbers never depend on the model.** Premium, limit, term, and installments are compared in SQL. Only the coverage and clause text goes to the LLM.
- **Rules are a table.** N01 to N08 are SQL over Delta, with the parameters in `normas_seguros`. Changing a payment term is a table update, not a code change.
- **Two Genie rooms, not one.** The English room has its own instructions (answer in English, translate the status labels, keep the names) and its own tested example SQL. The Portuguese room stays as it was for the PT mode.
- **Model endpoint pitfall.** The Claude Sonnet 5.5 endpoint rejects the `temperature` parameter. Leave it out of the request.

## Caveats

- Synthetic data. The problems in the documents (the LATAM limit that changes currency, the 20-day invoice, the scanned invoice without a policy number) were written on purpose by the generator. A real portfolio needs its own PoC.
- The source-text tab in Documents shows the PDF text as received, in Portuguese, on purpose. The tables keep their status words and categories in Portuguese; the app translates the labels it shows.
- The result tables of Genie show the stored values, which are in Portuguese (for example, `Não Conforme`), while its answers are in English.
- The clause comparison and the executive report come from an LLM and change a little between runs. The numbers above come from one run.
- The video does not show live processing, which writes a file to the Volume and creates a temporary table in the workspace.
- The time-saving figures on the Architecture page are an estimate set in the app, not a measurement.
