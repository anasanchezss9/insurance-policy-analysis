"""Cria/atualiza o Genie Space em inglês "BricksCare S.A. · Insurance Policies and Compliance (EN)".

Mesmas tabelas e o mesmo warehouse da sala em português (05_genie.py), com instruções, perguntas de
exemplo e SQL de exemplo em inglês. Os valores dos dados continuam em português; a instrução manda
responder em inglês e traduzir rótulos. Com GENIE_SPACE_ID_EN no ambiente, atualiza essa sala.
Depois rode 06_grants_app.py para dar CAN_RUN ao service principal do app.
"""

import hashlib
import json
import os

from databricks.sdk import WorkspaceClient

PROFILE = os.environ.get("DATABRICKS_PROFILE", "field-toolbox")
WAREHOUSE_ID = os.environ.get("WAREHOUSE_ID", "9fc569e6e984dcde")
PARENT_PATH = os.environ.get("GENIE_PARENT_PATH")  # padrão: home de quem roda
TITLE = "BricksCare S.A. · Insurance Policies and Compliance (EN)"
DESCRIPTION = (
    "Ask about the Fleet and Cyber insurance policies of BricksCare S.A. (a fictional company): terms, premiums, limits, "
    "installments, invoices, compliance findings, and renewal differences. Data was extracted automatically from the PDFs "
    "with ai_parse_document + ai_query. Answers are in English."
)
FQ = f'{os.environ.get("CATALOG", "field_toolbox_catalog")}.{os.environ.get("SCHEMA", "analise_apolices")}'
DATA_REFERENCIA = os.environ.get("DATA_REFERENCIA", "2026-11-06")

INSTRUCTIONS = f"""Context: the Corporate Insurance team of BricksCare S.A. (a fictional company) audits its own policies.
0. Demo reference date: {DATA_REFERENCIA}. Use it instead of current_date() for questions about "today", "next days" or "expired"; dias_para_vencer is already computed from it.
1. painel_apolices is the main view: one row per policy with alerta_vencimento (expiry alert), status_compliance and resumo_riscos.
2. situacao values: 'Vigente' (in force), 'Vencida' (expired), 'Substituída' (replaced by a reissue or renewal). For "active policies" use situacao <> 'Substituída'.
3. achados_compliance has one row per rule evaluated. Status values: Crítico (critical), Não conforme (non-compliant), Atenção (attention), Conforme (compliant). For "issues" or "pending items" filter status <> 'Conforme'. Column norma references normas_seguros.codigo.
4. diferencas_renovacao compares the prior and current policy item by item (status Idêntica = identical, Alterada = changed, Incluída = added, Excluída = removed).
5. Monetary values are in BRL (R$), except premios_cyber_latam (USD). Format with 2 decimal places.
6. "Payment term" = days between the policy issue date and the first due date (column prazo_pagamento_dias). Rule N01 requires at least 60 days.
7. The data values (status, categories, text columns) are in Portuguese. Always answer in English, even when the data values are in Portuguese. Translate category labels and status values in the answer (for example, Conforme = Compliant, Não conforme = Non-compliant, Crítico = Critical, Vigente = In force, Vencida = Expired, Substituída = Replaced). Keep policy numbers, insurer names and broker names as they are."""

SAMPLE_QUESTIONS = [
    "Which policies expire in the next 90 days?",
    "List all non-compliance findings and the recommended actions",
    "Compare the Cyber 2024-25 premium with 2025-26",
    "Which coverages were added or changed in the Cyber renewal?",
    "Does any invoice differ from its policy?",
    "What is the premium change by country in LATAM?",
    "Which policies had a payment term below 60 days?",
]

EXAMPLE_SQLS = [
    {
        "question": "Active policies with an expiry alert",
        "sql": f"SELECT apolice_id, ramo_seguro, nome_seguradora, corretora, data_vencimento, dias_para_vencer, alerta_vencimento, status_compliance\nFROM {FQ}.painel_apolices\nWHERE situacao <> 'Substituída'\nORDER BY dias_para_vencer",
    },
    {
        "question": "Open compliance findings by priority",
        "sql": f"SELECT a.apolice_id, a.ramo, a.norma, a.norma_titulo, a.status, a.evidencia, a.acao\nFROM {FQ}.achados_compliance a\nWHERE a.status <> 'Conforme'\nORDER BY a.prioridade, a.apolice_id",
    },
    {
        "question": "Premium change by country in LATAM",
        "sql": f"SELECT pais, premio_liquido_2024_2025_usd, premio_liquido_2025_2026_usd,\n       ROUND(premio_liquido_2025_2026_usd - premio_liquido_2024_2025_usd, 2) AS usd_change,\n       ROUND(100 * (premio_liquido_2025_2026_usd / premio_liquido_2024_2025_usd - 1), 2) AS pct_change\nFROM {FQ}.premios_cyber_latam ORDER BY pct_change",
    },
]

TABLES = {
    "painel_apolices": "MAIN VIEW. One row per policy with expiry, alert (90/60/30 days), compliance status and risk summary. Text values are in Portuguese.",
    "apolices": "Data extracted from each policy: insurer, broker, term, premium, limit, installments, coverages and clauses. Text values are in Portuguese.",
    "achados_compliance": "Results of the Compliance Guide rules per policy or invoice (status, evidence and recommended action). Text values are in Portuguese.",
    "comparacao_renovacao": "Prior vs current policy pairs with changes in premium, limit, broker and payment term.",
    "diferencas_renovacao": "Item-by-item differences in coverages and clauses between the prior and current policy (classified by AI). Text values are in Portuguese.",
    "parcelas": "Installments in the policies and in the invoices received (origem = apolice (policy) | boleto (invoice)).",
    "normas_seguros": "Insurance Compliance Guide (codes N01..N08).",
    "premios_cyber_latam": "Net premium by LATAM country (USD) 2024-25 vs 2025-26.",
    "prazos_pagamento_latam": "Negotiated payment term by country (days).",
}


def _id(seed: str) -> str:
    return hashlib.md5(seed.encode()).hexdigest()


def serialized_space() -> str:
    return json.dumps({
        "version": 2,
        "config": {"sample_questions": sorted(
            [{"id": _id(f"en-sq{i}"), "question": [q]} for i, q in enumerate(SAMPLE_QUESTIONS)], key=lambda x: x["id"])},
        "data_sources": {"tables": sorted(
            [{"identifier": f"{FQ}.{t}", "description": [d]} for t, d in TABLES.items()], key=lambda x: x["identifier"])},
        "instructions": {
            "text_instructions": [{"id": _id("en-inst"), "content": [INSTRUCTIONS]}],
            "example_question_sqls": sorted(
                [{"id": _id(f"en-ex{i}"), "question": [e["question"]], "sql": [e["sql"]]} for i, e in enumerate(EXAMPLE_SQLS)],
                key=lambda x: x["id"]),
        },
    }, ensure_ascii=False)


def main():
    w = WorkspaceClient(profile=PROFILE)
    space_id = os.environ.get("GENIE_SPACE_ID_EN")
    if space_id:
        r = w.genie.update_space(space_id=space_id, title=TITLE, description=DESCRIPTION,
                                 serialized_space=serialized_space(), warehouse_id=WAREHOUSE_ID)
    else:
        parent = PARENT_PATH or f"/Workspace/Users/{w.current_user.me().user_name}"
        r = w.genie.create_space(warehouse_id=WAREHOUSE_ID, serialized_space=serialized_space(), title=TITLE,
                                 description=DESCRIPTION, parent_path=parent)
    print("SPACE_ID:", r.space_id)
    print(f"URL: {w.config.host}/genie/rooms/{r.space_id}")


if __name__ == "__main__":
    main()
