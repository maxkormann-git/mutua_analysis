# Metodologia

## Os índices usados

### IPCA — Índice Nacional de Preços ao Consumidor Amplo
Publicado mensalmente pelo **IBGE**. É o índice oficial de inflação do Brasil: o Banco
Central usa o IPCA como referência para o **regime de metas de inflação** (o "centro"
que a Selic tenta manter dentro da banda definida pelo CMN). Mede a variação de preços
para famílias com renda de 1 a 40 salários mínimos — cobre a cesta de consumo da classe
média em diante. Série SGS: **433**.

### INPC — Índice Nacional de Preços ao Consumidor
Também publicado pelo **IBGE**, com metodologia parecida com a do IPCA, mas focado em
famílias de renda mais baixa (1 a 5 salários mínimos). É o índice usado oficialmente
para reajuste de salário mínimo e de benefícios do INSS. Tende a andar muito perto do
IPCA (ambos capturam preços ao consumidor final), o que se confirma no gráfico da EDA —
as duas linhas praticamente se sobrepõem o período todo. Série SGS: **188**.

### IGP-M — Índice Geral de Preços do Mercado
Publicado mensalmente pela **FGV** (não é um índice do governo). É uma composição de
três índices: 60% IPA (preços no atacado/produtor), 30% IPC (preços ao consumidor) e
10% INCC (custos da construção civil). O peso grande em preços de atacado o torna muito
mais sensível a **câmbio e commodities internacionais** — quando o dólar sobe ou o preço
do petróleo/minério dispara, o IGP-M reage muito mais forte e mais rápido que IPCA/INPC.
É por isso que ele aparece disparado na EDA (picos de +4,3% e vales de -1,9% em um único
mês, contra uma faixa de -0,7% a +1,7% do IPCA/INPC). É o índice mais usado em contratos
de aluguel no Brasil. Série SGS: **189**.

### Poupança — rendimento da caderneta de poupança
Não é um índice de inflação, é a **remuneração oficial da poupança**, definida por regra
do Banco Central (vigente desde 04/05/2012):
- Se a Selic está **acima de 8,5% a.a.**: poupança = TR + 0,5% ao mês
- Se a Selic está **em 8,5% a.a. ou abaixo**: poupança = TR + 70% da Selic

Na fórmula da MÚTUA, a poupança funciona como um **teto/comparação**: como ela é fixada
por regra (e não flutua livremente como os índices de mercado), serve de contrapeso —
quando a inflação dispara, a poupança segura a taxa; quando a inflação está baixa/negativa,
é o piso de 0,35% que segura. A série publicada pelo BCB é **diária** (uma taxa por dia,
referente ao ciclo mensal que começa naquele dia); usamos a taxa do dia 1º de cada mês
para comparar com as séries mensais de inflação. Série SGS: **195**.

## A fórmula da taxa MÚTUA

Conforme o [simulador oficial da MÚTUA](https://www.mutua.com.br/simulador-de-beneficios/):

```
media_indices = média(IPCA, INPC, IGP-M)        [variação mensal de cada índice]
menor_indexador = min(media_indices, poupança_mensal)
taxa_mutua = max(menor_indexador, 0.35%)
```

Ou seja: a taxa nunca é maior que a média dos 3 índices, nunca é maior que a poupança
(usa-se sempre o **menor** dos dois), e nunca é menor que 0,35% ao mês (piso de equilíbrio
econômico-financeiro da cooperativa).

## Achados da análise exploratória (2020–2026)

- A taxa MÚTUA ficou **no piso mínimo de 0,35% em 60,3% dos meses** (47 de 78) — a maior
  parte do período já esteve no menor custo possível do empréstimo.
- Média de 0,41% a.m., mediana de 0,35% a.m., máxima histórica de 0,674% a.m. (mar/2026).
- IPCA e INPC andam quase colados; IGP-M é isoladamente o mais volátil (desvio-padrão de
  1,25 contra 0,42/0,43 dos outros dois), o que faz sentido dado seu componente de atacado
  sensível a câmbio/commodities.
- A poupança, por ser fixada por regra, é a série mais estável — e por isso tem sido cada
  vez mais o "menor indexador" (o fator que trava a taxa) nos últimos anos.
- A volatilidade móvel (6 meses) da taxa MÚTUA mostra picos visíveis em 2022 (choque
  inflacionário pós-pandemia) e novamente crescendo em 2026 — candidato natural para
  cruzar com a lista de eventos macro no próximo notebook.

## Limitações

- A relação entre eventos macro e variação da taxa é **exploratória e correlacional**, não
  prova causalidade. Explicações geradas pelo agente de IA são hipóteses a verificar, não
  fatos.
- A série mensal tem poucos pontos (78 entre 2020–2026), o que limita a complexidade dos
  modelos de forecasting que fazem sentido usar.
