"""Forecasting da taxa_mutua: abordagem direta vs. por componentes, com backtest walk-forward.

A taxa_mutua não é uma série livre — é uma transformação determinística (média, min,
piso) de 4 outras séries (`compute_taxa_mutua`, ver `src/data_ingestion.py`). Por isso
comparamos duas estratégias:

1. **Direta**: modela `taxa_mutua` como série univariada.
2. **Componentes**: modela ipca/inpc/igpm/poupança separadamente e recompõe via
   `compute_taxa_mutua` — respeita o piso/min que a série final tem por construção.

Cada estratégia é testada com os mesmos 3 modelos (ingênuo sazonal, ARIMA, XGBoost),
avaliados por backtest walk-forward (janela expansível, 1 passo à frente) em vez de um
único split treino/teste — com ~78 observações totais, um split fixo deixaria poucos
pontos de teste para tirar qualquer conclusão robusta.

Sem componente sazonal explícito no ARIMA pelo mesmo motivo do item 5 de
`docs/decisions.md` (STL): com só ~6 ciclos anuais disponíveis, um SARIMA sazonal
estimaria essa sazonalidade a partir de pouquíssima evidência. A sazonalidade de
calendário já documentada (`monthly_seasonality`, item 6) entra só como feature (mês)
no XGBoost, que consegue usá-la sem *assumir* uma forma fixa de repetição anual.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tools.sm_exceptions import ConvergenceWarning
from xgboost import XGBRegressor

from src.data_ingestion import PISO_MUTUA, compute_taxa_mutua

COMPONENTES = ["ipca", "inpc", "igpm", "poupanca"]
LAGS = (1, 2, 3, 6, 12)


def _target_date(historico: pd.Series, horizonte: int) -> pd.Timestamp:
    return historico.index[-1] + pd.DateOffset(months=horizonte)


def prever_ingenuo_sazonal(historico: pd.Series, horizonte: int = 1) -> float:
    """Repete o valor de 12 meses atrás da data-alvo; sem histórico suficiente, repete o último valor."""
    alvo = _target_date(historico, horizonte)
    data_ano_anterior = alvo - pd.DateOffset(months=12)
    if data_ano_anterior in historico.index:
        return float(historico.loc[data_ano_anterior])
    return float(historico.iloc[-1])


def prever_arima(historico: pd.Series, horizonte: int = 1, order: tuple[int, int, int] = (1, 1, 1)) -> float:
    """ARIMA não-sazonal (ver módulo docstring) treinado com o histórico até o momento.

    Com janelas de treino curtas (min_train=36 no backtest), o otimizador às vezes não
    converge de verdade (aviso do statsmodels) — suprimido aqui de propósito porque é
    esperado dado o tamanho da amostra, não um bug a corrigir; a previsão resultante
    ainda é usável, só potencialmente subótima nas primeiras origens do backtest.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=ConvergenceWarning)
        modelo = ARIMA(historico.values, order=order).fit()
    previsao = modelo.forecast(steps=horizonte)
    return float(previsao[-1])


def _features_xgb(serie: pd.Series, lags: tuple[int, ...] = LAGS) -> pd.DataFrame:
    df = pd.DataFrame({"y": serie})
    for lag in lags:
        df[f"lag_{lag}"] = serie.shift(lag)
    df["mes"] = serie.index.month
    return df.dropna()


def prever_xgboost(historico: pd.Series, horizonte: int = 1, lags: tuple[int, ...] = LAGS) -> float:
    """XGBoost com features de lag + mês, treinado no histórico e projetado recursivamente
    até `horizonte` (a previsão de cada passo vira lag de entrada do próximo).

    Árvores rasas e poucos estimadores (`max_depth=2`, `n_estimators=80`) de propósito:
    com dezenas de observações de treino, um XGBoost "default" (mais profundo) memoriza
    ruído em vez de aprender padrão.
    """
    treino = _features_xgb(historico, lags)
    modelo = XGBRegressor(n_estimators=80, max_depth=2, learning_rate=0.1, random_state=0)
    modelo.fit(treino.drop(columns="y"), treino["y"])

    serie_estendida = historico.copy()
    for passo in range(1, horizonte + 1):
        proxima_data = serie_estendida.index[-1] + pd.DateOffset(months=1)
        linha = {f"lag_{lag}": serie_estendida.iloc[-lag] for lag in lags}
        linha["mes"] = proxima_data.month
        entrada = pd.DataFrame([linha])[treino.drop(columns="y").columns]
        pred = float(modelo.predict(entrada)[0])
        serie_estendida.loc[proxima_data] = pred

    return float(serie_estendida.iloc[-1])


MODELOS = {
    "ingenuo_sazonal": prever_ingenuo_sazonal,
    "arima": prever_arima,
    "xgboost": prever_xgboost,
}


def walk_forward_backtest(
    series: pd.Series, modelo: str, min_train: int = 36, horizonte: int = 1
) -> pd.DataFrame:
    """Backtest de janela expansível: em cada origem `t`, treina só com dados até `t` e
    prevê `t + horizonte`, comparando com o valor real quando ele existe.
    """
    prever = MODELOS[modelo]
    linhas = []
    for t in range(min_train, len(series) - horizonte + 1):
        historico = series.iloc[:t]
        alvo = _target_date(historico, horizonte)
        if alvo not in series.index:
            continue
        pred = prever(historico, horizonte)
        linhas.append({"data": alvo, "y_real": series.loc[alvo], "y_pred": pred})

    return pd.DataFrame(linhas)


def backtest_direto(df: pd.DataFrame, modelo: str, coluna: str = "taxa_mutua", min_train: int = 36) -> pd.DataFrame:
    """Backtest da abordagem direta: `modelo` treinado direto sobre `coluna`."""
    return walk_forward_backtest(df[coluna], modelo, min_train=min_train)


def backtest_componentes(df: pd.DataFrame, modelo: str, min_train: int = 36) -> pd.DataFrame:
    """Backtest da abordagem por componentes: `modelo` treinado em cada um dos 4 componentes,
    recompostos via `compute_taxa_mutua` a cada origem para gerar a previsão de taxa_mutua.
    """
    prever = MODELOS[modelo]
    linhas = []
    for t in range(min_train, len(df)):
        historico = df.iloc[:t]
        alvo = historico.index[-1] + pd.DateOffset(months=1)
        if alvo not in df.index:
            continue

        pred_componentes = {col: prever(historico[col], horizonte=1) for col in COMPONENTES}
        pred_taxa = compute_taxa_mutua(pd.DataFrame([pred_componentes]))["taxa_mutua"].iloc[0]
        linhas.append({"data": alvo, "y_real": df["taxa_mutua"].loc[alvo], "y_pred": pred_taxa})

    return pd.DataFrame(linhas)


def metricas(resultado: pd.DataFrame) -> dict[str, float]:
    erro = resultado["y_pred"] - resultado["y_real"]
    return {
        "mae": float(erro.abs().mean()),
        "rmse": float(np.sqrt((erro**2).mean())),
        "n": len(resultado),
    }


def comparar_modelos(df: pd.DataFrame, min_train: int = 36) -> pd.DataFrame:
    """Roda o backtest direto e por componentes para todos os modelos em MODELOS, mais o
    baseline "sempre piso" (só faz sentido para taxa_mutua: ela passa 60% do tempo lá),
    e retorna uma tabela comparativa de MAE/RMSE.
    """
    linhas = []

    alvo_min = df.index[min_train]
    reais = df.loc[df.index >= alvo_min, "taxa_mutua"]
    erro_piso = reais - PISO_MUTUA
    linhas.append(
        {
            "abordagem": "direto",
            "modelo": "sempre_piso",
            "mae": float(erro_piso.abs().mean()),
            "rmse": float(np.sqrt((erro_piso**2).mean())),
            "n": len(reais),
        }
    )

    for modelo in MODELOS:
        resultado_direto = backtest_direto(df, modelo, min_train=min_train)
        linhas.append({"abordagem": "direto", "modelo": modelo, **metricas(resultado_direto)})

        resultado_componentes = backtest_componentes(df, modelo, min_train=min_train)
        linhas.append({"abordagem": "componentes", "modelo": modelo, **metricas(resultado_componentes)})

    return pd.DataFrame(linhas).sort_values("mae").reset_index(drop=True)
