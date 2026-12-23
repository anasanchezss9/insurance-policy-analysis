import { useEffect, useState } from 'react'
import { Bot, FileSearch, FileText, GitCompare, Home, Layers, ShieldAlert, Sparkles, UploadCloud, MessagesSquare, Route } from 'lucide-react'
import { gravarRoteiroNaUrl, lerRoteiroDaUrl, Roteiro } from './components/Roteiro'
import { PASSOS } from './roteiro'
import Inicio from './pages/Inicio'
import Documentos from './pages/Documentos'
import AoVivo from './pages/AoVivo'
import Renovacao from './pages/Renovacao'
import Compliance from './pages/Compliance'
import Relatorio from './pages/Relatorio'
import Agente from './pages/Agente'
import Genie from './pages/Genie'
import Arquitetura from './pages/Arquitetura'
import { useI18n, type Lang } from './i18n'

export type PageKey = 'inicio' | 'documentos' | 'aovivo' | 'renovacao' | 'compliance' | 'relatorio' | 'agente' | 'genie' | 'arquitetura'

const NAV: { key: PageKey; en: string; pt: string; icon: typeof Home; step?: string }[] = [
  { key: 'inicio', en: 'Overview', pt: 'Visão geral', icon: Home },
  { key: 'documentos', en: 'Documents', pt: 'Documentos', icon: FileSearch, step: '1' },
  { key: 'aovivo', en: 'Process live', pt: 'Processar ao vivo', icon: UploadCloud, step: '2' },
  { key: 'renovacao', en: 'Compare renewal', pt: 'Comparar renovação', icon: GitCompare, step: '3' },
  { key: 'compliance', en: 'Compliance & alerts', pt: 'Compliance & alertas', icon: ShieldAlert, step: '4' },
  { key: 'relatorio', en: 'Executive report', pt: 'Relatório executivo', icon: FileText, step: '5' },
  { key: 'agente', en: 'Insurance agent', pt: 'Agente de seguros', icon: Bot, step: '6' },
  { key: 'genie', en: 'Genie (self-service)', pt: 'Genie (self-service)', icon: MessagesSquare, step: '7' },
  { key: 'arquitetura', en: 'Architecture & value', pt: 'Arquitetura & valor', icon: Layers },
]

function LangSwitch() {
  const { lang, setLang } = useI18n()
  const opts: { v: Lang; label: string }[] = [{ v: 'en', label: 'EN' }, { v: 'pt', label: 'PT' }]
  return (
    <div role="group" aria-label="Language / Idioma" className="inline-flex rounded-lg bg-white/10 p-0.5 text-[11px] font-semibold">
      {opts.map((o) => (
        <button key={o.v} onClick={() => setLang(o.v)} aria-pressed={lang === o.v}
          className={`px-2.5 py-1 rounded-md transition ${lang === o.v ? 'bg-white text-terra-900' : 'text-terra-100 hover:bg-white/10'}`}>{o.label}</button>
      ))}
    </div>
  )
}

const INICIO = lerRoteiroDaUrl(PASSOS.length)

export default function App() {
  const { t } = useI18n()
  const [page, setPage] = useState<PageKey>(() => (INICIO.ativo ? PASSOS[INICIO.passo - 1].aba as PageKey : (window.location.hash.slice(1) as PageKey) || 'inicio'))
  const [roteiro, setRoteiro] = useState(INICIO.ativo)
  const [passo, setPasso] = useState(INICIO.passo)
  useEffect(() => gravarRoteiroNaUrl(page, roteiro, passo), [page, roteiro, passo])
  const irParaPasso = (n: number) => {
    setPasso(n)
    setPage(PASSOS[n - 1].aba as PageKey)
  }
  useEffect(() => {
    window.location.hash = page
    window.scrollTo({ top: 0 })
  }, [page])
  useEffect(() => {
    const onHash = () => setPage((window.location.hash.slice(1) as PageKey) || 'inicio')
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  return (
    <div className="min-h-screen flex">
      <aside className="w-64 shrink-0 bg-terra-900 text-terra-100 flex flex-col sticky top-0 h-screen">
        <div className="px-5 pt-6 pb-5 border-b border-white/10">
          <div className="flex items-center gap-2">
            <div className="w-9 h-9 rounded-xl bg-brand-500 flex items-center justify-center"><Sparkles size={18} className="text-white" /></div>
            <div>
              <div className="font-bold text-white leading-tight">BricksCare S.A.</div>
              <div className="text-[11px] text-terra-200">{t('Insurance policy analysis agent · fictional company', 'Agente de Análise de Apólices · empresa fictícia')}</div>
            </div>
          </div>
          <div className="mt-4"><LangSwitch /></div>
        </div>
        <nav className="flex-1 p-3 space-y-1 overflow-auto">
          {NAV.map(({ key, en, pt, icon: Icon, step }) => (
            <button
              key={key}
              onClick={() => setPage(key)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm transition ${page === key ? 'bg-brand-500 text-white shadow' : 'hover:bg-white/5 text-terra-200'}`}
            >
              <Icon size={17} />
              <span className="flex-1 text-left">{t(en, pt)}</span>
              {step && <span className={`text-[10px] w-5 h-5 rounded-full flex items-center justify-center ${page === key ? 'bg-white/25' : 'bg-white/10'}`}>{step}</span>}
            </button>
          ))}
        </nav>
        <div className="px-3 pb-3">
          <button
            onClick={() => { if (roteiro) setRoteiro(false); else { irParaPasso(1); setRoteiro(true) } }}
            title={t('Guided demo: the app walks you through the presentation step by step (?roteiro=1)', 'Demo guiada: o app conduz a apresentação passo a passo (?roteiro=1)')}
            className={`w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold border transition ${roteiro ? 'bg-brand-500 border-brand-500 text-white' : 'border-white/20 text-terra-100 hover:bg-white/5'}`}
          >
            <Route size={16} /> {t('Guided demo', 'Roteiro')}
          </button>
        </div>
        <div className="p-4 border-t border-white/10 text-[11px] text-terra-200 leading-relaxed">
          <div className="flex items-center gap-2 mb-1"><span className="w-2 h-2 rounded-full bg-dbx" /> Powered by Databricks</div>
          Unity Catalog · ai_parse_document · ai_query · Foundation Model API · Genie · Databricks Apps
        </div>
      </aside>
      <main className="flex-1 min-w-0 p-8 max-w-[1400px]">
        <div key={page} className="fade-in">
          {page === 'inicio' && <Inicio go={setPage} />}
          {page === 'documentos' && <Documentos />}
          {page === 'aovivo' && <AoVivo />}
          {page === 'renovacao' && <Renovacao />}
          {page === 'compliance' && <Compliance />}
          {page === 'relatorio' && <Relatorio />}
          {page === 'agente' && <Agente />}
          {page === 'genie' && <Genie />}
          {page === 'arquitetura' && <Arquitetura />}
        </div>
      </main>
      {roteiro && <Roteiro passos={PASSOS} passo={passo} onPasso={irParaPasso} onSair={() => setRoteiro(false)} />}
    </div>
  )
}
