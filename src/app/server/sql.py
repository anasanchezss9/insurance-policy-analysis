import time
from typing import Any

from databricks.sdk.service.sql import Disposition, Format, StatementState

from .config import CATALOG, SCHEMA, WAREHOUSE_ID, get_workspace_client

_cache: dict[str, tuple[float, list[dict]]] = {}
CACHE_TTL = 300


def _convert(value: str | None, type_name: str) -> Any:
    if value is None:
        return None
    t = (type_name or "").upper()
    try:
        if t in ("INT", "BIGINT", "SMALLINT", "TINYINT", "LONG", "SHORT", "BYTE"):
            return int(value)
        if t in ("DOUBLE", "FLOAT", "DECIMAL"):
            return float(value)
        if t == "BOOLEAN":
            return value.lower() == "true"
    except ValueError:
        return value
    return value


def query(statement: str, cache: bool = True, timeout_s: int = 600) -> list[dict]:
    if cache and statement in _cache and time.time() - _cache[statement][0] < CACHE_TTL:
        return _cache[statement][1]
    w = get_workspace_client()
    resp = w.statement_execution.execute_statement(
        warehouse_id=WAREHOUSE_ID,
        statement=statement,
        catalog=CATALOG,
        schema=SCHEMA,
        wait_timeout="30s",
        disposition=Disposition.INLINE,
        format=Format.JSON_ARRAY,
    )
    t0 = time.time()
    while resp.status.state in (StatementState.PENDING, StatementState.RUNNING):
        if time.time() - t0 > timeout_s:
            w.statement_execution.cancel_execution(resp.statement_id)
            raise TimeoutError("Consulta excedeu o tempo limite")
        time.sleep(2)
        resp = w.statement_execution.get_statement(resp.statement_id)
    if resp.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(resp.status.error.message if resp.status.error else str(resp.status.state))
    if not resp.manifest or not resp.manifest.schema or not resp.manifest.schema.columns:
        return []
    cols = [(c.name, c.type_name.value if c.type_name else "") for c in resp.manifest.schema.columns]
    rows = []
    for r in (resp.result.data_array if resp.result and resp.result.data_array else []):
        rows.append({name: _convert(v, t) for (name, t), v in zip(cols, r)})
    if cache:
        _cache[statement] = (time.time(), rows)
    return rows


def clear_cache():
    _cache.clear()
