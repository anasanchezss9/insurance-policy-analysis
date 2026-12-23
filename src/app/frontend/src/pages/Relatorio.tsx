import { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Car, Copy, Loader2, RefreshCw, ShieldHalf } from 'lucide-react'
import { get } from '../api'
import { tv, useI18n } from '../i18n'
import { BehindTheScenes, Card, ErrorBox, Loading, PageHeader } from '../components/ui'

type Rel = { ramo: string; apolice_anterior: string; apolice_atual: string; tipo_movimento: string; gerado_em: string; relatorio_markdown: string }

const CODE = `-- Batch reports (Job): one opinion per renewal, stored in Delta
CREATE OR REPLACE TABLE relatorios_executivos AS
SELECT apolice_atual,
       ai_query('databricks-claude-sonnet-5-5',
                concat(<team's "Insurance Policy Validator" prompt>,
                       to_json(comparacao), to_json(achados), to_json(diferencas))) AS relatorio_markdown
FROM comparacao_renovacao ...;

# On demand (app): the same instruction, with token-by-token streaming
POST /serving-endpoints/databricks-claude-sonnet-5-5/invocations  { "stream": true, ... }`

export default function Relatorio() {
  const { t, lang } = useI18n()
  const [rels, setRels] = useState<Rel[] | null>(null)
  const [sel, setSel] = useState('')
  const [texto, setTexto] = useState('')
  const [streaming, setStreaming] = useState(false)
  const [err, setErr] = useState<string | null>(null)
  const es = useRef<EventSource | null>(null)

  useEffect(() => {
    get<Rel[]>('/api/relatorios').then((r) => { setRels(r); if (r[0]) setSel(r[0].apolice_atual) }).catch((e) => setErr(String(e)))
    return () => es.current?.close()
  }, [])

  // The stored reports are in Portuguese. In English the report is written live, in the chosen language;
  // in Portuguese the stored version is shown.
  useEffect(() => {
    if (!sel || !rels) return
    if (lang === 'en') { gerar(); return () => es.current?.close() }
    es.current?.close(); setStreaming(false); setErr(null)
    setTexto(rels.find((r) => r.apolice_atual === sel)?.relatorio_markdown ?? '')
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang, sel, rels])

  function escolher(r: Rel) {
    es.current?.close(); setStreaming(false)
    setSel(r.apolice_atual)
  }

  function gerar() {
    es.current?.close()
    setTexto(''); setStreaming(true); setErr(null)
    const src = new EventSource(`/api/relatorios/${sel}/stream?lang=${lang}`)
    es.current = src
    src.onmessage = (ev) => {
      if (ev.data === '[DONE]') { src.close(); setStreaming(false); return }
      const m = JSON.parse(ev.data)
      if (m.erro) { setErr(m.erro); src.close(); setStreaming(false); return }
      setTexto((t) => t + m.t)
    }
    src.onerror = () => { src.close(); setStreaming(false) }
  }

  const atual = rels?.find((r) => r.apolice_atual === sel)

  return (
    <div className="space-y-6">
      <PageHeader eyebrow={t('Step 5 · Opinion', 'Etapa 5 · Parecer')} title={t('Executive report and draft note to the broker', 'Relatório executivo e minuta para a corretora')}
        subtitle={t('The opinion format the insurance team already uses (Executive Summary, Points of Attention, Detailed Analysis), now based on validated data and with an email ready for the broker.', 'O formato de parecer que a área de Seguros já usa (Resumo Executivo, Pontos de Atenção, Análise Detalhada), agora com base nos dados validados e com o e-mail pronto para a corretora.')}
        right={rels && (
          <div className="flex gap-2">
            {rels.map((r) => (
              <button key={r.apolice_atual} onClick={() => escolher(r)} className={`flex items-center gap-2 px-4 py-2 rounded-xl border text-sm font-semibold ${sel === r.apolice_atual ? 'bg-brand-500 text-white border-brand-500' : 'bg-white border-terra-200 hover:border-brand-400'}`}>
                {r.ramo.startsWith('Riscos') ? <ShieldHalf size={16} /> : <Car size={16} />}{r.ramo.startsWith('Riscos') ? 'Cyber' : t('Fleet', 'Frota')}
              </button>
            ))}
          </div>
        )} />
      {err && <ErrorBox error={err} />}
      {!rels && !err && <Loading />}
      {atual && (
        <Card tour="relatorio">
          <div className="flex items-center gap-3 px-6 py-4 border-b border-terra-200">
            <div>
              <div className="font-semibold">{tv(atual.ramo)} · {tv(atual.tipo_movimento)} {atual.apolice_anterior} → {atual.apolice_atual}</div>
              <div className="text-xs text-terra-500">{streaming ? t('Writing now with Claude Sonnet 5.5…', 'Gerando agora com Claude Sonnet 5.5…') : lang === 'en' ? t('Written live in English with Claude Sonnet 5.5', '') : `Gerado em ${new Date(atual.gerado_em).toLocaleString('pt-BR')}`}</div>
            </div>
            <div className="ml-auto flex gap-2">
              <button onClick={() => navigator.clipboard.writeText(texto)} className="flex items-center gap-2 px-3 py-2 rounded-lg border border-terra-200 text-sm hover:bg-terra-50"><Copy size={14} />{t('Copy', 'Copiar')}</button>
              <button onClick={gerar} disabled={streaming} className="flex items-center gap-2 px-4 py-2 rounded-lg bg-dbx text-white text-sm font-semibold disabled:opacity-60">
                {streaming ? <Loader2 size={14} className="animate-spin" /> : <RefreshCw size={14} />}{t('Generate live', 'Gerar ao vivo')}
              </button>
            </div>
          </div>
          <div className="px-10 py-8 prose-md max-w-none">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{texto}</ReactMarkdown>
            {streaming && <span className="inline-block w-2 h-4 bg-brand-500 animate-pulse align-middle" />}
          </div>
        </Card>
      )}
      <BehindTheScenes code={CODE}>
        <p>{t('The LLM receives only the ', 'O LLM recebe somente os ')}<b>{t('structured data and the findings', 'dados estruturados e os achados')}</b>{t(' already computed, not the raw PDFs. This reduces hallucination and keeps each statement in the opinion traceable to a table row. Models served by ', ' já calculados, e não os PDFs crus. Isso reduz alucinação e deixa cada afirmação do parecer rastreável até uma linha de tabela. Modelos servidos pelo ')}<b>Databricks Model Serving / AI Gateway</b>{t(', with governance, rate limits, and usage logs.', ', com governança, rate limit e log de uso.')}</p>
      </BehindTheScenes>
    </div>
  )
}
