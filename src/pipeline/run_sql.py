"""Executa arquivos .sql (separados por ';' no fim da linha) no SQL Warehouse, com polling.

Uso: python run_sql.py 00_setup.sql 01_parse.sql [...]
     python run_sql.py -q "SELECT 1"

Os arquivos usam {{CATALOG}}, {{SCHEMA}} e {{DATA_REFERENCIA}}, substituídos a partir
das variáveis de ambiente abaixo (com os valores do fevm-field-toolbox como padrão).
DATA_REFERENCIA fixa o "hoje" das regras de vigência para a demo contar sempre a
mesma história (Cyber a 15 dias de vencer, Frota vencida); use a data real num cliente.
"""
import os
import sys
import time

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementState

PROFILE = os.environ.get("DATABRICKS_PROFILE", "field-toolbox")
WAREHOUSE_ID = os.environ.get("WAREHOUSE_ID", "9fc569e6e984dcde")
CATALOG = os.environ.get("CATALOG", "field_toolbox_catalog")
SCHEMA = os.environ.get("SCHEMA", "analise_apolices")
DATA_REFERENCIA = os.environ.get("DATA_REFERENCIA", "2026-11-06")

w = WorkspaceClient(profile=PROFILE)


def render(sql: str) -> str:
    return (sql.replace("{{CATALOG}}", CATALOG).replace("{{SCHEMA}}", SCHEMA)
            .replace("{{DATA_REFERENCIA}}", DATA_REFERENCIA))


def split_statements(sql: str) -> list[str]:
    stmts, buf = [], []
    for line in sql.splitlines():
        if line.strip().startswith("--") and not buf:
            continue
        buf.append(line)
        if line.rstrip().endswith(";"):
            s = "\n".join(buf).strip().rstrip(";").strip()
            if s:
                stmts.append(s)
            buf = []
    rest = "\n".join(buf).strip()
    if rest:
        stmts.append(rest)
    return stmts


def run(statement: str, show_rows: int = 20, use_schema: bool = True):
    t0 = time.time()
    resp = w.statement_execution.execute_statement(
        warehouse_id=WAREHOUSE_ID,
        statement=statement,
        catalog=CATALOG if use_schema else None,
        schema=SCHEMA if use_schema else None,
        wait_timeout="0s",
    )
    sid = resp.statement_id
    while resp.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(3)
        resp = w.statement_execution.get_statement(sid)
    first = statement.strip().splitlines()[0][:100]
    print(f"[{resp.status.state.value} {time.time() - t0:6.1f}s] {first}")
    if resp.status.state != StatementState.SUCCEEDED:
        print("   ERRO:", resp.status.error.message if resp.status.error else resp.status)
        sys.exit(1)
    if resp.result and resp.result.data_array and show_rows:
        cols = [c.name for c in resp.manifest.schema.columns]
        print("   ", " | ".join(cols))
        for r in resp.result.data_array[:show_rows]:
            print("   ", " | ".join("" if v is None else str(v)[:160] for v in r))
    return resp


if __name__ == "__main__":
    if sys.argv[1] == "-q":
        run(render(sys.argv[2]), show_rows=200)
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        for f in sys.argv[1:]:
            print(f"=== {f}")
            # 00_setup cria o próprio schema; não dá para usá-lo como contexto antes de existir
            setup = os.path.basename(f).startswith("00_")
            for s in split_statements(render(open(os.path.join(here, f)).read())):
                run(s, use_schema=not setup)
