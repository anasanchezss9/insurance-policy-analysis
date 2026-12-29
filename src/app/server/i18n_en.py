"""English view of the Portuguese text stored in the tables.

The data (summaries, clause comparisons, findings, rule texts) was written in Portuguese by the LLM
steps of the pipeline. `textos_en` holds one English translation per distinct Portuguese text, generated
once (pipeline/07_traducao_en.py), so the app does not translate on each request. Values with no entry
pass through unchanged, and the PT mode never touches them.
"""

from .config import FQ
from .sql import query

_MAP: dict[str, str] | None = None


def _en_map() -> dict[str, str]:
    global _MAP
    if _MAP is None:
        try:
            _MAP = {r["texto_pt"]: r["texto_en"] for r in query(f"SELECT texto_pt, texto_en FROM {FQ}.textos_en")}
        except Exception:  # noqa: BLE001 - table missing: show the stored text rather than fail the page
            _MAP = {}
    return _MAP


def localize(obj, lang: str):
    """Returns a copy of rows/dicts/lists with the English text for EN mode. PT mode returns obj as is."""
    if lang != "en":
        return obj
    m = _en_map()

    def walk(x):
        if isinstance(x, str):
            return m.get(x.strip(), x)
        if isinstance(x, list):
            return [walk(i) for i in x]
        if isinstance(x, dict):
            return {k: walk(v) for k, v in x.items()}
        return x

    return walk(obj)
