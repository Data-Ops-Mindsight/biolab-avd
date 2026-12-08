import pandas as pd
import streamlit as st

import analise
import auth
import config
import ui

user, dados, bench = ui.contexto(
    "Visão Biolab", "Média por valor e por comportamento (escala 1–4, avaliação do gestor). A linha tracejada marca 3 = 'Atende plenamente'.")
pess, resp = ui.filtrar(dados, "vb")

if pess.empty:
    st.info("Nenhuma pessoa nos filtros escolhidos.")
    st.stop()

c = st.columns(3)
c[0].metric("Pessoas avaliadas", f"{len(pess)}")
c[1].metric("Média geral", f"{pess['media_geral'].mean():.2f}")
c[2].metric("Futuríveis", f"{int(pess['futurivel'].sum())}")

st.subheader("Média por valor")
esc = analise.media(resp, pess, ["valor"])
esc = esc.rename(columns={"media": "nota"}).assign(referencia="Escopo")
emp = bench["empresa"].rename(columns={"media": "nota"}).assign(referencia="Média Biolab")
juntos = pd.concat([esc[["valor", "referencia", "nota"]], emp[["valor", "referencia", "nota"]]])
# Sem filtro e com acesso total, "Escopo" seria igual à média Biolab: mostra só a Biolab.
if auth.escopo_areas(user) is None and len(pess) == len(dados["pessoas"]):
    juntos = juntos[juntos["referencia"] == "Média Biolab"]
st.altair_chart(ui.pontos_referencia(juntos))

st.subheader("Média por comportamento")
comp = analise.media(resp, pess, ["valor", "comportamento"])
comp = comp.dropna(subset=["media"])
if comp.empty:
    st.info(f"Grupo menor que {config.GRUPO_MIN} pessoas: média não exibida.")
else:
    ordem = [c["nome"] for v in config.VALORES.values() for c in v["comportamentos"]
             if not c.get("so_lideranca")]
    st.altair_chart(ui.barras_comportamento(comp, ordem))
st.caption("Escala: 1 Não atende · 2 Atende parcialmente · 3 Atende plenamente · 4 Supera. "
           "Média comparável: o comportamento extra da liderança (Desafiar para desenvolver) fica de fora.")
