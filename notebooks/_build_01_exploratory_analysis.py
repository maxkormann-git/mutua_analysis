"""Gera notebooks/01_exploratory_analysis.ipynb a partir deste script.

Por que um gerador em vez de editar o .ipynb direto: o notebook é reconstruído do
zero a cada mudança de conteúdo (célula por célula, via nbformat), o que facilita
revisar diffs de texto/código no Git em vez de diffs de JSON de notebook. Rodar:

    python notebooks/_build_01_exploratory_analysis.py

Depois reexecutar o notebook (célula a célula no VS Code, ou headless):

    jupyter nbconvert --to notebook --execute --inplace notebooks/01_exploratory_analysis.ipynb
"""

from pathlib import Path

import nbformat as nbf

nb = nbf.v4.new_notebook()

md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell

cells = []

cells.append(md("""# Análise Exploratória — Taxa MÚTUA (2020–2026)

Objetivo deste notebook: entender a variabilidade histórica da taxa mensal cobrada pela MÚTUA, calculada como

```
taxa_mutua = max(min(média(IPCA, INPC, IGP-M), poupança_mensal), 0.35%)
```

Este notebook cobre:
1. Carregamento do dataset (via `src/data_ingestion.py`)
2. Estatísticas descritivas e proporção de meses no piso mínimo
3. Comparação visual dos 4 indexadores (IPCA, INPC, IGP-M, poupança)
4. A série resultante `taxa_mutua`, com o piso e a mediana histórica marcados
5. Volatilidade móvel (janela de 6 meses) para identificar regimes de estabilidade vs. turbulência

A continuação (eventos macro, anomalias, forecasting e o agente de IA) está nos próximos notebooks."""))

cells.append(code("""import sys
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path.cwd().parent))

from src.data_ingestion import build_dataset
from src.viz_style import DISPLAY_NAMES, INK, SERIES_COLORS, STATUS, apply_style, spread_offsets

apply_style()

df = build_dataset(start="2020-01-01")  # usa cache local se já existir
df.tail()"""))

cells.append(md("""`df` tem uma linha por mês (jan/2020 até o mês mais recente disponível) com:

- `ipca`, `inpc`, `igpm`: variação mensal (%) de cada índice
- `poupanca`: rendimento mensal (%) da poupança (regra pós 04/05/2012), alinhada ao dia 1º do mês
- `media_indices`: média simples dos 3 índices de inflação
- `menor_indexador`: `min(media_indices, poupanca)` — a regra da MÚTUA
- `taxa_mutua`: `menor_indexador` com piso de 0,35% a.m."""))

cells.append(code("""resumo = df[["ipca", "inpc", "igpm", "poupanca", "taxa_mutua"]].describe().round(3)
resumo"""))

cells.append(code("""pct_no_piso = (df["taxa_mutua"] == 0.35).mean() * 100
n_no_piso = (df["taxa_mutua"] == 0.35).sum()
print(f"Meses no piso mínimo (0,35%): {pct_no_piso:.1f}% do período ({n_no_piso} de {len(df)} meses)")
print(f"Taxa média: {df['taxa_mutua'].mean():.3f}% a.m. | mediana: {df['taxa_mutua'].median():.3f}% a.m.")
print(f"Taxa mínima: {df['taxa_mutua'].min():.3f}% a.m. | máxima: {df['taxa_mutua'].max():.3f}% a.m. (em {df['taxa_mutua'].idxmax():%m/%Y})")"""))

cells.append(md("""## Comparando os 4 indexadores

Este gráfico responde: **os 3 índices de inflação se movem juntos, e a poupança acompanha?**
Cada série usa uma cor categórica fixa (mesma cor em qualquer gráfico do projeto, ver
`src/viz_style.py`), sem eixo duplo — os 4 estão na mesma escala de %, então não há
necessidade de normalizar. Optamos por legenda simples (sem rótulo no fim de cada linha):
como IPCA e INPC terminam quase no mesmo valor no fim do período, rótulos diretos ali
colidiriam — a legenda evita esse problema."""))

cells.append(code("""fig, ax = plt.subplots(figsize=(11, 5))

for col in ["ipca", "inpc", "igpm", "poupanca"]:
    ax.plot(df.index, df[col], color=SERIES_COLORS[col], label=DISPLAY_NAMES[col])

ax.axhline(0, color=INK["axis"], linewidth=0.8)
ax.xaxis.set_major_locator(mdates.YearLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_ylabel("Variação mensal (%)")
ax.set_title("IPCA, INPC, IGP-M e Poupança — variação mensal (2020–2026)",
             color=INK["primary"], loc="left", fontsize=13)
ax.legend(loc="upper left", frameon=False, ncol=4, fontsize=9)
fig.tight_layout()

Path("../docs/figures").mkdir(parents=True, exist_ok=True)
fig.savefig("../docs/figures/01_indices_comparacao.png", dpi=150, bbox_inches="tight")
plt.show()"""))

cells.append(md("""## A taxa MÚTUA resultante

Aqui a série vira "herói": uma única linha (a taxa que efetivamente entra no contrato),
sem legenda — o título já identifica a série. Marcamos:
- a **mediana histórica** (linha de referência neutra, tinta secundária) — útil como o
  patamar contra o qual comparar "a taxa está mais barata ou mais cara que o normal?"
- os **meses em que o piso de 0,35% foi acionado** (marcador de status "good": nesses
  meses a taxa não podia ficar mais barata, é o cenário mais atrativo possível)"""))

cells.append(code("""fig, ax = plt.subplots(figsize=(11, 4.5))

ax.plot(df.index, df["taxa_mutua"], color=SERIES_COLORS["taxa_mutua"])

mediana = df["taxa_mutua"].median()
ax.axhline(mediana, color=INK["secondary"], linewidth=1, linestyle="--")
ax.annotate(f"mediana {mediana:.2f}%", xy=(df.index[0], mediana), xytext=(0, 4),
            textcoords="offset points", color=INK["secondary"], fontsize=9)

no_piso = df[df["taxa_mutua"] == 0.35]
ax.scatter(no_piso.index, no_piso["taxa_mutua"], color=STATUS["good"], s=24, zorder=5,
           label="piso mínimo (0,35%)")

ax.xaxis.set_major_locator(mdates.YearLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_ylabel("Taxa mensal (%)")
ax.set_title("Taxa MÚTUA — 2020–2026", color=INK["primary"], loc="left", fontsize=13)
ax.legend(loc="upper left", frameon=False, fontsize=9)
fig.tight_layout()
fig.savefig("../docs/figures/02_taxa_mutua.png", dpi=150, bbox_inches="tight")
plt.show()"""))

cells.append(md("""## Volatilidade móvel

Desvio-padrão móvel de 6 meses da `taxa_mutua`: mostra em que períodos a taxa ficou mais
instável mês a mês (útil mais tarde para comparar com a lista de eventos macro — picos de
volatilidade tendem a coincidir com choques). Janela de 6 meses é um meio-termo: curta o
suficiente para reagir a choques, longa o suficiente para não virar ruído mês a mês (com
~75 observações totais, uma janela de 12 meses deixaria poucos pontos no início da série)."""))

cells.append(code("""vol = df["taxa_mutua"].rolling(6).std()

fig, ax = plt.subplots(figsize=(11, 3.5))
ax.plot(vol.index, vol, color=SERIES_COLORS["taxa_mutua"])
ax.xaxis.set_major_locator(mdates.YearLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_ylabel("Desvio-padrão móvel (6m)")
ax.set_title("Volatilidade da taxa MÚTUA", color=INK["primary"], loc="left", fontsize=13)
fig.tight_layout()
fig.savefig("../docs/figures/03_volatilidade.png", dpi=150, bbox_inches="tight")
plt.show()"""))

cells.append(md("""## Eventos macro

Lista curada em `src/events.py` (pandemia, ciclos da Selic, guerras, crises cambiais,
eleições, política interna). Para cada evento, comparamos a média da `taxa_mutua` nos
3 meses antes vs. os 3 meses a partir do mês do evento (`src/analysis.py`, teste t de
Welch). Com apenas 3 observações por janela o teste tem baixo poder estatístico e não
aplicamos correção para múltiplos testes (14 eventos) — trate os p-valores como
indicativos, não como prova."""))

cells.append(code("""from src.analysis import event_study_table
from src.events import EVENTOS

tabela_eventos = event_study_table(df, janela_meses=3)
tabela_display = tabela_eventos.copy()
tabela_display["data_evento"] = tabela_display["data_evento"].dt.strftime("%Y-%m")
tabela_display.round(3)"""))

cells.append(md("""**Leitura dos resultados:**

- Vários eventos (pandemia, início dos ciclos de alta/corte da Selic) mostram delta
  zero: a taxa já estava colada no piso de 0,35% antes *e* depois. Isso é o efeito
  esperado do piso — ele torna a taxa "grudenta" (sticky), insensível a choques
  enquanto a inflação seguir baixa o suficiente.
- O maior movimento (delta +0,162, p=0,009) aparece na retomada do aperto monetário
  (set/2024): faz sentido mecanicamente — Selic mais alta eleva a poupança, que pode
  deixar de ser o menor indexador e "libertar" a taxa do piso. Não é um achado
  espúrio, é a própria fórmula da MÚTUA reagindo à política monetária.
- O maior delta negativo (-0,102, p=0,387) é a Lei Complementar 194/2022 (teto do
  ICMS) — o que parece um paradoxo (o próprio evento que classificamos como causa do
  pico de jun/22, ver `docs/decisions.md` item 9) na verdade confirma o mecanismo: a
  janela "antes/depois" fica centrada em jun/22, então "depois" captura justamente a
  deflação de julho (IPCA -0,68%) que a lei provocou ao entrar em vigor — o evento
  primeiro empurra a taxa para cima (pressão de combustíveis) e depois para baixo (o
  próprio teto do ICMS), dentro da mesma janela de 3 meses.
- Eleições e crises cambiais aparecem com deltas positivos moderados, mas p-valores
  altos (>0,05) — não dá para separar do ruído normal da série com essa amostra."""))

cells.append(md("""## Taxa MÚTUA com os eventos marcados

Linhas verticais finas e numeradas (ordem cronológica) marcam cada evento sobre a série;
os nomes completos ficam na tabela acima em vez de rótulos no gráfico, para não colidir
quando vários eventos caem próximos (ex: set/out/nov de 2024)."""))

cells.append(code("""fig, ax = plt.subplots(figsize=(11, 5))

ax.plot(df.index, df["taxa_mutua"], color=SERIES_COLORS["taxa_mutua"])

eventos_ordenados = sorted(EVENTOS, key=lambda e: e["data"])
datas = [pd.Timestamp(e["data"]) for e in eventos_ordenados]

# Uma única fileira de números logo acima do eixo; eventos próximos (ex: set/out/nov
# de 2024) se espalham dentro do próprio "cluster" via spread_offsets (src/viz_style.py).
offsets = spread_offsets(datas)

for idx, evento in enumerate(eventos_ordenados):
    data_evento = datas[idx]
    ax.axvline(data_evento, color=INK["axis"], linewidth=1, linestyle=":", zorder=1)
    dx = offsets[idx]
    ha = "center" if dx == 0 else ("left" if dx > 0 else "right")
    ax.annotate(str(idx + 1), xy=(data_evento, 1.02), xycoords=("data", "axes fraction"),
                xytext=(dx, 2), textcoords="offset points", ha=ha, va="bottom",
                fontsize=8, color=INK["secondary"], annotation_clip=False)

ax.xaxis.set_major_locator(mdates.YearLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_ylabel("Taxa mensal (%)")
ax.set_title("Taxa MÚTUA e eventos macro — 2020–2026", color=INK["primary"], loc="left",
              fontsize=13, pad=28)
# subplots_adjust (não tight_layout): tight_layout ignora anotações fora dos eixos
# (y > 1 com annotation_clip=False) e espreme o espaço reservado para elas, colidindo
# com o título.
fig.subplots_adjust(top=0.82, left=0.07, right=0.98, bottom=0.1)
fig.savefig("../docs/figures/04_eventos.png", dpi=150, bbox_inches="tight")
plt.show()"""))

cells.append(code("""# Legenda cronológica (número no gráfico -> evento), já que a tabela acima está
# ordenada por impacto (delta), não por data.
legenda = pd.DataFrame(
    [{"nº": i + 1, "data": e["data"], "evento": e["nome"], "categoria": e["categoria"]}
     for i, e in enumerate(eventos_ordenados)]
)
legenda"""))

cells.append(md("""## Detecção de anomalias (independente da lista de eventos)

Até aqui partimos de datas que *nós* já sabíamos serem importantes. Agora invertemos a
pergunta: em vez de apontar as datas, deixamos os dados apontarem quais meses foram
estatisticamente mais extremos — mais uma lente para explicar os picos, que vamos
combinar com eventos e sazonalidade na seção final.

**Como funciona** (`src/anomaly.py`):
1. Extraímos a tendência de longo prazo com LOWESS (suavização por regressão local) e
   calculamos o resíduo: `residuo = observado - tendência` — o quanto aquele mês
   "surpreendeu" além do nível de longo prazo já esperado naquele momento.
2. Padronizamos o resíduo em z-score; `|z| >= 2` marca os meses mais extremos.

Olhar o resíduo em vez da série bruta importa aqui: como a taxa passa 60% do tempo
grudada no piso de 0,35%, qualquer critério ingênuo sobre o valor bruto marcaria quase
todo pico como "anômalo" só por sair do piso — o que é, na verdade, um comportamento
normal e recorrente da fórmula. Tirar a tendência primeiro controla por mudanças de
patamar mais lentas (a própria volatilidade já vimos que não é constante no período).

**Por que sem sazonalidade nesta etapa:** uma primeira versão usou STL (tendência +
sazonalidade + resíduo, período=12). Comparando manualmente todos os meses de pico, a
STL tinha "aprendido" — com só ~6 dezembros disponíveis — que dezembro é sazonalmente
esperado ser alto; isso fazia dezembros realmente altos (dez/2022, dez/2023, dez/2024)
terem resíduo perto de zero e escaparem da detecção, mesmo com valores tão altos quanto
meses que foram marcados. A sazonalidade em si é real (ver próxima seção) — o problema
era só de método: com poucos ciclos, embuti-la direto no cálculo do resíduo mascarava
picos em vez de explicá-los. Por isso ela vira sua própria seção, separada, em vez de
um componente escondido dentro do resíduo."""))

cells.append(code("""from src.anomaly import detect_anomalies

anomalias = detect_anomalies(df["taxa_mutua"])
extremos = anomalias[anomalias["anomalia"]]
print(f"{len(extremos)} de {len(anomalias)} meses são estatisticamente extremos (|z| >= 2):")
extremos[["observado", "z_score"]].round(3)"""))

cells.append(md("""Só 4 meses cruzam esse limiar (fev/2025 e o trio mar/abr/mai de 2026 — os maiores
valores de toda a série). Isso não quer dizer que os outros picos não importam — só que
esses 4 são extremos mesmo *depois* de descontar tendência, evento e sazonalidade. Os
outros picos têm explicações próprias, que a seção final reúne todas juntas."""))

cells.append(md("""## Sazonalidade de calendário

As duas seções anteriores respondem "que evento pontual explica esse pico". Mas parte
dos picos pode vir de um padrão que se repete todo ano, não de um evento único — e
entender isso importa na prática: se existe um mês do ano historicamente mais barato,
esse é o mês para tentar contratar o empréstimo. Esta seção soma-se às anteriores, não
substitui — o objetivo é responder os dois tipos de pergunta.

**Método**: agrupamos todos os anos por mês do calendário (`src/analysis.py`,
`monthly_seasonality`) e comparamos média, mediana e % de vezes no piso de cada mês.
Rodamos também um teste de Kruskal-Wallis (não-paramétrico, mais seguro que ANOVA com
grupos pequenos) para checar se a diferença entre meses é estatisticamente defensável."""))

cells.append(code("""from src.analysis import monthly_seasonality, seasonality_test

sazonalidade = monthly_seasonality(df, "taxa_mutua")
sazonalidade.round(3)"""))

cells.append(code("""fig, ax = plt.subplots(figsize=(11, 4.5))

cores = [STATUS["good"] if pct >= 50 else SERIES_COLORS["taxa_mutua"] for pct in sazonalidade["pct_piso"]]
ax.bar(sazonalidade.index, sazonalidade["media"], color=cores, width=0.6)

media_geral = df["taxa_mutua"].mean()
ax.axhline(media_geral, color=INK["secondary"], linewidth=1, linestyle="--")

for i, (mes, linha) in enumerate(sazonalidade.iterrows()):
    ax.annotate(f"{linha['pct_piso']:.0f}%\\nno piso", xy=(i, linha["media"]), xytext=(0, 4),
                textcoords="offset points", ha="center", va="bottom",
                fontsize=7.5, color=INK["muted"])

ax.set_ylabel("Taxa média (%)")
ax.set_title("Taxa MÚTUA — média por mês do calendário (tracejado = média geral)",
              color=INK["primary"], loc="left", fontsize=13)
fig.tight_layout()
fig.savefig("../docs/figures/06_sazonalidade.png", dpi=150, bbox_inches="tight")
plt.show()"""))

cells.append(md("""**Meses em verde**: pelo menos metade das observações históricas daquele mês estavam
exatamente no piso de 0,35% (o cenário mais barato possível)."""))

cells.append(code("""print("Teste de Kruskal-Wallis (a taxa/índice difere por mês do calendário?):\\n")
for coluna in ["taxa_mutua", "ipca", "inpc", "igpm", "poupanca"]:
    h, p = seasonality_test(df, coluna)
    print(f"{coluna:12s} H={h:5.2f}  p={p:.4f}")"""))

cells.append(md("""**Leitura dos resultados:**

- **Agosto** foi o mês historicamente mais barato: nas 6 observações (2020-2025), a
  taxa esteve **sempre** exatamente no piso de 0,35% (desvio-padrão zero). Julho vem
  logo atrás (83% no piso).
- **Dezembro** foi o mês mais caro: média de 0,49% a.m., só 33% das vezes no piso.
- Olhando os índices que compõem a taxa: IPCA e INPC têm um vale nítido em agosto
  (~0,13-0,14%) e um pico em dezembro/fevereiro (~0,68-0,83%). A **poupança é praticamente
  plana o ano todo** (0,46-0,53%). Ou seja, quando esse padrão sazonal aparece, ele vem
  da inflação — a poupança não é a causa, mas ao ficar estável ela deixa a inflação
  "aparecer" mais na taxa final quando esta sobe ou desce sazonalmente.
- **Mas o teste estatístico pede cautela**: Kruskal-Wallis não rejeita a hipótese de
  "sem diferença entre meses" para a taxa_mutua (p≈0,50) nem para IGP-M/poupança
  (p≈0,99). Só o IPCA chega perto da significância convencional (p≈0,07). Com 6-7
  observações por mês, o teste tem pouco poder — um padrão visualmente forte (como
  agosto 100% no piso) pode ainda assim não ser estatisticamente distinguível de
  coincidência de amostra pequena.
- **Hipóteses econômicas** para o padrão em IPCA/INPC (não confirmadas aqui, apenas
  plausíveis e consistentes com o formato do calendário brasileiro — sem fonte formal
  citada): dezembro/fevereiro concentram reajustes de início de ano (mensalidades
  escolares, tarifas administradas) e consumo de fim de ano; agosto historicamente é um
  mês de inflação mais fraca no Brasil, possível efeito de entressafra agrícola sobre
  preços de alimentos e acomodação de preços pós-Carnaval. Vale investigar mais a fundo
  (inclusive com o agente de IA) antes de tratar isso como certeza."""))

cells.append(md("""## Todos os picos, juntando as três lentes

As seções anteriores olharam separadamente para eventos específicos, extremos
estatísticos e sazonalidade de calendário. Aqui juntamos as três: pegamos **todo pico
local** da série (não só os 4 estatisticamente mais extremos) e classificamos cada um
pela explicação mais forte disponível — evento específico > padrão sazonal > extremo
estatístico > não explicado (`classify_peaks`, `src/anomaly.py`). Um pico pode se
encaixar em mais de uma categoria (ex: fev/2025 é sazonal *e* extremo); a tabela mostra
todas as colunas para isso ficar visível, mesmo classificando por uma cor/forma
principal no gráfico."""))

cells.append(code("""from src.anomaly import classify_peaks

picos = classify_peaks(df, "taxa_mutua", altura_min=0.40, janela_meses=2)
print(picos["motivo"].value_counts().to_string())
print()
picos[["data", "valor", "mes", "z_score", "evento_proximo", "mes_tende_caro",
       "extremo_estatistico", "motivo"]].round(3)"""))

cells.append(code("""fig, ax = plt.subplots(figsize=(11, 5.5))

ax.plot(df.index, df["taxa_mutua"], color=SERIES_COLORS["taxa_mutua"], zorder=2)

marcadores = {
    "Evento específico": "o",
    "Padrão sazonal": "s",
    "Extremo estatístico": "^",
    "Não explicado": "D",
}

datas_picos = list(picos["data"])
offsets_picos = spread_offsets(datas_picos)

for motivo, marca in marcadores.items():
    subset = picos[picos["motivo"] == motivo]
    if len(subset):
        ax.scatter(subset["data"], subset["valor"], marker=marca, s=45,
                   color=STATUS["warning"], edgecolor=INK["primary"], linewidth=0.6,
                   zorder=5, label=motivo)

for i, data_pico in enumerate(datas_picos):
    dx = offsets_picos[i]
    ha = "center" if dx == 0 else ("left" if dx > 0 else "right")
    ax.annotate(f"{data_pico:%m/%y}", xy=(data_pico, picos['valor'].iloc[i]), xytext=(dx, 8),
                textcoords="offset points", ha=ha, va="bottom", fontsize=7.5, color=INK["secondary"])

ax.xaxis.set_major_locator(mdates.YearLocator())
ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax.set_ylabel("Taxa mensal (%)")
ax.set_title("Taxa MÚTUA — todos os picos, classificados", color=INK["primary"],
              loc="left", fontsize=13)
ax.legend(loc="upper left", frameon=False, fontsize=9, ncol=2)
fig.tight_layout()
fig.savefig("../docs/figures/07_picos_classificados.png", dpi=150, bbox_inches="tight")
plt.show()"""))

cells.append(md("""**Leitura final:**

- **9 picos têm uma explicação direta**: 7 por evento específico (invasão da Ucrânia em
  mar/22, Lei Complementar 194/2022 — teto do ICMS sobre combustíveis — em jun/22, atos
  golpistas em fev/23, enchentes no Rio Grande do Sul em mai/24, eleições municipais em
  out/24, pacote fiscal em dez/24, fim do bônus de Itaipu na conta de luz em set/25) e 2
  mais extremos estatisticamente (mar e mai/2026).
- **4 picos batem com o padrão sazonal** de início/fim de ano (jan/22, dez/22, dez/23,
  fev/25) — meses em que IPCA/INPC tendem a estar sazonalmente altos (ver seção
  anterior), mesmo sem um evento específico associado.
- **Nenhum pico ficou sem explicação** nesta rodada — os 3 que antes caíam em "não
  explicado" (jun/22, mai/24, set/25) foram investigados manualmente (reajustes de
  combustíveis + LC 194/2022; enchentes no RS pressionando o IGP-M; fim do bônus de
  Itaipu na tarifa de energia) e viraram eventos curados em `src/events.py`. Ver
  `docs/decisions.md` item 9 para as fontes.
- Resposta prática à pergunta original: **agosto é o mês historicamente mais barato**
  (sempre no piso) e **dezembro/fevereiro tendem a ser os mais caros** — mas eventos
  específicos (guerra, eleições, política fiscal, clima) podem empurrar a taxa pra cima
  em qualquer mês, então sazonalidade é só um fator a favor, não uma garantia."""))

cells.append(md("""### ⚠️ Disclaimer: o que "Extremo estatístico" e "Não explicado" NÃO significam

Essas duas categorias geram uma confusão fácil: elas são rótulos sobre **meses
específicos do histórico**, não um indicador de "situação atual". Vale deixar isso
bem explícito:

- **"Extremo estatístico"** significa que, *naquele mês*, a taxa desviou muito
  (|z| ≥ 2) da tendência de longo prazo — mesmo depois de descontar eventos curados e
  sazonalidade de calendário. Não diz *por quê* aconteceu, só que foi incomum. E não
  quer dizer que a taxa **continua** alta depois desse mês.
- **"Não explicado"** significa que nenhuma das três lentes deste projeto (evento
  curado, sazonalidade, extremo estatístico) achou uma causa — é "causa não
  identificada com as ferramentas daqui", não "sem causa nenhuma". São candidatos a
  investigar mais (com o agente de IA no próximo notebook, ou pesquisando notícias da
  época), não conclusões finais.

**E a situação *hoje* (26/07/2026)?** Os picos mar-mai/2026 foram marcados como
"Extremo estatístico" porque são os maiores valores do histórico — mas isso é sobre
*aqueles* três meses, não sobre agora. Rodando a busca de novo hoje contra a API do
BCB:"""))

cells.append(code("""df_atual = build_dataset(start="2020-01-01", use_cache=False)
ultimo_mes = df_atual.index[-1]
ultima_taxa = df_atual["taxa_mutua"].iloc[-1]
print(f"Mês mais recente publicado na API do BCB hoje: {ultimo_mes:%m/%Y}")
print(f"Taxa nesse mês: {ultima_taxa:.3f}%  (mediana histórica: {df_atual['taxa_mutua'].median():.3f}%)")"""))

cells.append(md("""O mês mais recente **realmente publicado** é **junho/2026**, e a taxa nesse mês já
**voltou ao piso de 0,35%** — o episódio extremo de mar-mai/2026 durou 3 meses e já
passou. Julho/2026 ainda não tem dados publicados (IPCA/INPC saem por volta do dia 8-11
do mês seguinte, IGP-M perto da virada do mês — nenhum dos três costuma estar disponível
ainda no dia 26 do próprio mês de referência), então não dá pra afirmar nada sobre o mês
corrente com dados oficiais ainda. Se a impressão de "taxa alta agora" veio de outro
lugar (ex: notícia recente sobre inflação), vale trazer para investigarmos junto — os
dados oficiais desta série, por enquanto, mostram o oposto."""))

cells.append(md("""## Próximos passos

- Continua no notebook `02_forecasting_and_agent.ipynb`: modelos de forecasting
  (baseline estatístico + ML) e o agente de IA com tool-calling, que vai poder consultar
  interativamente tudo o que construímos aqui (séries, eventos, anomalias, previsão)."""))

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3 (mutua_analysis)", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.13"},
}

out_path = Path(__file__).resolve().parent / "01_exploratory_analysis.ipynb"
with open(out_path, "w", encoding="utf-8") as f:
    nbf.write(nb, f)

print("wrote", out_path)
