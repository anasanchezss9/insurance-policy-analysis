"""Cria/atualiza o Genie Space "BricksCare S.A. - Apólices e Compliance".

Usa as mesmas variáveis de ambiente do run_sql.py. Imprime o SPACE_ID, que vai
no app.yaml (GENIE_SPACE_ID). Com GENIE_SPACE_ID no ambiente, atualiza essa sala
em vez de procurar pelo título.
"""

import hashlib
import json
import os

from databricks.sdk import WorkspaceClient

PROFILE = os.environ.get("DATABRICKS_PROFILE", "field-toolbox")
WAREHOUSE_ID = os.environ.get("WAREHOUSE_ID", "9fc569e6e984dcde")
PARENT_PATH = os.environ.get("GENIE_PARENT_PATH")  # padrão: home de quem roda
TITLE = "BricksCare S.A. - Apólices e Compliance"
DESCRIPTION = (
    "Pergunte sobre as apólices de Frota e Cyber da BricksCare S.A. (empresa fictícia): vigências, prêmios, limites, "
    "parcelas, boletos, achados de compliance e diferenças entre renovações. Dados extraídos "
    "automaticamente dos PDFs com ai_parse_document + ai_query."
)
FQ = f'{os.environ.get("CATALOG", "field_toolbox_catalog")}.{os.environ.get("SCHEMA", "analise_apolices")}'
DATA_REFERENCIA = os.environ.get("DATA_REFERENCIA", "2026-11-06")

INSTRUCTIONS = f"""Contexto: area de Seguros Corporativos da BricksCare S.A. (empresa ficticia), que confere as proprias apolices.
0. Data de referencia da demo: {DATA_REFERENCIA}. Use-a no lugar de current_date() em perguntas sobre "hoje", "proximos dias" ou "vencidas"; dias_para_vencer ja esta calculado a partir dela.
1. painel_apolices e a visao principal: uma linha por apolice com alerta_vencimento, status_compliance e resumo_riscos.
2. situacao: 'Vigente', 'Vencida' ou 'Substituída' (apolice trocada por reemissao/renovacao). Para "apolices ativas" use situacao <> 'Substituída'.
3. achados_compliance tem uma linha por regra avaliada. Status possiveis: Crítico, Não conforme, Atenção, Conforme. Para "problemas" ou "pendências" filtre status <> 'Conforme'. A coluna norma referencia normas_seguros.codigo.
4. diferencas_renovacao compara apolice anterior x atual item a item (status Idêntica, Alterada, Incluída, Excluída).
5. Valores monetarios em reais (R$), exceto premios_cyber_latam (USD). Formate com 2 casas decimais.
6. "Prazo de pagamento" = dias entre emissao da apolice e o primeiro vencimento (coluna prazo_pagamento_dias). Norma N01 exige no minimo 60 dias.
7. Responda em portugues."""

SAMPLE_QUESTIONS = [
    "Quais apólices vencem nos próximos 90 dias?",
    "Liste todas as não conformidades e ações recomendadas",
    "Compare o prêmio do Cyber 2024-25 com o 2025-26",
    "Quais coberturas foram incluídas ou alteradas na renovação do Cyber?",
    "Algum boleto diverge da apólice?",
    "Qual a economia de prêmio por país na LATAM?",
    "Quais apólices tiveram prazo de pagamento abaixo de 60 dias?",
]

EXAMPLE_SQLS = [
    {
        "question": "Apólices ativas com alerta de vencimento",
        "sql": f"SELECT apolice_id, ramo_seguro, nome_seguradora, corretora, data_vencimento, dias_para_vencer, alerta_vencimento, status_compliance\nFROM {FQ}.painel_apolices\nWHERE situacao <> 'Substituída'\nORDER BY dias_para_vencer",
    },
    {
        "question": "Pendências de compliance por prioridade",
        "sql": f"SELECT a.apolice_id, a.ramo, a.norma, a.norma_titulo, a.status, a.evidencia, a.acao\nFROM {FQ}.achados_compliance a\nWHERE a.status <> 'Conforme'\nORDER BY a.prioridade, a.apolice_id",
    },
    {
        "question": "Economia de prêmio por país na LATAM",
        "sql": f"SELECT pais, premio_liquido_2024_2025_usd, premio_liquido_2025_2026_usd,\n       ROUND(premio_liquido_2025_2026_usd - premio_liquido_2024_2025_usd, 2) AS variacao_usd,\n       ROUND(100 * (premio_liquido_2025_2026_usd / premio_liquido_2024_2025_usd - 1), 2) AS variacao_pct\nFROM {FQ}.premios_cyber_latam ORDER BY variacao_pct",
    },
]

TABLES = {
    "painel_apolices": "VISAO PRINCIPAL. Uma linha por apolice com vencimento, alerta (90/60/30 dias), status de compliance e resumo de riscos.",
    "apolices": "Dados extraidos de cada apolice: seguradora, corretora, vigencia, premio, limite, parcelas, coberturas e clausulas.",
    "achados_compliance": "Resultado das regras do Guia de Normas por apolice/boleto (status, evidencia e acao recomendada).",
    "comparacao_renovacao": "Pares apolice anterior x atual com variacoes de premio, limite, corretora e prazo de pagamento.",
    "diferencas_renovacao": "Diferencas item a item de coberturas e clausulas entre apolice anterior e atual (classificadas por IA).",
    "parcelas": "Parcelas previstas nas apolices e nos boletos recebidos (origem = apolice | boleto).",
    "normas_seguros": "Guia de Normas de Seguros (codigo N01..N08).",
    "premios_cyber_latam": "Premio liquido por pais LATAM (USD) 2024-25 x 2025-26.",
    "prazos_pagamento_latam": "Prazo de pagamento negociado por pais (dias).",
}


def _id(seed: str) -> str:
    return hashlib.md5(seed.encode()).hexdigest()


def serialized_space() -> str:
    return json.dumps({
        "version": 2,
        "config": {"sample_questions": sorted(
            [{"id": _id(f"sq{i}"), "question": [q]} for i, q in enumerate(SAMPLE_QUESTIONS)], key=lambda x: x["id"])},
        "data_sources": {"tables": sorted(
            [{"identifier": f"{FQ}.{t}", "description": [d]} for t, d in TABLES.items()], key=lambda x: x["identifier"])},
        "instructions": {
            "text_instructions": [{"id": _id("inst"), "content": [INSTRUCTIONS]}],
            "example_question_sqls": sorted(
                [{"id": _id(f"ex{i}"), "question": [e["question"]], "sql": [e["sql"]]} for i, e in enumerate(EXAMPLE_SQLS)],
                key=lambda x: x["id"]),
        },
    })


def main():
    w = WorkspaceClient(profile=PROFILE)
    space_id = os.environ.get("GENIE_SPACE_ID")
    if not space_id:
        existing = next((s for s in (w.genie.list_spaces().spaces or []) if s.title == TITLE), None)
        space_id = existing.space_id if existing else None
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
