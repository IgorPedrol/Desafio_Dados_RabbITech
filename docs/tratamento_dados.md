# Documentação do Tratamento de Dados e Rastreabilidade

Este documento registra todas as decisões de engenharia de dados, regras de limpeza, modelagem analítica e reconciliação aplicadas no projeto **Rabbitech Sales BI**, garantindo rastreabilidade integral de cada número exibido no dashboard até o arquivo bruto original.

---

## 1. Origem dos Dados

- **Fonte adotada:** arquivo local imutável [`data/raw/vendas_brutas.csv`](../data/raw/vendas_brutas.csv) (codificação `UTF-8`, delimitador `,`, `232` linhas de dados + `1` linha de cabeçalho, `6` colunas: `data`, `regiao`, `produto`, `quantidade`, `valor`, `vendedor`).
- **Relação com a API do desafio:** o enunciado oferece como alternativa o endpoint local `GET http://localhost:3001/sales.csv`. Optou-se por versionar e consumir o CSV bruto diretamente na camada `raw` (mantendo-o inalterado) para garantir reprodutibilidade offline da auditoria e abertura imediata do `.pbix` sem dependência de servidor local ativo, preservando exatamente o mesmo payload entregue pela API.
- **Pipeline documentado:** implementado no Power Query (`src/powerquery/fVendas.m` e `src/powerquery/dCalendario.m`) e validado de forma independente pelo script zero-dependência [`scripts/audit_and_validate.py`](../scripts/audit_and_validate.py).

---

## 2. Diagnóstico da Base Bruta e Regras Aplicadas

| Dimensão / Problema | O que foi identificado na base bruta (`232` linhas) | Tratamento aplicado no ETL (`fVendas.m`) | Impacto / Resultado |
| :--- | :--- | :--- | :--- |
| **Strings vazias e espaços** | Campos ausentes representados como texto vazio `""` e risco de espaços laterais | Substituição de `""` por `null` (`VaziosParaNull`) seguida de `Text.Trim` em todas as colunas textuais | Padronização prévia para detecção confiável de nulos e duplicatas |
| **Regiões inconsistentes** | **13 variações** de grafia/capitalização (`Norte`, `norte`, `Nordeste`, `nordeste`, `Sudeste`, `sudeste`, `SUDESTE`, `Sul`, `sul`, `SUL`, `Centro-Oeste`, `Centro Oeste`, `centro-oeste`) | Capitalização com `Text.Proper` seguida de substituição de `"Centro Oeste"` por `"Centro-Oeste"` | Consolidação nas **5 regiões oficiais** (`Norte`, `Nordeste`, `Sudeste`, `Sul`, `Centro-Oeste`) |
| **Datas heterogêneas** | **3 formatos mistos** (`YYYY-MM-DD`, `DD-MM-YYYY` e `DD/MM/YYYY`), abrangendo `01/01/2025` a `24/10/2025` (com 60 linhas de dia ≤ 12 sujeitas à inversão silenciosa dia/mês em locale `en-US`) | Conversão explícita com locale `pt-BR` no Power Query (`DataPadronizada`) e parser explícito por formato no auditor Python (`parse_data`) | 100% das datas normalizadas para o tipo `date` sem inversão de mês/dia |
| **Tipagem numérica** | `quantidade` e `valor` lidos como texto | `quantidade` convertida para `Int64.Type`; `valor` convertido para `Currency.Type` com locale `en-US` | Precisão monetária garantida sem erro de separador decimal |
| **Duplicatas exatas** | **12 registros duplicados** (12 pares idênticos após padronização), sendo que 1 par possuía `vendedor` nulo (linhas 65 e 83) e 1 par possuía `valor` nulo (linhas 87 e 206) | `Table.Distinct` aplicada **após** a padronização de datas/regiões e **antes** do tratamento de nulos | `232` → **`220` linhas únicas** (`12` duplicatas removidas) |
| **Nulos em `vendedor`** | `8` ocorrências brutas → **`7` registros únicos** após deduplicação (linhas 21, 42, 65, 69, 72, 163 e 222), somando `R$ 43.515,00` (`4,48%` da receita) | Imputação para a categoria explícita `"Não informado"` | Receita e volume preservados integralmente, com transparência no gráfico de vendedores |
| **Nulos em `valor`** | `5` ocorrências brutas → **`4` registros únicos** após deduplicação (linhas 64, 87, 93 e 106) | **Estratégia Conservadora (descarte):** `Table.SelectRows(..., each [valor] <> null)` | `220` → **`216` vendas válidas** na fato final `fVendas` |

---

## 3. Justificativa Técnica das Principais Premissas

### 3.1. Descarte dos 4 registros com `valor` nulo (em vez de imputação)
Durante a auditoria exploratória, verificou-se que os `227` registros brutos preenchidos seguiam uma tabela aparente de preços unitários fixos (`Plano Basico`: `R$ 99,00`; `Plano Pro`: `R$ 249,00`; `Suporte Premium`: `R$ 399,00`; `Plano Enterprise`: `R$ 899,00`; `Consultoria`: `R$ 1.500,00`).

Foram avaliadas duas alternativas para os **4 registros únicos** com `valor` nulo (linhas `64`, `87`, `93` e `106` do CSV bruto):
- **Opção A — Conservadora (Adotada):** descartar os 4 registros sem valor monetário (`216` vendas válidas; Receita Total = `R$ 971.854,00`; Ticket Médio = `R$ 4.499,32`).
- **Opção B — Imputação determinística (Descartada):** calcular `quantidade × preço unitário` (`220` vendas; Receita Total = `R$ 980.270,00`; Ticket Médio = `R$ 4.455,77`).

**Por que a Opção A foi escolhida:** sem confirmação formal de negócio sobre a causa da ausência de `valor` (possível cortesia, desconto integral, pedido cancelado ou falha de faturamento), imputar receita artificialmente comprometeria a integridade contábil do relatório. O descarte explícito e documentado garante que **100% da receita exibida exista literalmente na fonte bruta**.

### 3.2. Ordem da deduplicação
A remoção de duplicatas (`Table.Distinct`) ocorre **depois** da normalização de texto, regiões e datas e **antes** da remoção/imputação de nulos. Isso impede que duas linhas idênticas escritas em formatos diferentes passem despercebidas e evita contar em dobro os nulos presentes em pares duplicados (linhas `65/83` e `87/206`).

### 3.3. Período coberto e alerta de mês parcial
Os dados reais cobrem o período de **`01/01/2025` a `24/10/2025`** (10 meses). Para compatibilidade total com funções de Inteligência Temporal em DAX (`PREVIOUSMONTH`), a dimensão `dCalendario` foi construída cobrindo o ano calendário completo (`01/01/2025` a `31/12/2025`), com ordenação cronológica explícita (`MesAno` ordenado por `AnoMesOrdem`) e `Auto Date/Time` desativado. Como **Outubro/2025 está incompleto** (dados até o dia 24), o dashboard exibe um alerta explícito no cabeçalho e no título do gráfico mensal, e a medida `Variacao MoM %` utiliza guarda `ISBLANK` para evitar falsos `-100%` nos meses futuros sem movimento.

---

## 4. Modelagem Analítica e Camada Semântica

- **Arquitetura:** Star Schema com relacionamento `1:N` unidirecional `dCalendario[Data]` (1) → `fVendas[Data]` (*).
- **Tabela dedicada `_Medidas` (`src/dax/medidas_kpis.dax`):**
  - `Receita Total = SUM ( fVendas[Valor] )`
  - `Qtd Vendas = COUNTROWS ( fVendas )`
  - `Ticket Medio = DIVIDE ( [Receita Total], [Qtd Vendas] )`
  - `Qtd Unidades = SUM ( fVendas[Quantidade] )`
  - `Receita Mes Anterior = CALCULATE ( [Receita Total], PREVIOUSMONTH ( dCalendario[Data] ) )`
  - `Variacao MoM %` (com proteção `ISBLANK` para meses sem base)
  - `Participacao Receita %` (usando `ALLSELECTED ( fVendas )` para participação dinâmica sobre o recorte filtrado)

---

## 5. Tabela de Reconciliação Rastreável (CSV Bruto ↔ Python ↔ Power BI)

Todos os valores abaixo foram reconciliados com 100% de exatidão entre o Power BI (`dashboard/rabbitech_vendas_dashboard.pbix`) e a execução independente de `python scripts/audit_and_validate.py`:

### 5.1. Fluxo de Volumetria e KPIs Executivos

| Etapa / Indicador | Valor Reconciliado |
| :--- | ---: |
| Linhas brutas (`data/raw/vendas_brutas.csv`) | `232` |
| Duplicatas exatas removidas | `-12` |
| Registros com `vendedor` nulo imputados para `"Não informado"` | `7` |
| Registros com `valor` nulo descartados | `-4` |
| **Linhas finais carregadas (`fVendas` / `Qtd Vendas`)** | **`216`** |
| **Receita Total** | **`R$ 971.854,00`** |
| **Ticket Médio** (`Receita Total / Qtd Vendas`) | **`R$ 4.499,32`** |
| **Qtd Unidades** | **`1.691`** |

### 5.2. Receita por Região

| Região | Receita Total | Participação % |
| :--- | ---: | ---: |
| Norte | R$ 295.278,00 | 30,38% |
| Nordeste | R$ 251.750,00 | 25,90% |
| Sul | R$ 158.369,00 | 16,30% |
| Sudeste | R$ 154.268,00 | 15,87% |
| Centro-Oeste | R$ 112.189,00 | 11,54% |
| **Total** | **R$ 971.854,00** | **100,00%** |

### 5.3. Receita por Produto

| Produto | Receita Total | Participação % |
| :--- | ---: | ---: |
| Consultoria | R$ 367.500,00 | 37,81% |
| Plano Enterprise | R$ 338.923,00 | 34,87% |
| Suporte Premium | R$ 136.458,00 | 14,04% |
| Plano Pro | R$ 94.620,00 | 9,74% |
| Plano Basico | R$ 34.353,00 | 3,53% |
| **Total** | **R$ 971.854,00** | **100,00%** |

### 5.4. Receita por Vendedor

| Vendedor | Receita Total | Participação % |
| :--- | ---: | ---: |
| Elisa Prado | R$ 257.105,00 | 26,46% |
| Diego Alves | R$ 246.140,00 | 25,33% |
| Ana Souza | R$ 154.828,00 | 15,93% |
| Bruno Lima | R$ 148.946,00 | 15,33% |
| Carla Dias | R$ 121.320,00 | 12,48% |
| Não informado | R$ 43.515,00 | 4,48% |
| **Total** | **R$ 971.854,00** | **100,00%** |

### 5.5. Evolução Mensal de Vendas (2025)

| Mês | Receita Total | Variação MoM % | Observação |
| :--- | ---: | ---: | :--- |
| Jan/2025 | R$ 58.911,00 | — | Mês inicial da série |
| Fev/2025 | R$ 161.227,00 | +173,68% | Pico de receita no período |
| Mar/2025 | R$ 106.121,00 | -34,18% | |
| Abr/2025 | R$ 57.833,00 | -45,50% | Menor faturamento mensal |
| Mai/2025 | R$ 118.197,00 | +104,38% | |
| Jun/2025 | R$ 107.624,00 | -8,95% | |
| Jul/2025 | R$ 64.547,00 | -40,03% | |
| Ago/2025 | R$ 126.161,00 | +95,46% | |
| Set/2025 | R$ 69.132,00 | -45,20% | |
| Out/2025 | R$ 102.101,00 | +47,69% | **Mês parcial (dados até 24/10/2025)** |
| **Total** | **R$ 971.854,00** | — | |

---

## 6. Uso de IA

### Ferramentas utilizadas
- **Google Gemini (Web):** apoio no planejamento arquitetural do repositório, auditoria exploratória inicial da base bruta, estruturação de issues no GitHub Flow, revisão das fórmulas M/DAX e criação da especificação do script de auditoria.
- **Antigravity (agente de desenvolvimento local):** automação da geração e refino dos visuais do relatório via formato **PBIR (`.pbip`)**, adaptação do tema JSON para a identidade visual da Rabbitech, execução da auditoria em Python e organização do fluxo Git.

### Etapas em que a IA apoiou
1. **Diagnóstico da base bruta:** levantamento dos 3 formatos mistos de data, das 13 variações de região, dos 12 pares duplicados e da relação entre registros duplicados e campos nulos.
2. **ETL, modelagem e reconciliação:** validação da ordem das etapas no Power Query (`src/powerquery/fVendas.m`), criação da dimensão `dCalendario`, definição das medidas DAX (`src/dax/medidas_kpis.dax`) e implementação do script independente `scripts/audit_and_validate.py`.
3. **Construção visual e identidade de marca:** estruturação dos arquivos PBIR (posicionamento em grade `1280 × 720`, ordenações e tooltips), integração do ícone da Rabbitech e tradução dos tokens CSS oficiais do site da Rabbitech para `src/theme/rabbitech_theme.json`.
4. **Documentação técnica:** consolidação da tabela de reconciliação rastreável e revisão da documentação final.

### Exemplos concretos de sugestões recusadas ou corrigidas

1. **Recusa da imputação determinística para registros com `valor` nulo**
   - **Sugestão inicial avaliada com a IA:** preencher os `4` registros únicos sem `valor` multiplicando `quantidade × preço unitário` (elevando a base para `220` linhas e a receita para `R$ 980.270,00`), já que os preços unitários eram constantes nos demais registros.
   - **Decisão e justificativa:** sugestão **recusada**. Sem validação da área comercial garantindo que esses 4 lançamentos não eram cortesias, descontos integrais ou registros cancelados, imputar faturamento quebraria a rastreabilidade contábil. Adotou-se o descarte conservador e explícito (`216` vendas válidas, `R$ 971.854,00`), priorizando confiabilidade financeira sobre volume.

2. **Correção de tema, posicionamento de rótulos e ruído visual no dashboard**
   - **Sugestão inicial da IA:** utilizar um tema claro genérico (`#F4F6F9` / `#1E3A8A`) com configuração padrão de rótulos de dados (`Auto`) nos gráficos de barras e confiar nos padrões do tema base do Power BI.
   - **Correção aplicada e justificativa:** durante a revisão visual no Power BI Desktop, constatou-se que (a) o tema claro genérico não dialogava com a marca da Rabbitech nem comportava a logo metálica clara; (b) na barra mais longa (`Consultoria`), o posicionamento `Auto` deslocava o rótulo para dentro da barra escura, comprometendo a leitura; e (c) o tema base `Fluent2` exibia subtítulos automáticos truncados com nomes técnicos das medidas (`Receita Total, Participacao Receita %, Ticket Medio ...`). O tema foi reescrito com os tokens escuros oficiais da Rabbitech (`#0A0B13`, `#12141D`, `#E9EBEE`, `#C2CAD4`, `#9FD6B5`), os rótulos foram fixados externamente (`labelPosition: OutsideEnd` + `labelOverflow: true`) e os subtítulos automáticos foram desativados (`subTitle: false`) antes da exportação do `.pbix` final.
