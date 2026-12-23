import { useEffect, useState } from 'react'
import { AlertTriangle, ArrowRight, Bot, CalendarClock, Clock, Database, FileSearch, FileText, FolderOpen, GitCompare, ScanText, ShieldCheck, Sparkles } from 'lucide-react'
import { get, dt, type Overview } from '../api'
import { Card, ErrorBox, Loading, Stat } from '../components/ui'
import type { PageKey } from '../App'
import { tv, useI18n } from '../i18n'

const FLOW: { icon: typeof FolderOpen; en: [string, string]; pt: [string, string]; page: PageKey; tech: string }[] = [
  { icon: FolderOpen, en: ['Google Drive', 'Policies, invoices, and emails arrive as they do today'], pt: ['Google Drive', 'Apólices, boletos e e-mails chegam como hoje'], page: 'documentos', tech: 'Google Drive connector → UC Volume' },
  { icon: ScanText, en: ['Smart reading', 'OCR, tables, and layout for any PDF'], pt: ['Leitura inteligente', 'OCR, tabelas e layout de qualquer PDF'], page: 'documentos', tech: 'ai_parse_document' },
  { icon: Database, en: ['Structured extraction', 'Standard fields, whatever the layout'], pt: ['Extração estruturada', 'Campos padronizados, independente do layout'], page: 'aovivo', tech: 'ai_query + JSON Schema' },
  { icon: GitCompare, en: ['Comparison', 'Renewal vs. prior year, clause by clause'], pt: ['Comparação', 'Renovação × ano anterior, cláusula a cláusula'], page: 'renovacao', tech: 'SQL + LLM' },
  { icon: ShieldCheck, en: ['Compliance', 'Compliance guide, payment terms, and 90/60/30-day alerts'], pt: ['Compliance', 'Guia de Normas, prazos e alertas 90/60/30'], page: 'compliance', tech: 'Rules in SQL (Delta)' },
  { icon: FileText, en: ['Report & agent', 'Executive opinion, draft note, and free questions'], pt: ['Relatório & agente', 'Parecer executivo, minuta e perguntas livres'], page: 'relatorio', tech: 'Claude · Agent · Genie' },
]

function destaques(data: Overview | null, t: (en: string, pt: string) => string) {
  const prox = data?.alertas.find((a) => a.dias_para_vencer >= 0)
  return [
    {
      tag: 'Cyber 2025-26', tone: 'red', page: 'renovacao' as PageKey,
      title: t('Local LATAM limits switched from USD to R$', 'Limites locais LATAM mudaram de USD para R$'),
      text: t(
        'In the 2024-25 policy, Argentina and Mexico had USD 2.0 million; at renewal they show R$ 2.0 million. Local coverage shrinks several times over, in a table row that only OCR with table reading caught.',
        'Na apólice 2024-25 Argentina e México tinham USD 2,0 mi; na renovação aparecem R$ 2,0 mi. A cobertura local encolhe várias vezes, numa linha de tabela que só a leitura com OCR de tabelas capturou.',
      ),
    },
    {
      tag: prox ? `${prox.ramo_seguro} · ${prox.nome_seguradora}` : t('Term', 'Vigência'), tone: 'red', page: 'compliance' as PageKey,
      title: prox ? t(`Policy expires in ${prox.dias_para_vencer} days`, `Apólice vence em ${prox.dias_para_vencer} dias`) : t('90/60/30-day expiry alerts', 'Alertas de vencimento 90/60/30'),
      text: prox
        ? t(`The term ends on ${dt(prox.data_vencimento)}. A 🚨 alert fired automatically to start the renewal.`, `Vigência termina em ${dt(prox.data_vencimento)}. Alerta 🚨 disparado automaticamente para iniciar a renovação.`)
        : t('Each active policy is classified by how far it is from the end of its term.', 'Cada apólice ativa é classificada pela distância até o fim da vigência.'),
    },
    {
      tag: t('Fleet (Lumen Brokerage)', 'Frota (Lumen Corretora)'), tone: 'orange', page: 'compliance' as PageKey,
      title: t('Invoice gives 20 days to pay (rule: 60)', 'Boleto com 20 dias de prazo (norma: 60)'),
      text: t(
        'Policy issued on 04/07/2025 with a due date of 24/07/2025, and the broker’s own sending email suggests asking for an extension.',
        'Apólice emitida em 04/07/2025 com vencimento em 24/07/2025, e o próprio corretor sugere pedir prorrogação no e-mail de envio.',
      ),
    },
    {
      tag: t('Fleet (Vega Brokers)', 'Frota (Vega Corretores)'), tone: 'amber', page: 'aovivo' as PageKey,
      title: t('Scanned invoice does not match the policy', 'Boleto escaneado diverge da apólice'),
      text: t(
        'The invoice (an image, with no text and no policy number) is due on 10/11/2025, but the policy says 25/10/2025. Process it live: the agent finds the policy by amount and asks you to confirm the extension.',
        'O boleto (imagem, sem texto e sem nº de apólice) vence em 10/11/2025, mas a apólice prevê 25/10/2025. Processe-o ao vivo: o agente acha a apólice pelo valor e pede confirmação da prorrogação.',
      ),
    },
  ]
}

const TONES: Record<string, string> = {
  red: 'border-l-red-500 bg-red-50/40',
  orange: 'border-l-orange-500 bg-orange-50/40',
  amber: 'border-l-amber-500 bg-amber-50/40',
}

export default function Inicio({ go }: { go: (p: PageKey) => void }) {
  const { t, lang } = useI18n()
  const [data, setData] = useState<Overview | null>(null)
  const [err, setErr] = useState<string | null>(null)
  useEffect(() => { get<Overview>('/api/overview').then(setData).catch((e) => setErr(String(e))) }, [])

  const pend = data?.achados.filter((a) => a.status !== 'Conforme').reduce((s, a) => s + a.n, 0) ?? 0
  const mudancas = data?.diferencas.filter((d) => d.status !== 'Idêntica').reduce((s, a) => s + a.n, 0) ?? 0
  const prox = data?.alertas.find((a) => a.dias_para_vencer >= 0)

  return (
    <div className="space-y-8">
      <div className="rounded-3xl bg-gradient-to-br from-terra-900 via-terra-700 to-brand-700 text-white p-10 relative overflow-hidden">
        <div className="absolute -right-20 -top-20 w-80 h-80 rounded-full bg-brand-500/30 blur-3xl" />
        <div className="relative max-w-3xl">
          <div className="inline-flex items-center gap-2 text-xs font-semibold tracking-widest uppercase bg-white/10 rounded-full px-3 py-1 mb-4">
            <Sparkles size={14} /> {t('BricksCare S.A. · Corporate insurance (fictional company and data)', 'BricksCare S.A. · Seguros Corporativos (empresa e dados fictícios)')}
          </div>
          <h1 className="text-4xl font-bold leading-tight">{t('From PDF to compliance report in minutes, not days.', 'Do PDF ao parecer de compliance em minutos, não em dias.')}</h1>
          <p className="mt-4 text-lg text-terra-100">
            {t(
              'The corporate insurance team reviews ',
              'O time de Seguros Corporativos confere ',
            )}
            <b className="text-white">{t('hundreds of documents a month', 'centenas de documentos por mês')}</b>
            {t(
              ' (Brazil and LATAM): amounts, clauses, terms, and invoices, with layouts that change at every renewal and with every insurer. This agent does the first read, compares, flags non-compliance, and leaves the decision to the analyst.',
              ' (Brasil e LATAM): valores, cláusulas, vigências e boletos, com layouts que mudam a cada renovação e a cada seguradora. Este agente faz a primeira leitura, compara, aponta não conformidades e deixa o analista decidir.',
            )}
          </p>
          <div className="flex gap-3 mt-6">
            <button onClick={() => go('renovacao')} className="bg-brand-500 hover:bg-brand-600 px-5 py-2.5 rounded-xl font-semibold flex items-center gap-2">{t('See the Cyber renewal', 'Ver a renovação do Cyber')} <ArrowRight size={16} /></button>
            <button onClick={() => go('aovivo')} className="bg-white/10 hover:bg-white/20 px-5 py-2.5 rounded-xl font-semibold">{t('Process a PDF live', 'Processar um PDF ao vivo')}</button>
          </div>
        </div>
      </div>

      {err && <ErrorBox error={err} />}
      {!data && !err && <Loading />}
      {data && (
        <div data-tour="kpis" className="grid grid-cols-4 gap-4">
          <Stat icon={<FileSearch size={16} />} label={t('Documents read', 'Documentos lidos')} value={data.documentos.documentos} hint={t(`${data.documentos.paginas} pages · ${data.documentos.apolices} policies · ${data.documentos.boletos} invoices`, `${data.documentos.paginas} páginas · ${data.documentos.apolices} apólices · ${data.documentos.boletos} boletos`)} />
          <Stat icon={<GitCompare size={16} />} label={t('Changes between versions', 'Mudanças entre versões')} value={mudancas} hint={t('coverages, clauses, and terms compared', 'coberturas, cláusulas e condições comparadas')} />
          <Stat icon={<AlertTriangle size={16} />} label={t('Points of attention', 'Pontos de atenção')} value={pend} hint={t('vs. compliance guide (N01–N08)', 'vs. Guia de Normas (N01–N08)')} />
          <Stat accent icon={<CalendarClock size={16} />} label={t('Next expiry', 'Próximo vencimento')} value={t(`${prox?.dias_para_vencer ?? '—'} days`, `${prox?.dias_para_vencer ?? '—'} dias`)} hint={`${tv(prox?.ramo_seguro ?? '')} · ${dt(prox?.data_vencimento)} · ${t('ref.', 'ref.')} ${dt(data.data_referencia)}`} />
        </div>
      )}

      <div>
        <h2 className="text-lg font-bold mb-3">{t('How it works', 'Como funciona')}</h2>
        <div className="grid grid-cols-6 gap-3">
          {FLOW.map((s, i) => {
            const [title, desc] = lang === 'en' ? s.en : s.pt
            return (
              <button key={i} onClick={() => go(s.page)} className="group text-left">
                <Card className="p-4 h-full hover:border-brand-400 hover:shadow-md transition relative">
                  <div className="flex items-center justify-between">
                    <div className="w-10 h-10 rounded-xl bg-brand-50 text-brand-600 flex items-center justify-center group-hover:bg-brand-500 group-hover:text-white transition"><s.icon size={20} /></div>
                    <span className="text-xs text-terra-500">{i + 1}</span>
                  </div>
                  <div className="font-semibold mt-3">{title}</div>
                  <div className="text-xs text-terra-500 mt-1">{desc}</div>
                  <div className="text-[11px] mt-3 font-mono text-dbx bg-red-50 rounded px-1.5 py-0.5 inline-block">{s.tech}</div>
                </Card>
              </button>
            )
          })}
        </div>
      </div>

      <div>
        <h2 className="text-lg font-bold mb-3">{t('What the agent found in the documents', 'O que o agente encontrou nos documentos')}</h2>
        <div data-tour="destaques" className="grid grid-cols-2 gap-4">
          {destaques(data, t).map((d) => (
            <button key={d.title} onClick={() => go(d.page)} className="text-left">
              <Card className={`p-5 border-l-4 ${TONES[d.tone]} hover:shadow-md transition`}>
                <div className="text-xs font-semibold text-terra-500 uppercase tracking-wide">{d.tag}</div>
                <div className="font-bold text-lg mt-1">{d.title}</div>
                <div className="text-sm text-terra-700 mt-1">{d.text}</div>
              </Card>
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <Card className="p-5 flex gap-4"><Clock className="text-brand-500 shrink-0" /><div><div className="font-semibold">{t('Less manual review', 'Menos conferência manual')}</div><div className="text-sm text-terra-500">{t('The analyst reviews the findings instead of reading 100 pages per policy.', 'O analista revisa os apontamentos em vez de ler 100 páginas por apólice.')}</div></div></Card>
        <Card className="p-5 flex gap-4"><ShieldCheck className="text-brand-500 shrink-0" /><div><div className="font-semibold">{t('End-to-end governance', 'Governança ponta a ponta')}</div><div className="text-sm text-terra-500">{t('Documents, extractions, and decisions in Unity Catalog, with lineage and access control.', 'Documentos, extrações e decisões no Unity Catalog, com linhagem e controle de acesso.')}</div></div></Card>
        <Card className="p-5 flex gap-4"><Bot className="text-brand-500 shrink-0" /><div><div className="font-semibold">{t('Human in control', 'Humano no controle')}</div><div className="text-sm text-terra-500">{t('The AI suggests, cites its source, and drafts the note; the insurance team approves.', 'A IA sugere, cita a fonte e redige a minuta; quem aprova é o time de Seguros.')}</div></div></Card>
      </div>
    </div>
  )
}
