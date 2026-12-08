"""v0 – aba de análises com IA (ILUSTRATIVA).

Nesta versão NÃO há modelo de IA nem envio de texto a terceiros: os temas vêm de contagem
por palavra-chave sobre textos fictícios. A versão real depende da decisão de LGPD (D3).
"""
import pandas as pd

import config

TEMAS = {  # tema: palavras-chave
    "Colaboração": ["colabor", "integra", "joga junto", "entre times"],
    "Foco no cliente": ["cliente"],
    "Resultado": ["resultado", "meta", "urgência", "faz acontecer"],
    "Aprendizado": ["aprende", "feedback com frequência", "desafios novos"],
    "Comunicação": ["comunic", "alinhar", "transparência"],
    "Inovação": ["inova", "melhorias", "ideias novas"],
    "Priorização": ["prioriz", "essencial", "concentrar"],
    "Delegação": ["delegar", "autonomia", "distribuir"],
    "Visão do todo": ["visão do todo", "outras áreas"],
    "Escuta": ["ouvir", "pensa diferente"],
    "Desenvolvimento do time": ["desafiar", "desenvolvimento", "dar feedback"],
}
TIPO = {2: "Pontos fortes", 3: "Pontos de melhoria"}


def temas(resp: pd.DataFrame) -> pd.DataFrame:
    """Nº de pessoas citadas por tema, separado em pontos fortes e de melhoria."""
    ab = resp[(resp["tipo"] == "aberta") & resp["question_id"].isin(TIPO)]
    linhas = []
    for _, r in ab.iterrows():
        txt = (r["texto"] or "").lower()
        for tema, chaves in TEMAS.items():
            if any(c in txt for c in chaves):
                linhas.append({"tipo": TIPO[r["question_id"]], "tema": tema, "pessoa_id": r["pessoa_id"]})
    if not linhas:
        return pd.DataFrame(columns=["tipo", "tema", "pessoas"])
    d = pd.DataFrame(linhas).drop_duplicates()
    g = d.groupby(["tipo", "tema"]).size().rename("pessoas").reset_index()
    return g


def cargos_chave(pess: pd.DataFrame, top: int = 3) -> pd.DataFrame:
    """ILUSTRATIVO: por local, futuríveis de nível Coordenador/Gerente/Especialista
    com maior média. Não é uma projeção estatística."""
    alvo = pess[pess["futurivel"] & pess["nivel"].isin(["Coordenadores", "Gerente", "Especialista"])]
    alvo = alvo.sort_values("media_geral", ascending=False)
    return (alvo.groupby("local", group_keys=False).head(top)
            [["pessoa_id", "nome", "nivel", "area", "local", "tempo_casa_anos", "media_geral"]])


def textos_pessoa(resp: pd.DataFrame, pessoa_id: str) -> pd.DataFrame:
    ab = resp[(resp["pessoa_id"] == pessoa_id) & (resp["tipo"] == "aberta")].copy()
    ab["tipo"] = ab["question_id"].map(TIPO)
    return ab[["tipo", "texto"]]
