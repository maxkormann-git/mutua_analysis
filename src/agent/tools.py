"""Ferramentas do agente: cada uma expõe, para o Claude, uma capacidade já
construída nos notebooks anteriores (série histórica, gráficos, eventos curados,
anomalias, sazonalidade de calendário, forecasting) — para o agente responder com
dados reais em vez de estimar números de memória.
"""

from __future__ import annotations

import base64
import io

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from src.analysis import monthly_seasonality, seasonality_test
from src.anomaly import classify_peaks, detect_anomalies
from src.data_ingestion import build_dataset
from src.events import EVENTOS
from src.forecasting import PISO_MUTUA, prever_arima
from src.viz_style import DISPLAY_NAMES, INK, SERIES_COLORS, apply_style

apply_style()

COLUNAS_VALIDAS = ["ipca", "inpc", "igpm", "poupanca", "taxa_mutua"]
CATEGORIAS_EVENTOS = ["pandemia", "politica_monetaria", "cambio", "guerra", "eleicoes", "politica_interna"]

_DF_CACHE: pd.DataFrame | None = None


def _df() -> pd.DataFrame:
    """Carrega (e mantém em cache no processo) o dataset completo — evita reconsultar
    a API do BCB a cada chamada de ferramenta dentro da mesma sessão do agente.
    """
    global _DF_CACHE
    if _DF_CACHE is None:
        _DF_CACHE = build_dataset(start="2020-01-01")
    return _DF_CACHE


def _filtrar_periodo(df: pd.DataFrame, inicio: str | None, fim: str | None) -> pd.DataFrame:
    if inicio:
        df = df[df.index >= inicio]
    if fim:
        df = df[df.index <= fim]
    return df


def _registros_sem_nan(df: pd.DataFrame) -> list[dict]:
    """`DataFrame.where(df.notna(), None)` reintroduz NaN em colunas de string (a
    dtype "str" do pandas usa NaN como próprio marcador de nulo) — troca célula a
    célula em vez disso, para o `json.dumps` do tool_result emitir `null` e não o
    token não-padrão `NaN`.
    """
    return [{chave: (None if pd.isna(valor) else valor) for chave, valor in linha.items()} for linha in df.to_dict(orient="records")]


def consultar_serie(colunas: list[str], inicio: str | None = None, fim: str | None = None) -> dict:
    df = _filtrar_periodo(_df(), inicio, fim)
    linhas = df[colunas].round(4).reset_index()
    linhas["data"] = linhas["data"].dt.strftime("%Y-%m")
    return {"linhas": linhas.to_dict(orient="records")}


def gerar_grafico(
    colunas: list[str], inicio: str | None = None, fim: str | None = None, titulo: str | None = None
) -> dict:
    df = _filtrar_periodo(_df(), inicio, fim)

    fig, ax = plt.subplots(figsize=(9, 4))
    for col in colunas:
        ax.plot(df.index, df[col], color=SERIES_COLORS[col], label=DISPLAY_NAMES[col])
    ax.axhline(0, color=INK["axis"], linewidth=0.8)
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_ylabel("% mensal")
    ax.set_title(
        titulo or " / ".join(DISPLAY_NAMES[c] for c in colunas), loc="left", color=INK["primary"], fontsize=12
    )
    if len(colunas) > 1:
        ax.legend(loc="upper left", frameon=False, fontsize=8)
    fig.tight_layout()

    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=130, bbox_inches="tight")
    plt.close(fig)
    buffer.seek(0)
    imagem_base64 = base64.standard_b64encode(buffer.read()).decode("utf-8")

    return {"imagem_base64": imagem_base64, "descricao": f"Gráfico de {', '.join(colunas)} gerado."}


def listar_eventos(categoria: str | None = None) -> dict:
    eventos = EVENTOS if not categoria else [e for e in EVENTOS if e["categoria"] == categoria]
    return {"eventos": eventos}


def consultar_anomalias(z_thresh: float = 2.0) -> dict:
    anomalias = detect_anomalies(_df()["taxa_mutua"], z_thresh=z_thresh)
    extremos = anomalias[anomalias["anomalia"]].reset_index()
    extremos["data"] = extremos["data"].dt.strftime("%Y-%m")
    return {"meses_anomalos": extremos[["data", "observado", "z_score"]].round(4).to_dict(orient="records")}


def consultar_picos_classificados(altura_min: float = 0.40) -> dict:
    picos = classify_peaks(_df(), "taxa_mutua", altura_min=altura_min).copy()
    picos["data"] = picos["data"].dt.strftime("%Y-%m")
    return {"picos": _registros_sem_nan(picos.round(4))}


def consultar_sazonalidade() -> dict:
    df = _df()
    tabela = monthly_seasonality(df, "taxa_mutua").round(4)
    h, p = seasonality_test(df, "taxa_mutua")
    return {
        "por_mes": tabela.reset_index(names="mes").to_dict(orient="records"),
        "teste_kruskal_wallis": {"h": round(float(h), 3), "p_valor": round(float(p), 4)},
    }


def prever_proximo_mes() -> dict:
    df = _df()
    proximo_mes = df.index[-1] + pd.DateOffset(months=1)
    previsao = prever_arima(df["taxa_mutua"])
    return {
        "ultimo_mes_fechado": df.index[-1].strftime("%Y-%m"),
        "taxa_ultimo_mes": round(float(df["taxa_mutua"].iloc[-1]), 4),
        "mes_previsto": proximo_mes.strftime("%Y-%m"),
        "previsao_arima": round(float(previsao), 4),
        "baseline_sempre_piso": PISO_MUTUA,
    }


TOOL_FUNCS = {
    "consultar_serie": consultar_serie,
    "gerar_grafico": gerar_grafico,
    "listar_eventos": listar_eventos,
    "consultar_anomalias": consultar_anomalias,
    "consultar_picos_classificados": consultar_picos_classificados,
    "consultar_sazonalidade": consultar_sazonalidade,
    "prever_proximo_mes": prever_proximo_mes,
}

TOOLS = [
    {
        "name": "consultar_serie",
        "description": (
            "Retorna os valores mensais de uma ou mais séries (ipca, inpc, igpm, poupanca, "
            "taxa_mutua) num intervalo de datas. Use para responder perguntas sobre valores "
            "específicos em vez de estimar de memória."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "colunas": {
                    "type": "array",
                    "items": {"type": "string", "enum": COLUNAS_VALIDAS},
                    "description": "Quais séries retornar.",
                },
                "inicio": {"type": "string", "description": "Data inicial YYYY-MM-DD (padrão: 2020-01-01)."},
                "fim": {"type": "string", "description": "Data final YYYY-MM-DD (padrão: mês mais recente)."},
            },
            "required": ["colunas"],
        },
    },
    {
        "name": "gerar_grafico",
        "description": (
            "Gera um gráfico de linha com uma ou mais séries ao longo do tempo e retorna a "
            "imagem para você analisar visualmente. Use para checar visualmente um padrão "
            "antes de descrevê-lo, ou quando o usuário pedir explicitamente um gráfico."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "colunas": {
                    "type": "array",
                    "items": {"type": "string", "enum": COLUNAS_VALIDAS},
                    "description": "Quais séries plotar juntas (mesma escala de %).",
                },
                "inicio": {"type": "string", "description": "Data inicial YYYY-MM-DD (opcional)."},
                "fim": {"type": "string", "description": "Data final YYYY-MM-DD (opcional)."},
                "titulo": {"type": "string", "description": "Título do gráfico (opcional)."},
            },
            "required": ["colunas"],
        },
    },
    {
        "name": "listar_eventos",
        "description": "Lista os eventos macroeconômicos curados usados na análise de correlação, opcionalmente filtrados por categoria.",
        "input_schema": {
            "type": "object",
            "properties": {
                "categoria": {
                    "type": "string",
                    "enum": CATEGORIAS_EVENTOS,
                    "description": "Filtra por categoria; omita para listar todos.",
                }
            },
        },
    },
    {
        "name": "consultar_anomalias",
        "description": (
            "Retorna os meses em que a taxa_mutua foi estatisticamente extrema (|z-score| do "
            "resíduo vs. tendência LOWESS acima do limiar), independente da lista de eventos."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "z_thresh": {"type": "number", "description": "Limiar de |z-score| (padrão: 2.0)."}
            },
        },
    },
    {
        "name": "consultar_picos_classificados",
        "description": (
            "Retorna todo pico local da taxa_mutua, classificado pela explicação mais forte "
            "disponível: evento específico, padrão sazonal, extremo estatístico, ou não "
            "explicado. Use para responder 'por que esse pico aconteceu'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "altura_min": {
                    "type": "number",
                    "description": "Valor mínimo de taxa_mutua para considerar um pico (padrão: 0.40).",
                }
            },
        },
    },
    {
        "name": "consultar_sazonalidade",
        "description": (
            "Retorna média/mediana/%no-piso da taxa_mutua por mês do calendário (Jan-Dez), "
            "somando todos os anos, mais o teste de Kruskal-Wallis de significância. Use para "
            "responder 'qual a melhor época do ano para contratar o empréstimo'."
        ),
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "prever_proximo_mes",
        "description": (
            "Previsão ARIMA da taxa_mutua para o mês seguinte ao último mês fechado "
            "(publicado pelo BCB), junto com o baseline trivial 'sempre piso' para comparação."
        ),
        "input_schema": {"type": "object", "properties": {}},
    },
]
