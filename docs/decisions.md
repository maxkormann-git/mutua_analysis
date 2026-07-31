# Log de decisões

Registro das decisões e correções de rumo feitas durante o desenvolvimento — parte do
processo, útil para explicar em entrevista como o projeto evoluiu com revisão crítica,
não só "pediu e saiu pronto".

## 1. Definição da fórmula da taxa MÚTUA
O simulador oficial da MÚTUA descreve a taxa como "média do IGP-M, INPC e IPCA
comparada com a poupança, usando sempre o menor indexador", com piso de 0,35% a.m.
quando o menor indexador apurado é ≤ 0,35%. Confirmado que é a variação **mensal** de
cada índice (não o acumulado em 12 meses) — isso definiu a forma de toda a análise.
Ver [methodology.md](methodology.md).

## 2. Fluxo de trabalho via notebooks interativos
Preferência por rodar e revisar os notebooks célula a célula no VS Code (kernel
`mutua_analysis` registrado via `ipykernel`), não só execução headless via `nbconvert`.
Toda fase nova é regenerada e reexecutada, mas o objetivo é o usuário poder abrir e
rodar também, não só ver o resultado final.

## 3. Mostrar resultados antes de commitar
Combinado que toda fase (números, tabelas, gráficos) é mostrada no chat *antes* do
commit — não commitar "às cegas" e só depois mostrar o resultado.

## 4. Push para o GitHub fica para o final
Commits são só locais (`git commit`) ao longo do projeto. Criar o repositório remoto e
dar `git push` fica para a última fase, com confirmação explícita antes de executar.

## 5. Bug de sazonalidade na detecção de anomalias (STL)
Primeira versão da detecção de anomalias usou STL (tendência + sazonalidade + resíduo).
Revisão visual do gráfico apontou vários picos de tamanho parecido (dez/2022, dez/2023,
mai/2024, dez/2024) que não tinham sido marcados, enquanto outros picos semelhantes
foram. Investigação mostrou que a STL, com só ~6 ciclos anuais disponíveis, "aprendeu"
que dezembro é sazonalmente esperado ser alto — isso fazia o resíduo de dezembros
realmente altos ficar perto de zero e escapar da detecção. Correção: a detecção de
anomalias (picos mais extremos da série) passou a usar tendência via LOWESS, sem
componente sazonal embutido. Ver [anomaly.py](../src/anomaly.py).

## 6. Sazonalidade como análise complementar, não substituta
A detecção de anomalias (item 5) e o estudo de eventos específicos (guerra, eleições,
ciclos da Selic — [analysis.py](../src/analysis.py)) respondem "que evento pontual
explica esse pico". Mas parte dos picos parece estar ligada a um padrão de calendário
recorrente (ex: início de ano), não a um evento único — e o objetivo prático do usuário
é identificar a melhor época do ano para contratar o empréstimo. Por isso a sazonalidade
de calendário entra como uma terceira lente própria (média/mediana da taxa por mês do
ano, hipóteses econômicas para a causa), **somada** às duas análises anteriores, não no
lugar delas — a ideia é que o projeto final consiga responder tanto "por que esse pico
específico" (evento) quanto "por que esse período do ano costuma ser mais caro"
(sazonalidade).

## 7. Forecasting: direto vs. por componentes, testado empiricamente
A taxa_mutua não é uma série livre: é `max(min(média(ipca,inpc,igpm), poupança), piso)`,
uma transformação determinística de 4 outras séries (`compute_taxa_mutua`, ver
[data_ingestion.py](../src/data_ingestion.py)). Em vez de assumir que respeitar essa
estrutura ajuda o forecasting, comparamos empiricamente as duas abordagens (ver
[forecasting.py](../src/forecasting.py)):
- **Direta**: ingênuo sazonal / ARIMA / XGBoost direto sobre `taxa_mutua`.
- **Componentes**: os mesmos 3 modelos em cada um dos 4 componentes, recompostos via
  `compute_taxa_mutua`.

Avaliados por **backtest walk-forward** (janela expansível, 1 mês à frente, ~42 origens
a partir do 36º mês) em vez de um único split treino/teste — com ~78 observações totais,
um split fixo deixaria poucos pontos de teste para qualquer conclusão robusta.

**Resultado**: por componentes **não superou** a abordagem direta nesta série (ARIMA
componentes: MAE 0,084 vs. ARIMA direto: MAE 0,085/RMSE 0,122, melhor RMSE do grupo;
XGBoost componentes ficou pior que XGBoost direto nas duas métricas). Hipótese: os erros
de previsão de cada um dos 4 componentes se acumulam antes de passar pelo `min`/piso, em
vez de se cancelarem. Mantemos os dois caminhos implementados e documentados (valor de
portfólio em mostrar que a hipótese "óbvia" foi testada, não só assumida), mas o próximo
passo (agente de IA) usa a abordagem direta, que é a mais simples e não perdeu para a
outra.

Duas decisões auxiliares no mesmo commit, pela mesma lógica do item 5 (poucos ciclos
anuais → não confiar em sazonalidade estimada automaticamente):
- **ARIMA sem componente sazonal** (SARIMA) — com só ~6 ciclos, o componente sazonal
  seria estimado com muito pouca evidência. A sazonalidade de calendário (item 6) entra
  só como *feature* de mês no XGBoost, não como estrutura assumida.
- **Baseline "sempre piso"** incluído na comparação — como a taxa passa 60% do tempo em
  0,35%, é o baseline honesto a bater (mais informativo que uma média histórica), e de
  fato **nenhum modelo o supera em MAE** — só o ARIMA direto o supera em RMSE (mais
  sensível aos poucos meses de pico). Achado incômodo mas real: vale mais a pena
  reportar do que esconder.

## 8. Agente de IA: Haiku em vez de Opus (decisão final, não só teste)
`src/agent/client.py` usa a API paga da Anthropic (não é grátis). Para não gastar
créditos em Opus enquanto ainda estávamos testando o loop de tool-calling manualmente, o
`MODEL` foi trocado de `claude-opus-5` para `claude-haiku-4-5` (~5x mais barato por
token). O loop, as 7 tools e o prompt não mudam — é só o modelo por trás.

Testado com 5 perguntas reais cobrindo todas as 7 ferramentas (consulta de série,
gráfico, eventos, anomalias, picos classificados, sazonalidade, forecasting) — respostas
coerentes, bem fundamentadas nos dados retornados pelas ferramentas (não inventadas), e
inclusive citando corretamente os eventos macro cadastrados em `src/events.py` (ex.:
invasão da Ucrânia em fev/2022, pacote fiscal em nov/2024) para explicar picos da série.
Como o Haiku já entregou qualidade suficiente, mantido como modelo final (não só para
teste) — também mais barato para quem for reexecutar o notebook depois (recrutador,
o próprio autor).

## 9. Investigação manual dos 3 picos "não explicados"
`classify_peaks` (item 6) deixava jun/22, mai/24 e set/25 na categoria "não explicado" —
nenhum evento curado a até 2 meses antes, nenhum padrão sazonal, nenhum extremo
estatístico. Em vez de deixar assim, investigamos cada um olhando qual dos 4 componentes
(`ipca`, `inpc`, `igpm`, `poupanca`) puxou o pico e pesquisando o contexto macro real:

- **jun/2022** (0,63%, componentes equilibrados ~0,6-0,67% cada): sequência de reajustes
  de combustíveis pela Petrobras no início de 2022 (gasolina +18,8%, diesel +24,9%)
  pressionou IPCA/INPC até a Lei Complementar 194/2022, sancionada em 23/06, limitar o
  ICMS sobre combustíveis/energia/telecom/transporte a 17-18% — o que explica também a
  forte deflação de julho/2022 (IPCA -0,68%) logo em seguida, quando o efeito da lei
  entrou em vigor.
- **mai/2024** (0,59%, puxado pelo IGP-M a 0,89% — o dobro de IPCA/INPC no mês):
  enchentes extremas no Rio Grande do Sul (fim de abril/maio) destruíram ~23% da safra de
  arroz do estado e ameaçaram ~4% da produção nacional de soja, pressionando o componente
  de atacado do IGP-M (mais sensível a choques de oferta agrícola) — efeito que persiste
  em jun/24 (IGP-M ainda em 0,81%).
- **set/2025** (0,47%, componentes equilibrados ~0,42-0,52%, sem índice dominante): fim
  do bônus extraordinário de Itaipu que havia reduzido as contas de luz em agosto/2025
  (subitem energia elétrica -4,21%) — em setembro o subitem sobe 10,31%, maior impacto
  individual (0,41 p.p.) no IPCA do mês. Evento tarifário/regulatório, não um choque
  inflacionário amplo.

Os três viraram eventos curados em `src/events.py` (novas categorias: `choque_oferta`,
`clima`, `tarifas_publicas`), pesquisados via web search e cruzados com os valores reais
dos componentes antes de aceitar a hipótese — não são afirmações categóricas de
causalidade, mas hipóteses bem fundamentadas em fontes públicas (Agência Brasil, IBGE,
IPEA, Senado). Depois da adição, `classify_peaks` não deixa nenhum pico como "não
explicado" nesta rodada — ver `notebooks/01_exploratory_analysis.ipynb`, seção "Todos os
picos".
