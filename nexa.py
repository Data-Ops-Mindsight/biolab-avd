"""v0 – cruzamento Performance × Nexa (resultado FICTÍCIO).

Pontos fora da curva = resíduo da regressão linear Nexa ~ performance acima de 1,5 desvio.
A matriz 3×3 (nine box) é opcional e fica desligada: o cliente ainda não decidiu (E3).
"""
import numpy as np
import pandas as pd

LIMITE_Z = 1.5


def base(pess: pd.DataFrame) -> pd.DataFrame:
    return pess[pess["nexa_score"].notna() & pess["media_geral"].notna()].copy()


def fora_da_curva(pess: pd.DataFrame) -> pd.DataFrame:
    d = base(pess)
    if len(d) < 8:
        d["z"], d["fora_da_curva"] = np.nan, False
        return d
    a, b = np.polyfit(d["media_geral"], d["nexa_score"], 1)
    res = d["nexa_score"] - (a * d["media_geral"] + b)
    d["z"] = (res / res.std()).round(2)
    d["fora_da_curva"] = d["z"].abs() >= LIMITE_Z
    d["sentido"] = np.where(d["z"] > 0, "Nexa acima do esperado", "Nexa abaixo do esperado")
    return d


def por_local(d: pd.DataFrame) -> pd.DataFrame:
    g = (d.groupby("local").agg(futuriveis=("pessoa_id", "count"),
                                  fora=("fora_da_curva", "sum")).reset_index())
    g["pct_fora"] = (g["fora"] / g["futuriveis"] * 100).round(1)
    return g


def matriz(d: pd.DataFrame) -> pd.DataFrame:
    """Contagem por terço de performance × terço de Nexa."""
    if len(d) < 9:
        return pd.DataFrame(columns=["performance", "nexa", "pessoas"])
    rot = ["Baixo", "Médio", "Alto"]
    p = pd.qcut(d["media_geral"].rank(method="first"), 3, labels=rot)
    n = pd.qcut(d["nexa_score"].rank(method="first"), 3, labels=rot)
    return (pd.DataFrame({"performance": p, "nexa": n}).value_counts()
            .rename("pessoas").reset_index())
