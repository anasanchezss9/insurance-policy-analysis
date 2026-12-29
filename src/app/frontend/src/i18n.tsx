import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react'

// Language switch. English is the default; Portuguese stays available. The choice lives in
// the URL (?lang=pt|en) and in localStorage, so a link can open the app in a given language.
export type Lang = 'en' | 'pt'

const KEY = 'analise-apolices-lang'

function readLang(): Lang {
  const q = new URLSearchParams(window.location.search).get('lang')
  if (q === 'pt' || q === 'en') return q
  try {
    const saved = window.localStorage.getItem(KEY)
    if (saved === 'pt' || saved === 'en') return saved
  } catch {
    /* storage disabled: fall back to the default */
  }
  return 'en'
}

let current: Lang = readLang()

/** Current language, for helpers that run outside React (money and date formatting). */
export function currentLang(): Lang {
  return current
}

type Ctx = { lang: Lang; setLang: (l: Lang) => void }
const LangContext = createContext<Ctx>({ lang: 'en', setLang: () => {} })

export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(current)
  const setLang = useCallback((l: Lang) => {
    current = l
    setLangState(l)
    try {
      window.localStorage.setItem(KEY, l)
    } catch {
      /* ignore */
    }
    const q = new URLSearchParams(window.location.search)
    q.set('lang', l)
    history.replaceState(null, '', `${window.location.pathname}?${q}${window.location.hash}`)
  }, [])
  const value = useMemo(() => ({ lang, setLang }), [lang, setLang])
  return <LangContext.Provider value={value}>{children}</LangContext.Provider>
}

/** `t(english, portuguese)` picks the string for the current language. */
export function useI18n() {
  const { lang, setLang } = useContext(LangContext)
  const t = <T,>(en: T, pt: T): T => (lang === 'en' ? en : pt)
  return { lang, setLang, t }
}

const PT_EN: Record<string, string> = {
  'Crítico': 'Critical',
  'Não conforme': 'Non-compliant',
  'Não Conforme': 'Non-compliant',
  'Atenção': 'Attention',
  'Conforme': 'Compliant',
  'Idêntica': 'Identical',
  'Alterada': 'Changed',
  'Incluída': 'Added',
  'Excluída': 'Removed',
  'Alta': 'High',
  'Média': 'Medium',
  'Baixa': 'Low',
  'Informativa': 'Info',
  'Vigente': 'In force',
  'Vencida': 'Expired',
  'Substituída': 'Replaced',
  'Renovação': 'Renewal',
  'Riscos Cibernéticos': 'Cyber risks',
  'Automóvel - Frota': 'Fleet auto',
  'Automóvel Frota': 'Fleet auto',
  'Apólice': 'Policy',
  'Boleto': 'Invoice',
  'E-mail': 'Email',
  'Certificado': 'Certificate',
  'Proposta': 'Proposal',
  'Condições gerais': 'General conditions',
  'Seguradora': 'Insurer',
  'Corretora': 'Broker',
  'Homologada': 'Approved',
  'Gestão de vigência': 'Term management',
  'Emissão tempestiva': 'Timely issuance',
  'Prazo mínimo de pagamento': 'Minimum payment term',
  'Variação de prêmio na renovação': 'Premium change at renewal',
  'Manutenção de limites': 'Limits maintained',
  'Reemissão / troca de corretora': 'Reissue / broker change',
  'Aderência do boleto': 'Invoice match',
  'Prazo de pagamento LATAM': 'LATAM payment term',
  'Seguradoras e corretoras homologadas': 'Approved insurers and brokers',
  'Gestão de vigência ': 'Term management ',
  '🚨 30 dias': '🚨 30 days',
  '🚨 60 dias': '🚨 60 days',
  '🚨 90 dias': '🚨 90 days',
  '⚠️ 60 dias': '⚠️ 60 days',
  'ℹ️ 90 dias': 'ℹ️ 90 days',
}

/** Translates a status, type, or category value that comes from the data. Unknown values pass through. */
export function tv(value: string): string {
  if (current === 'pt') return value
  return PT_EN[value] ?? value
}

/** Currency with the R$ prefix. Keeps the BR number format in Portuguese and uses en-US in English. */
export const brl = (v: number | null | undefined, dec = 2) =>
  v == null ? '—' : 'R$ ' + v.toLocaleString(current === 'en' ? 'en-US' : 'pt-BR', { minimumFractionDigits: dec, maximumFractionDigits: dec })

export const usd = (v: number | null | undefined) =>
  v == null ? '—' : v.toLocaleString('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 2 })

export const num = (v: number | null | undefined, dec = 0) =>
  v == null ? '—' : v.toLocaleString(current === 'en' ? 'en-US' : 'pt-BR', { minimumFractionDigits: dec, maximumFractionDigits: dec })

const MESES_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** Date from a YYYY-MM-DD string: 10 Nov 2025 in English, 10/11/2025 in Portuguese. */
export const dt = (s: string | null | undefined) => {
  if (!s) return '—'
  const [y, m, d] = s.slice(0, 10).split('-')
  if (current === 'en') return `${Number(d)} ${MESES_EN[Number(m) - 1]} ${y}`
  return `${d}/${m}/${y}`
}
