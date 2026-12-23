#!/usr/bin/env python3
"""Gera os 13 PDFs fictícios da BricksCare S.A. (Frota + Cyber).

Todos os nomes, CNPJs, números de apólice, valores e pessoas são inventados. Os
documentos reproduzem a estrutura de apólices, boletos e e-mails reais do mercado
para que o pipeline (ai_parse_document + ai_query) encontre os mesmos tipos de
achado que encontraria num cliente: renovação com mudança de moeda nos limites
locais, boleto com prazo curto, boleto escaneado divergente, troca de corretora.

Requisitos: Google Chrome (print-to-pdf), pdftoppm (poppler), ffmpeg e sips (macOS)
para o boleto escaneado.

    python3 gerar_documentos.py            # gera em ./documentos/{frota,cyber}
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
OUT = Path(__file__).parent / "documentos"

# ---------------------------------------------------------------- entidades fictícias
SEG = {
    "nome": "BRICKSCARE S.A.",
    "nome_curto": "BricksCare S.A.",
    "cnpj": "11.222.333/0001-81",
    "end": "AV. DAS NAÇÕES LAKEHOUSE, 2026 – TORRE DELTA, 12º ANDAR – VILA OLÍMPIA – SÃO PAULO – SP – CEP 04551-000",
}
COSSEG_2024 = ["BRICKSCARE LOGÍSTICA LTDA (CNPJ 22.333.444/0001-05)"]
COSSEG_2025 = COSSEG_2024 + [
    "BRICKSCARE PAY SERVIÇOS FINANCEIROS LTDA (CNPJ 33.444.555/0001-10)",
    "BRICKSCARE INDÚSTRIA S.A. (CNPJ 44.555.666/0001-29)",
]
LATAM = [
    ("Argentina", "BRICKSCARE ARGENTINA S.A. – CUIT 30-71234567-9"),
    ("Chile", "BRICKSCARE CHILE SpA – RUT 77.123.456-7"),
    ("Uruguai", "BRICKSCARE URUGUAY S.A. – RUT 217654320011"),
    ("Peru", "BRICKSCARE PERÚ S.A.C. – RUC 20612345678"),
    ("México", "BRICKSCARE MÉXICO, S.A. DE C.V. – RFC BME190312AB1"),
    ("Colômbia", "BRICKSCARE COLOMBIA S.A.S. – NIT 901234567-1"),
    ("Equador", "BRICKSCARE ECUADOR S.A.S. – RUC 1793212345001"),
]
AURORA = {
    "nome": "AURORA SEGUROS CORPORATIVOS S.A.", "cnpj": "98.765.432/0001-10", "susep": "09876",
    "end": "Rua das Figueiras, 880 – 9º andar – Itaim Bibi – São Paulo – SP – CEP 04533-010",
    "site": "www.auroraseguros.example",
}
MERIDIANO = {
    "nome": "MERIDIANO SEGUROS S.A.", "cnpj": "45.678.901/0001-23", "susep": "07421",
    "end": "Av. Engenheiro Luís Carlos Berrini, 1500 – Brooklin – São Paulo – SP – CEP 04571-000",
}
LUMEN = {"nome": "LUMEN CORRETORA DE SEGUROS LTDA", "susep": "100123456", "dom": "lumencorretora.example"}
VEGA = {"nome": "VEGA CORRETORES DE SEGUROS LTDA", "susep": "100654321", "dom": "vegacorretores.example",
        "cnpj": "55.666.777/0001-34", "end": "Av. Brigadeiro Faria Lima, 3900 – 15º andar – São Paulo – SP – CEP 04538-132"}
DOM = "brickscare.example"

AVISO = "DOCUMENTO FICTÍCIO – gerado para demonstração Databricks. Empresas, pessoas e valores inventados."

CSS = """
@page { size: A4; margin: 13mm 12mm 14mm 12mm; }
* { box-sizing: border-box; }
body { font-family: Arial, Helvetica, sans-serif; font-size: 9.6pt; color: #111; margin: 0; }
h1 { font-size: 14pt; margin: 0 0 4px; } h2 { font-size: 11pt; margin: 12px 0 5px; border-bottom: 1.5px solid #333; padding-bottom: 2px; }
h3 { font-size: 10pt; margin: 9px 0 4px; }
table { width: 100%; border-collapse: collapse; margin: 4px 0 8px; }
td, th { border: 0.6pt solid #777; padding: 3px 5px; vertical-align: top; }
th { background: #e9edf2; text-align: left; font-size: 8.8pt; }
.r { text-align: right; } .c { text-align: center; } .b { font-weight: bold; } .s { font-size: 8.2pt; color: #333; }
.box { border: 1pt solid #333; padding: 6px 8px; margin: 6px 0; }
.hdr { display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 2.5px solid #1b3a5c; padding-bottom: 5px; margin-bottom: 8px; }
.logo { font-size: 17pt; font-weight: bold; color: #1b3a5c; letter-spacing: .5px; }
.logo small { display: block; font-size: 8pt; font-weight: normal; color: #555; letter-spacing: 0; }
.pg { page-break-after: always; position: relative; min-height: 262mm; padding-bottom: 12mm; }
.pg:last-child { page-break-after: auto; }
.rod { position: absolute; bottom: 0; left: 0; right: 0; font-size: 7.4pt; color: #555; border-top: .6pt solid #999; padding-top: 3px; display: flex; justify-content: space-between; }
.aviso { color: #a33; }
.mail { font-size: 10pt; } .mail .meta { color: #333; font-size: 9pt; border-bottom: 1px solid #ccc; padding-bottom: 6px; margin-bottom: 10px; }
.mail blockquote { border-left: 2.5px solid #bbb; margin: 10px 0 10px 4px; padding-left: 10px; color: #222; }
.mailtop { display: flex; justify-content: space-between; font-size: 8pt; color: #555; margin-bottom: 8px; }
.ass { color: #444; font-size: 9pt; margin-top: 8px; }
.boleto td { font-size: 8.4pt; height: 26px; } .boleto .lbl { display: block; font-size: 6.6pt; color: #444; }
.barra { height: 46px; margin-top: 6px; background: repeating-linear-gradient(90deg,#000 0 2px,#fff 2px 3px,#000 3px 4px,#fff 4px 7px,#000 7px 10px,#fff 10px 11px); width: 104mm; }
.cmp td, .cmp th { padding: 1.5px 4px; font-size: 8.1pt; }
.corte { border-top: 1px dashed #555; margin: 14px 0 10px; font-size: 7pt; color: #555; text-align: right; }
"""


def brl(v: float) -> str:
    return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def usd(v: float) -> str:
    return "USD " + brl(v)


def rodape(esq: str, pag: int, tot: int) -> str:
    return f'<div class="rod"><span>{esq}</span><span class="aviso">{AVISO}</span><span>{pag}/{tot}</span></div>'


def doc(titulo: str, paginas: list[str]) -> str:
    return (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>{titulo}</title>'
            f'<style>{CSS}</style></head><body>{"".join(paginas)}</body></html>')


def render(html: str, destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(html)
        src = f.name
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={destino}", f"file://{src}"],
                   check=True, capture_output=True)
    os.unlink(src)
    print(f"  {destino.relative_to(OUT)}")


# ---------------------------------------------------------------- boleto
def boleto_html(*, beneficiario: dict, apolice: str | None, parcela: str, venc: str, valor: float,
                nosso: str, linha: str, emissao: str, instrucoes: list[str]) -> str:
    ref = f"Apólice {apolice} – Parcela {parcela}" if apolice else f"Parcela {parcela} – Seguro Automóvel Frota"
    instr = "<br>".join(instrucoes)
    via = lambda nome: f"""
<table class="boleto">
<tr><td style="width:24%" class="b">{beneficiario['nome'].split()[0]} | 999-9</td><td colspan="3" class="b r" style="font-size:10.5pt">{linha}</td></tr>
<tr><td colspan="3"><span class="lbl">Local de pagamento</span>Pagável em qualquer banco até o vencimento</td><td><span class="lbl">Vencimento</span><b>{venc}</b></td></tr>
<tr><td colspan="3"><span class="lbl">Beneficiário</span>{beneficiario['nome']} – CNPJ {beneficiario['cnpj']}</td><td><span class="lbl">Agência / Código beneficiário</span>0001 / 7654321-0</td></tr>
<tr><td><span class="lbl">Data do documento</span>{emissao}</td><td><span class="lbl">Nº do documento</span>{ref}</td><td><span class="lbl">Espécie doc.</span>DS</td><td><span class="lbl">Nosso número</span>{nosso}</td></tr>
<tr><td colspan="3" rowspan="3"><span class="lbl">Instruções (texto de responsabilidade do beneficiário)</span>{instr}</td><td><span class="lbl">(=) Valor do documento</span><b>R$ {brl(valor)}</b></td></tr>
<tr><td><span class="lbl">(-) Desconto / Abatimento</span>&nbsp;</td></tr>
<tr><td><span class="lbl">(=) Valor cobrado</span>&nbsp;</td></tr>
<tr><td colspan="4"><span class="lbl">Pagador</span>{SEG['nome']} – CNPJ {SEG['cnpj']}<br>{SEG['end']}</td></tr>
</table>
<div class="s">{nome}</div><div class="barra"></div>"""
    return f"""<div class="hdr"><div class="logo">{beneficiario['nome'].split()[0]}<small>Boleto de cobrança de prêmio de seguro</small></div>
<div class="s r">Emitido em {emissao}</div></div>
<div class="s">Recibo do pagador</div>{via('Autenticação mecânica')}
<div class="corte">corte aqui ✂</div>
<div class="s">Ficha de compensação</div>{via('Autenticação mecânica – Ficha de Compensação')}"""


# ---------------------------------------------------------------- frota
FROTA_ITENS = [
    ("1", "REBOQUE E SEMIRREBOQUE NAC", "SEMIRREBOQUE", "Carga seca 3 eixos", "2014/2014", "BKC1A23",
     [("Casco", "98.000,00", "12.740,00", "2.731,40"), ("Garantia Única (RCF-DM/DC)", "800.000,00", "", "1.912,20"),
      ("Danos Morais", "100.000,00", "", "90,15")], []),
    ("2", "FURGÃO CARGA NAC", "RENAULT", "Master Furgão L3H2 2.3 Diesel", "2019/2019", "BKC4D56",
     [("Casco (100% FIPE)", "VMR", "16.900,00", "2.988,70"), ("Garantia Única (RCF-DM/DC)", "800.000,00", "", "1.600,20"),
      ("Danos Morais", "100.000,00", "", "90,15")],
     [("Assistência 24h – 400 km", "271,50"), ("Veículo reserva – 15 dias", "88,40"), ("Vidros completo", "352,50")]),
]
FROTA_SEC = [("Casco", 5720.10), ("Garantia Única (RCF-DM/DC)", 3512.40), ("Danos Morais", 180.30)]
FROTA_SERV = [("Assistência 24h – 400 km", 271.50), ("Veículo reserva – 15 dias", 88.40), ("Vidros completo", 352.50)]
LIQ_SEC = round(sum(v for _, v in FROTA_SEC), 2)            # 9.412,80
IOF_SEC = round(LIQ_SEC * 0.0738, 2)                        # 694,66
LIQ_SERV = round(sum(v for _, v in FROTA_SERV), 2)          # 712,40
IOF_SERV = round(LIQ_SERV * 0.0738, 2)                      # 52,58
FROTA_TOTAL = round(LIQ_SEC + IOF_SEC + LIQ_SERV + IOF_SERV, 2)  # 10.872,44


def frota_apolice(*, apolice: str, anterior: str, proposta: str, corretora: dict, emissao: str, venc: str,
                  via2: str | None = None) -> str:
    tot = 4
    esq = f"Apólice {apolice} – Endosso 0"
    sec = "".join(f"<tr><td>{n}</td><td class='r'>{brl(v)}</td></tr>" for n, v in FROTA_SEC)
    serv = "".join(f"<tr><td>{n}</td><td class='r'>{brl(v)}</td></tr>" for n, v in FROTA_SERV)
    head = lambda: f"""<div class="hdr"><div class="logo">MERIDIANO<small>{MERIDIANO['nome']} – Código SUSEP {MERIDIANO['susep']}</small></div>
<div class="r"><b>APÓLICE DE FROTA</b><br><span class="s">Seguro de Automóvel – Ramo 0531<br>e/ou RC Facultativa e/ou APP</span>{f'<br><span class="s">{via2} – 2ª via</span>' if via2 else ''}</div></div>"""
    p1 = f"""<div class="pg">{head()}
<h2>DADOS DO SEGURADO</h2>
<table><tr><th style="width:70%">Nome</th><th>CPF / CNPJ</th></tr><tr><td>{SEG['nome']}</td><td>{SEG['cnpj']}</td></tr>
<tr><th colspan="2">Endereço</th></tr><tr><td colspan="2">{SEG['end']}</td></tr></table>
<h2>DADOS DO SEGURO</h2>
<table><tr><th>Proposta / Opção</th><th>Apólice</th><th>Ap. Anterior</th><th>Endosso</th><th>Vigência</th></tr>
<tr><td>{proposta} / 1</td><td class="b">{apolice}</td><td>{anterior}</td><td>0</td><td>Das 24:00h do dia 30/06/2025 às 24:00h do dia 30/06/2026</td></tr></table>
<div style="display:flex;gap:10px">
<table style="width:50%"><tr><th colspan="2">DEMONSTRATIVO DE PRÊMIOS SECURITÁRIOS (R$)</th></tr>{sec}
<tr><td class="b">Líquido Total</td><td class="r b">{brl(LIQ_SEC)}</td></tr><tr><td>Juros Cob. Securitárias</td><td class="r">0,00</td></tr>
<tr><td>Custo de Emissão</td><td class="r">0,00</td></tr><tr><td>I.O.F.</td><td class="r">{brl(IOF_SEC)}</td></tr>
<tr><td class="b">Sub-Total</td><td class="r b">{brl(LIQ_SEC + IOF_SEC)}</td></tr></table>
<table style="width:50%"><tr><th colspan="2">DEMONSTRATIVO DE PRÊMIOS DE SERVIÇOS (R$)</th></tr>{serv}
<tr><td class="b">Líquido Total</td><td class="r b">{brl(LIQ_SERV)}</td></tr><tr><td>Juros Serviços</td><td class="r">0,00</td></tr>
<tr><td>I.O.F. de Serviços</td><td class="r">{brl(IOF_SERV)}</td></tr><tr><td class="b">Sub-Total</td><td class="r b">{brl(LIQ_SERV + IOF_SERV)}</td></tr></table></div>
<div class="box b" style="font-size:11pt">TOTAL: R$ {brl(FROTA_TOTAL)} &nbsp;&nbsp;&nbsp; À VISTA</div>
<h2>PRAZO E FORMA DE PAGAMENTO</h2>
<table><tr><th>Parcela</th><th>Data Vencimento</th><th class="r">Prêmio Total</th><th class="r">Adicional de Fracionamento</th><th>Tipo de Documento</th></tr>
<tr><td>1</td><td class="b">{venc}</td><td class="r">{brl(FROTA_TOTAL)}</td><td class="r">0,00</td><td>CARNÊ / BOLETO</td></tr></table>
<table><tr><th style="width:55%">CORRETOR</th><th>Código SUSEP</th><th>Tipo de remessa</th></tr>
<tr><td>{corretora['nome']}</td><td>{corretora['susep']}</td><td>DIGITAL</td></tr></table>
<table><tr><th>ORGANIZAÇÃO EMISSORA</th><th>LOCAL E DATA DE EMISSÃO</th></tr>
<tr><td>Sucursal São Paulo – {MERIDIANO['end']}</td><td class="b">SÃO PAULO, {emissao}</td></tr></table>
<p class="s">Número do Processo Administrativo SUSEP: 15414.000000/2010-00 (fictício). As condições contratuais deste produto podem ser consultadas
no site da seguradora. Em atendimento à Lei 12.741/12 informamos que incidem as alíquotas de 0,65% de PIS/PASEP e de 4% de COFINS sobre os prêmios de seguros.</p>
{rodape(esq, 1, tot)}</div>"""
    itens = []
    for num, especie, marca, modelo, ano, placa, cob, serv_i in FROTA_ITENS:
        cobs = "".join(f"<tr><td>{n}</td><td class='r'>{l}</td><td class='r'>{f}</td><td class='r'>{p}</td></tr>" for n, l, f, p in cob)
        servs = "".join(f"<tr><td colspan='3'>{n}</td><td class='r'>{p}</td></tr>" for n, p in serv_i)
        itens.append(f"""<h3>Item: {num} &nbsp;&nbsp; Cobertura: COMPREENSIVA &nbsp;&nbsp; Vigência: 30/06/2025 a 30/06/2026</h3>
<table><tr><th>Espécie</th><th>Marca</th><th>Modelo</th><th>Ano fabr/mod</th><th>Placa</th><th>Classe de bônus</th></tr>
<tr><td>{especie}</td><td>{marca}</td><td>{modelo}</td><td>{ano}</td><td>{placa}</td><td>Zero</td></tr></table>
<table><tr><th>Demonstrativo de Coberturas Securitárias</th><th class="r">LMI (R$)</th><th class="r">Franquia (R$)</th><th class="r">Prêmio (R$)</th></tr>{cobs}
{('<tr><th colspan="3">Serviços contratados</th><th class="r">Prêmio (R$)</th></tr>' + servs) if servs else ''}</table>
<p class="s">Cláusulas: 5025 5053 5062{' 5017' if num == '2' else ''}</p>""")
    p2 = f"""<div class="pg">{head()}<p class="s">Produto: PEQUENAS FROTAS &nbsp; | &nbsp; Estipulante: {SEG['nome']} &nbsp; | &nbsp; Apólice: {apolice} &nbsp; | &nbsp; Endosso: 0</p>
{''.join(itens)}<p class="s">No caso de extinção da Tabela FIPE, a Seguradora utilizará como referência para Indenização Integral a tabela que a substituir.</p>
{rodape(esq, 2, tot)}</div>"""
    p3 = f"""<div class="pg">{head()}<h2>CLÁUSULAS PARTICULARES E ESPECIAIS</h2>
<h3>5017 – RASTREADOR EM COMODATO</h3><p>No caso de instalação do dispositivo de rastreamento indicado pela Seguradora, concedido em regime de comodato pelo período de vigência,
o Segurado deverá comunicar imediatamente roubo ou furto às autoridades e à empresa de rastreamento, sob pena de perda do direito à indenização integral.</p>
<h3>5025 – EXCLUSÃO PARA ATOS DE TERRORISMO</h3><p>Não estarão cobertos danos e perdas causados direta ou indiretamente por ato terrorista ou pessoa agindo por motivo político.</p>
<h3>5053 – MANUTENÇÃO DE REGISTROS</h3><p>Para fins da legislação de prevenção à lavagem de dinheiro, o Segurado se compromete a manter atualizados os seus dados cadastrais e os de seus representantes legais.</p>
<h3>5062 – PAGAMENTO DO PRÊMIO</h3><p>O prêmio deverá ser pago até a data de vencimento indicada no documento de cobrança. A falta de pagamento na data acordada implicará
o cancelamento da apólice, observada a tabela de prazo curto. Prorrogações de vencimento só têm validade mediante endosso emitido pela Seguradora.</p>
{rodape(esq, 3, tot)}</div>"""
    p4 = f"""<div class="pg">{head()}<h2>INFORMAÇÕES IMPORTANTES</h2>
<p>1. Em caso de sinistro, comunique imediatamente a Seguradora pela Central 24h 0800 000 0000 (fictícia).</p>
<p>2. O Segurado poderá consultar a situação cadastral do seu corretor de seguros no site da SUSEP.</p>
<p>3. Esta apólice {('substitui integralmente a apólice ' + anterior + ', por solicitação do Segurado, em razão da transferência de corretagem para ' + corretora['nome'] + '.') if anterior == '30081514' else 'renova a apólice ' + anterior + ' nas mesmas condições de cobertura.'}</p>
<p>4. Ouvidoria: 0800 000 0001 (fictícia). Atendimento SUSEP: 0800 021 8484.</p>
{rodape(esq, 4, tot)}</div>"""
    return doc(f"Apólice Frota {apolice}", [p1, p2, p3, p4])


def frota_email() -> str:
    corpo = f"""<div class="pg mail"><div class="mailtop"><span>18/07/2025, 15:10</span><span>E-mail de {SEG['nome_curto']} – RES: 30081514 – BRICKSCARE S.A. – AUTOMÓVEL</span></div>
<h1>RES: 30081514 – BRICKSCARE S.A. – AUTOMÓVEL</h1>
<div class="meta"><b>Diego Prado</b> &lt;diego.prado@{LUMEN['dom']}&gt; &nbsp; 18 de julho de 2025 às 15:03<br>
Para: Bianca Lopes &lt;bianca.lopes@{DOM}&gt;<br>Cc: Henrique Sato &lt;henrique.sato@{LUMEN['dom']}&gt;</div>
<p>Bianca, boa tarde!</p><p>Tudo bem?</p>
<p>Segue a apólice e o boleto da Meridiano. O vencimento está para o dia <b>24/07</b>; acredito que vamos precisar pedir a prorrogação. Me confirma, por favor.</p>
<p>A respeito do envio, a plataforma da seguradora só aceita um contato para recebimento, por isso quando você clica em receber os documentos é a Carla que recebe o código para fazer o download.</p>
<p>Fico no aguardo.<br>Abraços,</p>
<div class="ass">Diego Prado, Gerente de Relacionamento<br>Lumen Corretora de Seguros | Riscos Corporativos<br>Rua Fictícia, 100 – São Paulo – SP</div>
<blockquote><b>De:</b> Bianca Lopes &lt;bianca.lopes@{DOM}&gt;<br><b>Enviada em:</b> sexta-feira, 18 de julho de 2025 12:44<br>
<b>Para:</b> Diego Prado; Henrique Sato<br><b>Assunto:</b> Fwd: 30081514 – BRICKSCARE S.A. – AUTOMÓVEL<br><br>
Diego e Henrique, boa tarde.<br>Não consigo baixar a apólice de frota e o boleto, pois não tenho acesso. Por gentileza, poderiam me enviar?<br><br>
Obrigada,<br>Bianca Lopes<br>Analista / Seguros Corporativos<br>Diretoria de Riscos, Controles Internos e Seguros LATAM – {SEG['nome_curto']}</blockquote>
<blockquote><b>De:</b> Carla Menezes &lt;carla.menezes@{DOM}&gt;<br><b>Date:</b> ter., 8 de jul. de 2025 às 13:57<br>
<b>Subject:</b> Fwd: 30081514 – BRICKSCARE S.A. – AUTOMÓVEL<br><b>To:</b> Bianca Lopes<br><br>
Bia, boa tarde, tudo bem?<br>Recebi o aviso de emissão da apólice de frota renovada (vigência 30/06/2025 a 30/06/2026), emitida em 04/07/2025.
Pode baixar e conferir com a planilha de controle? Lembrando que a nossa norma pede no mínimo 60 dias entre a emissão e o primeiro vencimento.<br><br>
Carla Menezes<br>Analista Sênior / Seguros</blockquote>
<blockquote><b>De:</b> Plataforma Meridiano &lt;nao-responda@meridiano.example&gt;<br><b>Date:</b> sex., 4 de jul. de 2025 às 18:20<br>
<b>Subject:</b> 30081514 – BRICKSCARE S.A. – AUTOMÓVEL<br><br>
Prezado cliente, a apólice nº 30081514 (Automóvel – Pequenas Frotas) foi emitida. Prêmio total: R$ {brl(FROTA_TOTAL)} em 1 parcela, vencimento 24/07/2025.
Clique no link para receber os documentos.</blockquote>
{rodape('E-mail – apólice de frota 30081514', 1, 2)}</div>
<div class="pg mail"><blockquote><b>De:</b> Henrique Sato &lt;henrique.sato@{LUMEN['dom']}&gt;<br><b>Date:</b> seg., 30 de jun. de 2025 às 10:02<br>
<b>Subject:</b> Renovação Frota 2025-2026 – BricksCare<br><br>
Carla, bom dia. Confirmamos a renovação da apólice de frota 30077209 com a Meridiano, mantidas as coberturas (casco, garantia única de R$ 800 mil e danos morais),
com 2 itens. Assim que a seguradora emitir, enviamos apólice e boleto.</blockquote>
<p class="s">Anexos: apolice_30081514.pdf (212 KB), boleto_30081514.pdf (64 KB)</p>
{rodape('E-mail – apólice de frota 30081514', 2, 2)}</div>"""
    return doc("E-mail corretor – envio de apólice", [corpo])


# ---------------------------------------------------------------- cyber
CYB = {
    "2024": dict(apolice="0451200731", renova="0451200518", proposta="2841107", emissao="27/12/2024",
                 vig="21/11/2024", fim="21/11/2025", corretora=LUMEN, liquido=2840000.00,
                 parcelas=[("01", "25/02/2025"), ("02", "27/03/2025"), ("03", "26/04/2025"), ("04", "26/05/2025")],
                 restauracao="60 dias", cosseg=COSSEG_2024),
    "2025": dict(apolice="0451200952", renova="1200731", proposta="3270318", emissao="04/12/2025",
                 vig="21/11/2025", fim="21/11/2026", corretora=VEGA, liquido=2566508.00,
                 parcelas=[("01", "04/03/2026"), ("02", "03/04/2026")],
                 restauracao="180 dias", cosseg=COSSEG_2025),
}
LMG = 100_000_000.00

COB_2024 = [
    ("Coberturas de Resposta a Incidentes", None, None),
    ("1. Custos de Gerenciamento de Eventos", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("2. Despesas Emergenciais", "Aplicável por evento", "Sublimite de 10% do Limite Máximo de Garantia"),
    ("Coberturas de Perdas do Segurado", None, None),
    ("3.1 Perda de receita por Evento de Privacidade ou Evento de Segurança", "Franquia por evento e/ou 24 horas *", "Cobertura até o Limite Máximo de Garantia"),
    ("3.2 Perda de receita subsidiária por Evento de Privacidade ou Evento de Segurança", "Franquia por evento e/ou 72 horas *", "Sublimite de 50% do Limite Máximo de Garantia"),
    ("3.3 Perda de receita por erro administrativo ou por Falha de Sistemas", "Franquia por evento e/ou 72 horas *", "Sublimite de 50% do Limite Máximo de Garantia"),
    ("4. Despesas de Reconstituição de Ativo Digital", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("5.1 Pagamentos de Recompensa", "Não Contratado", "Não Contratado"),
    ("5.2 Pagamentos e Despesas de Extorsão", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("Coberturas de Responsabilidade Civil", None, None),
    ("6. Responsabilidade Civil pela Privacidade", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("7. Responsabilidade Civil pela Segurança", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("8.1 Procedimentos Regulatórios (incluindo LGPD) – Multas e Penalidades", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("8.2 Procedimentos Regulatórios – Custos de Defesa", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("9. Procedimento GDPR (multas e custos de defesa)", "Não Contratado", "Não Contratado"),
    ("10. Reclamação PCI-DSS", "Não Contratado", "Não Contratado"),
    ("11. Responsabilidade Civil pela Publicação Eletrônica", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("Coberturas Adicionais", None, None),
    ("Perda de Receita por Danos à Reputação", "Franquia por evento e/ou 72 horas *", "Sublimite de 20% do Limite Máximo de Garantia – Cap diário R$ 800.000,00"),
    ("Despesas de Substituição de Hardware (“Bricking”)", "Aplicável por evento", "Sublimite de 10% do Limite Máximo de Garantia"),
]
COB_2025 = [
    ("Coberturas de Resposta a Incidentes", None, None),
    ("1. Custos de Gerenciamento de Eventos", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("2. Despesas Emergenciais", "Aplicável por evento", "Sublimite de 10% do Limite Máximo de Garantia"),
    ("Coberturas de Perdas do Segurado", None, None),
    ("3.1 Perda de receita por Evento de Privacidade ou Evento de Segurança", "Franquia por evento e/ou 24 horas *", "Cobertura até o Limite Máximo de Garantia"),
    ("3.2 Perda de receita subsidiária por Evento de Privacidade ou Evento de Segurança", "Franquia por evento e/ou 24 horas *", "Cobertura até o Limite Máximo de Garantia"),
    ("3.3 Perda de receita por erro administrativo ou por Falha de Sistemas", "Franquia por evento e/ou 24 horas *", "Cobertura até o Limite Máximo de Garantia"),
    ("4. Despesas de Reconstituição de Ativo Digital", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("5.1 Pagamentos de Recompensa", "Aplicável por evento", "Sublimite de R$ 1.000.000,00"),
    ("5.2 Pagamentos e Despesas de Extorsão", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("Coberturas de Responsabilidade Civil", None, None),
    ("6. Responsabilidade Civil pela Privacidade", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("7. Responsabilidade Civil pela Segurança", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("8.1 Procedimentos Regulatórios (incluindo LGPD) – Multas e Penalidades", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("8.2 Procedimentos Regulatórios – Custos de Defesa", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("9. Procedimento GDPR (multas e custos de defesa)", "Não Contratado", "Não Contratado"),
    ("10. Reclamação PCI-DSS", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("11. Responsabilidade Civil pela Publicação Eletrônica", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
    ("Coberturas Adicionais", None, None),
    ("10 – Perda de Receita por Danos à Reputação", "Franquia por evento e/ou 24 horas *", "Sublimite de 50% do Limite Máximo de Garantia – Cap diário R$ 800.000,00"),
    ("11 – Perda por Fraude Cibernética e por Engenharia Social", "Aplicável por evento", "Sublimite de R$ 1.000.000,00"),
    ("12 – Despesas de Campanha de Fidelidade", "Aplicável por evento", "Sublimite de R$ 4.000.000,00 – limite por cupom R$ 120,00"),
    ("13 – Despesas de Substituição de Hardware (“Bricking”)", "Aplicável por evento", "Cobertura até o Limite Máximo de Garantia"),
]
CLAUS_2025 = [
    "06 – CLÁUSULA PARTICULAR DE EXCLUSÃO DE FALHA DE INFRAESTRUTURA CRÍTICA",
    "07 – CLÁUSULA PARTICULAR DE EXCLUSÃO DE GUERRA E DE GUERRA CIBERNÉTICA",
    "09 – CLÁUSULA PARTICULAR DE EXCLUSÃO DE TERRORISMO",
    "CLÁUSULA PARTICULAR DE SANÇÕES E EMBARGOS",
    "04 – APÓLICE DE PROGRAMAS INTERNACIONAIS",
    "CLÁUSULA ESPECÍFICA DE ESCLARECIMENTO DE COBERTURA",
    "CLÁUSULA PARTICULAR PARA ALTERAÇÃO DE DEFINIÇÃO DE PERÍODO DE RESTAURAÇÃO",
]
LIM_LOCAL = {"Argentina": 2_000_000, "Chile": 1_200_000, "Uruguai": 1_200_000, "Peru": 1_200_000,
             "México": 2_000_000, "Colômbia": 1_200_000, "Equador": 1_200_000}
BASE_JUR = {"Argentina": "FInC DIC/DIL", "Chile": "DIC/DIL", "Uruguai": "FInC DIC/DIL", "Peru": "DIC/DIL",
            "México": "FInC DIC/DIL", "Colômbia": "DIC/DIL", "Equador": "FInC DIC/DIL"}
PREMIOS_LATAM = [  # país, prêmio líquido 2024-25, 2025-26 (USD, sem impostos locais)
    ("Argentina", 8200.00, 7380.00), ("Chile", 10100.00, 7900.00), ("Uruguai", 9800.00, 8700.00),
    ("Peru", 7600.00, 6850.00), ("México", 8900.00, 7950.00), ("Colômbia", 5400.00, 5120.00),
    ("Equador", 9900.00, 7800.00),
]
PRAZOS_LATAM = [("Argentina", "60 dias (conforme legislação local)"),
                ("Chile", "90 dias (apólice será cancelada automaticamente em caso de atraso)"),
                ("Uruguai", "90 dias (apólice será cancelada automaticamente em caso de atraso)"),
                ("Peru", "60 dias (por compliance a seguradora não emite invoice com 60 dias, mas concedeu o pagamento em 60 dias – usar a mesma referência do ano anterior)"),
                ("México", "60 dias"),
                ("Colômbia", "90 dias (apólice será cancelada automaticamente em caso de atraso)"),
                ("Equador", "60 dias")]


def cyber_apolice(ano: str) -> str:
    d = CYB[ano]
    iof = round(d["liquido"] * 0.0738, 2)
    total = round(d["liquido"] + iof, 2)
    n = len(d["parcelas"])
    liq_p = [round(d["liquido"] / n, 2)] * n
    iof_p = [round(iof / n, 2)] * n
    liq_p[-1] = round(d["liquido"] - sum(liq_p[:-1]), 2)
    iof_p[-1] = round(iof - sum(iof_p[:-1]), 2)
    com_boletos = ano == "2025"
    tot = 6 + (2 if com_boletos else 0)
    esq = f"Apólice {d['apolice']} – Endosso 000000"
    head = lambda: f"""<div class="hdr"><div class="logo">AURORA<small>{AURORA['nome']} – Código SUSEP {AURORA['susep']}</small></div>
<div class="r"><b>Apólice de Seguros</b><br><span class="s">Ramo 0327 – Riscos Cibernéticos</span></div></div>"""
    p1 = f"""<div class="pg">{head()}
<table><tr><th>Proposta Nº</th><th>Renova Apólice Nº</th><th>Moeda</th><th>Apólice Nº</th></tr>
<tr><td>{d['proposta']}</td><td>{d['renova']}</td><td>R$ – REAL</td><td class="b">{d['apolice']}</td></tr></table>
<table><tr><th colspan="2">Segurado</th></tr><tr><td>Nome: {SEG['nome']}</td><td>CPF/CNPJ: {SEG['cnpj']}</td></tr>
<tr><td colspan="2">Endereço: {SEG['end']}</td></tr></table>
<table><tr><th>Nº de Dias</th><th>Vigência</th></tr><tr><td>365</td><td>A PARTIR DAS VINTE E QUATRO HORAS DE {d['vig']} ATÉ AS VINTE E QUATRO HORAS DE {d['fim']}</td></tr></table>
<table><tr><th>Ramo</th><th>Descrição</th><th>Processo SUSEP</th></tr><tr><td>0327</td><td>RISCOS CIBERNÉTICOS</td><td>15414.900000/2018-00 (fictício)</td></tr></table>
<table><tr><th style="width:65%">Corretor</th><th>Código SUSEP</th></tr><tr><td>{d['corretora']['nome']}{(' – ' + VEGA['end'] + ' / CNPJ ' + VEGA['cnpj']) if d['corretora'] is VEGA else ''}</td><td>{d['corretora']['susep']}</td></tr></table>
<h2>Limite Máximo de Garantia / Coberturas / Cláusulas / Franquia / Observações</h2>
<table style="width:70%">
<tr><td>LMI</td><td class="r">= R$ {brl(LMG)}</td></tr><tr><td>PRÊMIO LÍQUIDO</td><td class="r">= R$ {brl(d['liquido'])}</td></tr>
<tr><td>ADIC. DE FRACIONAMENTO</td><td class="r">= R$ 0,00</td></tr><tr><td>CUSTO DA APÓLICE</td><td class="r">= R$ 0,00</td></tr>
<tr><td>VALOR DO I.O.F.</td><td class="r">= R$ {brl(iof)}</td></tr><tr><td class="b">PRÊMIO TOTAL</td><td class="r b">= R$ {brl(total)}</td></tr></table>
<p>MAIS INFORMAÇÕES: CONFORME CLÁUSULAS ANEXAS. &nbsp; FORMA DE PAGAMENTO: Boleto</p>
<table><tr><th>Distribuição de Cosseguro – Código / Seguradora</th><th>CNPJ</th><th>Participação</th></tr>
<tr><td>{AURORA['susep']} {AURORA['nome']}</td><td>{AURORA['cnpj']}</td><td>100%</td></tr></table>
<table><tr><th>Local e Data de Emissão</th><th>Seguradora</th></tr><tr><td class="b">SÃO PAULO, {d['emissao']}</td><td>{AURORA['nome']}<br><span class="s">{AURORA['end']} – CNPJ {AURORA['cnpj']}</span></td></tr></table>
<p class="s">Em caso de inexatidão ou alteração das informações, o segurado deverá comunicar imediatamente a seguradora para sua regularização, sob pena de perder o direito à indenização.
O registro do produto é automático e não representa aprovação ou recomendação por parte da SUSEP.</p>
{rodape(esq, 1, tot)}</div>"""
    linhas = "".join(
        f"<tr><td>{p}</td><td class='r'>{brl(liq_p[i])}</td><td class='r'>0,00</td><td class='r'>0,00</td><td class='r'>{brl(iof_p[i])}</td>"
        f"<td class='r'>{brl(liq_p[i] + iof_p[i])}</td><td>{v}</td></tr>" for i, (p, v) in enumerate(d["parcelas"]))
    p2 = f"""<div class="pg">{head()}<h2>Cláusula especial de fracionamento do prêmio</h2>
<table style="width:60%"><tr><th>Apólice Nº</th><th>Endosso Nº</th><th>Proposta Nº</th></tr><tr><td>{d['apolice']}</td><td>000000</td><td>{d['proposta']}</td></tr></table>
<p>I – Fica entendido e ajustado que o prêmio da referida apólice/endosso será pago em parcelas mensais e sucessivas, vencendo a primeira em
<b>{d['parcelas'][0][1]}</b> e as demais conforme o disposto no quadro a seguir:</p>
<table><tr><th>Parcela</th><th class="r">Prêmio líquido</th><th class="r">Adic. fracionamento</th><th class="r">Custo de emissão</th><th class="r">I.O.F.</th><th class="r">Prêmio total</th><th>Vencimento</th></tr>{linhas}</table>
<p>II – O não pagamento das parcelas implicará o cancelamento da apólice, nos termos da cláusula de fracionamento de prêmio contida nas condições gerais.</p>
<p>III – Ocorrendo perda total, as prestações vencidas, excluindo o adicional de fracionamento, serão exigidas por ocasião do pagamento de indenização.</p>
<p class="b">Prêmio Total à Vista: {brl(total)} &nbsp;&nbsp; Taxa de juros ao mês de 0,0000 &nbsp;&nbsp; *** Valores expressos em R$</p>
{rodape(esq, 2, tot)}</div>"""
    retro = ("21/12/2020 – BRICKSCARE S.A. e suas subsidiárias<br>21/05/2024 – BRICKSCARE LOGÍSTICA LTDA e suas subsidiárias"
             + ("<br>21/11/2025 – BRICKSCARE PAY e BRICKSCARE INDÚSTRIA e suas subsidiárias" if ano == "2025" else ""))
    p3 = f"""<div class="pg">{head()}<h1>Especificação da Apólice – Aurora Cyber Protect</h1>
<h2>1. Dados do Tomador</h2>
<table><tr><td style="width:72%">{SEG['nome']} e suas subsidiárias brasileiras, além das seguintes empresas incluídas no programa internacional<br><br>
<b>Cossegurado:</b><br>{'<br>'.join(d['cosseg'])}<br><br><b>Empresas incluídas no Programa Internacional:</b><br>{'<br>'.join(f'{e} – {p}' for p, e in LATAM)}<br><br>
Esta apólice não ampara as subsidiárias dos países que não estão relacionados na estrutura de Programa Internacional.</td><td>CNPJ<br>{SEG['cnpj']}</td></tr></table>
<h2>2. Dados do Seguro</h2>
<table><tr><td style="width:36%">Vigência da Apólice</td><td>A partir de 24h do dia {d['vig']} até a 24h do dia {d['fim']}, incluindo ambas as datas.</td></tr>
<tr><td>Data Limite da Retroatividade</td><td>{retro}</td></tr>
<tr><td>Período de Restauração</td><td class="b">{d['restauracao']}</td></tr>
<tr><td>Período Indenitário de Mídia Negativa</td><td>N/A</td></tr>
<tr><td>Prazo Adicional sem cobrança de prêmio</td><td>12 meses</td></tr>
<tr><td>Prazo Adicional com cobrança de prêmio</td><td>12 meses – 75% do prêmio líquido indicado – não contratado</td></tr>
<tr><td>Limite Máximo da Garantia</td><td class="b">R$ {brl(LMG)}</td></tr>
<tr><td>Âmbito Geográfico</td><td>Mundial exceto EUA e Canadá – qualquer lugar no mundo, exceto países bloqueados por sanções econômicas (OFAC, ONU ou governo brasileiro)</td></tr></table>
<h2>3. Dados da Seguradora</h2>
<table><tr><td>Seguradora: {AURORA['nome']}</td><td>CNPJ: {AURORA['cnpj']}</td></tr><tr><td>Código SUSEP: {AURORA['susep']}</td><td>Endereço: {AURORA['end']}</td></tr></table>
<h2>4. Prêmio e Cosseguro</h2>
<table style="width:60%"><tr><th>Prêmio Líquido</th><th>Cosseguradora</th><th>Participação</th></tr><tr><td class="b">R$ {brl(d['liquido'])}</td><td>#N/D</td><td>0,00%</td></tr></table>
{rodape(esq, 3, tot)}</div>"""
    cobs = COB_2024 if ano == "2024" else COB_2025
    rows = "".join(f"<tr><th colspan='3'>{n}</th></tr>" if f is None else f"<tr><td>{n}</td><td>{f}</td><td>{l}</td></tr>" for n, f, l in cobs)
    claus = ("<p class='c'>N/A</p>" if ano == "2024" else "<ul>" + "".join(f"<li>{c}</li>" for c in CLAUS_2025) + "</ul>")
    p4 = f"""<div class="pg">{head()}<h2>5. Limites Máximos de Garantia, Coberturas e Franquias</h2>
<table><tr><td style="width:30%" class="b">Franquia</td><td>P.O.S. de 0% dos prejuízos com mínimo de R$ 4.000.000,00 aplicável por evento</td></tr></table>
<table class="cmp"><tr><th style="width:44%">Cobertura</th><th style="width:22%">Franquia</th><th>Limite Máximo da Indenização</th></tr>{rows}</table>
<p class="s">* Aplicando sempre o que for de maior valor.</p>
<h3>Cláusulas Particulares Contratadas:</h3>{claus}
{rodape(esq, 4, tot)}</div>"""
    moeda = "USD" if ano == "2024" else "R$"
    paises = "".join(
        f"<tr><td>{p}</td><td>Emissão de Apólice Local – Aurora Partners</td><td>{'FInC' if 'FInC' in BASE_JUR[p] else 'DIC/DIL'} a partir da Master Brasil</td>"
        f"<td>{BASE_JUR[p]}</td><td class='r b'>{moeda} {brl(LIM_LOCAL[p])}</td></tr>" for p, _ in LATAM)
    p5 = f"""<div class="pg">{head()}<h2>6. Apólice de Programas Internacionais</h2>
<p>Limites apresentados são combinados em um único Limite Máximo de Garantia de R$ {brl(LMG)}.</p>
<table><tr><th>País</th><th>Solução Proposta</th><th>Cobertura</th><th>Base Jurídica</th><th class="r">Limite</th></tr>
<tr><td>Brasil</td><td>Emissão de Apólice Master – Aurora</td><td>Apólice Master</td><td>Host License</td><td class="r">De acordo com a opção contratada</td></tr>{paises}</table>
<p>Os limites das apólices locais não deverão ser superiores ao limite da apólice Master Brasil.</p>
<p>Franquia do Programa Internacional: USD 800.000,00 &nbsp;|&nbsp; Franquia de horas para as coberturas de lucros cessantes: {'72H' if ano == '2024' else '24H'}</p>
<h2>7. Informações Importantes</h2>
<p>7.1. Em caso de inexatidão ou alteração das informações, o segurado deverá comunicar imediatamente a seguradora, sob pena de perder o direito à indenização.</p>
<p>7.2. O presente seguro é regido pelas Condições Contratuais (Condições Gerais Aurora Cyber Protect), parte integrante desta apólice.</p>
<p>7.3. As indenizações, quando devidas, serão pagas de uma única vez, respeitado o limite contratado.</p>
<p>7.4. Notificações de reclamações e circunstâncias devem ser comunicadas ao Departamento de Sinistros: sinistros.cyber@auroraseguros.example.</p>
{rodape(esq, 5, tot)}</div>"""
    restaura = ("<p><b>CLÁUSULA PARTICULAR PARA ALTERAÇÃO DE DEFINIÇÃO DE PERÍODO DE RESTAURAÇÃO</b> – Fica alterada a definição 75 das Condições Gerais: "
                "o Período de Restauração terá início na ocorrência do Evento de Segurança e em nenhum caso poderá exceder 180 dias a partir do seu início.</p>"
                if ano == "2025" else
                "<p>Período de Restauração: conforme definição 75 das Condições Gerais, limitado a 60 dias contados do início da interrupção.</p>")
    p6 = f"""<div class="pg">{head()}<h2>8. Condições Especiais e Definições Aplicáveis</h2>{restaura}
<p><b>Perda de Receita</b> – redução do lucro líquido do Segurado, antes dos impostos, decorrente da interrupção de sistemas por Evento de Segurança ou Evento de Privacidade,
após o período de carência (franquia de horas) indicado na especificação.</p>
<p><b>Programa Internacional</b> – conjunto de Apólices Locais emitidas por parceiras da Seguradora nos países listados, coordenadas pela Apólice Master Brasil,
com cobertura de Diferença de Condições (DIC) e Diferença de Limites (DIL) e, quando aplicável, Interesse Financeiro (FInC).</p>
<p><b>Pagamento do prêmio</b> – o prêmio deve ser pago nas datas indicadas na Cláusula de Fracionamento; prorrogações somente por endosso.</p>
<p><b>Proteção de dados</b> – a Seguradora trata os dados do Segurado exclusivamente para execução do contrato, conforme a LGPD.</p>
{rodape(esq, 6, tot)}</div>"""
    pages = [p1, p2, p3, p4, p5, p6]
    if com_boletos:
        for i, (p, v) in enumerate(d["parcelas"]):
            valor = round(liq_p[i] + iof_p[i], 2)
            pages.append(f"""<div class="pg">{boleto_html(beneficiario=AURORA, apolice=d['apolice'], parcela=f'{int(p)}/{n}', venc=v, valor=valor,
                nosso=f"0045{d['apolice'][-6:]}{p}-7", linha=f"99990.00009 0451{i}.20095 2{p}010.00000{i + 1} 7 {13900 + 90 * i}{int(valor * 100):010d}",
                emissao=d['emissao'], instrucoes=[f"Prêmio de seguro – Riscos Cibernéticos – apólice {d['apolice']}, parcela {int(p)}/{n}.",
                                                  "Não receber após o vencimento sem endosso de prorrogação.", "Valores em R$."])}
{rodape(esq, 7 + i, tot)}</div>""")
    return doc(f"Apólice Cyber {d['apolice']}", pages)


def cyber_certificado() -> str:
    d = CYB["2025"]
    p1 = f"""<div class="pg"><div class="hdr"><div class="logo">AURORA<small>{AURORA['nome']}</small></div><div class="r b">Certificado de Seguro</div></div>
<p class="s">Este Certificado não emenda, estende ou altera as coberturas concedidas pela apólice a ser emitida.</p>
<table><tr><td style="width:18%" class="b">Tomador</td><td>{SEG['nome']} e suas subsidiárias brasileiras, além das seguintes empresas incluídas no programa internacional<br><br>
<b>Cossegurado:</b><br>{'<br>'.join(COSSEG_2025)}<br><br><b>Empresas incluídas no Programa Internacional:</b><br>{'<br>'.join(f'{e} – {p}' for p, e in LATAM)}<br><br>
Esta apólice não ampara as subsidiárias dos países que não estão relacionados na estrutura de Programa Internacional.</td></tr>
<tr><td class="b">CNPJ</td><td>{SEG['cnpj']}</td></tr></table>
<h2>COBERTURA</h2>
<p>Este documento certifica que a apólice de seguro mencionada abaixo encontra-se em processo de emissão, em nome do Tomador em referência pelo período indicado,
e cobrirá reclamações por danos decorrentes da Responsabilidade Civil Cibernética, conforme a especificação que será anexada à referida apólice.</p>
<p>O presente Certificado tem prazo de validade de 07 dias contados a partir da data de sua assinatura.</p>
<table><tr><td style="width:30%">Modalidade</td><td>Responsabilidade Civil Cibernética – Apólice Aurora Cyber Protect</td></tr>
<tr><td>Importância Segurada</td><td class="b">R$ {brl(LMG)}</td></tr>
<tr><td>Vigência</td><td>A partir de 24h do dia {d['vig']} até a 24h do dia {d['fim']}, incluindo ambas as datas.</td></tr>
<tr><td>Corretora</td><td>{VEGA['nome']}</td></tr></table>
{rodape('Certificado Cyber 2025-2026 BR e LATAM', 1, 2)}</div>
<div class="pg"><p><b>Ressalva:</b> O presente certificado só terá validade considerando que as informações prestadas no momento da negociação da Apólice permaneçam inalteradas
até a data de apresentação do questionário atualizado, datado e assinado por um representante legal do Tomador.</p>
<p>O CLIENTE reconhece que os dados do presente documento são os mesmos fornecidos no preenchimento da proposta e que foram usados pela SEGURADORA para aceitação do risco.
A SEGURADORA cumpre integralmente a Lei Geral de Proteção de Dados.</p>
<p>O segurado poderá consultar a situação cadastral do corretor de seguros e da sociedade seguradora no site da SUSEP.</p>
<p class="r">São Paulo, quinta-feira, 4 de dezembro de 2025</p>
{rodape('Certificado Cyber 2025-2026 BR e LATAM', 2, 2)}</div>"""
    return doc("Certificado Cyber 2025-2026", [p1])


def cyber_email_valores() -> str:
    linhas = "".join(f"<tr><td>{p}</td><td>{'Apólice Local Aurora Partners' if i == 3 else ''}</td><td class='r'>$ {brl(LIM_LOCAL[p])}</td>"
                     f"<td class='r'>{usd(a)}</td><td class='r'>{usd(b)}</td></tr>" for i, (p, a, b) in enumerate(PREMIOS_LATAM))
    corpo = f"""<div class="pg mail"><div class="mailtop"><span>08/01/2026, 10:48</span><span>E-mail de {SEG['nome_curto']} – Fwd: Renovação Póliza Cyber 2025-2026</span></div>
<h1>Fwd: Renovação Póliza Cyber 2025-2026</h1>
<div class="meta"><b>Lucía Ferreyra</b> &lt;lucia.ferreyra@{DOM}&gt; &nbsp; 15 de dezembro de 2025 às 18:12<br>
Para: Martín Alvarez &lt;martin.alvarez@{DOM}&gt;, Valentina Rojas &lt;valentina.rojas@{DOM}&gt;, Diego Castillo &lt;diego.castillo@{DOM}&gt;, Andrea Molina &lt;andrea.molina@{DOM}&gt;<br>
Cc: Rafael Toledo &lt;rafael.toledo@{DOM}&gt;, Carla Menezes &lt;carla.menezes@{DOM}&gt;</div>
<p>Buenas tardes, ¿cómo están?</p>
<p>Por medio del presente, confirmamos la renovación anual de la póliza de Cyber, por el período 21/11/2025 a 21/11/2026.</p>
<p>Adjunto encontrarán el certificado provisorio para Latam. Las pólizas definitivas y las correspondientes notas fiscales locales serán recibidas durante el primer trimestre de 2026.
Es importante considerar que se ha logrado una reducción generalizada sobre los valores de la renovación anterior; por tanto, los valores actuales deben estar dentro de lo presupuestado localmente.</p>
<p>Muchas gracias,<br>¡Abrazo!</p><div class="ass">Lucía Ferreyra<br>Riesgos &amp; Control Interno – Responsable Hispana | {SEG['nome_curto']}</div>
<blockquote><b>De:</b> Carla Menezes &lt;carla.menezes@{DOM}&gt;<br><b>Date:</b> lun, 8 dic 2025 a las 18:12<br><b>Subject:</b> Renovação Póliza Cyber 2025-2026<br>
<b>To:</b> Lucía Ferreyra<br><b>Cc:</b> Rafael Toledo<br><br>
Boa tarde, Lucía,<br><br>Gostaria de informar que o seguro Cyber foi renovado com vigência atualizada de 21/11/2025 a 21/11/2026.<br><br>
Conseguimos uma redução significativa no valor total do prêmio em relação ao período 2024/2025, com cerca de 13% de economia média nos países. Abaixo estão as condições negociadas
para os países da LATAM. Os valores de prêmio listados estão sem a incidência de impostos locais.
<table style="margin-top:8px"><tr><th>País</th><th>Seguradora local – razão social</th><th class="r">LMG</th><th class="r">Prêmio líquido por país sem impostos 2024-2025</th><th class="r">Prêmio líquido por país sem impostos 2025-2026</th></tr>{linhas}</table>
Segue anexo o certificado de cobertura que abrange todos os países; a apólice e as faturas serão emitidas somente em 2026.<br><br>Saludos,<br>
Carla Menezes<br>Analista Sênior / Seguros – {SEG['nome_curto']}</blockquote>
<p class="s">📎 Certificado – BricksCare_2025-26 – CYBER BR e LATAM.pdf (140 KB)</p>
{rodape('E-mail – renovação Cyber LATAM', 1, 1)}</div>"""
    return doc("E-mail renovação Cyber LATAM", [corpo])


def cyber_email_pagamento() -> str:
    def lista(prazos):
        return "<ul>" + "".join(f"<li><b>{p}:</b> {t}</li>" for p, t in prazos) + "</ul>"
    pendente = [(p, ("30 dias (aguardando esclarecimento, pois na última vigência foi concedido 60 dias – estamos cobrando a seguradora diariamente)" if p == "Peru" else t)) for p, t in PRAZOS_LATAM]
    pendente2 = [(p, ("pendente" if p == "México" else t)) for p, t in pendente]
    ass = f"<div class='ass'>Marina Couto<br>Account Executive – Multinational Client Management<br>Vega Corretores de Seguros | {VEGA['end']}<br>marina.couto@{VEGA['dom']}</div>"
    p1 = f"""<div class="pg mail"><div class="mailtop"><span>09/02/2026, 12:39</span><span>E-mail de {SEG['nome_curto']} – RES: BricksCare – Apresentação Proposta Cyber – 05-12</span></div>
<h1>RES: BricksCare – Apresentação Proposta Cyber – 05-12</h1>
<div class="meta"><b>Marina Couto</b> &lt;marina.couto@{VEGA['dom']}&gt; &nbsp; 9 de fevereiro de 2026 às 12:31<br>
Para: Paula Siqueira &lt;paula.siqueira@{VEGA['dom']}&gt;, Tiago Ramos &lt;tiago.ramos@{VEGA['dom']}&gt;<br>
Cc: Carla Menezes &lt;carla.menezes@{DOM}&gt;, Fabiana Lins &lt;fabiana.lins@{VEGA['dom']}&gt;</div>
<p>Olá, boa tarde!</p><p>Segue atualização dos prazos de pagamento das apólices locais do programa Cyber LATAM:</p>{lista(PRAZOS_LATAM)}
<p>Atenciosamente / Best regards / Saludos cordiales,</p>{ass}
<blockquote><b>De:</b> Marina Couto<br><b>Enviada em:</b> quinta-feira, 29 de janeiro de 2026 17:34<br><b>Assunto:</b> RES: BricksCare – Apresentação Proposta Cyber – 05-12<br><br>
Olá, pessoal, boa tarde! Segue retorno abaixo:{lista(pendente)}</blockquote>
{rodape('E-mail – condição de pagamento LATAM', 1, 3)}</div>"""
    p2 = f"""<div class="pg mail"><blockquote><b>De:</b> Paula Siqueira &lt;paula.siqueira@{VEGA['dom']}&gt;<br><b>Enviada em:</b> quinta-feira, 29 de janeiro de 2026 17:08<br>
<b>Assunto:</b> RE: BricksCare – Apresentação Proposta Cyber – 05-12 &nbsp; <b>Prioridade:</b> Alta<br><br>
Olá, pessoal, boa tarde! Conseguimos retorno da seguradora até amanhã a respeito dos casos destacados em amarelo?{lista(pendente2)}Obrigada e fico no aguardo.<br>
Paula Siqueira – Business Support Supervisor – Vega Corretores</blockquote>
<blockquote><b>From:</b> Marina Couto<br><b>Sent:</b> Monday, January 26, 2026 6:12 PM<br><b>To:</b> Carla Menezes; Fabiana Lins<br><br>
Oi Carla, boa tarde! Conforme falamos, cobrei a Aurora novamente e pedi um rápido retorno em relação aos prazos no México e no Peru. Te atualizo assim que eles responderem.</blockquote>
<blockquote><b>De:</b> Carla Menezes &lt;carla.menezes@{DOM}&gt;<br><b>Enviada em:</b> sexta-feira, 16 de janeiro de 2026 09:40<br><br>
Marina, bom dia. Lembrando que a nossa norma interna (Guia de Normas de Seguros – N01) exige prazo mínimo de 60 dias entre a emissão e o primeiro vencimento.
No Brasil, a apólice master 0451200952 foi emitida em 04/12/2025 com 1º vencimento em 04/03/2026 (90 dias, em 2 parcelas). Precisamos da mesma confirmação por país antes de liberar os pagamentos locais.</blockquote>
{rodape('E-mail – condição de pagamento LATAM', 2, 3)}</div>"""
    p3 = f"""<div class="pg mail"><blockquote><b>De:</b> Marina Couto<br><b>Enviada em:</b> sexta-feira, 5 de dezembro de 2025 16:02<br>
<b>Assunto:</b> BricksCare – Apresentação Proposta Cyber – 05-12<br><br>
Carla e Rafael, boa tarde. Obrigada pela reunião de hoje. Conforme apresentado, a proposta de renovação do programa Cyber 2025-2026 com a Aurora contempla:
<ul><li>Prêmio líquido master Brasil de R$ {brl(CYB['2025']['liquido'])} (redução de 9,63% sobre 2024-2025), mantido o LMG de R$ {brl(LMG)};</li>
<li>pagamento em 2 parcelas, com 1º vencimento em 90 dias da emissão;</li><li>período de restauração ampliado de 60 para 180 dias;</li>
<li>inclusão de PCI-DSS, pagamentos de recompensa, fraude cibernética/engenharia social e campanha de fidelidade;</li>
<li>limites das apólices locais LATAM mantidos (2,0 milhões Argentina e México; 1,2 milhão demais países).</li></ul>
Seguimos à disposição.</blockquote>{ass}
{rodape('E-mail – condição de pagamento LATAM', 3, 3)}</div>"""
    return doc("E-mail condição de pagamento LATAM", [p1, p2, p3])


def cyber_proposta() -> str:
    d24, d25 = CYB["2024"], CYB["2025"]
    var = 100 * (d25["liquido"] / d24["liquido"] - 1)
    head = f"""<div class="hdr"><div class="logo">VEGA<small>Vega Corretores de Seguros – Riscos Corporativos</small></div><div class="r b">Proposta Técnica e Comercial<br><span class="s">Programa Cyber 2025-2026 – {SEG['nome_curto']}</span></div></div>"""
    comp = [("Seguradora líder", "Aurora Seguros Corporativos", "Aurora Seguros Corporativos"),
            ("Corretora", "Lumen Corretora de Seguros", "Vega Corretores de Seguros"),
            ("Limite Máximo de Garantia", f"R$ {brl(LMG)}", f"R$ {brl(LMG)}"),
            ("Prêmio líquido master", f"R$ {brl(d24['liquido'])}", f"R$ {brl(d25['liquido'])} ({var:+.2f}%)".replace(".", ",")),
            ("Parcelamento", "4 parcelas – 1º vencimento em 60 dias", "2 parcelas – 1º vencimento em 90 dias"),
            ("Período de restauração", "60 dias", "180 dias"),
            ("Perda de receita subsidiária / erro administrativo", "Sublimite 50% – carência 72h", "Até o LMG – carência 24h"),
            ("Danos à reputação", "Sublimite 20% – carência 72h", "Sublimite 50% – carência 24h"),
            ("Pagamentos de recompensa", "Não contratado", "Sublimite R$ 1.000.000,00"),
            ("PCI-DSS", "Não contratado", "Até o LMG"),
            ("Fraude cibernética / engenharia social", "Não contratado", "Sublimite R$ 1.000.000,00"),
            ("Campanha de fidelidade", "Não contratado", "Sublimite R$ 4.000.000,00"),
            ("Bricking", "Sublimite 10%", "Até o LMG"),
            ("Cossegurados", "BricksCare Logística", "BricksCare Logística, BricksCare Pay, BricksCare Indústria"),
            ("Limites locais LATAM", "2,0 MM Argentina/México; 1,2 MM demais", "2,0 MM Argentina/México; 1,2 MM demais")]
    rows = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in comp)
    p1 = f"""<div class="pg">{head}<h1>1. Sumário executivo</h1>
<p>Apresentamos a proposta de renovação do programa de Riscos Cibernéticos da {SEG['nome']} para a vigência 21/11/2025 a 21/11/2026, após processo de cotação
com quatro seguradoras. A melhor condição técnica e comercial foi obtida com a Aurora Seguros Corporativos, seguradora líder do programa atual.</p>
<p>Destaques: redução de prêmio de {abs(var):.2f}% com manutenção do limite, ampliação relevante de coberturas e melhoria das condições de pagamento.</p>
<h2>2. Quadro comparativo 2024-2025 x 2025-2026</h2><table><tr><th>Item</th><th>2024-2025 (vigente)</th><th>2025-2026 (proposta)</th></tr>{rows}</table>
{rodape('Proposta técnica e comercial Cyber 2025', 1, 3)}</div>""".replace(f"{abs(var):.2f}%", f"{abs(var):.2f}%".replace(".", ","))
    cot = [("Aurora Seguros Corporativos", f"R$ {brl(d25['liquido'])}", "Recomendada"),
           ("Atlântica Re Seguros", "R$ 2.910.400,00", "Sublimites menores em perda de receita"),
           ("Cordilheira Seguros", "R$ 3.105.000,00", "Sem programa internacional"),
           ("Pampa Seguros", "Declinou", "Capacidade insuficiente")]
    p2 = f"""<div class="pg">{head}<h2>3. Resultado da cotação</h2>
<table><tr><th>Seguradora</th><th>Prêmio líquido master</th><th>Observação</th></tr>{''.join(f'<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>' for a, b, c in cot)}</table>
<h2>4. Programa internacional</h2><p>As apólices locais serão emitidas por parceiras da Aurora em Argentina, Chile, Uruguai, Peru, México, Colômbia e Equador,
com cobertura DIC/DIL a partir da master Brasil. Os limites locais permanecem nos mesmos patamares do programa vigente.</p>
<h2>5. Condições de pagamento</h2><p>Master Brasil: 2 parcelas, 1º vencimento 90 dias após a emissão. Apólices locais: prazos por país a confirmar com a seguradora (Argentina 60, Chile 90, Uruguai 90, Peru a confirmar, México a confirmar, Colômbia 90, Equador 60).</p>
<h2>6. Cronograma</h2><table><tr><th>Etapa</th><th>Data</th></tr><tr><td>Apresentação da proposta</td><td>05/12/2025</td></tr><tr><td>Aprovação do orçamento</td><td>até 10/12/2025</td></tr>
<tr><td>Emissão da apólice master</td><td>até 20/12/2025</td></tr><tr><td>Emissão das apólices locais</td><td>1º trimestre de 2026</td></tr></table>
{rodape('Proposta técnica e comercial Cyber 2025', 2, 3)}</div>"""
    p3 = f"""<div class="pg">{head}<h2>7. Premissas e ressalvas</h2>
<p>Proposta válida por 15 dias. Sujeita à manutenção das informações do questionário de risco e à ausência de sinistros até a data de início de vigência.
A nomeação da Vega Corretores de Seguros como corretora do programa depende de carta de nomeação assinada pelo Tomador.</p>
<h2>8. Equipe Vega</h2><p>Marina Couto – Account Executive<br>Paula Siqueira – Business Support Supervisor<br>Tiago Ramos – Especialista em Linhas Financeiras</p>
{rodape('Proposta técnica e comercial Cyber 2025', 3, 3)}</div>"""
    return doc("Proposta técnica e comercial Cyber 2025", [p1, p2, p3])


def cyber_condicoes() -> str:
    head = f"""<div class="hdr"><div class="logo">AURORA<small>{AURORA['nome']}</small></div><div class="r b">Condições Gerais<br><span class="s">Aurora Cyber Protect – Seguro de Riscos Cibernéticos</span></div></div>"""
    secoes = [
        ("1. Objeto do seguro", "Este seguro garante, até o Limite Máximo de Garantia, o reembolso de perdas e o pagamento de indenizações decorrentes de Eventos de Segurança, Eventos de Privacidade e Reclamações cobertas, ocorridos durante a vigência e relatados nos prazos desta apólice."),
        ("2. Coberturas básicas", "Custos de gerenciamento de eventos; despesas emergenciais; perda de receita; reconstituição de ativos digitais; responsabilidade civil pela privacidade e pela segurança; procedimentos regulatórios; responsabilidade civil pela publicação eletrônica."),
        ("3. Coberturas opcionais", "Pagamentos de recompensa e extorsão; PCI-DSS; GDPR; danos à reputação; fraude cibernética e engenharia social; campanha de fidelidade; substituição de hardware (bricking). Só estão contratadas as coberturas expressamente indicadas na especificação da apólice."),
        ("4. Riscos excluídos", "Guerra e guerra cibernética; falha de infraestrutura crítica; atos de terrorismo; atos dolosos do Segurado; multas não seguráveis por lei; danos corporais; perdas decorrentes de sanções econômicas."),
        ("5. Franquias e carência", "Aplica-se a franquia indicada na especificação por evento. Nas coberturas de perda de receita aplica-se, alternativamente, a carência em horas indicada, prevalecendo o que for de maior valor."),
        ("6. Pagamento do prêmio", "O prêmio será pago à vista ou em parcelas, conforme Cláusula de Fracionamento. O atraso no pagamento de qualquer parcela implica a suspensão da cobertura e, após o prazo legal, o cancelamento da apólice. Alterações de vencimento somente produzem efeito mediante endosso."),
        ("7. Programa internacional", "Quando contratado, as Apólices Locais respondem primeiro; a Apólice Master responde pela diferença de condições e de limites (DIC/DIL). Os limites locais integram e não se somam ao Limite Máximo de Garantia."),
        ("8. Definições", "75. Período de Restauração: período que se inicia na interrupção dos sistemas e termina quando os sistemas são restaurados ou poderiam ter sido restaurados com razoável diligência, limitado ao número de dias indicado na especificação. 68. Pagamento PCI-DSS: multas e avaliações contratuais devidas por descumprimento do padrão PCI-DSS."),
        ("9. Sinistros", "O Segurado deverá comunicar o evento à Seguradora tão logo tome conhecimento, adotando medidas para minorar as perdas e preservando evidências."),
        ("10. Disposições finais", "Fica eleito o foro do domicílio do Segurado. Este seguro é regido pela legislação brasileira e pelas normas da SUSEP."),
    ]
    pags, tot = [], 4
    for i in range(tot):
        bloco = secoes[i * 3:(i + 1) * 3] if i < 3 else secoes[9:]
        corpo = "".join(f"<h2>{t}</h2><p>{x}</p><p>{x}</p>" for t, x in bloco)
        pags.append(f"<div class='pg'>{head}{corpo}{rodape('Condições Gerais Aurora Cyber Protect – versão 03/2024', i + 1, tot)}</div>")
    return doc("Condições Gerais Aurora Cyber Protect", pags)


# ---------------------------------------------------------------- boleto escaneado
def escanear(pdf: Path) -> None:
    """Rasteriza, inclina, suja e regrava o PDF como imagem (sem camada de texto)."""
    tmp = Path(tempfile.mkdtemp())
    subprocess.run(["pdftoppm", "-r", "120", "-gray", "-png", "-singlefile", str(pdf), str(tmp / "p")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp / "p.png"), "-vf",
                    "rotate=0.9*PI/180:fillcolor=white:ow=iw:oh=ih,noise=alls=14:allf=t,eq=contrast=1.25:brightness=-0.04:gamma=0.92,gblur=sigma=0.5",
                    "-pix_fmt", "gray", str(tmp / "s.png")], check=True)
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "55", str(tmp / "s.png"), "--out", str(tmp / "s.jpg")],
                   check=True, capture_output=True)
    subprocess.run(["sips", "-s", "format", "pdf", str(tmp / "s.jpg"), "--out", str(pdf)], check=True, capture_output=True)
    shutil.rmtree(tmp)


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    fr, cy = OUT / "frota", OUT / "cyber"
    print("Frota:")
    render(frota_apolice(apolice="30081514", anterior="30077209", proposta="784512", corretora=LUMEN,
                         emissao="04/07/2025", venc="24/07/2025"), fr / "frota_apolice_30081514_lumen.pdf")
    render(frota_apolice(apolice="30082207", anterior="30081514", proposta="791206", corretora=VEGA,
                         emissao="22/08/2025", venc="25/10/2025", via2="25/08/2025"), fr / "frota_apolice_30082207_vega.pdf")
    render(doc("Boleto 30081514", [f"<div class='pg'>{boleto_html(beneficiario=MERIDIANO, apolice='30081514', parcela='1/1', venc='24/07/2025', valor=FROTA_TOTAL, nosso='30081514001-3', linha='99990.00009 30081.514001 30010.000001 3 11510001087244', emissao='04/07/2025', instrucoes=['Prêmio de seguro – Automóvel Frota – apólice 30081514, parcela única.', 'Corretor: LUMEN CORRETORA DE SEGUROS LTDA.', 'Após o vencimento, somente com endosso de prorrogação.'])}{rodape('Boleto apólice 30081514', 1, 1)}</div>"]),
           fr / "frota_boleto_30081514_venc_2025-07-24.pdf")
    render(doc("Boleto 30082207", [f"<div class='pg'>{boleto_html(beneficiario=MERIDIANO, apolice='30082207', parcela='1/1', venc='25/10/2025', valor=FROTA_TOTAL, nosso='30082207001-8', linha='99990.00009 30082.207001 80010.000001 8 12450001087244', emissao='22/08/2025', instrucoes=['Prêmio de seguro – Automóvel Frota – apólice 30082207, parcela única.', 'Corretor: VEGA CORRETORES DE SEGUROS LTDA.', 'Após o vencimento, somente com endosso de prorrogação.'])}{rodape('Boleto apólice 30082207', 1, 1)}</div>"]),
           fr / "frota_boleto_30082207_venc_2025-10-25.pdf")
    esc = fr / "frota_boleto_vega_venc_2025-11-10_escaneado.pdf"
    render(doc("Boleto escaneado", [f"<div class='pg'>{boleto_html(beneficiario=MERIDIANO, apolice=None, parcela='1/1', venc='10/11/2025', valor=FROTA_TOTAL, nosso='0000452610-1', linha='99990.00009 30082.200021 10010.000001 1 12610001087244', emissao='27/10/2025', instrucoes=['Prêmio de seguro – Automóvel Frota – BRICKSCARE S.A.', 'Corretor: VEGA CORRETORES DE SEGUROS LTDA.', 'Reemissão a pedido da corretora.'])}{rodape('Boleto reemitido', 1, 1)}</div>"]), esc)
    escanear(esc)
    render(frota_email(), fr / "frota_email_corretor_envio_apolice.pdf")
    print("Cyber:")
    render(cyber_apolice("2024"), cy / "cyber_apolice_2024-2025_aurora_0451200731.pdf")
    render(cyber_apolice("2025"), cy / "cyber_apolice_2025-2026_aurora_0451200952_com_boletos.pdf")
    render(cyber_certificado(), cy / "cyber_certificado_2025-2026_br_latam.pdf")
    render(cyber_email_valores(), cy / "cyber_email_renovacao_valores_latam.pdf")
    render(cyber_email_pagamento(), cy / "cyber_email_condicao_pagamento_latam.pdf")
    render(cyber_proposta(), cy / "cyber_proposta_tecnica_comercial_2025.pdf")
    render(cyber_condicoes(), cy / "cyber_condicoes_gerais_aurora.pdf")


if __name__ == "__main__":
    main()
