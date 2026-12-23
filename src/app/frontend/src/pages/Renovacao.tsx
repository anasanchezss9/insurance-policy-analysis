import { useEffect, useMemo, useState } from 'react'
import { ArrowRight, Car, ShieldHalf } from 'lucide-react'
import { get, type Diferenca, type Par } from '../api'
import { brl, dt, num, tv, usd, useI18n } from '../i18n'
import { Badge, Bar, BehindTheScenes, Card, Delta, ErrorBox, Loading, PageHeader } from '../components/ui'

type Comparacoes = {
  pares: Par[]
  diferencas: Diferenca[]
  resumos: Record<string, string>
  latam: { pais: string; lmg_usd: number; premio_liquido_2024_2025_usd: number; premio_liquido_2025_2026_usd: number }[]
  prazos_latam: { pais: string; prazo_dias: number; observacao: string }[]
}

// Values as they come from the data (Portuguese); the labels are translated by Badge.
const STATUS = ['Alterada', 'Incluída', 'Excluída', 'Idêntica'] as const

const CODE = `-- Automatic pairing: the new policy cites the one it replaces
CREATE OR REPLACE TABLE comparacao_renovacao AS
SELECT ... , round(100 * (n.premio_liquido / a.premio_liquido - 1), 2) AS var_premio_liquido_pct
FROM apolices n JOIN apolices a ON endswith(a.apolice_id, n.apolice_anterior_id);

-- Clause-by-clause semantic comparison (the policies have 83 and 106 pages)
SELECT ai_query('databricks-gpt-5-5',
         concat('Compare the two policies and list each coverage, limit, deductible, and clause as ',
                'Identical | Changed | Added | Removed, with impact and severity...',
                '\\n\\nPRIOR:\\n', ant.texto, '\\n\\nCURRENT:\\n', atu.texto),
         responseFormat => '{ "type": "json_schema", ... }')
FROM comparacao_renovacao ...;`

export default function Renovacao() {
  const { t } = useI18n()
  const [data, setData] = useState<Comparacoes | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [sel, setSel] = useState<string>('')
  const [filtro, setFiltro] = useState<string[]>(['Alterada', 'Incluída', 'Excluída'])
  const [cat, setCat] = useState<string>('Todas')

  useEffect(() => {
    get<Comparacoes>('/api/comparacoes').then((d) => { setData(d); setSel(d.pares[0]?.apolice_atual ?? '') }).catch((e) => setErr(String(e)))
  }, [])

  const par = data?.pares.find((p) => p.apolice_atual === sel)
  const difs = useMemo(() => data?.diferencas.filter((d) => d.apolice_atual === sel) ?? [], [data, sel])
  const cats = useMemo(() => ['Todas', ...Array.from(new Set(difs.map((d) => d.categoria)))], [difs])
  const visiveis = difs
    .filter((d) => filtro.includes(d.status) && (cat === 'Todas' || d.categoria === cat))
    .sort((a, b) => sevRank(a.severidade) - sevRank(b.severidade))

  return (
    <div className="space-y-6">
      <PageHeader eyebrow={t('Step 3 · Comparison', 'Etapa 3 · Comparação')} title={t('Renewal × prior policy', 'Renovação × apólice anterior')}
        subtitle={t('The agent pairs each renewal with the policy it replaces and compares amounts, coverages, limits, deductibles, and clauses, even when the layout and the order of sections change.', 'O agente pareia cada renovação com a apólice que ela substitui e compara valores, coberturas, limites, franquias e cláusulas, mesmo quando o layout e a ordem das seções mudam.')}
        right={data && (
          <div className="flex gap-2">
            {data.pares.map((p) => (
              <button key={p.apolice_atual} onClick={() => { setSel(p.apolice_atual); setCat('Todas') }}
                className={`flex items-center gap-2 px-4 py-2 rounded-xl border text-sm font-semibold ${sel === p.apolice_atual ? 'bg-brand-500 text-white border-brand-500' : 'bg-white border-terra-200 hover:border-brand-400'}`}>
                {p.ramo.startsWith('Riscos') ? <ShieldHalf size={16} /> : <Car size={16} />}{p.ramo.startsWith('Riscos') ? 'Cyber' : t('Fleet', 'Frota')}
              </button>
            ))}
          </div>
        )} />
      {err && <ErrorBox error={err} />}
      {!data && !err && <Loading />}
      {par && data && (
        <>
          <Card tour="renovacao-par" className="p-6">
            <div className="grid grid-cols-[1fr_auto_1fr] gap-6 items-center">
              <Lado titulo={t('Prior', 'Anterior')} id={par.apolice_anterior} seg={par.anterior_seguradora} cor={par.anterior_corretora} ini={par.anterior_inicio} fim={par.anterior_fim} pag={par.anterior_paginas} />
              <div className="flex flex-col items-center text-brand-600"><ArrowRight size={28} /><span className="text-xs font-semibold mt-1">{tv(par.tipo_movimento)}</span></div>
              <Lado titulo={t('Current', 'Atual')} id={par.apolice_atual} seg={par.atual_seguradora} cor={par.atual_corretora} ini={par.atual_inicio} fim={par.atual_fim} pag={par.atual_paginas} destaque={par.anterior_corretora !== par.atual_corretora} />
            </div>
            <div className="grid grid-cols-5 gap-3 mt-6">
              <Kpi label={t('Net premium', 'Prêmio líquido')} ant={brl(par.anterior_premio_liquido)} atu={brl(par.atual_premio_liquido)} delta={<Delta pct={par.var_premio_liquido_pct} />} />
              <Kpi label={t('Total premium', 'Prêmio total')} ant={brl(par.anterior_premio_total)} atu={brl(par.atual_premio_total)} delta={<Delta pct={par.var_premio_total_pct} />} />
              <Kpi label={t('Max. coverage limit', 'Limite máx. garantia')} ant={brl(par.anterior_lmg, 0)} atu={brl(par.atual_lmg, 0)} delta={<Delta pct={par.var_lmg_pct} invert />} />
              <Kpi label={t('Installments · 1st due date term', 'Parcelas · prazo 1º venc.')} ant={`${par.anterior_parcelas ?? '—'}x · ${par.anterior_prazo_pagamento ?? '—'}${t('d', 'd')}`} atu={`${par.atual_parcelas ?? '—'}x · ${par.atual_prazo_pagamento ?? '—'}${t('d', 'd')}`} />
              <Kpi label={t('Coverages · clauses', 'Coberturas · cláusulas')} ant={`${par.anterior_qtd_coberturas ?? '—'} · ${par.anterior_qtd_clausulas ?? '—'}`} atu={`${par.atual_qtd_coberturas ?? '—'} · ${par.atual_qtd_clausulas ?? '—'}`} />
            </div>
          </Card>

          {data.resumos[sel] && (
            <Card tour="resumo-ia" className="p-5 bg-brand-50 border-brand-200">
              <div className="text-xs font-semibold uppercase tracking-wide text-brand-700 mb-1">{t('AI-generated summary', 'Resumo gerado pela IA')}</div>
              <p className="text-sm text-terra-900 leading-relaxed">{data.resumos[sel]}</p>
            </Card>
          )}

          <div data-tour="filtro-status" className="grid grid-cols-4 gap-3">
            {STATUS.map((s) => {
              const n = difs.filter((d) => d.status === s).length
              const on = filtro.includes(s)
              return (
                <button key={s} onClick={() => setFiltro(on ? filtro.filter((x) => x !== s) : [...filtro, s])}
                  className={`rounded-2xl border p-4 text-left transition ${on ? 'bg-white border-brand-400 shadow-sm' : 'bg-terra-50 border-terra-200 opacity-60'}`}>
                  <Badge>{s}</Badge>
                  <div className="text-3xl font-bold mt-2">{n}</div>
                </button>
              )
            })}
          </div>

          <Card>
            <div className="flex items-center gap-2 p-4 border-b border-terra-200 flex-wrap">
              {cats.map((c) => (
                <button key={c} onClick={() => setCat(c)} className={`px-3 py-1 rounded-full text-xs font-semibold ${cat === c ? 'bg-terra-900 text-white' : 'bg-terra-100 text-terra-700 hover:bg-terra-200'}`}>{c}</button>
              ))}
              <span className="ml-auto text-xs text-terra-500">{visiveis.length} {t(visiveis.length === 1 ? 'item' : 'items', 'item(ns)')}</span>
            </div>
            <div className="divide-y divide-terra-100">
              {visiveis.map((d, i) => (
                <div key={i} className={`grid grid-cols-[200px_1fr_1fr_1fr] gap-4 p-4 text-sm ${/USD/.test(d.anterior + d.atual) && /R\$/.test(d.atual) ? 'bg-red-50/50' : ''}`}>
                  <div>
                    <div className="flex gap-1.5 flex-wrap"><Badge>{d.status}</Badge><Badge>{d.severidade}</Badge></div>
                    <div className="font-semibold mt-2">{d.item}</div>
                    <div className="text-xs text-terra-500">{d.categoria}</div>
                  </div>
                  <div><div className="text-xs text-terra-500 mb-1">{t('Prior', 'Anterior')}</div><div className="text-terra-700">{d.anterior || '—'}</div></div>
                  <div><div className="text-xs text-terra-500 mb-1">{t('Current', 'Atual')}</div><div className="text-terra-900 font-medium">{d.atual || '—'}</div></div>
                  <div><div className="text-xs text-terra-500 mb-1">{t('Impact', 'Impacto')}</div><div className="text-terra-700">{d.impacto}</div></div>
                </div>
              ))}
            </div>
          </Card>

          {par.ramo.startsWith('Riscos') && data.latam.length > 0 && <Latam latam={data.latam} prazos={data.prazos_latam} />}
        </>
      )}
      <BehindTheScenes code={CODE}>
        <p>{t('Numbers (premium, limit, terms) are compared by ', 'Os números (prêmio, limite, prazos) são comparados por ')}<b>{t('deterministic SQL', 'SQL determinístico')}</b>{t('. The text (coverages and clauses) is compared by the LLM with ', '. O texto (coberturas e cláusulas) é comparado pelo LLM com ')}<b>{t('structured output', 'saída estruturada')}</b>{t(', and the result is stored in the Delta table ', ', e o resultado fica gravado na tabela Delta ')}<code>diferencas_renovacao</code>{t(', auditable and queryable through Genie.', ', auditável e consultável pelo Genie.')}</p>
      </BehindTheScenes>
    </div>
  )
}

function sevRank(s: string) { return s === 'Alta' ? 0 : s === 'Média' ? 1 : s === 'Baixa' ? 2 : 3 }

function Lado({ titulo, id, seg, cor, ini, fim, pag, destaque }: { titulo: string; id: string; seg: string; cor: string; ini: string; fim: string; pag: number; destaque?: boolean }) {
  const { t } = useI18n()
  return (
    <div className="rounded-2xl bg-terra-50 p-4">
      <div className="text-xs font-semibold uppercase tracking-wide text-terra-500">{titulo}</div>
      <div className="text-xl font-bold mt-1">{t('Policy', 'Apólice')} {id}</div>
      <div className="text-sm text-terra-700">{seg}</div>
      <div className={`text-sm ${destaque ? 'text-orange-700 font-semibold' : 'text-terra-500'}`}>{t('Broker', 'Corretora')}: {cor}</div>
      <div className="text-xs text-terra-500 mt-1">{dt(ini)} → {dt(fim)} · {pag} {t(pag === 1 ? 'page' : 'pages', 'páginas')}</div>
    </div>
  )
}

function Kpi({ label, ant, atu, delta }: { label: string; ant: string; atu: string; delta?: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-terra-200 p-3">
      <div className="text-xs text-terra-500">{label}</div>
      <div className="text-xs text-terra-500 line-through mt-1">{ant}</div>
      <div className="font-bold">{atu}</div>
      {delta && <div className="text-sm">{delta}</div>}
    </div>
  )
}

function Latam({ latam, prazos }: { latam: Comparacoes['latam']; prazos: Comparacoes['prazos_latam'] }) {
  const { t } = useI18n()
  const max = Math.max(...latam.map((l) => Math.max(l.premio_liquido_2024_2025_usd, l.premio_liquido_2025_2026_usd)))
  return (
    <div className="grid grid-cols-[1fr_340px] gap-4">
      <Card tour="latam" className="p-5">
        <div className="font-semibold">{t('LATAM international program · net premium by country (USD)', 'Programa internacional LATAM · prêmio líquido por país (USD)')}</div>
        <div className="text-xs text-terra-500 mb-4">{t('Source: broker email with the renewal amounts, cross-checked against the policies', 'Fonte: e-mail da corretora com os valores de renovação, cruzado com as apólices')}</div>
        <div className="space-y-3">
          {latam.map((l) => {
            const pct = (100 * (l.premio_liquido_2025_2026_usd / l.premio_liquido_2024_2025_usd - 1))
            return (
              <div key={l.pais} className="grid grid-cols-[110px_1fr_90px_70px] gap-3 items-center text-sm">
                <span className="font-medium">{l.pais}</span>
                <div className="space-y-1">
                  <Bar value={l.premio_liquido_2024_2025_usd} max={max} color="bg-terra-200" />
                  <Bar value={l.premio_liquido_2025_2026_usd} max={max} />
                </div>
                <span className="text-right tabular-nums">{usd(l.premio_liquido_2025_2026_usd)}</span>
                <span className="text-right"><Delta pct={Math.round(pct * 100) / 100} /></span>
              </div>
            )
          })}
        </div>
        <div className="flex gap-4 text-xs text-terra-500 mt-4"><span className="flex items-center gap-1"><span className="w-3 h-2 bg-terra-200 rounded" />2024-25</span><span className="flex items-center gap-1"><span className="w-3 h-2 bg-brand-500 rounded" />2025-26</span><span>{t('Local max. limit', 'LMG local')}: {usd(latam[0]?.lmg_usd)}</span></div>
      </Card>
      <Card className="p-5">
        <div className="font-semibold mb-3">{t('Payment term by country (N02)', 'Prazo de pagamento por país (N02)')}</div>
        <table className="w-full text-sm"><tbody>
          {prazos.map((p) => (
            <tr key={p.pais} className="border-b border-terra-100"><td className="py-1.5">{p.pais}</td><td className="text-right font-semibold">{num(p.prazo_dias)} {t('days', 'dias')}</td></tr>
          ))}
        </tbody></table>
      </Card>
    </div>
  )
}
