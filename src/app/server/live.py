"""Live processing of a new PDF: Volume -> ai_parse_document -> ai_query -> rules."""

import io
import json
import re
import threading
import time
import uuid
from datetime import datetime

from .config import DATA_REFERENCIA, EXTRACTION_ENDPOINT, FQ, VOLUME_PATH, get_workspace_client
from .sql import query

EXTRACTION_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "extracao_seguro",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "tipo_documento": {"type": "string"},
                "ramo": {"type": "string"},
                "numero_apolice": {"type": ["string", "null"]},
                "apolice_anterior": {"type": ["string", "null"]},
                "seguradora": {"type": ["string", "null"]},
                "corretora": {"type": ["string", "null"]},
                "segurado": {"type": ["string", "null"]},
                "data_emissao": {"type": ["string", "null"]},
                "vigencia_inicio": {"type": ["string", "null"]},
                "vigencia_fim": {"type": ["string", "null"]},
                "premio_liquido": {"type": ["number", "null"]},
                "premio_total": {"type": ["number", "null"]},
                "limite_maximo_garantia": {"type": ["number", "null"]},
                "parcelas": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "numero": {"type": ["integer", "null"]},
                            "vencimento": {"type": ["string", "null"]},
                            "valor": {"type": ["number", "null"]},
                        },
                        "required": ["numero", "vencimento", "valor"],
                        "additionalProperties": False,
                    },
                },
                "coberturas": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {"nome": {"type": "string"}, "limite": {"type": ["string", "null"]}},
                        "required": ["nome", "limite"],
                        "additionalProperties": False,
                    },
                },
                "observacoes_relevantes": {"type": "array", "items": {"type": "string"}},
                "resumo_documento": {"type": "string"},
            },
            "required": ["tipo_documento", "ramo", "numero_apolice", "apolice_anterior", "seguradora", "corretora",
                         "segurado", "data_emissao", "vigencia_inicio", "vigencia_fim", "premio_liquido", "premio_total",
                         "limite_maximo_garantia", "parcelas", "coberturas", "observacoes_relevantes", "resumo_documento"],
            "additionalProperties": False,
        },
    },
}

PROMPTS = {
    "pt": (
        "Voce e um analista senior de seguros corporativos de uma empresa segurada. Leia o documento e extraia os campos pedidos. "
        "Datas YYYY-MM-DD; valores numericos sem separador de milhar com ponto decimal; null quando nao existir. Nao invente. "
        "tipo_documento: apolice | boleto | email | certificado | proposta | condicoes_gerais. "
        "Liste todas as parcelas/boletos com vencimento e valor. Em observacoes_relevantes e resumo_documento, escreva em portugues cite fatos importantes para auditoria."
    ),
    "en": (
        "You are a senior corporate insurance analyst at an insured company. Read the document and extract the requested fields. "
        "Dates YYYY-MM-DD; numeric amounts without thousands separators and with a dot as decimal point; null when absent. Do not invent. "
        "tipo_documento: apolice | boleto | email | certificado | proposta | condicoes_gerais (keep these values as they are). "
        "List every installment/invoice with due date and amount. In observacoes_relevantes and resumo_documento, write in English and cite facts that matter for audit. "
        "The document is in Portuguese: keep names of insurers, brokers, and policy numbers as they appear."
    ),
}

STEP_TITLES = {
    "en": {
        "upload": "Upload to the Unity Catalog Volume",
        "parse": "ai_parse_document (OCR + layout + tables)",
        "extract": "ai_query: structured extraction (JSON Schema)",
        "rules": "Compliance guide rules + comparison with the base",
    },
    "pt": {
        "upload": "Upload no Unity Catalog Volume",
        "parse": "ai_parse_document (OCR + layout + tabelas)",
        "extract": "ai_query: extração estruturada (JSON Schema)",
        "rules": "Regras do Guia de Normas + comparação com a base",
    },
}

JOBS: dict[str, dict] = {}


def _sql_str(s: str) -> str:
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _step(job: dict, key: str, status: str, detail: str = "", data=None):
    for s in job["steps"]:
        if s["key"] == key:
            s["status"] = status
            if detail:
                s["detail"] = detail
            if data is not None:
                s["data"] = data
            if status == "running":
                s["t0"] = time.time()
            if status in ("done", "error") and s.get("t0"):
                s["duracao_s"] = round(time.time() - s["t0"], 1)


def start_job(filename: str, content: bytes, lang: str = "en") -> str:
    job_id = uuid.uuid4().hex[:10]
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", filename)
    titles = STEP_TITLES.get(lang, STEP_TITLES["en"])
    JOBS[job_id] = {
        "id": job_id,
        "arquivo": safe,
        "status": "running",
        "steps": [{"key": k, "titulo": titles[k], "status": "pending"} for k in ("upload", "parse", "extract", "rules")],
    }
    threading.Thread(target=_run, args=(job_id, safe, content, lang), daemon=True).start()
    return job_id


def _run(job_id: str, filename: str, content: bytes, lang: str = "en"):
    job = JOBS[job_id]
    tmp_table = f"{FQ}.tmp_ao_vivo_{job_id}"
    try:
        w = get_workspace_client()
        path = f"{VOLUME_PATH}/ao_vivo/{job_id}_{filename}"
        _step(job, "upload", "running")
        w.files.upload(path, io.BytesIO(content), overwrite=True)
        _step(job, "upload", "done", f"{path} ({len(content) / 1024:.0f} KB)")

        _step(job, "parse", "running")
        query(f"""
            CREATE OR REPLACE TABLE {tmp_table} AS
            WITH p AS (
              SELECT ai_parse_document(content, map('version', '2.0')) AS parsed
              FROM READ_FILES({_sql_str(path)}, format => 'binaryFile')
            )
            SELECT size(try_cast(parsed:document:pages AS ARRAY<VARIANT>)) AS paginas,
                   size(try_cast(parsed:document:elements AS ARRAY<VARIANT>)) AS elementos,
                   size(filter(try_cast(parsed:document:elements AS ARRAY<VARIANT>), e -> try_cast(e:type AS STRING) = 'table')) AS tabelas,
                   concat_ws('\\n', transform(try_cast(parsed:document:elements AS ARRAY<VARIANT>), e -> coalesce(try_cast(e:content AS STRING), ''))) AS texto
            FROM p""", cache=False)
        info = query(f"SELECT paginas, elementos, tabelas, length(texto) AS caracteres, substr(texto, 1, 1500) AS amostra FROM {tmp_table}", cache=False)[0]
        if lang == "en":
            _step(job, "parse", "done", f"{info['paginas']} page(s), {info['elementos']} elements, {info['tabelas']} table(s), {info['caracteres']} characters", info)
        else:
            _step(job, "parse", "done", f"{info['paginas']} página(s), {info['elementos']} elementos, {info['tabelas']} tabela(s), {info['caracteres']} caracteres", info)

        _step(job, "extract", "running")
        rows = query(f"""
            SELECT ai_query({_sql_str(EXTRACTION_ENDPOINT)},
                            concat({_sql_str(PROMPTS.get(lang, PROMPTS["en"]))}, '\\n\\nARQUIVO: ', {_sql_str(filename)}, '\\n\\nDOCUMENTO:\\n', substr(texto, 1, 240000)),
                            responseFormat => {_sql_str(json.dumps(EXTRACTION_SCHEMA))}) AS r
            FROM {tmp_table}""", cache=False)
        campos = json.loads(rows[0]["r"])
        _step(job, "extract", "done", f"{campos.get('tipo_documento')} · {campos.get('seguradora') or '-'}", campos)

        _step(job, "rules", "running")
        achados = _avaliar(campos, lang)
        n_attn = sum(1 for a in achados if a["status"] != "Conforme")
        _step(job, "rules", "done", f"{n_attn} point(s) of attention" if lang == "en" else f"{n_attn} ponto(s) de atenção", achados)
        job["status"] = "done"
    except Exception as e:  # noqa: BLE001
        for s in job["steps"]:
            if s["status"] == "running":
                _step(job, s["key"], "error", str(e)[:400])
        job["status"] = "error"
        job["erro"] = str(e)[:400]
    finally:
        try:
            query(f"DROP TABLE IF EXISTS {tmp_table}", cache=False)
        except Exception:  # noqa: BLE001
            pass


def _d(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d").date() if s else None
    except ValueError:
        return None


def _avaliar(c: dict, lang: str = "en") -> list[dict]:
    en = lang == "en"

    def T(e: str, p: str) -> str:
        return e if en else p

    out = []
    emissao, ini, fim = _d(c.get("data_emissao")), _d(c.get("vigencia_inicio")), _d(c.get("vigencia_fim"))
    parcelas = c.get("parcelas") or []
    venc1 = _d(parcelas[0].get("vencimento")) if parcelas else None
    if emissao and venc1:
        dias = (venc1 - emissao).days
        out.append({"norma": "N01", "titulo": T("Minimum payment term", "Prazo mínimo de pagamento"), "status": "Não conforme" if dias < 60 else "Conforme",
                    "evidencia": T(f"1st due date {venc1:%b %d, %Y}, {dias} days after issue ({emissao:%b %d, %Y}). Minimum: 60 days.",
                                   f"1º vencimento {venc1:%d/%m/%Y}, {dias} dias após a emissão ({emissao:%d/%m/%Y}). Mínimo: 60 dias.")})
    if emissao and ini:
        dias = (emissao - ini).days
        out.append({"norma": "N03", "titulo": T("Timely issuance", "Emissão tempestiva"), "status": "Atenção" if dias > 0 else "Conforme",
                    "evidencia": (T(f"Issued {dias} day(s) after the start of the term ({ini:%b %d, %Y}).", f"Emitida {dias} dia(s) após o início de vigência ({ini:%d/%m/%Y}).")
                                  if dias > 0 else T("Issued before the start of the term.", "Emitida antes do início de vigência."))})
    if fim:
        dias = (fim - DATA_REFERENCIA).days
        st = "Crítico" if dias <= 30 else "Atenção" if dias <= 90 else "Conforme"
        if en:
            ev = f"Term ends {fim:%b %d, %Y}: " + (f"expired {-dias} days ago." if dias < 0 else f"{dias} days left.")
        else:
            ev = f"Vigência até {fim:%d/%m/%Y}: " + (f"vencida há {-dias} dias." if dias < 0 else f"faltam {dias} dias.")
        out.append({"norma": "N07", "titulo": T("Term management", "Gestão de vigência"), "status": st, "evidencia": ev})
    parceiros = query(f"SELECT tipo, padrao_busca, status FROM {FQ}.parceiros_homologados")
    for tipo, campo in (("Seguradora", "seguradora"), ("Corretora", "corretora")):
        nome = (c.get(campo) or "").lower()
        if not nome:
            continue
        ok = next((p for p in parceiros if p["tipo"] == tipo and p["padrao_busca"] in nome), None)
        label = T("Insurer" if tipo == "Seguradora" else "Broker", tipo)
        if ok:
            ev = T(f"{c.get(campo)}: approved.", f"{c.get(campo)}: {ok['status']}.")
        else:
            ev = T(f"{c.get(campo)}: not on the approved list.", f"{c.get(campo)}: não consta na lista homologada.")
        out.append({"norma": "N06", "titulo": T(f"Approved {label.lower()}", f"{tipo} homologada"), "status": "Conforme" if ok else "Não conforme", "evidencia": ev})
    num = re.sub(r"\D", "", c.get("numero_apolice") or "").lstrip("0")
    if num:
        m = re.search(r"(\d{8,13})", c.get("numero_apolice") or "")
        key = (m.group(1).lstrip("0") if m else num)
        base = query(f"SELECT apolice_id, primeiro_vencimento, premio_total FROM {FQ}.apolices WHERE apolice_id = {_sql_str(key)}", cache=False)
        if base and c.get("tipo_documento") == "boleto" and venc1:
            prev = base[0]
            igual = str(venc1) == str(prev["primeiro_vencimento"])
            out.append({"norma": "N08", "titulo": T("Invoice match", "Aderência do boleto"), "status": "Conforme" if igual else "Atenção",
                        "evidencia": T(f"Invoice due {venc1:%b %d, %Y}; policy {key} expects {prev['primeiro_vencimento']}.",
                                       f"Boleto vence {venc1:%d/%m/%Y}; apólice {key} prevê {prev['primeiro_vencimento']}.")})
        elif base:
            out.append({"norma": "INFO", "titulo": T("Policy already in the base", "Apólice já existe na base"), "status": "Atenção",
                        "evidencia": T(f"Policy {key} is already registered: possible duplicate or reissue.", f"Apólice {key} já cadastrada: possível duplicidade ou reemissão.")})
    elif c.get("tipo_documento") == "boleto" and venc1 and parcelas[0].get("valor"):
        valor = float(parcelas[0]["valor"])
        cand = query(f"""
            SELECT p.apolice_id, p.parcela, p.vencimento, p.valor, a.seguradora
            FROM {FQ}.parcelas p JOIN {FQ}.apolices a USING (apolice_id)
            WHERE p.origem = 'apolice' AND abs(p.valor - {valor}) <= 0.01
            ORDER BY abs(datediff(p.vencimento, DATE'{venc1}'))""", cache=False)
        if cand:
            p = cand[0]
            igual = str(p["vencimento"]) == str(venc1)
            due_base = _d(str(p["vencimento"])[:10])
            if en:
                ev = (f"Invoice without a policy number; matched by amount {_brl(valor)} as installment {p['parcela']} of policy {p['apolice_id']} ({p['seguradora']}). "
                      f"Invoice due {venc1:%b %d, %Y}; policy expects {due_base:%b %d, %Y}."
                      + ("" if igual else " Confirm the formal extension (endorsement) before paying."))
            else:
                ev = (f"Boleto sem nº de apólice; identificado pelo valor {_brl(valor)} como a {p['parcela']}ª parcela da apólice {p['apolice_id']} ({p['seguradora']}). "
                      f"Boleto vence {venc1:%d/%m/%Y}; apólice prevê {due_base:%d/%m/%Y}."
                      + ("" if igual else " Confirmar prorrogação formal (endosso) antes de pagar."))
            out.append({"norma": "N08", "titulo": T("Invoice match", "Aderência do boleto"), "status": "Conforme" if igual else "Atenção", "evidencia": ev})
        else:
            out.append({"norma": "N08", "titulo": T("Invoice match", "Aderência do boleto"), "status": "Atenção",
                        "evidencia": T(f"No policy installment in the base with amount {_brl(valor)}: invoice without a matching contract.",
                                       f"Nenhuma parcela de apólice na base com valor {_brl(valor)}: boleto sem contrato correspondente.")})
    return out


def _brl(v: float) -> str:
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
