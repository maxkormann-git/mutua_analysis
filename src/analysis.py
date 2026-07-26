"""Estudo de evento: compara a taxa_mutua antes/depois de cada evento macro curado."""

from __future__ import annotations

import warnings

import pandas as pd
from scipy import stats

from src.events import EVENTOS


def event_window_stats(series: pd.Series, data_evento: str, janela_meses: int = 3) -> dict:
    """Compara a média da série nos `janela_meses` antes vs. nos `janela_meses` a partir do evento.

    O mês do evento entra na janela "depois" (convenção padrão de estudo de evento:
    o impacto já vale a partir do mês em que o evento ocorre). Faz um teste t de
    Welch (variâncias desiguais) — com poucas observações por janela, o teste tem
    baixo poder estatístico; trate o p-valor como indicativo, não conclusivo.
    """
    evento_ts = pd.Timestamp(data_evento).replace(day=1)

    antes = series[(series.index < evento_ts) & (series.index >= evento_ts - pd.DateOffset(months=janela_meses))]
    depois = series[(series.index >= evento_ts) & (series.index < evento_ts + pd.DateOffset(months=janela_meses))]

    if len(antes) == 0 or len(depois) == 0:
        return {
            "data_evento": evento_ts,
            "n_antes": len(antes),
            "n_depois": len(depois),
            "media_antes": float("nan"),
            "media_depois": float("nan"),
            "delta": float("nan"),
            "p_valor": float("nan"),
        }

    # Quando as duas janelas caem inteiramente no piso de 0,35% (variância ~0 nos dois
    # lados), o scipy emite um RuntimeWarning de perda de precisão num caso degenerado
    # mas matematicamente válido (t=0, p=1) — suprimimos só esse aviso específico.
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="Precision loss occurred in moment calculation")
        t_stat, p_valor = stats.ttest_ind(depois, antes, equal_var=False)

    return {
        "data_evento": evento_ts,
        "n_antes": len(antes),
        "n_depois": len(depois),
        "media_antes": antes.mean(),
        "media_depois": depois.mean(),
        "delta": depois.mean() - antes.mean(),
        "p_valor": p_valor,
    }


def event_study_table(df: pd.DataFrame, coluna: str = "taxa_mutua", janela_meses: int = 3) -> pd.DataFrame:
    """Roda `event_window_stats` para todos os eventos curados em `src/events.py`."""
    linhas = []
    for evento in EVENTOS:
        stats_evento = event_window_stats(df[coluna], evento["data"], janela_meses=janela_meses)
        linhas.append({"nome": evento["nome"], "categoria": evento["categoria"], **stats_evento})

    return pd.DataFrame(linhas).sort_values("delta", key=abs, ascending=False).reset_index(drop=True)
