import { useEffect, useState } from 'react'
import { Car, FileText, ShieldHalf } from 'lucide-react'
import { get, type Documento } from '../api'
import { brl, dt, num, tv, useI18n } from '../i18n'
import { Badge, BehindTheScenes, Card, ErrorBox, Loading, PageHeader } from '../components/ui'

type Detalhe = {
  arquivo: string; ramo: string; paginas: number
  campos: Record<string, any> | null
  elementos: { tipo: string; n: number }[]
  amostra_texto: string
}

const CODE = `-- 1) Read the PDFs from the Volume (source: Google Drive)
CREATE OR REPLACE TABLE documentos_parseados AS
SELECT path,
       ai_parse_document(content, map('version', '2.0')) AS parsed   -- OCR + layout + tables
FROM READ_FILES('/Volumes/.../analise_apolices/documentos/',
                format => 'binaryFile', recursiveFileLookup => true);

-- 2) Structured extraction, whatever the insurer's layout
SELECT arquivo,
       ai_query('databricks-gpt-5-5',
                concat('Extract the policy fields...', texto),
                responseFormat => '{ "type": "json_schema", ... }') AS extracao
FROM documentos_texto;`

export default function Documentos() {
  const { t } = useI18n()
  const [docs, setDocs] = useState<Documento[] | null>(null)
  const [sel, setSel] = useState<Documento | null>(null)
  const [det, setDet] = useState<Detalhe | null>(null)
  const [tab, setTab] = useState<'campos' | 'parse'>('campos')
  const [err, setErr] = useState<string | null>(null)

  const TIPO_LABEL: Record<string, string> = {
    apolice: t('Policy', 'Apólice'), boleto: t('Invoice', 'Boleto'), email: t('Email', 'E-mail'), certificado: t('Certificate', 'Certificado'),
    proposta: t('Proposal', 'Proposta'), condicoes_gerais: t('General conditions', 'Condições gerais'),
  }

  useEffect(() => {
    get<Documento[]>('/api/documentos').then((d) => { setDocs(d); setSel(d.find((x) => x.arquivo.startsWith('cyber_apolice_2025')) ?? d[0]) }).catch((e) => setErr(String(e)))
  }, [])
  useEffect(() => {
    if (!sel) return
    setDet(null)
    get<Detalhe>(`/api/documentos/${encodeURIComponent(sel.arquivo)}`).then(setDet).catch((e) => setErr(String(e)))
  }, [sel])

  return (
    <div className="space-y-6">
      <PageHeader eyebrow={t('Step 1 · Reading', 'Etapa 1 · Leitura')} title={t('Documents received from the insurance team', 'Documentos recebidos do time de Seguros')}
        subtitle={t(
          'The PDFs from Google Drive (policies, invoices, emails, and general conditions) are read with ai_parse_document. No template per insurer: the same pipeline reads policies from different insurers, scanned invoices, and emails.',
          'Os PDFs do Google Drive (apólices, boletos, e-mails e condições gerais) são lidos com ai_parse_document. Nenhum template por seguradora: o mesmo pipeline lê apólices de seguradoras diferentes, boletos escaneados e e-mails.',
        )} />
      {err && <ErrorBox error={err} />}
      {!docs && !err && <Loading />}
      {docs && (
        <div className="grid grid-cols-[340px_1fr] gap-6">
          <div data-tour="lista-docs" className="space-y-4">
            {(['cyber', 'frota'] as const).map((ramo) => (
              <Card key={ramo} className="p-3">
                <div className="flex items-center gap-2 px-2 py-1 font-semibold text-sm">
                  {ramo === 'cyber' ? <ShieldHalf size={16} className="text-brand-600" /> : <Car size={16} className="text-brand-600" />}
                  {ramo === 'cyber' ? t('Cyber Risks (Aurora)', 'Riscos Cibernéticos (Aurora)') : t('Fleet Auto (Meridiano)', 'Automóvel - Frota (Meridiano)')}
                </div>
                <div className="mt-1 space-y-1">
                  {docs.filter((d) => d.ramo === ramo).map((d) => (
                    <button key={d.arquivo} onClick={() => setSel(d)} className={`w-full text-left px-3 py-2 rounded-lg text-sm transition ${sel?.arquivo === d.arquivo ? 'bg-brand-50 ring-1 ring-brand-400' : 'hover:bg-terra-50'}`}>
                      <div className="flex items-center gap-2">
                        <FileText size={14} className="text-terra-500 shrink-0" />
                        <span className="truncate font-medium">{d.arquivo.replace(/^(cyber|frota)_/, '').replace('.pdf', '')}</span>
                      </div>
                      <div className="flex items-center gap-2 mt-1 pl-6">
                        <Badge tone="x">{TIPO_LABEL[d.tipo_documento] ?? d.tipo_documento}</Badge>
                        <span className="text-xs text-terra-500">{d.paginas} {t('pp.', 'pág.')}</span>
                      </div>
                    </button>
                  ))}
                </div>
              </Card>
            ))}
          </div>

          {sel && (
            <div data-tour="doc-aberto" className="grid grid-cols-2 gap-4 min-w-0">
              <Card className="overflow-hidden h-[78vh]">
                <iframe title="pdf" src={`/api/pdf/${sel.ramo}/${encodeURIComponent(sel.arquivo)}#view=FitH`} className="w-full h-full" />
              </Card>
              <Card className="h-[78vh] flex flex-col overflow-hidden">
                <div className="flex border-b border-terra-200">
                  {(['campos', 'parse'] as const).map((k) => (
                    <button key={k} onClick={() => setTab(k)} className={`px-5 py-3 text-sm font-semibold ${tab === k ? 'text-brand-600 border-b-2 border-brand-500' : 'text-terra-500'}`}>
                      {k === 'campos' ? t('Extracted fields (ai_query)', 'Campos extraídos (ai_query)') : t('Inside ai_parse_document', 'Por dentro do ai_parse_document')}
                    </button>
                  ))}
                </div>
                <div className="flex-1 overflow-auto p-5">
                  {!det ? <Loading /> : tab === 'campos' ? <Campos c={det.campos} /> : <Parse d={det} />}
                </div>
              </Card>
            </div>
          )}
        </div>
      )}
      <BehindTheScenes code={CODE}>
        <p>{t('The files sit in a ', 'Os arquivos ficam num ')}<b>{t('Unity Catalog Volume', 'Volume do Unity Catalog')}</b>{t(', with permissions, audit, and lineage. At a customer, they arrive through the ', ', com permissões, auditoria e linhagem. Num cliente, eles chegam pelo ')}<b>{t('Google Drive connector', 'conector do Google Drive')}</b>{t(' (or SharePoint), with no manual download.', ' (ou SharePoint), sem download manual.')}</p>
        <p>{t('ai_parse_document returns elements (text, tables, headers, figures) with coordinates. Then ', 'ai_parse_document devolve elementos (texto, tabelas, cabeçalhos, figuras) com coordenadas. Em seguida, ')}<code>ai_query</code>{t(' with a ', ' com ')}<b>JSON Schema</b>{t(' makes sure every document becomes the same table format.', ' garante que todo documento vire o mesmo formato de tabela.')}</p>
      </BehindTheScenes>
    </div>
  )
}

function Field({ k, v }: { k: string; v: any }) {
  return (
    <div className="py-2 border-b border-terra-100 grid grid-cols-[170px_1fr] gap-3 text-sm">
      <div className="text-terra-500">{k}</div>
      <div className="font-medium break-words">{v ?? <span className="text-terra-200">—</span>}</div>
    </div>
  )
}

function Campos({ c }: { c: Record<string, any> | null }) {
  const { t } = useI18n()
  const TIPO_LABEL: Record<string, string> = {
    apolice: t('Policy', 'Apólice'), boleto: t('Invoice', 'Boleto'), email: t('Email', 'E-mail'), certificado: t('Certificate', 'Certificado'),
    proposta: t('Proposal', 'Proposta'), condicoes_gerais: t('General conditions', 'Condições gerais'),
  }
  if (!c) return <div className="text-terra-500">{t('No extraction.', 'Sem extração.')}</div>
  return (
    <div className="space-y-5">
      <div className="rounded-xl bg-brand-50 p-4 text-sm text-terra-700">{c.resumo_documento}</div>
      <div>
        <Field k={t('Type', 'Tipo')} v={TIPO_LABEL[c.tipo_documento] ?? c.tipo_documento} />
        <Field k={t('Line of business', 'Ramo')} v={tv(c.ramo)} />
        <Field k={t('Policy no.', 'Nº apólice')} v={c.numero_apolice} />
        <Field k={t('Prior policy', 'Apólice anterior')} v={c.apolice_anterior} />
        <Field k={t('Insurer', 'Seguradora')} v={c.seguradora} />
        <Field k={t('Broker', 'Corretora')} v={c.corretora} />
        <Field k={t('Issued', 'Emissão')} v={c.data_emissao && dt(c.data_emissao)} />
        <Field k={t('Term', 'Vigência')} v={c.vigencia_inicio && `${dt(c.vigencia_inicio)} → ${dt(c.vigencia_fim)}`} />
        <Field k={t('Net premium', 'Prêmio líquido')} v={c.premio_liquido != null && brl(c.premio_liquido)} />
        <Field k={t('Total premium', 'Prêmio total')} v={c.premio_total != null && brl(c.premio_total)} />
        <Field k={t('Max. coverage limit', 'Limite máx. garantia')} v={c.limite_maximo_garantia != null && brl(c.limite_maximo_garantia, 0)} />
        <Field k={t('Deductible', 'Franquia')} v={c.franquia_principal} />
        <Field k={t('Countries', 'Países')} v={c.paises_cobertos?.length ? c.paises_cobertos.join(', ') : null} />
      </div>
      {c.parcelas?.length > 0 && (
        <div>
          <div className="font-semibold text-sm mb-2">{t('Installments / invoices', 'Parcelas / boletos')}</div>
          <table className="w-full text-sm"><tbody>
            {c.parcelas.map((p: any, i: number) => (
              <tr key={i} className="border-b border-terra-100"><td className="py-1.5">{p.numero ?? i + 1}{t('', 'ª')}</td><td>{dt(p.vencimento)}</td><td className="text-right font-medium">{brl(p.valor)}</td></tr>
            ))}
          </tbody></table>
        </div>
      )}
      {c.coberturas?.length > 0 && (
        <div>
          <div className="font-semibold text-sm mb-2">{t('Coverages', 'Coberturas')} ({c.coberturas.length})</div>
          <div className="space-y-1.5">
            {c.coberturas.map((cb: any, i: number) => (
              <div key={i} className="text-xs rounded-lg bg-terra-50 px-3 py-2"><b>{cb.nome}</b>{cb.limite && <span className="text-terra-500"> · {cb.limite}</span>}{cb.franquia && <span className="text-terra-500"> · {t('deductible', 'franquia')}: {cb.franquia}</span>}</div>
            ))}
          </div>
        </div>
      )}
      {c.observacoes_relevantes?.length > 0 && (
        <div>
          <div className="font-semibold text-sm mb-2">{t('Audit notes', 'Observações para auditoria')}</div>
          <ul className="list-disc pl-5 text-sm space-y-1 text-terra-700">{c.observacoes_relevantes.map((o: string, i: number) => <li key={i}>{o}</li>)}</ul>
        </div>
      )}
    </div>
  )
}

function Parse({ d }: { d: Detalhe }) {
  const { t, lang } = useI18n()
  const total = d.elementos.reduce((s, e) => s + e.n, 0)
  return (
    <div className="space-y-5">
      <div className="grid grid-cols-3 gap-3">
        <div className="rounded-xl bg-terra-50 p-3"><div className="text-xs text-terra-500">{t('Pages', 'Páginas')}</div><div className="text-2xl font-bold">{d.paginas}</div></div>
        <div className="rounded-xl bg-terra-50 p-3"><div className="text-xs text-terra-500">{t('Elements', 'Elementos')}</div><div className="text-2xl font-bold">{num(total)}</div></div>
        <div className="rounded-xl bg-terra-50 p-3"><div className="text-xs text-terra-500">{t('Tables', 'Tabelas')}</div><div className="text-2xl font-bold">{d.elementos.find((e) => e.tipo === 'table')?.n ?? 0}</div></div>
      </div>
      <div>
        <div className="font-semibold text-sm mb-2">{t('Element types detected', 'Tipos de elemento detectados')}</div>
        <div className="space-y-2">
          {d.elementos.map((e) => (
            <div key={e.tipo} className="grid grid-cols-[130px_1fr_50px] items-center gap-3 text-sm">
              <span className="font-mono text-xs">{e.tipo}</span>
              <div className="h-2.5 bg-terra-100 rounded-full"><div className="h-full bg-brand-500 rounded-full" style={{ width: `${(100 * e.n) / total}%` }} /></div>
              <span className="text-right text-terra-500">{e.n}</span>
            </div>
          ))}
        </div>
      </div>
      <div>
        <div className="font-semibold text-sm mb-2">{t('Source text as received, in Portuguese (start)', 'Texto reconstruído (início)')}</div>
        <pre className="text-xs bg-terra-50 rounded-xl p-4 whitespace-pre-wrap max-h-[40vh] overflow-auto leading-relaxed" lang={lang === 'en' ? 'en' : 'pt-BR'}>{d.amostra_texto.replace(/<[^>]+>/g, ' ').replace(/[ \t]+/g, ' ')}</pre>
      </div>
    </div>
  )
}
