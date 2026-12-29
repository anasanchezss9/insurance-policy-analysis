import json
import os
from urllib.parse import unquote

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from server import live
from server.agent import run_agent
from server.config import DATA_REFERENCIA, FQ, LLM_ENDPOINT, VOLUME_PATH, genie_space, get_workspace_client, get_workspace_host, norm_lang
from server.i18n_en import localize
from server.llm import chat_stream
from server.sql import clear_cache, query

app = FastAPI(title="BricksCare S.A. - Insurance Policy Analysis Agent")


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/refresh")
def refresh():
    clear_cache()
    return {"ok": True}


@app.get("/api/overview")
def overview(lang: str = "en"):
    docs = query(f"SELECT count(*) AS documentos, sum(paginas) AS paginas, count_if(tipo_documento='apolice') AS apolices, count_if(tipo_documento='boleto') AS boletos FROM {FQ}.documentos_campos")[0]
    achados = query(f"SELECT status, count(*) AS n FROM {FQ}.achados_compliance GROUP BY status")
    diffs = query(f"SELECT status, count(*) AS n FROM {FQ}.diferencas_renovacao GROUP BY status")
    alertas = query(f"SELECT apolice_id, ramo_seguro, nome_seguradora, data_vencimento, dias_para_vencer, alerta_vencimento, situacao FROM {FQ}.painel_apolices WHERE situacao <> 'Substituída' ORDER BY dias_para_vencer")
    return {"documentos": docs, "achados": achados, "diferencas": diffs, "alertas": alertas, "workspace": get_workspace_host(), "genie_space_id": genie_space(lang),
            "data_referencia": DATA_REFERENCIA.isoformat()}


@app.get("/api/documentos")
def documentos(lang: str = "en"):
    return localize(query(f"""
        SELECT c.arquivo, c.ramo_pasta AS ramo, c.tipo_documento, c.paginas, c.numero_apolice, c.seguradora, c.corretora,
               c.data_emissao, c.vigencia_inicio, c.vigencia_fim, c.premio_total, c.resumo_documento, t.tamanho_bytes
        FROM {FQ}.documentos_campos c JOIN {FQ}.documentos_texto t USING (arquivo)
        ORDER BY c.ramo_pasta, c.tipo_documento, c.arquivo"""), lang)


@app.get("/api/documentos/{arquivo}")
def documento(arquivo: str, lang: str = "en"):
    rows = query(f"SELECT to_json(d.extracao) AS extracao_raw, c.ramo_pasta, c.paginas FROM {FQ}.documentos_extraidos d JOIN {FQ}.documentos_campos c USING (arquivo) WHERE arquivo = :a".replace(":a", _lit(arquivo)))
    if not rows:
        raise HTTPException(404)
    r = rows[0]
    raw = json.loads(r["extracao_raw"])
    stats = query(f"""
        SELECT try_cast(e:type AS STRING) AS tipo, count(*) AS n
        FROM {FQ}.documentos_parseados LATERAL VIEW explode(try_cast(parsed:document:elements AS ARRAY<VARIANT>)) t AS e
        WHERE arquivo = {_lit(arquivo)} GROUP BY 1 ORDER BY 2 DESC""")
    amostra = query(f"SELECT substr(texto, 1, 6000) AS amostra FROM {FQ}.documentos_texto WHERE arquivo = {_lit(arquivo)}")[0]["amostra"]
    campos = json.loads(raw["result"]) if raw.get("result") else None
    return {"arquivo": arquivo, "ramo": r["ramo_pasta"], "paginas": r["paginas"], "campos": localize(campos, norm_lang(lang)),
            "elementos": stats, "amostra_texto": amostra}


@app.get("/api/pdf/{ramo}/{arquivo}")
def pdf(ramo: str, arquivo: str):
    if "/" in arquivo or ".." in arquivo or ramo not in ("frota", "cyber"):
        raise HTTPException(400)
    data = get_workspace_client().files.download(f"{VOLUME_PATH}/{ramo}/{arquivo}").contents.read()
    return Response(content=data, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{arquivo}"'})


@app.get("/api/apolices")
def apolices(lang: str = "en"):
    return localize(query(f"SELECT * FROM {FQ}.painel_apolices ORDER BY situacao DESC, dias_para_vencer"), norm_lang(lang))


@app.get("/api/achados")
def achados(lang: str = "en"):
    return localize(query(f"SELECT * FROM {FQ}.achados_compliance ORDER BY prioridade, apolice_id, norma"), norm_lang(lang))


@app.get("/api/normas")
def normas(lang: str = "en"):
    return localize(query(f"SELECT * FROM {FQ}.normas_seguros ORDER BY codigo"), norm_lang(lang))


@app.get("/api/comparacoes")
def comparacoes(lang: str = "en"):
    pares = query(f"SELECT * FROM {FQ}.comparacao_renovacao ORDER BY ramo DESC")
    diffs = query(f"SELECT * FROM {FQ}.diferencas_renovacao")
    resumos = query(f"SELECT DISTINCT apolice_atual, resumo_comparacao FROM {FQ}.diferencas_renovacao")
    latam = query(f"SELECT * FROM {FQ}.premios_cyber_latam ORDER BY pais")
    prazos = query(f"SELECT * FROM {FQ}.prazos_pagamento_latam ORDER BY pais")
    return localize({"pares": pares, "diferencas": diffs, "resumos": {r["apolice_atual"]: r["resumo_comparacao"] for r in resumos}, "latam": latam, "prazos_latam": prazos}, norm_lang(lang))


@app.get("/api/relatorios")
def relatorios():
    return query(f"SELECT ramo, apolice_anterior, apolice_atual, tipo_movimento, gerado_em, relatorio_markdown FROM {FQ}.relatorios_executivos ORDER BY ramo DESC")


@app.get("/api/relatorios/{apolice_atual}/stream")
def relatorio_stream(apolice_atual: str, lang: str = "en"):
    par = query(f"SELECT * FROM {FQ}.comparacao_renovacao WHERE apolice_atual = {_lit(apolice_atual)}")
    if not par:
        raise HTTPException(404)
    ach = query(f"SELECT norma, norma_titulo, status, evidencia, acao FROM {FQ}.achados_compliance WHERE apolice_id IN ({_lit(apolice_atual)}, {_lit(par[0]['apolice_anterior'])})")
    dif = query(f"SELECT categoria, item, status, anterior, atual, impacto, severidade FROM {FQ}.diferencas_renovacao WHERE apolice_atual = {_lit(apolice_atual)}")
    lang = norm_lang(lang)
    if lang == "en":
        prompt = (
            "Role: You are an expert Senior Risk, Insurance, and Compliance Specialist, acting exclusively as the Insurance Policy Validator for BricksCare S.A. "
            "Write in English, corporate tone, objective and advisory, in Markdown. Mandatory structure: "
            "'## 1. Executive Summary' (opinion: Approved / Approved with Reservations / Rejected + table of indicators), "
            "'## 2. Points of Attention / Non-Compliance' (table: Priority 🚨 Critical / ⚠️ Medium / ℹ️ Informative, Rule, Impact, Corrective action), "
            "'## 3. Detailed Analysis' (clauses and coverages, validation of amounts, term management with 🚨 for 90/60/30 days), "
            "'## 4. Draft Note to the Broker' (short email ready to send). Use ONLY the data below. The data is in Portuguese: translate the facts you report, keep policy numbers and insurer names. "
            f"Reference date: {DATA_REFERENCIA:%b %d, %Y}.\n\n"
            f"COMPARISON:\n{json.dumps(par[0], ensure_ascii=False, default=str)}\n\nFINDINGS:\n{json.dumps(ach, ensure_ascii=False, default=str)}\n\nDIFFERENCES:\n{json.dumps(dif, ensure_ascii=False, default=str)}"
        )
    else:
        prompt = (
            "Role: You are an expert Senior Risk, Insurance, and Compliance Specialist, acting exclusively as the Insurance Policy Validator for BricksCare S.A.. "
            "Escreva em português do Brasil, tom corporativo, objetivo e consultivo, em Markdown. Estrutura obrigatória: "
            "'## 1. Resumo Executivo' (parecer: Aprovado / Aprovado com Ressalvas / Reprovado + tabela de indicadores), "
            "'## 2. Pontos de Atenção / Não Conformidades' (tabela: Prioridade 🚨 Crítica / ⚠️ Média / ℹ️ Informativa, Norma, Impacto, Ação corretiva), "
            "'## 3. Análise Detalhada' (cláusulas e coberturas, validação de valores, gestão de vigência com 🚨 para 90/60/30 dias), "
            "'## 4. Minuta para a Corretora' (e-mail curto pronto para envio). Use SOMENTE os dados abaixo. "
            f"Data de referência: {DATA_REFERENCIA:%d/%m/%Y}.\n\n"
            f"COMPARAÇÃO:\n{json.dumps(par[0], ensure_ascii=False, default=str)}\n\nACHADOS:\n{json.dumps(ach, ensure_ascii=False, default=str)}\n\nDIFERENÇAS:\n{json.dumps(dif, ensure_ascii=False, default=str)}"
        )

    def gen():
        try:
            for piece in chat_stream(LLM_ENDPOINT, [{"role": "user", "content": prompt}], max_tokens=6000):
                yield f"data: {json.dumps({'t': piece})}\n\n"
        except Exception as e:  # noqa: BLE001
            yield f"data: {json.dumps({'erro': str(e)[:300]})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


class ChatRequest(BaseModel):
    messages: list[dict]


@app.post("/api/agente")
def agente(req: ChatRequest, lang: str = "en"):
    return run_agent([{"role": m["role"], "content": m["content"]} for m in req.messages if m.get("role") in ("user", "assistant")], lang=norm_lang(lang))


class GenieRequest(BaseModel):
    pergunta: str
    conversation_id: str | None = None


@app.post("/api/genie")
def genie(req: GenieRequest, lang: str = "en"):
    # EN mode uses the English Genie space (answers in English); PT mode keeps the Portuguese one
    space = genie_space(lang)
    w = get_workspace_client()
    if req.conversation_id:
        msg = w.genie.create_message_and_wait(space, req.conversation_id, req.pergunta)
    else:
        msg = w.genie.start_conversation_and_wait(space, req.pergunta)
    out = {"conversation_id": msg.conversation_id, "status": msg.status.value if msg.status else None, "texto": None, "sql": None, "descricao": None, "colunas": [], "linhas": []}
    for att in msg.attachments or []:
        if att.text and att.text.content:
            out["texto"] = att.text.content
        if att.query:
            out["sql"] = att.query.query
            out["descricao"] = att.query.description
            res = w.genie.get_message_attachment_query_result(space, msg.conversation_id, msg.id, att.attachment_id)
            sr = res.statement_response
            if sr and sr.manifest and sr.manifest.schema:
                out["colunas"] = [c.name for c in sr.manifest.schema.columns]
                out["linhas"] = (sr.result.data_array or [])[:200] if sr.result else []
    return out


@app.post("/api/ao-vivo")
async def ao_vivo(request: Request, lang: str = "en"):
    content = await request.body()
    if not content:
        raise HTTPException(400, "Empty file")
    if len(content) > 30 * 1024 * 1024:
        raise HTTPException(413, "File larger than 30 MB")
    filename = unquote(request.headers.get("x-filename", "documento.pdf"))
    return {"job_id": live.start_job(filename, content, norm_lang(lang))}


@app.get("/api/ao-vivo/{job_id}")
def ao_vivo_status(job_id: str):
    job = live.JOBS.get(job_id)
    if not job:
        raise HTTPException(404)
    return job


@app.get("/api/ao-vivo-exemplo/{ramo}/{arquivo}")
def ao_vivo_exemplo(ramo: str, arquivo: str, lang: str = "en"):
    if "/" in arquivo or ".." in arquivo or ramo not in ("frota", "cyber"):
        raise HTTPException(400)
    data = get_workspace_client().files.download(f"{VOLUME_PATH}/{ramo}/{arquivo}").contents.read()
    return {"job_id": live.start_job(arquivo, data, norm_lang(lang))}


def _lit(s: str) -> str:
    return "'" + str(s).replace("\\", "\\\\").replace("'", "\\'") + "'"


frontend_dir = os.path.join(os.path.dirname(__file__), "frontend", "dist")
if os.path.exists(frontend_dir):
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dir, "assets")), name="assets")

    @app.get("/{full_path:path}")
    def spa(full_path: str):
        f = os.path.join(frontend_dir, full_path)
        if full_path and os.path.isfile(f):
            return FileResponse(f)
        return FileResponse(os.path.join(frontend_dir, "index.html"), headers={"Cache-Control": "no-cache"})
