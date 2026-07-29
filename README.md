# Análise da Taxa MÚTUA (INPC/IGP-M/IPCA vs Poupança)

Projeto de estudo em **Data Analysis, Machine Learning e AI Engineering**, usando como caso real a
taxa de juros cobrada pela [MÚTUA](https://www.mutua.com.br/) (cooperativa de crédito do sistema
CREA/Confea) em seus empréstimos.

## Motivação

A MÚTUA calcula os juros mensais do empréstimo comparando dois indexadores e usando sempre o
**menor** deles, com um piso mínimo:

```
media_indices = média(IPCA, INPC, IGP-M)  [variação mensal de cada índice]
taxa_mutua    = max(min(media_indices, poupança_mensal), 0.35%)
```

Entre 2020 e 2022 essa taxa esteve historicamente baixa, tornando o empréstimo bastante atrativo.
Com o choque inflacionário de 2021-2022 ela subiu bastante. Este projeto nasceu da pergunta:
**dá para entender os padrões dessa variação e antecipar quando a taxa volta a ficar atrativa?**

## Objetivos do projeto

1. Coletar e consolidar as séries históricas (IPCA, INPC, IGP-M, Poupança) via API pública do
   Banco Central do Brasil (SGS) e calcular a série `taxa_mutua`.
2. Analisar a variabilidade da taxa (2020–presente), cruzando com eventos macroeconômicos
   conhecidos (pandemia, ciclos da Selic, guerras/choques do petróleo, eleições).
3. Detectar anomalias na série de forma automática, independente da lista de eventos curada.
4. Construir modelos de forecasting (estatístico clássico + Machine Learning) para projetar a
   taxa nos próximos meses.
5. Construir um **agente de IA** (Claude, com tool-calling) capaz de responder perguntas sobre a
   série, gerar gráficos e explicar picos/quedas usando as ferramentas acima.

## Status do projeto

- [x] Scaffolding do repositório
- [x] Pipeline de ingestão de dados (BCB SGS)
- [x] Análise exploratória (EDA)
- [x] Anotação de eventos macro e análise de correlação
- [x] Detecção de anomalias e sazonalidade de calendário
- [x] Modelos de forecasting (clássico + ML)
- [x] Agente Claude com tool-calling
- [x] Documentação final e metodologia

## Estrutura do repositório

```
src/
├── data_ingestion.py   # cliente BCB SGS + cache + cálculo da taxa_mutua
├── events.py           # eventos macro curados
├── analysis.py         # decomposição, volatilidade, estudo de evento
├── anomaly.py          # detecção de anomalias
├── forecasting.py      # baseline estatístico + modelo de ML
└── agent/               # agente de IA com tool-calling (Anthropic API)
notebooks/              # EDA e demonstração do agente
data/                   # cache de dados brutos e série processada
docs/                   # metodologia detalhada
```

## Como rodar

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
cp .env.example .env          # preencher ANTHROPIC_API_KEY (necessário só para o agente de IA)
```

- **Notebooks**: abra `notebooks/01_exploratory_analysis.ipynb` (EDA, eventos, anomalias,
  sazonalidade) e `notebooks/02_forecasting_and_agent.ipynb` (forecasting + agente de IA) com o
  kernel `mutua_analysis`, e rode célula a célula.
- **Agente via código**: `from src.agent import ask; resposta, historico = ask("sua pergunta")`.
- Os notebooks são gerados a partir dos scripts em `notebooks/_build_*.py` — edite o script, não o
  `.ipynb` diretamente, e regenere com `python notebooks/_build_<nome>.py`.

## Limitações e avisos

- A relação entre eventos macro e variação da taxa é **exploratória e correlacional**, não prova
  causalidade. Explicações geradas pelo agente de IA são hipóteses a verificar, não fatos.
- A série mensal tem poucos pontos (~75 entre 2020–2026), o que limita a complexidade dos modelos
  de forecasting que fazem sentido usar.

## Metodologia

Explicação de cada índice (IPCA, INPC, IGP-M, poupança), a fórmula completa da taxa e os
principais achados da análise exploratória estão em [docs/methodology.md](docs/methodology.md).

## Fontes de dados

- [API SGS do Banco Central do Brasil](https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados)
  — séries IPCA (433), INPC (188), IGP-M (189) e Poupança (195).
- [Simulador de benefícios da MÚTUA](https://www.mutua.com.br/simulador-de-beneficios/) — regra de
  cálculo da taxa.
