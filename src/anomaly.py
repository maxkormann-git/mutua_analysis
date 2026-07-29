"""Detecção de anomalias na taxa_mutua via tendência (LOWESS) + z-score dos resíduos.

Objetivo: achar meses atípicos de forma independente da lista curada de eventos
(`src/events.py`), para depois cruzar as duas e ver o que a lista não previu.

Por que sem componente sazonal: uma primeira versão usou STL (tendência + sazonalidade
+ resíduo). Com só ~6 ciclos anuais, a STL "aprendeu" que dezembro é sazonalmente
esperado ser alto (a partir de meia dúzia de dezembros), o que fez o resíduo de
dezembros realmente altos ficar perto de zero — mascarando picos reais em vez de
marcá-los como anomalia (checado manualmente: dez/2022, dez/2023, dez/2024 e mai/2024
tinham valores tão altos quanto meses marcados, mas sazonalidade absorveu o desvio).
Com poucos ciclos não dá pra confiar numa sazonalidade estimada a partir de tão pouca
evidência, então comparamos cada mês só contra a tendência de longo prazo (LOWESS),
sem assumir nenhum padrão anual.
"""

from __future__ import annotations

import pandas as pd
from scipy.signal import find_peaks
from statsmodels.nonparametric.smoothers_lowess import lowess

from src.analysis import monthly_seasonality
from src.events import EVENTOS


def _evento_mais_proximo(data: pd.Timestamp, janela_meses: int) -> str | None:
    """Evento curado mais próximo que aconteceu até `janela_meses` ANTES (ou no mesmo
    mês) de `data` — nunca depois, um evento não pode explicar algo que já tinha
    acontecido antes dele.
    """
    candidatos = [
        (evento["nome"], (data - pd.Timestamp(evento["data"]).replace(day=1)).days / 30.44)
        for evento in EVENTOS
        if pd.Timestamp(evento["data"]).replace(day=1) <= data
    ]
    candidatos = [(nome, dist) for nome, dist in candidatos if dist <= janela_meses]
    return min(candidatos, key=lambda item: item[1])[0] if candidatos else None


def trend_decompose(series: pd.Series, frac: float = 0.25) -> pd.DataFrame:
    """Extrai a tendência de longo prazo via LOWESS e o resíduo (observado - tendência).

    `frac` é a fração da série usada na janela local de suavização — maior `frac`
    produz uma tendência mais suave (menos sensível a picos isolados).
    """
    x = range(len(series))
    tendencia = lowess(series.values, x, frac=frac, return_sorted=False)
    tendencia = pd.Series(tendencia, index=series.index)

    return pd.DataFrame({"observado": series, "tendencia": tendencia, "residuo": series - tendencia})


def detect_anomalies(series: pd.Series, frac: float = 0.25, z_thresh: float = 2.0) -> pd.DataFrame:
    """Marca como anomalia todo mês cujo resíduo (observado - tendência) tenha |z-score| >= z_thresh."""
    decomposicao = trend_decompose(series, frac=frac)
    resid = decomposicao["residuo"]
    z_score = (resid - resid.mean()) / resid.std()

    decomposicao["z_score"] = z_score
    decomposicao["anomalia"] = z_score.abs() >= z_thresh
    return decomposicao


def cruzar_com_eventos(anomalias: pd.DataFrame, janela_meses: int = 2) -> pd.DataFrame:
    """Para cada mês anômalo, verifica se há um evento curado a até `janela_meses` antes dele.

    Meses anômalos sem nenhum evento próximo são achados "não explicados" pela lista
    curada — candidatos a investigar manualmente ou com o agente de IA.
    """
    linhas = []
    for data, linha in anomalias[anomalias["anomalia"]].iterrows():
        evento_proximo = _evento_mais_proximo(data, janela_meses)
        linhas.append(
            {
                "data": data,
                "valor": linha["observado"],
                "z_score": linha["z_score"],
                "evento_proximo": evento_proximo,
                "explicado": evento_proximo is not None,
            }
        )

    return pd.DataFrame(linhas)


MESES_PT = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]


def classify_peaks(
    df: pd.DataFrame, coluna: str = "taxa_mutua", altura_min: float = 0.40, janela_meses: int = 2
) -> pd.DataFrame:
    """Encontra todo pico local de `coluna` (não só os estatisticamente extremos) e
    classifica cada um pela explicação mais forte disponível, nesta ordem de
    prioridade: (1) evento específico curado, (2) padrão sazonal de calendário (mês
    historicamente caro — ver `monthly_seasonality`), (3) extremo estatístico (|z| >= 2
    vs. tendência), (4) não explicado. Um pico pode se qualificar em mais de uma
    categoria (ex: fev/2025 é sazonal E estatisticamente extremo) — aqui fica só a de
    maior prioridade; use as colunas auxiliares para ver todas as que se aplicam.
    """
    serie = df[coluna]
    anomalias = detect_anomalies(serie)
    sazonalidade = monthly_seasonality(df, coluna)
    meses_caros = set(sazonalidade[sazonalidade["pct_piso"] < 50].index)

    idx_picos, _ = find_peaks(serie.values, height=altura_min)

    linhas = []
    for i in idx_picos:
        data = serie.index[i]
        mes_nome = MESES_PT[data.month - 1]
        evento = _evento_mais_proximo(data, janela_meses)
        z = anomalias["z_score"].loc[data]
        mes_caro = mes_nome in meses_caros
        extremo = bool(z >= 2)

        if evento:
            motivo = "Evento específico"
        elif mes_caro:
            motivo = "Padrão sazonal"
        elif extremo:
            motivo = "Extremo estatístico"
        else:
            motivo = "Não explicado"

        linhas.append(
            {
                "data": data,
                "valor": serie.loc[data],
                "mes": mes_nome,
                "z_score": z,
                "evento_proximo": evento,
                "mes_tende_caro": mes_caro,
                "extremo_estatistico": extremo,
                "motivo": motivo,
            }
        )

    return pd.DataFrame(linhas)
