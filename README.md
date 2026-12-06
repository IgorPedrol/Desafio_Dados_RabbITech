# Rabbitech Sales BI — Painel Executivo de Performance Comercial - Igor Pedrol

Solução completa de Business Intelligence desenvolvida em **Power BI** para o desafio técnico de Dados da **Rabbitech**, cobrindo auditoria da base bruta, pipeline ETL documentado em Power Query (M), modelagem Star Schema, camada semântica em DAX, reconciliação independente em Python e painel executivo alinhado à identidade visual da marca.

---

## Visão Geral do Dashboard

![Dashboard Rabbitech — Performance Comercial 2025](docs/assets/dashboard_visao_geral.jpg)

O painel foi estruturado em grade `1280 × 720` com tema customizado baseado nos tokens visuais da Rabbitech ([`src/theme/rabbitech_theme.json`](src/theme/rabbitech_theme.json)) e responde de forma direta às perguntas do time comercial:

- **Cartões executivos (sem abreviação para auditoria):** `Receita Total`, `Ticket Medio`, `Qtd Vendas` e `Qtd Unidades`.
- **Evolução Mensal de Receita:** série cronológica (`Jan/2025` a `Out/2025`) com alerta explícito de **Outubro parcial (dados até 24/10/2025)** e tooltips com `Variacao MoM %`, `Ticket Medio` e `Qtd Vendas`.
- **Receita por Região e Receita por Produto:** barras horizontais ordenadas de forma decrescente, com rótulos externos e tooltips de `Participacao Receita %`.
- **Diferencial — Receita por Vendedor:** destaque visual da performance individual, evidenciando de forma transparente os registros atribuídos à categoria `"Não informado"`.
- **Filtros interativos:** segmentações suspensas por **Região**, **Produto** e **Mês/Ano** com filtro cruzado entre todos os visuais.

---

## Resumo dos KPIs Reconciliados

Todos os números do painel possuem **100% de rastreabilidade** entre o CSV bruto, o Power BI e o script auditor em Python:

| Indicador | Valor Final | Observação |
| :--- | ---: | :--- |
| **Receita Total** | **R$ 971.854,00** | Soma de `fVendas[Valor]` após ETL conservador |
| **Qtd Vendas** | **216** | `232` brutas − `12` duplicatas − `4` registros sem `valor` |
| **Ticket Médio** | **R$ 4.499,32** | `DIVIDE([Receita Total], [Qtd Vendas])` |
| **Qtd Unidades** | **1.691** | Soma de `fVendas[Quantidade]` |
| **Região líder** | **Norte** | `R$ 295.278,00` (`30,38%` da receita) |
| **Produto líder** | **Consultoria** | `R$ 367.500,00` (`37,81%` da receita) |
| **Vendedor líder** | **Elisa Prado** | `R$ 257.105,00` (`26,46%` da receita) |
| **Pico mensal** | **Fev/2025** | `R$ 161.227,00` (`+173,68%` MoM) |

---

## Modelagem Analítica (Star Schema)

![Modelo Star Schema — dCalendario, fVendas e _Medidas](docs/assets/modelo_star_schema.png)

- **Relacionamento `1:N` unidirecional:** `dCalendario[Data]` (1) → `fVendas[Data]` (*).
- **Boas práticas aplicadas:** `Auto Date/Time` desativado, `dCalendario` marcada como tabela de datas oficial (`2025-01-01` a `2025-12-31`), ordenação cronológica explícita (`MesAno` por `AnoMesOrdem`) e medidas centralizadas na tabela dedicada `_Medidas`.

---

## Estrutura do Repositório

```text
Desafio_Dados_RabbITech/
├── dashboard/
│   └── rabbitech_vendas_dashboard.pbix   # Entregável principal (Power BI Desktop)
├── data/
│   └── raw/
│       └── vendas_brutas.csv             # Base bruta original imutável (232 linhas)
├── docs/
│   ├── assets/
│   │   ├── dashboard_visao_geral.jpg     # Captura do painel executivo
│   │   └── modelo_star_schema.png        # Captura do modelo dimensional
│   └── tratamento_dados.md               # Documentação de ETL, reconciliação e "Uso de IA"
├── scripts/
│   └── audit_and_validate.py             # Auditoria independente em Python (stdlib)
├── src/
│   ├── dax/
│   │   └── medidas_kpis.dax              # Medidas DAX da tabela _Medidas
│   ├── powerquery/
│   │   ├── dCalendario.m                 # Dimensão calendário (Power Query M)
│   │   └── fVendas.m                     # Pipeline de limpeza e padronização (Power Query M)
│   └── theme/
│       └── rabbitech_theme.json          # Tema JSON customizado (identidade Rabbitech)
├── .gitignore
└── README.md
```

---

## Documentação de Tratamento de Dados e Uso de IA

Todos os detalhes técnicos sobre a limpeza dos dados — incluindo origem dos dados, remoção de `12` duplicatas, padronização de `3` formatos de data e `13` variações de região, justificativa da estratégia conservadora para nulos, tabelas completas de reconciliação e a seção obrigatória **Uso de IA** — estão documentados em:

- **[`docs/tratamento_dados.md`](docs/tratamento_dados.md)**

---

## Pré-requisitos e Como Executar

### 1. Abrir o Dashboard no Power BI
- **Pré-requisito:** [Power BI Desktop](https://powerbi.microsoft.com/desktop/) instalado (Windows).
- Abra diretamente o arquivo [`dashboard/rabbitech_vendas_dashboard.pbix`](dashboard/rabbitech_vendas_dashboard.pbix). O arquivo é autocontido (dados em cache, modelo, tema e logo já integrados), não exigindo servidor local para visualização.
- Caso deseje reprocessar os dados a partir do CSV versionado, atualize o caminho da fonte na consulta `fVendas` (`Transformar Dados → Editor Avançado`) apontando para o caminho local de `data/raw/vendas_brutas.csv`.

### 2. Executar a Auditoria Independente em Python
- **Pré-requisito:** Python 3.9+ (nenhuma biblioteca externa necessária — utiliza apenas a biblioteca padrão).
- Na raiz do repositório, execute:

```bash
python scripts/audit_and_validate.py
```

O script reproduz exatamente as mesmas regras de [`src/powerquery/fVendas.m`](src/powerquery/fVendas.m) diretamente sobre [`data/raw/vendas_brutas.csv`](data/raw/vendas_brutas.csv) e imprime todos os KPIs gerais, por região, por produto, por vendedor e mês a mês para conferência cruzada com o Power BI.

---

## Checklist de Entrega

- [x] Arquivo Power BI autocontido e validado (`dashboard/rabbitech_vendas_dashboard.pbix`)
- [x] Todos os tratamentos obrigatórios aplicados e documentados (duplicatas, nulos, datas e regiões)
- [x] Todos os KPIs obrigatórios e diferenciais implementados e reconciliados (`scripts/audit_and_validate.py`)
- [x] Documentação rastreável de tratamento de dados e seção obrigatória **Uso de IA** (`docs/tratamento_dados.md`)
- [x] Evidências visuais do dashboard e do Star Schema incluídas em `docs/assets/`
