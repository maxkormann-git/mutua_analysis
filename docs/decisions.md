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
