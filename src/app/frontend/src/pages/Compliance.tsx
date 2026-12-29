import { useEffect, useState } from 'react'
import { BookOpen, Mail } from 'lucide-react'
import { get, type Achado, type Apolice } from '../api'
import { brl, dt, tv, useI18n } from '../i18n'
import { Badge, BehindTheScenes, Card, ErrorBox, Loading, PageHeader } from '../components/ui'

type Norma = { codigo: string; norma: string; descricao: string; parametro: string; severidade_padrao: string; fonte: string }

const CODE = `-- The compliance guide becomes a versioned table: the insurance team tunes parameters without code
SELECT * FROM normas_seguros;   -- N01 minimum term 60d, N04 increase > 10%, N07 90/60/30 alerts...

-- Example: N01 · minimum payment term
SELECT apolice_id, 'N01' AS norma,
       CASE WHEN prazo_pagamento_dias < 60 THEN 'Non-compliant' ELSE 'Compliant' END AS status,
       concat('1st due date ', primeiro_vencimento, ', ', prazo_pagamento_dias, ' days after issue') AS evidencia
FROM apolices;

-- In production: daily Job + email alert (Databricks SQL Alerts)
SELECT * FROM achados_compliance WHERE status IN ('Crítico', 'Não conforme');`

const ORDEM = ['Crítico', 'Não conforme', 'Atenção', 'Conforme']

export default function Compliance() {
  const { t } = useI18n()
  const [ap, setAp] = useState<Apolice[] | null>(null)
  const [ach, setAch] = useState<Achado[] | null>(null)
  const [normas, setNormas] = useState<Norma[]>([])
  const [err, setErr] = useState<string | null>(null)
  const [st, setSt] = useState<string>('pendentes')
  const [norma, setNorma] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([get<Apolice[]>('/api/apolices'), get<Achado[]>('/api/achados'), get<Norma[]>('/api/normas')])
      .then(([a, b, c]) => { setAp(a); setAch(b); setNormas(c) }).catch((e) => setErr(String(e)))
  }, [])

  const lista = (ach ?? [])
    .filter((a) => (st === 'pendentes' ? a.status !== 'Conforme' : st === 'todos' ? true : a.status === st))
    .filter((a) => !norma || a.norma === norma)
    .sort((a, b) => ORDEM.indexOf(a.status) - ORDEM.indexOf(b.status))

  return (
    <div className="space-y-6">
      <PageHeader eyebrow={t('Step 4 · Compliance', 'Etapa 4 · Compliance')} title={t('Validation against the compliance guide', 'Validação contra o Guia de Normas')}
        subtitle={t('Every policy and invoice is checked against the internal rules: payment term, timely issuance, premium change, limits, approved partners, and 90/60/30-day expiries.', 'Cada apólice e boleto é checado contra as regras internas: prazo de pagamento, emissão tempestiva, variação de prêmio, limites, parceiros homologados e vencimentos de 90/60/30 dias.')} />
      {err && <ErrorBox error={err} />}
      {(!ap || !ach) && !err && <Loading />}
      {ap && ach && (
        <>
          <div data-tour="vigencias"><Timeline ap={ap} /></div>

          <div className="grid grid-cols-4 gap-3">
            {ORDEM.map((s) => (
              <button key={s} onClick={() => setSt(st === s ? 'pendentes' : s)} className={`rounded-2xl border p-4 text-left transition ${st === s ? 'border-brand-500 bg-white shadow' : 'border-terra-200 bg-white hover:border-brand-300'}`}>
                <Badge>{s}</Badge>
                <div className="text-3xl font-bold mt-2">{ach.filter((a) => a.status === s).length}</div>
              </button>
            ))}
          </div>

          <div className="grid grid-cols-[1fr_340px] gap-6">
            <Card tour="achados">
              <div className="flex items-center gap-2 p-4 border-b border-terra-200">
                <span className="font-semibold">{t('Findings', 'Achados')}</span>
                {norma && <button onClick={() => setNorma(null)} className="text-xs bg-terra-900 text-white rounded-full px-2 py-0.5">{norma} ✕</button>}
                <select value={st} onChange={(e) => setSt(e.target.value)} className="ml-auto text-sm border border-terra-200 rounded-lg px-2 py-1">
                  <option value="pendentes">{t('Open items only', 'Somente pendências')}</option>
                  <option value="todos">{t('All', 'Todos')}</option>
                  {ORDEM.map((s) => <option key={s} value={s}>{tv(s)}</option>)}
                </select>
              </div>
              <div className="divide-y divide-terra-100">
                {lista.map((a, i) => (
                  <div key={i} className="p-4 grid grid-cols-[120px_1fr] gap-4 text-sm fade-in">
                    <div className="space-y-1.5">
                      <Badge>{a.status}</Badge>
                      <div className="font-mono text-xs text-terra-500">{a.norma}</div>
                    </div>
                    <div>
                      <div className="font-semibold">{tv(a.norma_titulo)} · <span className="text-terra-500 font-normal">{tv(a.ramo)} · {t('policy', 'apólice')} {a.apolice_id}</span></div>
                      <div className="text-terra-900 mt-1">{a.evidencia}</div>
                      {a.acao && <div className="text-terra-500 mt-1">→ {a.acao}</div>}
                      {a.arquivo && <div className="text-[11px] text-terra-500 mt-1 font-mono">{t('source', 'fonte')}: {a.arquivo}</div>}
                    </div>
                  </div>
                ))}
                {lista.length === 0 && <div className="p-8 text-center text-terra-500 text-sm">{t('No findings for this filter.', 'Nenhum achado nesse filtro.')}</div>}
              </div>
            </Card>
            <div className="space-y-4">
              <Card tour="normas" className="p-4">
                <div className="flex items-center gap-2 font-semibold mb-3"><BookOpen size={16} className="text-brand-600" />{t('Compliance guide (demo)', 'Guia de Normas (demo)')}</div>
                <div className="space-y-2">
                  {normas.map((n) => (
                    <button key={n.codigo} onClick={() => setNorma(norma === n.codigo ? null : n.codigo)} className={`w-full text-left rounded-xl px-3 py-2 text-sm border ${norma === n.codigo ? 'border-brand-500 bg-brand-50' : 'border-transparent hover:bg-terra-50'}`}>
                      <div className="font-semibold"><span className="font-mono text-brand-700">{n.codigo}</span> {tv(n.norma)}</div>
                      <div className="text-xs text-terra-500">{tv(n.descricao)}</div>
                    </button>
                  ))}
                </div>
                <div className="text-[11px] text-terra-500 mt-3">{t('Sample rules for a corporate insurance team. At a customer, replace them with their own compliance guide.', 'Regras de exemplo de uma área de Seguros Corporativos. Num cliente, substitua pelo Guia de Normas dele.')}</div>
              </Card>
              <Card className="p-4 bg-dbx-dark text-white border-none">
                <div className="flex items-center gap-2 font-semibold"><Mail size={16} />{t('Automatic alert', 'Alerta automático')}</div>
                <div className="text-sm text-slate-300 mt-2">{t('In production, a daily Job re-evaluates the rules and a ', 'Em produção, um Job diário reavalia as regras e um ')}<b>SQL Alert</b>{t(' emails the team when a Critical finding or a 90/60/30-day expiry appears.', ' envia e-mail ao time quando surge um achado Crítico ou um vencimento de 90/60/30 dias.')}</div>
              </Card>
            </div>
          </div>
        </>
      )}
      <BehindTheScenes code={CODE}>
        <p>{t('The rules are ', 'As regras são ')}<b>{t('transparent SQL', 'SQL transparente')}</b>{t(' over Delta tables: the same result shows up in the app, in Genie, and in the report. The LLM is used only where there is free text (clause comparison and drafting the opinion).', ' sobre tabelas Delta: o mesmo resultado aparece no app, no Genie e no relatório. O LLM entra só onde há texto livre (comparação de cláusulas e redação do parecer).')}</p>
      </BehindTheScenes>
    </div>
  )
}

function Timeline({ ap }: { ap: Apolice[] }) {
  const { t } = useI18n()
  const ts = (s: string) => new Date(s).getTime()
  const min = Math.min(...ap.map((a) => ts(a.data_inicio)))
  const max = Math.max(...ap.map((a) => ts(a.data_vencimento)), Date.now()) + 30 * 864e5
  const pos = (v: number) => `${(100 * (v - min)) / (max - min)}%`
  const hoje = Date.now()
  const anos = []
  for (let y = new Date(min).getUTCFullYear() + 1; y <= new Date(max).getUTCFullYear(); y++) anos.push(Date.UTC(y, 0, 1))
  return (
    <Card className="p-5">
      <div className="font-semibold mb-4">{t('Terms and expiry alerts', 'Vigências e alertas de vencimento')}</div>
      <div className="relative">
        <div className="absolute inset-y-0 left-[280px] right-0">
          {anos.map((y) => <div key={y} className="absolute inset-y-0 border-l border-dashed border-terra-200" style={{ left: pos(y) }}><span className="absolute -top-5 -translate-x-1/2 text-[11px] text-terra-500">{new Date(y).getUTCFullYear()}</span></div>)}
          <div className="absolute inset-y-0 border-l-2 border-dbx z-10" style={{ left: pos(hoje) }}><span className="absolute -bottom-5 -translate-x-1/2 text-[11px] font-semibold text-dbx">{t('today', 'hoje')}</span></div>
        </div>
        <div className="space-y-3 pt-2 pb-4">
          {ap.map((a) => {
            const cor = a.situacao === 'Substituída' ? 'bg-slate-300' : a.dias_para_vencer < 0 ? 'bg-red-500' : a.dias_para_vencer <= 30 ? 'bg-red-500' : a.dias_para_vencer <= 90 ? 'bg-amber-400' : 'bg-brand-500'
            return (
              <div key={a.apolice_id} className="grid grid-cols-[280px_1fr] items-center">
                <div className="pr-4">
                  <div className="text-sm font-semibold">{a.ramo_seguro.startsWith('Riscos') ? 'Cyber' : t('Fleet', 'Frota')} · {a.apolice_id}</div>
                  <div className="flex items-center gap-2 mt-0.5"><Badge>{a.situacao}</Badge><span className="text-xs text-terra-500">{brl(a.valor_premio_total, 0)}</span></div>
                </div>
                <div className="relative h-8">
                  <div className={`absolute h-full rounded-lg ${cor} flex items-center px-2 text-[11px] text-white font-medium whitespace-nowrap overflow-hidden`} style={{ left: pos(ts(a.data_inicio)), width: `calc(${pos(ts(a.data_vencimento))} - ${pos(ts(a.data_inicio))})` }}>
                    {dt(a.data_inicio)} → {dt(a.data_vencimento)}
                  </div>
                  {a.situacao !== 'Substituída' && a.alerta_vencimento && (
                    <span className="absolute top-1/2 -translate-y-1/2 ml-2 text-xs font-semibold whitespace-nowrap" style={{ left: pos(ts(a.data_vencimento)) }}>
                      {tv(a.alerta_vencimento)}
                    </span>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </Card>
  )
}
