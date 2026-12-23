import { useState, type ReactNode } from 'react'
import { ChevronDown, Code2, Loader2 } from 'lucide-react'
import { tv, useI18n } from '../i18n'

export function Card({ children, className = '', tour }: { children: ReactNode; className?: string; tour?: string }) {
  return <div data-tour={tour} className={`bg-white rounded-2xl border border-terra-200 shadow-sm ${className}`}>{children}</div>
}

export function PageHeader({ eyebrow, title, subtitle, right }: { eyebrow: string; title: string; subtitle?: ReactNode; right?: ReactNode }) {
  return (
    <div className="flex items-end justify-between gap-6 mb-6">
      <div>
        <div className="text-xs font-semibold tracking-widest uppercase text-brand-600 mb-1">{eyebrow}</div>
        <h1 className="text-3xl font-bold text-terra-900">{title}</h1>
        {subtitle && <p className="text-terra-500 mt-2 max-w-3xl">{subtitle}</p>}
      </div>
      {right}
    </div>
  )
}

// Styles are keyed by the Portuguese value that comes from the data; the label is translated.
const STATUS_STYLES: Record<string, string> = {
  'Crítico': 'bg-red-100 text-red-800 border-red-200',
  'Não conforme': 'bg-orange-100 text-orange-800 border-orange-200',
  'Não Conforme': 'bg-orange-100 text-orange-800 border-orange-200',
  'Atenção': 'bg-amber-50 text-amber-800 border-amber-200',
  'Conforme': 'bg-emerald-50 text-emerald-700 border-emerald-200',
  'Idêntica': 'bg-slate-100 text-slate-600 border-slate-200',
  'Alterada': 'bg-sky-50 text-sky-800 border-sky-200',
  'Incluída': 'bg-emerald-50 text-emerald-800 border-emerald-200',
  'Excluída': 'bg-red-50 text-red-800 border-red-200',
  'Alta': 'bg-red-50 text-red-700 border-red-200',
  'Média': 'bg-amber-50 text-amber-700 border-amber-200',
  'Baixa': 'bg-slate-50 text-slate-600 border-slate-200',
  'Informativa': 'bg-slate-50 text-slate-500 border-slate-200',
  'Vigente': 'bg-emerald-50 text-emerald-700 border-emerald-200',
  'Vencida': 'bg-red-100 text-red-800 border-red-200',
  'Substituída': 'bg-slate-100 text-slate-500 border-slate-200',
}

export function Badge({ children, tone }: { children: ReactNode; tone?: string }) {
  const key = tone ?? String(children)
  const cls = STATUS_STYLES[key] ?? 'bg-terra-100 text-terra-700 border-terra-200'
  const label = typeof children === 'string' ? tv(children) : children
  return <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium border whitespace-nowrap ${cls}`}>{label}</span>
}

export function Stat({ label, value, hint, accent = false, icon }: { label: string; value: ReactNode; hint?: ReactNode; accent?: boolean; icon?: ReactNode }) {
  return (
    <Card className={`p-5 ${accent ? 'bg-gradient-to-br from-brand-500 to-brand-700 text-white border-none' : ''}`}>
      <div className={`flex items-center gap-2 text-sm ${accent ? 'text-brand-100' : 'text-terra-500'}`}>{icon}{label}</div>
      <div className="text-3xl font-bold mt-2">{value}</div>
      {hint && <div className={`text-xs mt-1 ${accent ? 'text-brand-100' : 'text-terra-500'}`}>{hint}</div>}
    </Card>
  )
}

export function BehindTheScenes({ title, children, code }: { title?: string; children?: ReactNode; code?: string }) {
  const { t } = useI18n()
  const [open, setOpen] = useState(false)
  return (
    <div className="rounded-2xl border border-dbx-dark/15 bg-dbx-dark text-slate-100 overflow-hidden">
      <button onClick={() => setOpen(!open)} className="w-full flex items-center gap-3 px-5 py-3 text-left hover:bg-white/5">
        <span className="w-7 h-7 rounded-lg bg-dbx flex items-center justify-center"><Code2 size={16} /></span>
        <span className="font-semibold">{title ?? t('How Databricks does this', 'Como o Databricks faz isso')}</span>
        <ChevronDown size={18} className={`ml-auto transition-transform ${open ? 'rotate-180' : ''}`} />
      </button>
      {open && (
        <div className="px-5 pb-5 fade-in">
          {children && <div className="text-sm text-slate-300 mb-3 space-y-2">{children}</div>}
          {code && <pre className="text-xs bg-black/40 rounded-xl p-4 overflow-auto max-h-96 leading-relaxed text-emerald-200 whitespace-pre-wrap">{code}</pre>}
        </div>
      )}
    </div>
  )
}

export function Loading({ label }: { label?: string }) {
  const { t } = useI18n()
  return <div className="flex items-center gap-2 text-terra-500 py-10 justify-center"><Loader2 className="animate-spin" size={18} />{label ?? t('Loading…', 'Carregando…')}</div>
}

export function ErrorBox({ error }: { error: string }) {
  return <div className="rounded-xl bg-red-50 border border-red-200 text-red-800 text-sm p-4">{error}</div>
}

export function Bar({ value, max, color = 'bg-brand-500' }: { value: number; max: number; color?: string }) {
  const pct = max > 0 ? Math.max(2, (100 * Math.abs(value)) / max) : 0
  return <div className="h-2.5 rounded-full bg-terra-100 overflow-hidden"><div className={`h-full rounded-full ${color} transition-all duration-700`} style={{ width: `${pct}%` }} /></div>
}

export function Delta({ pct, invert = false }: { pct: number | null | undefined; invert?: boolean }) {
  const { lang } = useI18n()
  if (pct == null) return <span className="text-terra-500">—</span>
  const good = invert ? pct > 0 : pct < 0
  const cls = pct === 0 ? 'text-terra-500' : good ? 'text-emerald-600' : 'text-red-600'
  return <span className={`font-semibold ${cls}`}>{pct > 0 ? '+' : ''}{pct.toLocaleString(lang === 'en' ? 'en-US' : 'pt-BR', { maximumFractionDigits: 2 })}%</span>
}
