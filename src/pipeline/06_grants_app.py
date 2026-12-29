"""Dá ao service principal do(s) app(s) o que a esteira não concede pelos recursos do app.

A esteira declara warehouse e endpoints de modelo; isto aqui cobre o resto:
- Unity Catalog: ler as tabelas, criar as tabelas temporárias do "Ao vivo" e gravar no Volume.
- Genie: CAN_RUN nas salas PT e EN, senão a aba Genie responde 403.

Uso (depois que o app existe; rode de novo se o app for recriado):
    python3 06_grants_app.py analise-apolices analise-apolices-homolog
"""

import os
import sys

from databricks.sdk import WorkspaceClient

PROFILE = os.environ.get("DATABRICKS_PROFILE", "field-toolbox")
WAREHOUSE_ID = os.environ.get("WAREHOUSE_ID", "9fc569e6e984dcde")
CATALOG = os.environ.get("CATALOG", "field_toolbox_catalog")
SCHEMA = os.environ.get("SCHEMA", "analise_apolices")
GENIE_SPACE_ID = os.environ.get("GENIE_SPACE_ID", "01f1df973d311ea38e7b5f7fd78eab03")
GENIE_SPACE_ID_EN = os.environ.get("GENIE_SPACE_ID_EN", "01f203abc5b410b094db6f3d6d09479c")

w = WorkspaceClient(profile=PROFILE)


def sql(stmt: str) -> None:
    r = w.statement_execution.execute_statement(warehouse_id=WAREHOUSE_ID, statement=stmt, wait_timeout="50s")
    estado = r.status.state.value
    print(f"  [{estado}] {stmt}")
    if estado != "SUCCEEDED":
        raise SystemExit(r.status.error.message if r.status.error else estado)


for nome in sys.argv[1:]:
    app = w.apps.get(name=nome)
    sp = app.service_principal_client_id
    print(f"{nome}: service principal {sp}")
    sql(f"GRANT USE CATALOG ON CATALOG {CATALOG} TO `{sp}`")
    sql(f"GRANT USE SCHEMA, SELECT, MODIFY, CREATE TABLE ON SCHEMA {CATALOG}.{SCHEMA} TO `{sp}`")
    sql(f"GRANT READ VOLUME, WRITE VOLUME ON VOLUME {CATALOG}.{SCHEMA}.documentos TO `{sp}`")
    for sala in (GENIE_SPACE_ID, GENIE_SPACE_ID_EN):
        w.api_client.do("PATCH", f"/api/2.0/permissions/genie/{sala}", body={
            "access_control_list": [{"service_principal_name": sp, "permission_level": "CAN_RUN"}]})
        print(f"  [OK] CAN_RUN no Genie {sala}")
