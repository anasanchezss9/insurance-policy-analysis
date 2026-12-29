import { useEffect, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { ExternalLink, Loader2, Send, Sparkles } from 'lucide-react'
import { get, post, type Overview } from '../api'
import { currentLang, dt, tv, useI18n } from '../i18n'
import { BehindTheScenes, Card, PageHeader } from '../components/ui'

type Resp = { conversation_id: string; status: string; texto: string | null; sql: string | null; descricao: string | null; colunas: string[]; linhas: (string | null)[][] }
type Turno = { pergunta: string; resp?: Resp; erro?: string }

const SUGESTOES_PT = [
  'Quais apólices vencem nos próximos 90 dias?',
  'Quantos achados críticos ou não conformes existem por ramo?',
  'Compare o prêmio líquido 2024-25 e 2025-26 por país da LATAM',
  'Liste as diferenças de severidade alta na renovação do Cyber',
  'Qual o prazo médio entre emissão e primeiro vencimento por apólice?',
]
const SUGESTOES_EN = [
  'Which policies expire in the next 90 days?',
  'How many critical or non-compliant findings are there by line of business?',
  'Compare the 2024-25 and 2025-26 net premium by LATAM country',
  'List the high-severity differences in the Cyber renewal',
  'What is the average time between issuance and the first due date, per policy?',
]

export default function Genie() {
  const { t, lang } = useI18n()
  const SUGESTOES = lang === 'en' ? SUGESTOES_EN : SUGESTOES_PT
  const [turnos, setTurnos] = useState<Turno[]>([])
  const [conv, setConv] = useState<string | null>(null)
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const [ov, setOv] = useState<Overview | null>(null)
  useEffect(() => { get<Overview>('/api/overview').then(setOv).catch(() => {}) }, [])

  async function perguntar(p: string) {
    if (!p.trim() || busy) return
    setTurnos((t) => [...t, { pergunta: p }]); setInput(''); setBusy(true)
    try {
      const r = await post<Resp>('/api/genie', { pergunta: p, conversation_id: conv })
      setConv(r.conversation_id)
      setTurnos((t) => t.map((x, i) => (i === t.length - 1 ? { ...x, resp: r } : x)))
    } catch (e) {
      setTurnos((t) => t.map((x, i) => (i === t.length - 1 ? { ...x, erro: String(e) } : x)))
    } finally { setBusy(false) }
  }

  const link = ov ? `${ov.workspace.replace(/\/$/, '')}/genie/rooms/${ov.genie_space_id}` : null

  return (
    <div className="space-y-6">
      <PageHeader eyebrow={t('Self-service analytics', 'Self-service analytics')} title={t('Genie: questions about the insurance portfolio', 'Genie: perguntas em português sobre a carteira de seguros')}
        subtitle={t('For management and audit: Genie turns the question into SQL over the validated tables (policies, installments, findings, differences) and shows the result and the query used.', 'Para gestão e auditoria: o Genie traduz a pergunta em SQL sobre as tabelas validadas (apólices, parcelas, achados, diferenças) e mostra o resultado e a consulta usada.')}
        right={<div className="flex gap-3 items-center">
          {turnos.length > 0 && <button onClick={() => { setTurnos([]); setConv(null) }} className="text-sm text-terra-500 hover:text-terra-900">{t('New conversation', 'Nova conversa')}</button>}
          {link && <a href={link} target="_blank" rel="noreferrer" className="flex items-center gap-2 text-sm px-3 py-2 rounded-lg border border-terra-200 bg-white hover:border-brand-400">{t('Open in Databricks', 'Abrir no Databricks')} <ExternalLink size={14} /></a>}
        </div>} />

      <div data-tour="genie-sugestoes" className="flex flex-wrap gap-2">
        {SUGESTOES.map((s) => <button key={s} disabled={busy} onClick={() => perguntar(s)} className="text-sm px-3 py-1.5 rounded-full border border-terra-200 bg-white hover:border-brand-400 hover:bg-brand-50 disabled:opacity-50">{s}</button>)}
      </div>

      <div className="space-y-5">
        {turnos.map((tr, i) => (
          <Card key={i} className="p-5 fade-in">
            <div className="font-semibold flex items-center gap-2"><Sparkles size={16} className="text-brand-500" />{tr.pergunta}</div>
            {!tr.resp && !tr.erro && <div className="flex items-center gap-2 text-sm text-terra-500 mt-4"><Loader2 size={16} className="animate-spin" />{t('Genie is writing the query…', 'Genie está gerando a consulta…')}</div>}
            {tr.erro && <div className="text-sm text-red-700 mt-3">{tr.erro}</div>}
            {tr.resp && (
              <div className="mt-3 space-y-3">
                {tr.resp.texto && <div className="text-sm text-terra-900 prose-md"><ReactMarkdown remarkPlugins={[remarkGfm]}>{tr.resp.texto}</ReactMarkdown></div>}
                {tr.resp.descricao && <p className="text-sm text-terra-700">{tr.resp.descricao}</p>}
                {tr.resp.colunas.length > 0 && (
                  <div className="overflow-auto max-h-96 rounded-xl border border-terra-200">
                    <table className="w-full text-sm">
                      <thead className="bg-terra-50 sticky top-0"><tr>{tr.resp.colunas.map((c) => <th key={c} className="text-left px-3 py-2 font-semibold whitespace-nowrap">{c}</th>)}</tr></thead>
                      <tbody>{tr.resp.linhas.map((l, j) => <tr key={j} className="border-t border-terra-100">{l.map((v, k) => <td key={k} className="px-3 py-1.5 align-top">{fmt(v)}</td>)}</tr>)}</tbody>
                    </table>
                  </div>
                )}
                {tr.resp.sql && (
                  <details className="rounded-xl bg-dbx-dark text-xs">
                    <summary className="px-4 py-2 cursor-pointer text-slate-200 font-semibold">{t('View generated SQL', 'Ver SQL gerado')}</summary>
                    <pre className="px-4 pb-4 text-emerald-200 whitespace-pre-wrap">{tr.resp.sql}</pre>
                  </details>
                )}
              </div>
            )}
          </Card>
        ))}
      </div>

      <form onSubmit={(e) => { e.preventDefault(); perguntar(input) }} className="flex gap-3 sticky bottom-4">
        <input value={input} onChange={(e) => setInput(e.target.value)} placeholder={t('Ask about policies, premiums, due dates, findings…', 'Pergunte sobre apólices, prêmios, vencimentos, achados…')} className="flex-1 rounded-xl border border-terra-200 bg-white px-4 py-3 outline-none focus:border-brand-500 shadow-sm" />
        <button disabled={busy || !input.trim()} className="px-5 rounded-xl bg-brand-500 text-white font-semibold disabled:opacity-50 flex items-center gap-2"><Send size={16} />{t('Ask', 'Perguntar')}</button>
      </form>

      <BehindTheScenes>
        <p>{t('The ', 'O ')}<b>Genie Space</b>{t(' was set up with the tables in the ', ' foi configurado com as tabelas do schema ')}<code>analise_apolices</code>{t(' schema, column descriptions, and business instructions (for example, “expired” only counts policies that were not replaced). It respects Unity Catalog permissions: each user sees only what they are allowed to see.', ', descrições de colunas e instruções de negócio (por exemplo, “vencida” só conta apólices não substituídas). Respeita as permissões do Unity Catalog: cada usuário só vê o que pode ver.')}</p>
        <p>{t('This screen uses the ', 'Esta tela usa a ')}<b>Genie Conversation API</b>{t('; the same room can be used directly in Databricks One or embedded in Teams.', '; a mesma sala pode ser usada direto no Databricks One ou embutida no Teams.')}</p>
      </BehindTheScenes>
    </div>
  )
}

function fmt(v: string | null) {
  if (v == null) return <span className="text-terra-200">—</span>
  const label = tv(v) // status and category values from the data, shown in English in EN mode
  if (label !== v) return label
  if (/^-?\d+(\.\d+)?$/.test(v)) {
    const n = Number(v)
    return Math.abs(n) >= 1000 ? n.toLocaleString(currentLang() === 'en' ? 'en-US' : 'pt-BR', { maximumFractionDigits: 2 }) : v
  }
  if (/^\d{4}-\d{2}-\d{2}/.test(v)) return dt(v)
  return v
}
