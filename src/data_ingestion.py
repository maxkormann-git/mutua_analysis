"""Ingestão das séries do Banco Central (SGS) e cálculo da taxa MÚTUA.

Fórmula da MÚTUA (simulador oficial: https://www.mutua.com.br/simulador-de-beneficios/):

    media_indices = média(IPCA, INPC, IGP-M)      [variação mensal de cada índice]
    taxa_mutua    = max(min(media_indices, poupança_mensal), 0.35)

Séries do SGS (variação mensal, %):
    IPCA      -> 433
    INPC      -> 188
    IGP-M     -> 189
    Poupança  -> 195 (rendimento mensal, regra vigente desde 04/05/2012)
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd
from bcb import sgs

INDICE_CODES = {
    "ipca": 433,
    "inpc": 188,
    "igpm": 189,
}
POUPANCA_CODE = 195

PISO_MUTUA = 0.35  # percentual mínimo mensal (%)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"


def _fetch_poupanca_mensal(start: str, end: str) -> pd.Series:
    """A série 195 (poupança) é publicada diariamente: cada dia tem a taxa do ciclo
    mensal iniciado naquele dia. Usamos o valor do dia 1º de cada mês como a taxa
    "do mês", comparável às séries mensais de inflação.
    """
    poup = sgs.get({"poupanca": POUPANCA_CODE}, start=start, end=end)
    mensal = poup.loc[poup.index.day == 1, "poupanca"]
    mensal.index = mensal.index.normalize()
    return mensal


def fetch_series(start: str = "2020-01-01", end: str | None = None, use_cache: bool = True) -> pd.DataFrame:
    """Busca as 4 séries do SGS e retorna um DataFrame mensal (colunas: ipca, inpc, igpm, poupanca).

    Usa cache local em ``data/raw`` para evitar chamadas repetidas à API. Passe
    ``use_cache=False`` para forçar um novo download.
    """
    end = end or dt.date.today().isoformat()
    cache_path = RAW_DIR / f"indices_{start}_{end}.csv"

    if use_cache and cache_path.exists():
        return pd.read_csv(cache_path, index_col=0, parse_dates=True)

    indices = sgs.get(INDICE_CODES, start=start, end=end)
    indices.index.name = "data"

    poupanca = _fetch_poupanca_mensal(start=start, end=end)

    df = indices.join(poupanca.rename("poupanca"), how="left")

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(cache_path)
    return df


def compute_taxa_mutua(df: pd.DataFrame) -> pd.DataFrame:
    """Aplica a fórmula da MÚTUA sobre o DataFrame de índices e retorna com a coluna `taxa_mutua`."""
    out = df.copy()
    out["media_indices"] = out[["ipca", "inpc", "igpm"]].mean(axis=1)
    out["menor_indexador"] = out[["media_indices", "poupanca"]].min(axis=1)
    out["taxa_mutua"] = out["menor_indexador"].clip(lower=PISO_MUTUA)
    return out


def build_dataset(start: str = "2020-01-01", end: str | None = None, use_cache: bool = True) -> pd.DataFrame:
    """Pipeline completo: busca as séries, calcula a taxa_mutua e salva em data/processed."""
    df = fetch_series(start=start, end=end, use_cache=use_cache)
    result = compute_taxa_mutua(df)

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    result.to_csv(PROCESSED_DIR / "taxa_mutua.csv")
    return result


if __name__ == "__main__":
    dataset = build_dataset(use_cache=False)
    print(dataset.tail(12))
