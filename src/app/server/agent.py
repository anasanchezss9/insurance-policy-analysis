import json
import re
import time
import unicodedata

from .config import DATA_REFERENCIA, FQ, LLM_ENDPOINT
from .llm import chat
from .sql import query

_TABELAS = f"""Tools:
- consultar_dados: read-only SQL (Databricks SQL) over the tables of schema {FQ}:
  painel_apolices(nome_seguradora, ramo_seguro, apolice_id, corretora, data_inicio, data_vencimento, dias_para_vencer, situacao, substituida_por, alerta_vencimento, valor_premio_liquido, valor_premio_total, limite_cobertura, status_compliance, resumo_riscos)
  apolices(apolice_id, ramo, seguradora, corretora, data_emissao, vigencia_inicio, vigencia_fim, dias_para_vencer, situacao, premio_liquido, iof, premio_total, limite_maximo_garantia, franquia_principal, qtd_parcelas, primeiro_vencimento, prazo_pagamento_dias, arquivo)
  achados_compliance(apolice_id, ramo, norma, norma_titulo, status, evidencia, acao, arquivo, prioridade)
  comparacao_renovacao(ramo, tipo_movimento, apolice_anterior, apolice_atual, anterior_premio_liquido, atual_premio_liquido, var_premio_liquido_pct, anterior_lmg, atual_lmg, var_lmg_pct, anterior_corretora, atual_corretora, anterior_parcelas, atual_parcelas, anterior_prazo_pagamento, atual_prazo_pagamento)
  diferencas_renovacao(ramo, apolice_anterior, apolice_atual, categoria, item, status, anterior, atual, impacto, severidade)
  parcelas(apolice_id, origem, arquivo, data_documento, parcela, vencimento, valor)
  normas_seguros(codigo, norma, descricao, parametro, severidade_padrao, fonte)
  premios_cyber_latam(pais, lmg_usd, premio_liquido_2024_2025_usd, premio_liquido_2025_2026_usd)
  prazos_pagamento_latam(pais, prazo_dias, observacao)
- buscar_nos_documentos: literal text search over the full text of the PDFs (policies, invoices, emails, general conditions).
- listar_documentos: lists the available documents.
"""

SYSTEM_PROMPT_PT = f"""Você é o Agente de Análise de Apólices da BricksCare S.A. (empresa fictícia; área de Seguros Corporativos, que confere as próprias apólices),
um especialista sênior em seguros corporativos, compliance e auditoria. Tom corporativo, objetivo e consultivo, em português do Brasil.

{_TABELAS}
Regras: sempre fundamente a resposta em dados das ferramentas; cite apólice/arquivo de origem; não invente valores.
Quando apontar não conformidade, cite a norma (N01..N08) e sugira a ação. Use tabelas Markdown quando ajudar.
Data de referência (use como "hoje"): {DATA_REFERENCIA:%d/%m/%Y}."""

SYSTEM_PROMPT_EN = f"""You are the Insurance Policy Analysis Agent of BricksCare S.A. (a fictional company; corporate insurance team that audits its own policies),
a senior expert in corporate insurance, compliance, and audit. Corporate, objective, and advisory tone. Answer in English.
Policy data and document text are in Portuguese; translate the facts you report, keep names of insurers, brokers, and policy numbers as they appear.

{_TABELAS}
Rules: always base the answer on the tool data; cite the policy and source file; do not invent figures.
When you flag non-compliance, cite the rule (N01..N08) and suggest the corrective action. Use Markdown tables when they help.
Reference date (use as "today"): {DATA_REFERENCIA:%b %d, %Y}."""

SYSTEM_PROMPTS = {"en": SYSTEM_PROMPT_EN, "pt": SYSTEM_PROMPT_PT}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "consultar_dados",
            "description": "Executa uma consulta SQL SELECT nas tabelas de apólices/compliance e retorna até 50 linhas.",
            "parameters": {
                "type": "object",
                "properties": {"sql": {"type": "string", "description": "Consulta SELECT usando nomes de tabela sem prefixo"}},
                "required": ["sql"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_nos_documentos",
            "description": "Busca um termo no texto integral dos documentos e retorna trechos ao redor das ocorrências.",
            "parameters": {
                "type": "object",
                "properties": {
                    "termo": {"type": "string", "description": "Palavra ou expressão a buscar (ex.: 'Período de Restauração')"},
                    "arquivo_contem": {"type": "string", "description": "Filtro opcional pelo nome do arquivo (ex.: 'cyber_apolice_2025')"},
                },
                "required": ["termo"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "listar_documentos",
            "description": "Lista os documentos disponíveis com tipo, ramo e resumo.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]

_textos: dict[str, str] = {}


def _norm(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def _load_textos() -> dict[str, str]:
    if not _textos:
        for r in query(f"SELECT arquivo, texto FROM {FQ}.documentos_texto"):
            _textos[r["arquivo"]] = re.sub(r"<[^>]+>", " ", r["texto"] or "")
    return _textos


def consultar_dados(sql: str) -> dict:
    s = sql.strip().rstrip(";")
    if not re.match(r"(?is)^\s*(select|with)\b", s) or re.search(r"(?i)\b(insert|update|delete|drop|alter|create|merge|grant)\b", s):
        return {"erro": "Somente consultas SELECT são permitidas."}
    if not re.search(r"(?i)\blimit\s+\d+", s):
        s = f"{s}\nLIMIT 50"
    try:
        rows = query(s, cache=False)
        return {"linhas": rows[:50], "total": len(rows)}
    except Exception as e:  # noqa: BLE001
        return {"erro": str(e)[:500]}


def buscar_nos_documentos(termo: str, arquivo_contem: str | None = None) -> dict:
    alvo = _norm(termo)
    resultados = []
    for arquivo, texto in _load_textos().items():
        if arquivo_contem and _norm(arquivo_contem) not in _norm(arquivo):
            continue
        tnorm = _norm(texto)
        start = 0
        hits = 0
        while hits < 3:
            i = tnorm.find(alvo, start)
            if i < 0:
                break
            trecho = re.sub(r"\s+", " ", texto[max(0, i - 400): i + 700]).strip()
            resultados.append({"arquivo": arquivo, "trecho": trecho})
            start = i + len(alvo)
            hits += 1
    return {"ocorrencias": resultados[:8], "total_documentos": len({r["arquivo"] for r in resultados})}


def listar_documentos() -> dict:
    return {"documentos": query(
        f"SELECT arquivo, ramo_pasta AS ramo, tipo_documento, paginas, numero_apolice, resumo_documento FROM {FQ}.documentos_campos ORDER BY arquivo"
    )}


FUNCS = {"consultar_dados": consultar_dados, "buscar_nos_documentos": buscar_nos_documentos, "listar_documentos": listar_documentos}


def _text(content) -> str:
    if isinstance(content, list):
        return "".join(p.get("text", "") for p in content if isinstance(p, dict))
    return content or ""


def run_agent(messages: list[dict], max_steps: int = 8, lang: str = "en") -> dict:
    convo = [{"role": "system", "content": SYSTEM_PROMPTS.get(lang, SYSTEM_PROMPT_EN)}] + messages
    trace = []
    for _ in range(max_steps):
        resp = chat(LLM_ENDPOINT, convo, tools=TOOLS, max_tokens=4000)
        msg = resp["choices"][0]["message"]
        tool_calls = msg.get("tool_calls") or []
        if not tool_calls:
            return {"resposta": _text(msg.get("content")), "trace": trace}
        convo.append({
            "role": "assistant",
            "content": _text(msg.get("content")),
            "tool_calls": [{"id": tc["id"], "type": "function", "function": {"name": tc["function"]["name"], "arguments": tc["function"].get("arguments") or "{}"}} for tc in tool_calls],
        })
        for tc in tool_calls:
            t0 = time.time()
            name = tc["function"]["name"]
            try:
                args = json.loads(tc["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            fn = FUNCS.get(name)
            result = fn(**args) if fn else {"erro": "ferramenta desconhecida"}
            payload = json.dumps(result, ensure_ascii=False, default=str)
            trace.append({
                "ferramenta": name,
                "argumentos": args,
                "resumo": _resumo(result),
                "duracao_s": round(time.time() - t0, 1),
            })
            convo.append({"role": "tool", "tool_call_id": tc["id"], "content": payload[:30000]})
    msg_limit = "I could not finish the analysis within the step limit." if lang == "en" else "Não consegui concluir a análise no número máximo de passos."
    return {"resposta": msg_limit, "trace": trace}


def _resumo(result: dict) -> str:
    if "erro" in result:
        return f"error: {result['erro'][:120]}"
    if "linhas" in result:
        return f"{result['total']} row(s) returned"
    if "ocorrencias" in result:
        return f"{len(result['ocorrencias'])} excerpt(s) in {result['total_documentos']} document(s)"
    if "documentos" in result:
        return f"{len(result['documentos'])} document(s)"
    return ""
