"""Cliente minimo OpenAI-compatible (chat completions) para Foundation Model APIs via httpx."""

import json
import os
from collections.abc import Iterator

import httpx

from .config import get_token, get_workspace_host


def _base_url() -> str:
    gateway_url = os.environ.get("AI_GATEWAY_URL")
    return gateway_url.rstrip("/") if gateway_url else f"{get_workspace_host()}/serving-endpoints"


def _headers() -> dict:
    return {"Authorization": f"Bearer {get_token()}", "Content-Type": "application/json"}


def chat(model: str, messages: list[dict], **kwargs) -> dict:
    body = {"model": model, "messages": messages, **kwargs}
    r = httpx.post(f"{_base_url()}/chat/completions", headers=_headers(), json=body, timeout=300)
    if r.status_code >= 400:
        raise RuntimeError(f"LLM {r.status_code}: {r.text[:500]}")
    return r.json()


def chat_stream(model: str, messages: list[dict], **kwargs) -> Iterator[str]:
    body = {"model": model, "messages": messages, "stream": True, **kwargs}
    with httpx.stream("POST", f"{_base_url()}/chat/completions", headers=_headers(), json=body, timeout=300) as r:
        if r.status_code >= 400:
            r.read()
            raise RuntimeError(f"LLM {r.status_code}: {r.text[:500]}")
        for line in r.iter_lines():
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                chunk = json.loads(data)
            except json.JSONDecodeError:
                continue
            for ch in chunk.get("choices") or []:
                delta = (ch.get("delta") or {}).get("content")
                if isinstance(delta, list):
                    delta = "".join(p.get("text", "") for p in delta if isinstance(p, dict))
                if delta:
                    yield delta
