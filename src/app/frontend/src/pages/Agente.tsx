import { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Bot, Database, FileSearch, Files, Loader2, Send, User } from 'lucide-react'
import { post } from '../api'
import { useI18n } from '../i18n'
import { BehindTheScenes, Card, PageHeader } from '../components/ui'

type Trace = { ferramenta: string; argumentos: Record<string, any>; resumo: string; duracao_s: number }
type Msg = { role: 'user' | 'assistant'; content: string; trace?: Trace[]; t?: number }

const SUGESTOES_PT = [
  'O boleto da apólice de Frota 30081514 está dentro da norma de pagamento?',
  'Na renovação do Cyber, o que mudou nos limites locais da Argentina e do México? Cite o trecho.',
  'Qual o período de restauração na apólice Cyber atual e na anterior?',
  'Quais apólices vencem nos próximos 90 dias e o que preciso fazer?',
  'Existe cobertura para engenharia social / fraude cibernética? Qual o sublimite?',
]
const SUGESTOES_EN = [
  'Is the Fleet policy 30081514 invoice within the payment rule?',
  'In the Cyber renewal, what changed in the local limits for Argentina and Mexico? Quote the passage.',
  'What is the restoration period in the current and the prior Cyber policy?',
  'Which policies expire in the next 90 days, and what do I need to do?',
  'Is there coverage for social engineering / cyber fraud? What is the sublimit?',
]

const TOOL_ICON: Record<string, typeof Database> = { consultar_dados: Database, buscar_nos_documentos: FileSearch, listar_documentos: Files }

const CODE = `tools = [
  consultar_dados(sql)            # SELECT over the Unity Catalog tables (policies, findings, differences...)
  buscar_nos_documentos(termo)    # text search over the ai_parse_document output, citing the file
  listar_documentos()
]
# Function-calling loop with databricks-claude-sonnet-5-5 (Model Serving)
# In production: Agent Bricks / Mosaic AI Agent Framework, evaluation with MLflow 3,
# tracing of every call (MLflow Tracing), and deployment to an endpoint with governance.`

export default function Agente() {
  const { t, lang } = useI18n()
  const SUGESTOES = lang === 'en' ? SUGESTOES_EN : SUGESTOES_PT
  const TOOL_LABEL: Record<string, string> = {
    consultar_dados: t('SQL over Delta tables', 'SQL nas tabelas Delta'),
    buscar_nos_documentos: t('Text search in the PDFs', 'Busca no texto dos PDFs'),
    listar_documentos: t('Document list', 'Lista de documentos'),
  }
  const [msgs, setMsgs] = useState<Msg[]>([])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)
  const end = useRef<HTMLDivElement>(null)
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth' }) }, [msgs, busy])

  async function enviar(texto: string) {
    if (!texto.trim() || busy) return
    const novo: Msg[] = [...msgs, { role: 'user', content: texto }]
    setMsgs(novo); setInput(''); setBusy(true)
    const t0 = Date.now()
    try {
      const r = await post<{ resposta: string; trace: Trace[] }>('/api/agente', { messages: novo.map(({ role, content }) => ({ role, content })) })
      setMsgs([...novo, { role: 'assistant', content: r.resposta, trace: r.trace, t: Math.round((Date.now() - t0) / 100) / 10 }])
    } catch (e) {
      setMsgs([...novo, { role: 'assistant', content: `${t('Error', 'Erro')}: ${String(e)}` }])
    } finally { setBusy(false) }
  }

  return (
    <div className="space-y-6">
      <PageHeader eyebrow={t('AI agent', 'Agente de IA')} title={t('Ask anything about the policies', 'Pergunte qualquer coisa sobre as apólices')}
        subtitle={t("The agent decides on its own whether to query the tables (SQL) or search the PDF text, and cites where each answer came from. It replaces “paste the PDF into a chatbot” with a governed query.", "O agente decide sozinho se consulta as tabelas (SQL) ou procura no texto dos PDFs, e cita de onde tirou cada resposta. Ele substitui o 'cola o PDF num chatbot' por uma consulta governada.")}
        right={msgs.length > 0 && <button onClick={() => setMsgs([])} className="text-sm text-terra-500 hover:text-terra-900">{t('New conversation', 'Nova conversa')}</button>} />

      <Card tour="agente" className="flex flex-col h-[68vh]">
        <div className="flex-1 overflow-auto p-6 space-y-6">
          {msgs.length === 0 && (
            <div className="h-full flex flex-col items-center justify-center text-center">
              <div className="w-14 h-14 rounded-2xl bg-brand-50 text-brand-600 flex items-center justify-center"><Bot size={28} /></div>
              <div className="font-semibold mt-3">{t('BricksCare Policy Validator', 'Validador de Apólices BricksCare')}</div>
              <div className="text-sm text-terra-500 mb-6">{t('Try one of these questions:', 'Experimente uma destas perguntas:')}</div>
              <div className="grid grid-cols-1 gap-2 max-w-2xl w-full">
                {SUGESTOES.map((s) => <button key={s} onClick={() => enviar(s)} className="text-left text-sm px-4 py-3 rounded-xl border border-terra-200 hover:border-brand-400 hover:bg-brand-50">{s}</button>)}
              </div>
            </div>
          )}
          {msgs.map((m, i) => (
            <div key={i} className="flex gap-3 fade-in">
              <div className={`w-8 h-8 shrink-0 rounded-lg flex items-center justify-center ${m.role === 'user' ? 'bg-terra-900 text-white' : 'bg-brand-500 text-white'}`}>{m.role === 'user' ? <User size={16} /> : <Bot size={16} />}</div>
              <div className="min-w-0 flex-1">
                {m.trace && m.trace.length > 0 && (
                  <div className="mb-3 space-y-1.5">
                    {m.trace.map((t, j) => {
                      const Icon = TOOL_ICON[t.ferramenta] ?? Database
                      return (
                        <details key={j} className="rounded-lg bg-dbx-dark text-slate-200 text-xs">
                          <summary className="px-3 py-2 cursor-pointer flex items-center gap-2"><Icon size={13} className="text-dbx" /><b>{TOOL_LABEL[t.ferramenta] ?? t.ferramenta}</b><span className="text-slate-400">· {t.resumo} · {t.duracao_s}s</span></summary>
                          <pre className="px-3 pb-3 whitespace-pre-wrap text-emerald-200">{t.argumentos.sql ?? JSON.stringify(t.argumentos, null, 2)}</pre>
                        </details>
                      )
                    })}
                  </div>
                )}
                <div className={m.role === 'user' ? 'font-medium pt-1' : 'prose-md'}>
                  {m.role === 'user' ? m.content : <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>}
                </div>
                {m.t && <div className="text-[11px] text-terra-500 mt-1">{m.t}s · {m.trace?.length ?? 0} {t('tool call(s)', 'chamada(s) de ferramenta')}</div>}
              </div>
            </div>
          ))}
          {busy && <div className="flex items-center gap-2 text-sm text-terra-500 pl-11"><Loader2 size={16} className="animate-spin" />{t('Analyzing documents and tables…', 'Analisando documentos e tabelas…')}</div>}
          <div ref={end} />
        </div>
        <form onSubmit={(e) => { e.preventDefault(); enviar(input) }} className="border-t border-terra-200 p-4 flex gap-3">
          <input value={input} onChange={(e) => setInput(e.target.value)} placeholder={t('E.g.: what is the liability deductible in the Fleet policy?', 'Ex.: qual a franquia de responsabilidade civil na apólice de Frota?')} className="flex-1 rounded-xl border border-terra-200 px-4 py-3 outline-none focus:border-brand-500" />
          <button disabled={busy || !input.trim()} className="px-5 rounded-xl bg-brand-500 text-white font-semibold disabled:opacity-50 flex items-center gap-2"><Send size={16} />{t('Send', 'Enviar')}</button>
        </form>
      </Card>
      <BehindTheScenes code={CODE}>
        <p>{t('Each reasoning step appears above the answer (open the dark blocks to see the generated SQL). In production, the same agent can be published with ', 'Cada passo do raciocínio aparece acima da resposta (abra os blocos escuros para ver o SQL gerado). Em produção, o mesmo agente pode ser publicado com ')}<b>Agent Bricks</b>{t(', evaluated with ', ', avaliado com ')}<b>MLflow</b>{t(' against an answer key from the insurance team, and exposed in Teams or Slack.', ' contra um gabarito do time de Seguros e exposto no Teams ou Slack.')}</p>
      </BehindTheScenes>
    </div>
  )
}
