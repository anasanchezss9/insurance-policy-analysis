import { useState } from 'react'
import { Bell, Bot, Database, FileText, FolderOpen, Lock, MessageSquare, ScanText, Sparkles, Workflow } from 'lucide-react'
import { num, useI18n } from '../i18n'
import { Card, PageHeader } from '../components/ui'

export default function Arquitetura() {
  const { t } = useI18n()
  const [docs, setDocs] = useState(300)
  const [min, setMin] = useState(40)
  const [auto, setAuto] = useState(70)
  const [hora, setHora] = useState(0)

  const CAMADAS = [
    { titulo: t('Source', 'Origem'), cor: 'bg-terra-100', itens: [{ i: FolderOpen, t: 'Google Drive', s: t('Insurance Drive: policies, invoices, emails', 'Google Drive de Seguros: apólices, boletos, e-mails') }, { i: MessageSquare, t: t('Broker emails', 'E-mail das corretoras'), s: 'Lumen, Vega…' }] },
    { titulo: t('Ingestion', 'Ingestão'), cor: 'bg-sky-50', itens: [{ i: Workflow, t: 'Lakeflow Connect', s: t('Google Drive connector', 'Conector Google Drive') }, { i: Database, t: 'UC Volume', s: '/analise_apolices/documentos' }] },
    { titulo: t('AI on the data', 'IA nos dados'), cor: 'bg-brand-50', itens: [{ i: ScanText, t: 'ai_parse_document', s: t('OCR · layout · tables', 'OCR · layout · tabelas') }, { i: Sparkles, t: 'ai_query + JSON Schema', s: t('Extraction and comparison', 'Extração e comparação') }] },
    { titulo: t('Rules & data', 'Regras & dados'), cor: 'bg-emerald-50', itens: [{ i: Database, t: t('Delta tables', 'Tabelas Delta'), s: t('policies · installments · differences', 'apolices · parcelas · diferenças') }, { i: Lock, t: t('Compliance guide', 'Guia de Normas'), s: 'normas_seguros (SQL)' }] },
    { titulo: t('Consumption', 'Consumo'), cor: 'bg-violet-50', itens: [{ i: Bot, t: t('Agent (FMAPI + tools)', 'Agente (FMAPI + ferramentas)'), s: t('Questions + citations', 'Perguntas + citações') }, { i: FileText, t: t('Databricks App', 'Databricks App'), s: t('This app · report', 'Este app · relatório') }, { i: Sparkles, t: 'Genie', s: t('Self-service', 'Self-service') }, { i: Bell, t: 'SQL Alerts', s: t('Email 90/60/30 days', 'E-mail 90/60/30d') }] },
  ]

  const ROADMAP = [
    { fase: t('Weeks 1-2', 'Semana 1-2'), titulo: t('Pilot with real data', 'Piloto com dados reais'), itens: [t('Connect the insurance Drive folder', 'Conectar a pasta do Drive de Seguros'), t('Validate the compliance guide with the team (parameters N01–N08)', 'Validar o Guia de Normas com o time (parâmetros N01–N08)'), t('Measure extraction accuracy on 30 policies (team answer key)', 'Medir acurácia da extração em 30 apólices (gabarito do time)')] },
    { fase: t('Weeks 3-4', 'Semana 3-4'), titulo: t('Assisted operation', 'Operação assistida'), itens: [t('Daily job processing new files', 'Job diário processando novos arquivos'), t('Expiry alerts and out-of-rule invoice alerts by email', 'Alertas de vencimento e de boleto fora da norma por e-mail'), t('Executive report per renewal, reviewed by the analyst', 'Relatório executivo por renovação, revisado pelo analista')] },
    { fase: t('Month 2+', 'Mês 2+'), titulo: t('LATAM scale-out', 'Escala LATAM'), itens: [t('Argentina, Mexico, Chile, Colombia, Peru (other languages and currencies)', 'Argentina, México, Chile, Colômbia, Peru (outros idiomas e moedas)'), t('Continuous evaluation with MLflow and analyst feedback', 'Avaliação contínua com MLflow e feedback do analista'), t('Agent in Teams, integrated with the payment approval flow', 'Agente no Teams, integração com o fluxo de aprovação de pagamento')] },
  ]

  const horasHoje = (docs * min) / 60
  const horasEconomizadas = horasHoje * (auto / 100)
  const diasMes = horasEconomizadas / 8

  return (
    <div className="space-y-8">
      <PageHeader eyebrow={t('Architecture & next steps', 'Arquitetura & próximos passos')} title={t('Everything inside the platform, governed by Unity Catalog', 'Tudo dentro da plataforma, governado pelo Unity Catalog')}
        subtitle={t('No documents exported to external tools: reading, extraction, rules, agent, and dashboards run in the same place, with access control, audit, and lineage from the PDF to the opinion.', 'Sem exportar documentos para ferramentas externas: leitura, extração, regras, agente e painéis rodam no mesmo lugar, com controle de acesso, auditoria e linhagem do PDF até o parecer.')} />

      <Card tour="arquitetura" className="p-6">
        <div className="grid grid-cols-5 gap-3">
          {CAMADAS.map((c, idx) => (
            <div key={c.titulo} className="relative">
              <div className="text-xs font-semibold uppercase tracking-wide text-terra-500 mb-2">{idx + 1}. {c.titulo}</div>
              <div className={`rounded-2xl ${c.cor} p-3 space-y-2 min-h-[260px]`}>
                {c.itens.map((it) => (
                  <div key={it.t} className="bg-white rounded-xl p-3 shadow-sm border border-terra-100">
                    <div className="flex items-center gap-2 font-semibold text-sm"><it.i size={16} className="text-brand-600" />{it.t}</div>
                    <div className="text-xs text-terra-500 mt-0.5">{it.s}</div>
                  </div>
                ))}
              </div>
              {idx < CAMADAS.length - 1 && (
                <div className="absolute top-1/2 -right-3 w-3 h-0.5 bg-brand-400 overflow-visible">
                  <span className="flow-dot absolute -top-[3px] w-2 h-2 rounded-full bg-brand-500" />
                </div>
              )}
            </div>
          ))}
        </div>
        <div className="mt-4 rounded-xl bg-dbx-dark text-slate-200 text-sm px-4 py-3 flex items-center gap-3">
          <Lock size={16} className="text-dbx" />
          <span>{t(
            <><b>Unity Catalog</b>: permissions by group (Insurance, Audit), lineage from the PDF to the report, and an audit trail of who queried what. <b>AI Gateway</b>: model control, rate limits, and AI usage logs.</>,
            <><b>Unity Catalog</b>: permissões por grupo (Seguros, Auditoria), linhagem do PDF até o relatório, auditoria de quem consultou o quê. <b>AI Gateway</b>: controle de modelos, rate limit e logs de uso de IA.</>,
          )}</span>
        </div>
      </Card>

      <div className="grid grid-cols-[1fr_420px] gap-6">
        <Card tour="simulador" className="p-6">
          <div className="font-semibold text-lg">{t('Time-saving simulator', 'Simulador de ganho de tempo')}</div>
          <div className="text-sm text-terra-500 mb-6">{t('Adjust with the team’s numbers; the starting values are hypotheses for discussion.', 'Ajuste com os números do time; os valores iniciais são hipóteses para discussão.')}</div>
          <div className="space-y-6">
            <Slider label={t('Documents analyzed per month', 'Documentos analisados por mês')} value={docs} set={setDocs} min={50} max={1000} step={10} fmt={(v) => t(`${v} docs`, `${v} docs`)} />
            <Slider label={t('Average manual time per document', 'Tempo manual médio por documento')} value={min} set={setMin} min={5} max={180} step={5} fmt={(v) => `${v} min`} />
            <Slider label={t('Share of the review done by the agent', 'Parcela da conferência feita pelo agente')} value={auto} set={setAuto} min={10} max={95} step={5} fmt={(v) => `${v}%`} />
            <Slider label={t('Analyst cost per hour (optional, hypothesis)', 'Custo/hora do analista (opcional, hipótese)')} value={hora} set={setHora} min={0} max={300} step={10} fmt={(v) => (v ? `R$ ${v}` : t('not provided', 'não informado'))} />
          </div>
        </Card>
        <div className="space-y-4">
          <Card className="p-6 bg-gradient-to-br from-brand-500 to-brand-700 text-white border-none">
            <div className="text-brand-100 text-sm">{t('Hours freed per month', 'Horas liberadas por mês')}</div>
            <div className="text-5xl font-bold mt-1">{num(horasEconomizadas)} h</div>
            <div className="text-brand-100 text-sm mt-1">{t(`≈ ${num(diasMes, 1)} working days of analyst time · out of ${num(horasHoje)} h of manual review`, `≈ ${num(diasMes, 1)} dias úteis de analista · de ${num(horasHoje)} h de conferência manual`)}</div>
          </Card>
          <Card className="p-5">
            <div className="text-sm text-terra-500">{t('Hours per year', 'Horas por ano')}</div>
            <div className="text-3xl font-bold">{num(horasEconomizadas * 12)} h</div>
            {hora > 0 && <div className="text-sm text-terra-700 mt-2">{t('Equivalent to ', 'Equivalente a ')}<b>R$ {num(horasEconomizadas * 12 * hora)}</b>{t(' per year at the cost per hour provided (hypothesis).', '/ano no custo/hora informado (hipótese).')}</div>}
          </Card>
          <Card className="p-5 text-sm text-terra-700">
            {t('Beyond time: ', 'Além do tempo: ')}<b>{t('less risk', 'menos risco')}</b>{t(' of paying an invoice outside the rules, of missing a due date, or of accepting a coverage reduction without noticing, such as the currency change in the LATAM limits.', ' de pagar boleto fora da norma, de perder um vencimento ou de aceitar uma redução de cobertura sem perceber, como a mudança de moeda nos limites LATAM.')}
          </Card>
        </div>
      </div>

      <div>
        <h2 className="text-lg font-bold mb-3">{t('Suggested roadmap', 'Roadmap sugerido')}</h2>
        <div data-tour="roadmap" className="grid grid-cols-3 gap-4">
          {ROADMAP.map((r, i) => (
            <Card key={i} className="p-5">
              <div className="flex items-center gap-2"><span className="w-7 h-7 rounded-full bg-brand-500 text-white text-sm font-bold flex items-center justify-center">{i + 1}</span><span className="text-xs font-semibold uppercase tracking-wide text-terra-500">{r.fase}</span></div>
              <div className="font-semibold mt-2">{r.titulo}</div>
              <ul className="list-disc pl-5 text-sm text-terra-700 mt-2 space-y-1">{r.itens.map((x) => <li key={x}>{x}</li>)}</ul>
            </Card>
          ))}
        </div>
      </div>
    </div>
  )
}

function Slider({ label, value, set, min, max, step, fmt }: { label: string; value: number; set: (v: number) => void; min: number; max: number; step: number; fmt: (v: number) => string }) {
  return (
    <div>
      <div className="flex justify-between text-sm mb-2"><span className="text-terra-700">{label}</span><span className="font-semibold">{fmt(value)}</span></div>
      <input type="range" min={min} max={max} step={step} value={value} onChange={(e) => set(Number(e.target.value))} className="w-full accent-brand-500" />
    </div>
  )
}
