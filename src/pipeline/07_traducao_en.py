"""Gera a tabela textos_en: a tradução para inglês de cada texto em português que o app mostra em EN.

Passos (rode depois do 04_comparacao_ia.sql e antes de subir o app):
  1. python run_sql.py 07_textos_pt.sql        -> inventário textos_pt (um registro por texto distinto)
  2. python 07_traducao_en.py                  -> traduz em lotes com o endpoint do LLM e grava textos_en

As datas viram marcadores [[Dn]] antes da tradução e voltam depois, para o modelo não trocar dd/mm por mm/dd.
Nomes próprios (seguradoras, corretoras, apólices) são mantidos. O app consulta textos_en em EN e
mostra o texto original quando não há tradução para ele.
"""

import base64
import concurrent.futures as cf
import json
import os
import re

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

PROFILE = os.environ.get("DATABRICKS_PROFILE", "field-toolbox")
WAREHOUSE_ID = os.environ.get("WAREHOUSE_ID", "9fc569e6e984dcde")
CATALOG = os.environ.get("CATALOG", "field_toolbox_catalog")
SCHEMA = os.environ.get("SCHEMA", "analise_apolices")
ENDPOINT = os.environ.get("TRADUCAO_ENDPOINT", "databricks-claude-sonnet-5-5")
FQ = f"{CATALOG}.{SCHEMA}"
DATE_RE = re.compile(r"\b\d{2}/\d{2}/\d{4}\b|\b\d{4}-\d{2}-\d{2}\b")
PROMPT = (
    "You translate short corporate-insurance texts from Portuguese (Brazil) to English for an audit app.\n"
    "Rules: faithful and concise; same meaning, numbers and currency amounts. Keep every token like [[D1]] EXACTLY as it is. "
    "Keep proper names EXACTLY as written (companies, insurers, brokers, product names, uppercase names, CNPJ). "
    "Keep rule codes N01..N08. Do not add notes or comments.\n"
    "Input: a JSON object {id: text}. Output: ONLY a JSON object with the same ids and the English text as values.\n\n"
)

w = WorkspaceClient(profile=PROFILE)


def traduz_lote(lote: dict) -> dict:
    from databricks.sdk.service.serving import ChatMessage, ChatMessageRole

    r = w.serving_endpoints.query(name=ENDPOINT, max_tokens=8000,
                                  messages=[ChatMessage(role=ChatMessageRole.USER, content=PROMPT + json.dumps(lote, ensure_ascii=False))])
    m = re.search(r"\{.*\}", r.choices[0].message.content, re.S)
    return json.loads(m.group(0))


def main():
    rows = [r[0] for r in _select(f"SELECT texto_pt FROM {FQ}.textos_pt ORDER BY texto_pt")]
    masked, datas = {}, {}
    for i, t in enumerate(rows):
        datas[str(i)] = DATE_RE.findall(t)
        m = t
        for k, d in enumerate(datas[str(i)], 1):
            m = m.replace(d, f"[[D{k}]]", 1)
        masked[str(i)] = m
    ids = list(masked)
    lotes = [{k: masked[k] for k in ids[s:s + 25]} for s in range(0, len(ids), 25)]
    resultado = {}
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        for parte in ex.map(traduz_lote, lotes):
            resultado.update(parte)
    pares = []
    for i, t in enumerate(rows):
        en = resultado.get(str(i), "")
        for k, d in enumerate(datas[str(i)], 1):
            en = en.replace(f"[[D{k}]]", d)
        if not en or "[[D" in en or not all(d in en for d in datas[str(i)]):
            raise SystemExit(f"Tradução inválida (datas ou marcadores): {t[:80]}")
        pares.append((t, en.strip()))
    b64 = lambda s: base64.b64encode(s.encode("utf-8")).decode("ascii")
    valores = ",\n".join(f"('{b64(p)}', '{b64(e)}')" for p, e in pares)
    _exec(f"CREATE OR REPLACE TABLE {FQ}.textos_en AS SELECT CAST(unbase64(pt) AS STRING) AS texto_pt, "
          f"CAST(unbase64(en) AS STRING) AS texto_en FROM VALUES\n{valores}\nAS v(pt, en)")
    print(f"textos_en: {len(pares)} textos")


def _exec(stmt: str):
    r = w.statement_execution.execute_statement(warehouse_id=WAREHOUSE_ID, statement=stmt, wait_timeout="50s")
    if r.status.state != StatementState.SUCCEEDED:
        raise SystemExit(r.status.error.message if r.status.error else str(r.status.state))
    return r


def _select(stmt: str):
    return _exec(stmt).result.data_array or []


if __name__ == "__main__":
    main()
