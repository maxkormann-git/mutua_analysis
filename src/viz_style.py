"""Estilo visual compartilhado pelos notebooks e pela tool `plot_series` do agente.

Paleta categórica e tokens de tinta seguem a ordem fixa validada para
distinguibilidade (CVD-safe) documentada na skill de dataviz do projeto —
mantemos a mesma ordem de cores em todos os gráficos para que uma série
(ex: `ipca`) tenha sempre a mesma cor em qualquer figura do repositório.
"""

from __future__ import annotations

import matplotlib.pyplot as plt
import pandas as pd

# Ordem categórica fixa (slots 1-5 da paleta): nunca reordenar por rank/valor.
DISPLAY_NAMES = {
    "ipca": "IPCA",
    "inpc": "INPC",
    "igpm": "IGP-M",
    "poupanca": "Poupança",
    "taxa_mutua": "Taxa MÚTUA",
}

SERIES_COLORS = {
    "ipca": "#2a78d6",       # slot 1 · azul
    "inpc": "#eb6834",       # slot 2 · laranja
    "igpm": "#1baf7a",       # slot 3 · aqua
    "poupanca": "#eda100",   # slot 4 · amarelo
    "taxa_mutua": "#2a78d6",  # série "herói": reusa o slot 1 quando exibida sozinha
}

INK = {
    "primary": "#0b0b0b",
    "secondary": "#52514e",
    "muted": "#898781",
    "grid": "#e1e0d9",
    "axis": "#c3c2b7",
}

STATUS = {
    "good": "#0ca30c",
    "warning": "#fab219",
    "critical": "#d03b3b",
}

SURFACE_LIGHT = "#fcfcfb"


def apply_style() -> None:
    """Aplica o estilo base (fonte, cores de eixo/grid, sem moldura) a todas as figuras."""
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Segoe UI", "system-ui", "Arial", "sans-serif"],
            "figure.facecolor": SURFACE_LIGHT,
            "axes.facecolor": SURFACE_LIGHT,
            "axes.edgecolor": INK["axis"],
            "axes.labelcolor": INK["secondary"],
            "axes.grid": True,
            "grid.color": INK["grid"],
            "grid.linewidth": 0.8,
            "text.color": INK["primary"],
            "xtick.color": INK["muted"],
            "ytick.color": INK["muted"],
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "lines.linewidth": 2.0,
            "lines.solid_capstyle": "round",
        }
    )


def spread_offsets(dates: list[pd.Timestamp], cluster_gap_days: int = 120, step: float = 11) -> dict[int, float]:
    """Agrupa datas a menos de `cluster_gap_days` uma da outra em clusters e retorna um
    deslocamento horizontal (em pontos) por posição na lista original, espalhando cada
    cluster em torno do seu centro — para rótulos de datas próximas não colidirem.
    Datas isoladas recebem offset 0 (rótulo centralizado no próprio marcador).
    """
    ordem = sorted(range(len(dates)), key=lambda i: dates[i])
    clusters, atual = [], [ordem[0]]
    for idx in ordem[1:]:
        if (dates[idx] - dates[atual[-1]]) < pd.Timedelta(days=cluster_gap_days):
            atual.append(idx)
        else:
            clusters.append(atual)
            atual = [idx]
    clusters.append(atual)

    offsets: dict[int, float] = {}
    for cluster in clusters:
        n = len(cluster)
        for pos, idx in enumerate(cluster):
            offsets[idx] = (pos - (n - 1) / 2) * step
    return offsets


def label_line_end(ax, x_last, y_last, text: str, color: str, offset: float = 3) -> None:
    """Marca o fim de uma linha com um ponto colorido (identidade) + rótulo em tinta neutra.

    Segue a regra "texto nunca herda a cor da série": o marcador carrega a cor,
    o texto fica em tinta secundária.
    """
    ax.scatter([x_last], [y_last], s=28, color=color, zorder=5, clip_on=False)
    ax.annotate(
        text,
        xy=(x_last, y_last),
        xytext=(offset, 0),
        textcoords="offset points",
        va="center",
        ha="left",
        color=INK["secondary"],
        fontsize=9,
    )
