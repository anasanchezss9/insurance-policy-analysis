import { currentLang } from './i18n'

/** Adds ?lang= to a URL so the backend answers in the language the user chose. */
export const withLang = (url: string) => `${url}${url.includes('?') ? '&' : '?'}lang=${currentLang()}`

export async function get<T>(url: string): Promise<T> {
  const r = await fetch(withLang(url))
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`)
  return r.json()
}

export async function post<T>(url: string, body: unknown): Promise<T> {
  const r = await fetch(withLang(url), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`)
  return r.json()
}

export { brl, usd, num, dt } from './i18n'

export type Overview = {
  documentos: { documentos: number; paginas: number; apolices: number; boletos: number }
  achados: { status: string; n: number }[]
  diferencas: { status: string; n: number }[]
  alertas: { apolice_id: string; ramo_seguro: string; nome_seguradora: string; data_vencimento: string; dias_para_vencer: number; alerta_vencimento: string; situacao: string }[]
  workspace: string
  genie_space_id: string
  data_referencia: string
}

export type Documento = {
  arquivo: string; ramo: string; tipo_documento: string; paginas: number; numero_apolice: string | null
  seguradora: string | null; corretora: string | null; data_emissao: string | null; vigencia_inicio: string | null
  vigencia_fim: string | null; premio_total: number | null; resumo_documento: string; tamanho_bytes: number
}

export type Achado = {
  apolice_id: string; ramo: string; norma: string; status: string; evidencia: string; acao: string | null
  arquivo: string | null; norma_titulo: string; norma_descricao: string; prioridade: number
}

export type Apolice = {
  nome_seguradora: string; ramo_seguro: string; apolice_id: string; corretora: string; data_inicio: string
  data_vencimento: string; dias_para_vencer: number; situacao: string; substituida_por: string | null
  alerta_vencimento: string; valor_premio_liquido: number; valor_premio_total: number; limite_cobertura: number
  status_compliance: string; resumo_riscos: string
}

export type Par = Record<string, any> & { ramo: string; apolice_anterior: string; apolice_atual: string; tipo_movimento: string }
export type Diferenca = { ramo: string; apolice_anterior: string; apolice_atual: string; categoria: string; item: string; status: string; anterior: string; atual: string; impacto: string; severidade: string }
