import { useEffect, useRef, useState } from 'react'
import { CheckCircle2, Circle, FileUp, Loader2, XCircle } from 'lucide-react'
import { get, withLang } from '../api'
import { brl, dt, useI18n } from '../i18n'
import { Badge, BehindTheScenes, Card, PageHeader } from '../components/ui'

type Step = { key: string; titulo: string; status: 'pending' | 'running' | 'done' | 'error'; detail?: string; data?: any; duracao_s?: number }
type Job = { id: string; arquivo: string; status: string; steps: Step[]; erro?: string }

const CODE = `-- Run by the app on every upload (Serverless SQL Warehouse)
CREATE OR REPLACE TABLE tmp_ao_vivo AS
SELECT ai_parse_document(content, map('version','2.0')) AS parsed
FROM READ_FILES('/Volumes/.../documentos/ao_vivo/<file>.pdf', format => 'binaryFile');

SELECT ai_query('databricks-gpt-5-5', concat(<prompt>, texto),
                responseFormat => <policy JSON Schema>) FROM tmp_ao_vivo;

-- In production: a scheduled Job (or one triggered by file arrival)
-- processes the whole Drive and writes to Delta + sends email alerts.`

export default function AoVivo() {
  const { t } = useI18n()
  const EXEMPLOS = [
    { ramo: 'frota', arquivo: 'frota_boleto_vega_venc_2025-11-10_escaneado.pdf', label: t('Scanned invoice (image, no text)', 'Boleto escaneado (imagem, sem texto)') },
    { ramo: 'frota', arquivo: 'frota_apolice_30081514_lumen.pdf', label: t('Fleet policy Meridiano / Lumen', 'Apólice de Frota Meridiano / Lumen') },
    { ramo: 'cyber', arquivo: 'cyber_certificado_2025-2026_br_latam.pdf', label: t('Cyber certificate BR + LATAM', 'Certificado Cyber BR + LATAM') },
  ]
  const [job, setJob] = useState<Job | null>(null)
  const [drag, setDrag] = useState(false)
  const timer = useRef<number | null>(null)
  const t0 = useRef<number>(0)
  const [elapsed, setElapsed] = useState(0)

  useEffect(() => () => { if (timer.current) window.clearInterval(timer.current) }, [])

  function poll(id: string) {
    t0.current = Date.now()
    if (timer.current) window.clearInterval(timer.current)
    timer.current = window.setInterval(async () => {
      setElapsed(Math.round((Date.now() - t0.current) / 1000))
      const j = await get<Job>(`/api/ao-vivo/${id}`)
      setJob(j)
      if (j.status !== 'running' && timer.current) window.clearInterval(timer.current)
    }, 1500)
  }

  async function upload(file: File) {
    setJob(null)
    const r = await fetch(withLang('/api/ao-vivo'), { method: 'POST', headers: { 'X-Filename': encodeURIComponent(file.name), 'Content-Type': 'application/pdf' }, body: file })
    const { job_id } = await r.json()
    poll(job_id)
  }

  async function exemplo(ramo: string, arquivo: string) {
    setJob(null)
    const { job_id } = await get<{ job_id: string }>(`/api/ao-vivo-exemplo/${ramo}/${encodeURIComponent(arquivo)}`)
    poll(job_id)
  }

  const extract = job?.steps.find((s) => s.key === 'extract')?.data
  const rules: any[] = job?.steps.find((s) => s.key === 'rules')?.data ?? []
  const running = job?.status === 'running'

  return (
    <div className="space-y-6">
      <PageHeader eyebrow={t('Step 2 · Extraction', 'Etapa 2 · Extração')} title={t('Process a document now', 'Processe um documento agora')}
        subtitle={t(
          'Drop any policy or invoice PDF (scanned included). The app writes it to the Volume, reads it with ai_parse_document, extracts the fields with ai_query, and applies the compliance guide, live.',
          'Arraste qualquer apólice ou boleto em PDF (inclusive escaneado). O app grava no Volume, lê com ai_parse_document, extrai os campos com ai_query e aplica o Guia de Normas, ao vivo.',
        )} />

      <div data-tour="ao-vivo" className="grid grid-cols-[1fr_380px] gap-6">
        <label
          onDragOver={(e) => { e.preventDefault(); setDrag(true) }}
          onDragLeave={() => setDrag(false)}
          onDrop={(e) => { e.preventDefault(); setDrag(false); const f = e.dataTransfer.files[0]; if (f) upload(f) }}
          className={`rounded-2xl border-2 border-dashed p-10 flex flex-col items-center justify-center text-center cursor-pointer transition ${drag ? 'border-brand-500 bg-brand-50' : 'border-terra-200 bg-white hover:border-brand-400'}`}
        >
          <FileUp size={40} className="text-brand-500" />
          <div className="font-semibold mt-3">{t('Drop a PDF here or click to choose', 'Arraste um PDF aqui ou clique para escolher')}</div>
          <div className="text-sm text-terra-500 mt-1">{t('Policy, invoice, endorsement, or certificate · up to 30 MB', 'Apólice, boleto, endosso ou certificado · até 30 MB')}</div>
          <input type="file" accept="application/pdf" className="hidden" onChange={(e) => { const f = e.target.files?.[0]; if (f) upload(f) }} disabled={running} />
        </label>
        <Card className="p-5">
          <div className="font-semibold mb-3">{t('Or use one of the sample documents', 'Ou use um dos documentos de exemplo')}</div>
          <div className="space-y-2">
            {EXEMPLOS.map((e) => (
              <button key={e.arquivo} disabled={running} onClick={() => exemplo(e.ramo, e.arquivo)} className="w-full text-left px-4 py-3 rounded-xl border border-terra-200 hover:border-brand-400 hover:bg-brand-50 disabled:opacity-50 text-sm">
                <div className="font-medium">{e.label}</div>
                <div className="text-xs text-terra-500 truncate">{e.arquivo}</div>
              </button>
            ))}
          </div>
        </Card>
      </div>

      {job && (
        <div className="grid grid-cols-[380px_1fr] gap-6 fade-in">
          <Card className="p-5">
            <div className="flex items-center justify-between mb-4">
              <div className="font-semibold truncate">{job.arquivo}</div>
              <span className="text-xs text-terra-500 tabular-nums">{elapsed}s</span>
            </div>
            <ol className="space-y-4">
              {job.steps.map((s) => (
                <li key={s.key} className="flex gap-3">
                  <div className="mt-0.5">
                    {s.status === 'done' && <CheckCircle2 size={20} className="text-emerald-600" />}
                    {s.status === 'running' && <Loader2 size={20} className="text-brand-500 animate-spin" />}
                    {s.status === 'pending' && <Circle size={20} className="text-terra-200" />}
                    {s.status === 'error' && <XCircle size={20} className="text-red-600" />}
                  </div>
                  <div className="min-w-0">
                    <div className={`text-sm font-medium ${s.status === 'pending' ? 'text-terra-500' : ''}`}>{s.titulo}</div>
                    {s.detail && <div className="text-xs text-terra-500 break-words">{s.detail}</div>}
                    {s.duracao_s != null && <div className="text-[11px] text-terra-500">{s.duracao_s}s</div>}
                  </div>
                </li>
              ))}
            </ol>
          </Card>

          <div className="space-y-4">
            {extract && (
              <Card className="p-5 fade-in">
                <div className="flex items-center gap-2 mb-3"><Badge tone="Alterada">{extract.tipo_documento}</Badge><span className="font-semibold">{extract.seguradora}</span></div>
                <div className="text-sm text-terra-700 mb-4">{extract.resumo_documento}</div>
                <div className="grid grid-cols-3 gap-3 text-sm">
                  <KV k={t('Document no.', 'Nº documento')} v={extract.numero_apolice} />
                  <KV k={t('Broker', 'Corretora')} v={extract.corretora} />
                  <KV k={t('Issued', 'Emissão')} v={dt(extract.data_emissao)} />
                  <KV k={t('Term', 'Vigência')} v={extract.vigencia_inicio ? `${dt(extract.vigencia_inicio)} → ${dt(extract.vigencia_fim)}` : '—'} />
                  <KV k={t('Total premium', 'Prêmio total')} v={brl(extract.premio_total)} />
                  <KV k={t('Due dates', 'Vencimentos')} v={(extract.parcelas ?? []).map((p: any) => `${dt(p.vencimento)} (${brl(p.valor)})`).join(' · ') || '—'} />
                </div>
              </Card>
            )}
            {rules.length > 0 && (
              <Card className="p-5 fade-in">
                <div className="font-semibold mb-3">{t('Automatic validation', 'Validação automática')}</div>
                <div className="space-y-2">
                  {rules.map((r, i) => (
                    <div key={i} className="flex gap-3 items-start text-sm border-b border-terra-100 pb-2">
                      <Badge>{r.status}</Badge>
                      <div><b>{r.norma} · {r.titulo}.</b> <span className="text-terra-700">{r.evidencia}</span></div>
                    </div>
                  ))}
                </div>
              </Card>
            )}
            {job.status === 'error' && <div className="rounded-xl bg-red-50 border border-red-200 text-red-800 text-sm p-4">{job.erro}</div>}
          </div>
        </div>
      )}

      <BehindTheScenes code={CODE}>
        <p>{t('The same code runs here, on demand, and in a scheduled ', 'O mesmo código roda aqui, sob demanda, e num ')}<b>Lakeflow Job</b>{t(' (for example, daily) across the whole insurance Drive. There is no OCR server and no model to train: these are managed SQL functions, billed per use.', ' agendado (por exemplo, diário) para todo o Drive de Seguros. Não há servidor de OCR nem modelo para treinar: são funções SQL gerenciadas, pagas por uso.')}</p>
      </BehindTheScenes>
    </div>
  )
}

function KV({ k, v }: { k: string; v: any }) {
  return <div className="rounded-xl bg-terra-50 px-3 py-2"><div className="text-xs text-terra-500">{k}</div><div className="font-medium break-words">{v ?? '—'}</div></div>
}
