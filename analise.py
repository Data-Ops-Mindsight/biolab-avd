"""Regras de negócio: escopo, médias, comparativos, futuríveis.

O escopo do usuário é aplicado em `carregar`, antes de qualquer tela. O benchmark da
empresa (`benchmark`) só devolve AGREGADOS (média Biolab e média por nível), nunca dados
de outras áreas nem de pessoas.
"""
import json

import numpy as np
import pandas as pd

import auth
import config
import db

FAIXAS_TEMPO = ["< 1 ano", "1 a 3 anos", "3 a 5 anos", "5 a 10 anos", "> 10 anos"]


def _df(conn, sql: str) -> pd.DataFrame:
    return pd.read_sql_query(sql, conn)


def _faixa(anos: float) -> str:
    if anos < 1:
        return FAIXAS_TEMPO[0]
    if anos < 3:
        return FAIXAS_TEMPO[1]
    if anos < 5:
        return FAIXAS_TEMPO[2]
    if anos < 10:
        return FAIXAS_TEMPO[3]
    return FAIXAS_TEMPO[4]


def normalizar_area(pess: pd.DataFrame) -> pd.DataFrame:
    """Aplica areas_alias (grafias duplicadas) e remove areas_excluir (ex.: TESTE)."""
    pess = pess.copy()
    pess["area"] = (pess["area"].fillna("").str.strip().str.upper()
                    .replace(config.CFG.get("areas_alias") or {}))
    return pess[~pess["area"].isin(config.CFG.get("areas_excluir") or [])]


def _comum(resp: pd.DataFrame) -> pd.DataFrame:
    """Só notas de escolha, sem o comportamento exclusivo da liderança (média comparável)."""
    return resp[(resp["tipo"] == "escolha") & (resp["extra"] == 0)]


def _enriquecer_pessoas(pess: pd.DataFrame, resp: pd.DataFrame, fut: pd.DataFrame,
                        nexa: pd.DataFrame) -> pd.DataFrame:
    hoje = pd.Timestamp(db.agora().date())
    pess = pess.copy()
    pess["tags"] = pess["tags"].apply(lambda s: json.loads(s or "[]"))
    adm = pd.to_datetime(pess["data_admissao"])
    pess["tempo_casa_anos"] = ((hoje - adm).dt.days / 365.25).round(1)
    pess["faixa_tempo_casa"] = pess["tempo_casa_anos"].apply(_faixa)
    pess["nivel"] = pd.Categorical(pess["nivel"], categories=config.NIVEIS, ordered=True)
    media = _comum(resp).groupby("pessoa_id")["nota"].mean().rename("media_geral")
    pess = pess.merge(media, on="pessoa_id", how="left")
    pess = pess.merge(fut[["pessoa_id", "resposta"]].rename(columns={"resposta": "futurivel"}),
                      on="pessoa_id", how="left")
    pess["futurivel"] = pess["futurivel"].eq("Sim")
    pess = pess.merge(nexa[["pessoa_id", "nexa_score"]], on="pessoa_id", how="left")
    return pess


def carregar(user: dict) -> dict:
    """Todas as tabelas já filtradas pelo escopo do usuário."""
    conn = db.conectar()
    try:
        pess = normalizar_area(_df(conn, "SELECT * FROM pessoas"))
        resp = _df(conn, "SELECT * FROM respostas")
        fut = _df(conn, "SELECT * FROM destaque_futuro")
        nexa = _df(conn, "SELECT * FROM nexa")
        meta = dict(conn.execute("SELECT chave, valor FROM meta").fetchall())
    finally:
        conn.close()

    esc = auth.escopo_areas(user)
    if esc is not None:
        pess = pess[pess["area"].isin(esc)]
    ids = set(pess["pessoa_id"])
    resp, fut = resp[resp["pessoa_id"].isin(ids)], fut[fut["pessoa_id"].isin(ids)]
    nexa = nexa[nexa["pessoa_id"].isin(ids)]

    pess = _enriquecer_pessoas(pess, resp, fut, nexa)
    return {"pessoas": pess, "resp": resp, "meta": meta}


def benchmark() -> dict:
    """Agregados da empresa toda (média Biolab por valor e por nível). Sem dados individuais."""
    conn = db.conectar()
    try:
        pess = normalizar_area(_df(conn, "SELECT pessoa_id, nivel, area FROM pessoas"))[["pessoa_id", "nivel"]]
        resp = _df(conn, "SELECT * FROM respostas")
    finally:
        conn.close()
    base = _comum(resp).merge(pess, on="pessoa_id")
    emp = base.groupby("valor").agg(media=("nota", "mean"), n=("pessoa_id", "nunique")).reset_index()
    niv = (base.groupby(["nivel", "valor"])
           .agg(media=("nota", "mean"), n=("pessoa_id", "nunique")).reset_index())
    niv.loc[niv["n"] < config.GRUPO_MIN, "media"] = np.nan
    geral = float(base["nota"].mean()) if len(base) else float("nan")
    return {"empresa": emp, "nivel": niv, "geral": geral}


def media(resp: pd.DataFrame, pess: pd.DataFrame, por: list, minimo: int | None = None) -> pd.DataFrame:
    """Média das notas agrupada por colunas de `resp` e/ou `pess`; n = pessoas distintas.
    Grupos com n abaixo do mínimo ficam com média vazia (NaN)."""
    minimo = config.GRUPO_MIN if minimo is None else minimo
    extras = [c for c in por if c in pess.columns and c not in resp.columns]
    d = _comum(resp).merge(pess[["pessoa_id"] + extras], on="pessoa_id")
    if d.empty:
        return pd.DataFrame(columns=list(por) + ["media", "n"])
    g = (d.groupby(por, dropna=False, observed=True)
         .agg(media=("nota", "mean"), n=("pessoa_id", "nunique")).reset_index())
    g.loc[g["n"] < minimo, "media"] = np.nan
    return g


def comparativo_pessoa(dados: dict, bench: dict, pessoa_id: str) -> pd.DataFrame:
    """Pessoa × média da área × média do nível × média Biolab, por valor."""
    pess = dados["pessoas"].set_index("pessoa_id")
    p = pess.loc[pessoa_id]
    resp = dados["resp"]
    da_pessoa = (_comum(resp[resp["pessoa_id"] == pessoa_id]).groupby("valor")["nota"].mean())
    mesma_dir = dados["pessoas"][dados["pessoas"]["area"] == p["area"]]
    dir_ = media(resp[resp["pessoa_id"].isin(mesma_dir["pessoa_id"])], dados["pessoas"], ["valor"])
    niv = bench["nivel"][bench["nivel"]["nivel"] == p["nivel"]].set_index("valor")["media"]
    emp = bench["empresa"].set_index("valor")["media"]
    linhas = []
    for v in config.ORDEM_VALORES:
        for ref, serie in (("Pessoa", da_pessoa), ("Média da área", dir_.set_index("valor")["media"]
                                                    if len(dir_) else pd.Series(dtype=float)),
                           ("Média do nível", niv), ("Média Biolab", emp)):
            linhas.append({"valor": v, "referencia": ref, "nota": serie.get(v, np.nan)})
    return pd.DataFrame(linhas)


def prioridades_por_nivel(dados: dict, bench: dict) -> pd.DataFrame:
    """Diferença (nível − média Biolab) por valor: negativo = abaixo da média Biolab."""
    niv = media(dados["resp"], dados["pessoas"], ["nivel", "valor"])
    emp = bench["empresa"].set_index("valor")["media"]
    niv["delta"] = niv["media"] - niv["valor"].map(emp)
    return niv


def distribuicao_futuriveis(pess: pd.DataFrame, por: str) -> pd.DataFrame:
    """Quantos e qual % de futuríveis por recorte (com n total para leitura)."""
    g = (pess.groupby(por, observed=True)
         .agg(pessoas=("pessoa_id", "count"), futuriveis=("futurivel", "sum")).reset_index())
    g["pct"] = (g["futuriveis"] / g["pessoas"] * 100).round(1)
    return g
