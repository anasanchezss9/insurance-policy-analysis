import json
import os
import subprocess
import time
from datetime import date
from functools import lru_cache

from databricks.sdk import WorkspaceClient

IS_DATABRICKS_APP = bool(os.environ.get("DATABRICKS_APP_NAME"))

CATALOG = os.environ.get("CATALOG", "field_toolbox_catalog")
SCHEMA = os.environ.get("SCHEMA", "analise_apolices")
FQ = f"{CATALOG}.{SCHEMA}"
VOLUME_PATH = f"/Volumes/{CATALOG}/{SCHEMA}/documentos"
WAREHOUSE_ID = os.environ.get("WAREHOUSE_ID", "9fc569e6e984dcde")
# Genie space in Portuguese (PT mode) and its English twin (EN mode): same tables, English instructions
GENIE_SPACE_ID = os.environ.get("GENIE_SPACE_ID", "01f1df973d311ea38e7b5f7fd78eab03")
GENIE_SPACE_ID_EN = os.environ.get("GENIE_SPACE_ID_EN", "01f203abc5b410b094db6f3d6d09479c")
LLM_ENDPOINT = os.environ.get("LLM_ENDPOINT", "databricks-claude-sonnet-5-5")
EXTRACTION_ENDPOINT = os.environ.get("EXTRACTION_ENDPOINT", "databricks-gpt-5-5")
# "Hoje" das regras de vigência; tem de ser o mesmo DATA_REFERENCIA usado no pipeline
DATA_REFERENCIA = date.fromisoformat(os.environ.get("DATA_REFERENCIA", "2026-11-06"))


_local_client: tuple[float, WorkspaceClient] | None = None


@lru_cache
def _app_client() -> WorkspaceClient:
    return WorkspaceClient()


def get_workspace_client() -> WorkspaceClient:
    global _local_client
    if IS_DATABRICKS_APP:
        return _app_client()
    # Local CLI OAuth tokens expire after ~1h
    if _local_client and time.time() - _local_client[0] < 30 * 60:
        return _local_client[1]
    profile = os.environ.get("DATABRICKS_PROFILE", "field-toolbox")
    out = json.loads(subprocess.check_output(["databricks", "auth", "token", "-p", profile]))
    host = json.loads(subprocess.check_output(["databricks", "auth", "describe", "-p", profile, "-o", "json"]))["details"]["host"]
    _local_client = (time.time(), WorkspaceClient(host=host, token=out["access_token"], auth_type="pat"))
    return _local_client[1]


def get_workspace_host() -> str:
    host = get_workspace_client().config.host or ""
    if host and not host.startswith("http"):
        host = f"https://{host}"
    return host.rstrip("/")


def get_token() -> str:
    headers = get_workspace_client().config.authenticate()
    return headers.get("Authorization", "").replace("Bearer ", "")


def norm_lang(lang: str | None) -> str:
    """'en' (default) or 'pt'; anything else falls back to English."""
    return "pt" if (lang or "").lower() == "pt" else "en"


def genie_space(lang: str | None) -> str:
    return GENIE_SPACE_ID if norm_lang(lang) == "pt" else GENIE_SPACE_ID_EN
