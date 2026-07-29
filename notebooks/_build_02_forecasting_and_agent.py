"""Gera notebooks/02_forecasting_and_agent.ipynb a partir deste script.

Mesma lógica do gerador do notebook 01 (ver `_build_01_exploratory_analysis.py`): o
notebook é reconstruído do zero via nbformat para manter diffs revisáveis no Git.
Rodar:

    python notebooks/_build_02_forecasting_and_agent.py

Depois reexecutar (célula a célula no VS Code, ou headless):

    jupyter nbconvert --to notebook --execute --inplace notebooks/02_forecasting_and_agent.ipynb

Duas fases neste notebook: forecasting (comparação direta vs. componentes) e, na
sequência, o agente de IA de tool-calling que consulta tudo o que foi construído no
projeto — requer ANTHROPIC_API_KEY em .env para reexecutar a segunda parte.
"""

from pathlib import Path

import nbformat as nbf

nb = nbf.v4.new_notebook()

md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

cells = []

cells.append(md("""# Forecasting — Taxa MÚTUA

Objetivo: projetar a `taxa_mutua` para os próximos meses, comparando duas estratégias:

1. **Direta**: modelar `taxa_mutua` como série univariada.
2. **Por componentes**: modelar IPCA, INPC, IGP-M e poupança separadamente e recompor
   com a fórmula real da MÚTUA (`compute_taxa_mutua`), já que `taxa_mutua` não é uma
   série livre — é uma transformação determinística (média, mínimo, piso) das outras 4.

As duas são testadas com os mesmos 3 modelos (ingênuo sazonal, ARIMA, XGBoost) via
backtest walk-forward (`src/forecasting.py`). Ver a decisão completa em
`docs/decisions.md`."""))

cells.append(code("""import sys
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path.cwd().parent))

from src.data_ingestion import build_dataset
from src.forecasting import PISO_MUTUA, backtest_direto, comparar_modelos, prever_arima
from src.viz_style import INK, SERIES_COLORS, STATUS, apply_style

apply_style()

df = build_dataset(start="2020-01-01")
df.tail()"""))

cells.append(md("""## Metodologia do backtest

**Walk-forward (janela expansível), não um único split treino/teste**: com ~78
observações totais, separar um bloco fixo de teste deixaria poucos pontos para tirar
qualquer conclusão robusta sobre qual modelo é melhor. Em vez disso, a cada origem `t`
(a partir do mês 36, ~3 anos de histórico mínimo) treinamos só com dados até `t` e
prevemos 1 mês à frente — repetindo isso ~42 vezes, obtemos 42 previsões "honestas"
(nunca usando dado futuro) para comparar contra o valor real.

**Sem componente sazonal explícito no ARIMA**: mesma razão do item 5 do
`docs/decisions.md` (o bug de sazonalidade da STL) — com só ~6 ciclos anuais, um SARIMA
sazonal estimaria essa sazonalidade a partir de pouquíssima evidência. A sazonalidade de
calendário já documentada (item 6) entra só como *feature* (mês) no XGBoost, que pode
usá-la sem assumir uma forma fixa de repetição anual.

**Baseline "sempre piso"**: como a taxa passa 60% do tempo grudada em 0,35%, incluímos
o baseline trivial "sempre prever o piso" — qualquer modelo real precisa justificar sua
complexidade batendo esse baseline, não só um "modelo vazio" tipo média histórica."""))

cells.append(code("""tabela_modelos = comparar_modelos(df, min_train=36)
tabela_modelos.round(4)"""))

cells.append(code("""cores_abordagem = {"direto": SERIES_COLORS["ipca"], "componentes": SERIES_COLORS["igpm"]}
rotulos = [f"{linha.modelo}\\n({linha.abordagem})" for linha in tabela_modelos.itertuples()]

fig, ax = plt.subplots(figsize=(9, 4.5))
ax.bar(rotulos, tabela_modelos["mae"], color=[cores_abordagem[a] for a in tabela_modelos["abordagem"]])
ax.set_ylabel("MAE — backtest walk-forward (p.p.)")
ax.set_title("Erro por modelo e abordagem, 1 mês à frente (menor é melhor)",
             color=INK["primary"], loc="left", fontsize=13)
fig.tight_layout()
fig.savefig("../docs/figures/08_forecast_erro_modelos.png", dpi=150, bbox_inches="tight")
plt.show()"""))

cells.append(md("""**Leitura dos resultados:**

- **Nenhum modelo bate o baseline "sempre piso" em MAE** (0,077 p.p.) — esperado: a
  série passa 60% do tempo exatamente em 0,35%, então "sempre prever o piso" já acerta
  (quase) na mosca na maioria dos meses.
- **Mas em RMSE, o ARIMA direto vence** (0,122 contra 0,134 do "sempre piso") — RMSE
  pune mais os erros grandes, e é justamente nos poucos meses de pico (onde "sempre
  piso" erra feio) que o ARIMA se sai melhor, mesmo errando um pouco mais em média nos
  meses "normais".
- **Por componentes não superou a abordagem direta** nesta série — ARIMA por
  componentes chega perto (0,084 MAE) mas não supera o direto em RMSE, e XGBoost por
  componentes ficou pior que o direto nas duas métricas. A hipótese de que "respeitar a
  estrutura da fórmula ajudaria" não se confirmou na prática aqui — provavelmente porque
  os erros de previsão de cada um dos 4 componentes se acumulam antes de passar pelo
  `min`/piso, em vez de se cancelarem.
- **O ingênuo sazonal dá exatamente o mesmo resultado nas duas abordagens** — isso não é
  coincidência nem bug: prever cada componente pelo valor de 12 meses atrás e recompor é
  matematicamente idêntico a prever a taxa_mutua direto pelo valor de 12 meses atrás,
  porque a fórmula é aplicada linha a linha (comuta com o deslocamento no tempo). Só
  ARIMA e XGBoost, que ajustam parâmetros a partir dos dados, podem divergir entre as
  duas abordagens.
- **Amostra pequena, ler com cautela**: são só 42 pontos de backtest, e as diferenças de
  MAE entre os modelos "reais" (ARIMA, XGBoost) são de 0,01-0,02 p.p. — próximo do que
  se esperaria por variação amostral, não necessariamente uma diferença robusta. Mesma
  cautela estatística já aplicada à sazonalidade (item 6)."""))

cells.append(code("""resultado_arima = backtest_direto(df, "arima", min_train=36)

fig, ax = plt.subplots(figsize=(11, 4.5))
ax.plot(resultado_arima["data"], resultado_arima["y_real"], color=SERIES_COLORS["taxa_mutua"],
        label="observado")
ax.plot(resultado_arima["data"], resultado_arima["y_pred"], color=STATUS["warning"], linestyle="--",
        label="previsto (ARIMA, 1 mês à frente)")
ax.xaxis.set_major_locator(mdates.YearLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_ylabel("Taxa mensal (%)")
ax.set_title("Backtest walk-forward — ARIMA (abordagem direta)", color=INK["primary"],
              loc="left", fontsize=13)
ax.legend(loc="upper left", frameon=False, fontsize=9)
fig.tight_layout()
fig.savefig("../docs/figures/09_forecast_arima_backtest.png", dpi=150, bbox_inches="tight")
plt.show()"""))

cells.append(md("""O padrão visual explica o número de RMSE: o ARIMA **segue** os picos com um mês de
atraso (ele só reage depois que a subida já começou, nunca antecipa) em vez de
prevê-los — mas ainda assim fica mais perto do valor real nesses meses do que "sempre
piso" ficaria (que erraria o pico inteiro). Isso é uma limitação conhecida de modelos
autorregressivos simples: eles são reativos, não preditivos, diante de choques (evento
específico ou sazonalidade) — para antecipar picos de verdade seria preciso incorporar
a lista de eventos/sazonalidade como informação exógena, não só o próprio histórico da
série."""))

cells.append(md("""## Previsão para o próximo mês

Usando todo o histórico disponível (sem reservar nada para teste, já que aqui o
objetivo é a previsão real, não avaliação de modelo):"""))

cells.append(code("""proximo_mes = df.index[-1] + pd.DateOffset(months=1)
previsao_arima = prever_arima(df["taxa_mutua"])

print(f"Último mês com dado fechado: {df.index[-1]:%m/%Y} (taxa: {df['taxa_mutua'].iloc[-1]:.3f}%)")
print(f"Previsão ARIMA para {proximo_mes:%m/%Y}: {previsao_arima:.3f}%")
print(f"Baseline 'sempre piso' para {proximo_mes:%m/%Y}: {PISO_MUTUA:.3f}%")"""))

cells.append(md("""**Leitura**: como o mês mais recente fechado (ver seção de validação com o usuário no
notebook anterior) já voltou ao piso, e não há evento/sazonalidade forte apontando pro
mês seguinte, é esperado que ARIMA e o baseline fiquem próximos aqui — é exatamente o
regime (sem choque) em que os dois modelos convergem, coerente com o gráfico de backtest
acima."""))

cells.append(md("""## Agente de IA (Claude, tool-calling)

Fechando o roadmap do projeto: um agente conversacional que consulta, sob demanda,
tudo o que foi construído nas seções anteriores — série histórica, eventos curados,
detecção de anomalias, picos classificados, sazonalidade de calendário e a previsão
ARIMA desta seção — em vez de estimar números de memória.

**Decisões de implementação** (detalhadas em `docs/decisions.md`, item 8):

- **Loop manual, não o Tool Runner beta do SDK** (`src/agent/client.py`): escolha
  deliberada para expor o mecanismo de tool-calling "por baixo do capô" — envio da
  lista de tools, leitura de `stop_reason == "tool_use"`, execução local de cada tool e
  devolução do `tool_result` — em vez de escondê-lo atrás de um wrapper.
- **7 ferramentas** (`src/agent/tools.py`), cada uma envolvendo uma função já existente
  nos módulos de análise: `consultar_serie`, `gerar_grafico` (retorna um PNG que o
  próprio modelo enxerga, não só texto), `listar_eventos`, `consultar_anomalias`,
  `consultar_picos_classificados`, `consultar_sazonalidade`, `prever_proximo_mes`.
- **Modelo `claude-haiku-4-5`, não Opus**: testado com perguntas reais cobrindo as 7
  ferramentas, com respostas coerentes e corretamente fundamentadas nos dados
  retornados (inclusive citando os eventos certos de `src/events.py` para explicar
  picos) — qualidade suficiente, e mais barato para quem for reexecutar este notebook.

Requer uma chave da API da Anthropic em `ANTHROPIC_API_KEY` (arquivo `.env`, fora do
Git — ver `.env.example`); a API é paga (não tem tier gratuito contínuo)."""))

cells.append(code("""import base64
import os

from IPython.display import Image, display

from src.agent import ask

assert os.environ.get("ANTHROPIC_API_KEY"), (
    "ANTHROPIC_API_KEY não encontrada. Configure o arquivo .env na raiz do projeto "
    "(ver .env.example) antes de rodar esta seção."
)


def extrair_imagem(historico: list[dict]) -> bytes | None:
    \"\"\"Extrai a última imagem (base64) devolvida por um tool_result no histórico —
    é assim que gerar_grafico entrega o PNG de volta ao modelo; aqui só reaproveitamos
    para exibir no notebook.
    \"\"\"
    for msg in reversed(historico):
        if msg["role"] != "user" or not isinstance(msg["content"], list):
            continue
        for item in msg["content"]:
            if item.get("type") != "tool_result":
                continue
            for bloco in item.get("content", []):
                if isinstance(bloco, dict) and bloco.get("type") == "image":
                    return base64.standard_b64decode(bloco["source"]["data"])
    return None"""))

cells.append(md("""### Exemplo 1 — gráfico sob demanda

`gerar_grafico` devolve a imagem para o próprio modelo analisar antes de responder —
não é só um gráfico estático anexado depois."""))

cells.append(code("""resposta, historico = ask("Mostre um gráfico da taxa mútua dos últimos 12 meses.")
print(resposta)

imagem = extrair_imagem(historico)
if imagem:
    display(Image(data=imagem))"""))

cells.append(md("""### Exemplo 2 — sazonalidade de calendário

Pergunta prática que motivou a análise de sazonalidade (item 6 de `docs/decisions.md`):
qual a melhor época do ano para contratar o empréstimo."""))

cells.append(code("""resposta, historico = ask(
    "Qual o melhor mês do ano para contratar o empréstimo, segundo a sazonalidade de "
    "calendário?"
)
print(resposta)"""))

cells.append(md("""### Exemplo 3 — previsão

Usa a mesma previsão ARIMA calculada na seção de forecasting acima, agora acessível
por linguagem natural."""))

cells.append(code("""resposta, historico = ask("Qual a previsão da taxa mútua para o próximo mês?")
print(resposta)"""))

cells.append(md("""### Exemplo 4 — explicação de picos via eventos curados

Pergunta mais aberta, que exige o agente combinar `consultar_picos_classificados` e/ou
`listar_eventos` com `gerar_grafico` para justificar a resposta com dados, não opinião."""))

cells.append(code("""resposta, historico = ask(
    "Qual o principal fato no mundo ou no Brasil que mais impactou a taxa nos últimos "
    "5 anos? Me mostre no gráfico e explique."
)
print(resposta)

imagem = extrair_imagem(historico)
if imagem:
    display(Image(data=imagem))"""))

cells.append(md("""## Conclusão

Com o agente de tool-calling, fecha o roadmap do README: ingestão de dados → EDA →
anotação de eventos → detecção de anomalias e sazonalidade → forecasting → agente de
IA. O agente não substitui as análises anteriores — ele as torna consultáveis
interativamente, sempre citando números vindos de ferramentas reais (nunca estimados de
memória), e herda as mesmas ressalvas estatísticas documentadas ao longo do projeto:
amostra pequena (~78 meses), sazonalidade estatisticamente fraca (Kruskal-Wallis não
rejeita ausência de sazonalidade), e a relação evento↔taxa é exploratória/correlacional,
não uma prova de causalidade."""))

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3 (mutua_analysis)", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.13"},
}

out_path = Path(__file__).resolve().parent / "02_forecasting_and_agent.ipynb"
with open(out_path, "w", encoding="utf-8") as f:
    nbf.write(nb, f)

print("wrote", out_path)
