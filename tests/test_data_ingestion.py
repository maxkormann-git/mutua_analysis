import pandas as pd

from src.data_ingestion import PISO_MUTUA, compute_taxa_mutua


def _make_df(rows: dict[str, list[float]]) -> pd.DataFrame:
    return pd.DataFrame(rows, index=pd.date_range("2020-01-01", periods=len(next(iter(rows.values()))), freq="MS"))


def test_media_indices_abaixo_da_poupanca_e_usada_direto():
    # média(ipca, inpc, igpm) = média(0.4, 0.5, 0.6) = 0.5, menor que a poupança (0.7)
    df = _make_df({"ipca": [0.4], "inpc": [0.5], "igpm": [0.6], "poupanca": [0.7]})
    out = compute_taxa_mutua(df)
    assert out["media_indices"].iloc[0] == 0.5
    assert out["menor_indexador"].iloc[0] == 0.5
    assert out["taxa_mutua"].iloc[0] == 0.5


def test_poupanca_menor_que_media_dos_indices_e_usada():
    # média(ipca, inpc, igpm) = média(1.0, 1.2, 1.4) = 1.2, maior que a poupança (0.6)
    df = _make_df({"ipca": [1.0], "inpc": [1.2], "igpm": [1.4], "poupanca": [0.6]})
    out = compute_taxa_mutua(df)
    assert out["media_indices"].iloc[0] == 1.2
    assert out["menor_indexador"].iloc[0] == 0.6
    assert out["taxa_mutua"].iloc[0] == 0.6


def test_piso_minimo_aplicado_quando_indexador_fica_abaixo_de_035():
    # deflação: média dos índices negativa, poupança também abaixo do piso
    df = _make_df({"ipca": [-0.5], "inpc": [-0.3], "igpm": [-0.4], "poupanca": [0.1]})
    out = compute_taxa_mutua(df)
    assert out["menor_indexador"].iloc[0] < PISO_MUTUA
    assert out["taxa_mutua"].iloc[0] == PISO_MUTUA


def test_indexador_exatamente_no_piso_nao_e_alterado():
    df = _make_df({"ipca": [0.35], "inpc": [0.35], "igpm": [0.35], "poupanca": [0.35]})
    out = compute_taxa_mutua(df)
    assert out["taxa_mutua"].iloc[0] == PISO_MUTUA
