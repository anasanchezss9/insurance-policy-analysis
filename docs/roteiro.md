# Roteiro da demo: Análise de Apólices de Seguros (BricksCare S.A.)

**Empresa e dados fictícios.** A BricksCare S.A. é a segurada, uma empresa de qualquer setor: o time de Seguros
Corporativos dela confere as próprias apólices (Frota e Cyber, Brasil e LATAM), as
cobranças das seguradoras e as renovações. Seguradoras (Aurora, Meridiano) e
corretoras (Lumen, Vega) também são inventadas.

**Duração:** 25 a 30 min de demo, mais conversa.
**Data de referência da demo:** 06/11/2026. Os alertas de vencimento são calculados
a partir dela, não de hoje, então os números do roteiro não mudam com o calendário.

---

## Antes de começar (10 min antes)

1. Abrir o app e passar por todas as páginas uma vez. Isso acorda o SQL Warehouse.
2. Em **Processar ao vivo**, rodar um exemplo para confirmar que o `ai_parse_document`
   responde (o primeiro leva de 30 a 45 s).
3. Se quiser arrastar um arquivo, deixe no Desktop o
   `frota_boleto_vega_venc_2025-11-10_escaneado.pdf` (está em
   `src/dados/documentos/frota`).

---

## 1. Abertura e contexto (2 min), página Visão geral

> "Quem cuida de seguros corporativos confere centenas de documentos por mês, cada
> seguradora com seu layout, e o layout muda a cada renovação. Vou mostrar o caminho
> do PDF ao parecer de compliance rodando inteiro no Databricks."

- Dores típicas: volume de documentos, Brasil e LATAM, **layout que muda a cada
  ano**, **boleto aderente ao contrato** e comparação entre renovações.
- KPIs: 13 documentos, 41 páginas, 38 mudanças entre versões (varia um pouco a
  cada rodada do pipeline, porque a comparação é feita por LLM), 9 pontos de atenção e
  o próximo vencimento em 15 dias.
- Os **4 destaques** funcionam como gancho: "vamos ver de onde cada um veio".

## 2. Leitura dos documentos (3 min), página Documentos

- Abrir a **apólice Cyber 2025-26** da Aurora. O PDF aparece à esquerda e os campos
  extraídos à direita: parcelas, coberturas e "observações para auditoria".
- Aba **Por dentro do ai_parse_document**: tabelas, cabeçalhos e figuras detectados.
- Abrir o **boleto escaneado**: "é imagem, não tem texto, e mesmo assim foi lido".
- **Como o Databricks faz isso**: "não é template por seguradora, é SQL com IA".

## 3. Ao vivo (3 min), página Processar ao vivo

- Arrastar o PDF ou clicar no exemplo do boleto escaneado (30 a 45 s).
- Narrar os 4 passos: Volume no Unity Catalog, `ai_parse_document`, `ai_query` com
  JSON Schema e regras.
- Resultado esperado: **N08 · Atenção**. O boleto não traz número de apólice; o
  agente acha a apólice de Frota 30082207 pelo valor (R$ 10.872,44) e aponta que o
  boleto vence em **10/11/2025**, e a apólice previa **25/10/2025**.
  > "É o 'conferir se o boleto está aderente ao contrato', feito sozinho."

## 4. Comparação de renovação (5 min), página Comparar renovação. **Momento principal.**

- Cyber, apólice 0451200731 (2024-25) contra 0451200952 (2025-26): prêmio líquido
  de R$ 2.840.000 para R$ 2.566.508 (−9,63%), LMG de R$ 100 mi mantido, corretora
  trocada de Lumen para Vega, parcelas de 4 para 2 e prazo do 1º vencimento de 60
  para 90 dias.
- Ler o **Resumo gerado pela IA**.
- Filtrar por **Alterada**. Destaques:
  - **Limites locais LATAM passaram de USD para R$**: USD 2,0 mi viraram R$ 2,0 mi na
    Argentina e no México, e USD 1,2 mi viraram R$ 1,2 mi nos demais países.
    > "A moeda mudou numa linha de tabela. Leitura simples de texto não pega isso; o
    > `ai_parse_document` pegou."
  - Período de restauração de **60 para 180 dias**; danos à reputação de 20% para
    50% do LMG, com carência de 72h para 24h.
  - Novas coberturas: PCI-DSS, engenharia social, pagamentos de recompensa e
    campanha de fidelidade.
- Descer até o **gráfico LATAM** (prêmio por país) e o **prazo de pagamento por país**.
- Trocar para **Frota**: a apólice 30082207 (Vega) substitui a 30081514 (Lumen).

## 5. Compliance e alertas (4 min), página Compliance & alertas

- **Linha do tempo de vigências**, com o marcador da data de referência:
  - Cyber 0451200952 vence em **15 dias**: Crítico.
  - Frota 30082207 **vencida há 129 dias** e sem renovação carregada: Crítico.
- Achados:
  - **N01 Não conforme**: boleto da Frota 30081514 (Lumen) com **20 dias de prazo**,
    quando a norma pede 60. O próprio e-mail do corretor sugere pedir prorrogação.
  - **N03 Atenção**: emissão depois do início de vigência (4, 13, 36 e 53 dias).
  - **N04**: prêmio do Cyber caiu 9,63%. **N06**: troca de corretora pede carta de
    nomeação.
- Clicar nas normas da direita para filtrar.
  > "As normas N01 a N08 são uma tabela. O time ajusta os parâmetros sem código."

## 6. Relatório executivo (3 min), página Relatório executivo

- Formato: Resumo Executivo, Pontos de Atenção, Análise Detalhada e **Minuta para a
  Corretora**, um e-mail pronto para enviar.
- Clicar em **Gerar ao vivo**. O texto começa em cerca de 15 s.
- Mensagem: a IA recebe **dados já validados**, não o PDF cru. Menos alucinação, e
  cada afirmação é rastreável.

## 7. Agente (3 min), página Agente de seguros

Perguntas testadas:

1. "Na renovação do Cyber, o que mudou nos limites locais da Argentina e do México?
   Cite o trecho." O agente cita as duas apólices e acha o mesmo padrão nos outros
   países (cerca de 30 s).
2. "O boleto da apólice de Frota 30081514 está dentro da norma de pagamento?"
   Resposta: não, 20 dias contra 60 da N01.
3. Pedir para a plateia fazer uma pergunta livre.

Abrir os blocos escuros para mostrar o SQL e a busca que o agente fez.

## 8. Genie (2 min), página Genie

- "Quantos achados críticos ou não conformes existem por ramo?"
- "Compare o prêmio líquido 2024-25 e 2025-26 por país da LATAM."
- "Quais apólices vencem nos próximos 30 dias?" (responde o Cyber, 15 dias.)
- Mostrar o SQL gerado e **Abrir no Databricks**: a mesma sala serve gestão e auditoria.

## 9. Arquitetura, valor e próximos passos (3 min), página Arquitetura & valor

- Diagrama: Google Drive (conector do Lakeflow Connect), Volume, IA no SQL, Delta e,
  no consumo, App, Agente, Genie e Alertas.
- **Simulador**: preencher com o cliente quantos minutos leva cada documento hoje.
  Os valores iniciais são hipótese (300 docs, 40 min, 70%).
- Roadmap: piloto em 2 semanas com os documentos reais, operação assistida com Job
  diário e alertas, depois escala LATAM.

---

## Próximos passos para propor

1. Conectar a pasta de documentos de seguros (Google Drive ou SharePoint) num
   workspace do cliente.
2. Receber o Guia de Normas oficial e montar um gabarito de cerca de 30 documentos
   para medir acurácia.
3. Definir o piloto: ramos, países e quem valida.
4. Publicar o agente com Agent Bricks e avaliação com MLflow.

## Perguntas prováveis

| Pergunta | Resposta curta |
|---|---|
| Os documentos saem da empresa? | Não. Ficam no Unity Catalog do workspace, e os modelos são servidos pelo próprio Databricks. |
| E se o layout mudar de novo? | Não há template: `ai_parse_document` e extração com schema. O boleto escaneado e apólices de layouts diferentes passam pelo mesmo pipeline. |
| Funciona em espanhol? | Sim, os modelos são multilíngues. A LATAM entra no roadmap com validação por país. |
| Quanto custa? | O conector do Drive não tem custo adicional; o processamento é por uso (tokens e warehouse serverless). Estimar com o volume real no piloto. |
| A IA pode errar? | Pode. Por isso números e regras são SQL determinístico, a IA cita a fonte e o analista aprova. |
