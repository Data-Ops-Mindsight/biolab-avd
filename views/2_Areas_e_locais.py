import streamlit as st

import analise
import config
import ui

user, dados, bench = ui.contexto(
    "Áreas e locais", "Mapas de calor por valor, para apoiar a conversa da BP com cada diretor.")
pess, resp = ui.filtrar(dados, "du", rodada=True, nivel=True, tag=True)

if pess.empty:
    st.info("Nenhuma pessoa nos filtros escolhidos.")
    st.stop()

aba1, aba2, aba3 = st.tabs(["Áreas", "Locais de trabalho", "Área × local"])

with aba1:
    m = analise.media(resp, pess, ["area", "valor"])
    ordem = sorted(pess["area"].unique())
    st.altair_chart(ui.mapa_calor(m, "valor", "area", ordem_y=ordem, ordem_x=config.ORDEM_VALORES))
    tam = pess.groupby("area").size().rename("Pessoas").reset_index()
    st.dataframe(tam, hide_index=True)

with aba2:
    m = analise.media(resp, pess, ["local", "valor"])
    ordem = sorted(pess["local"].unique())
    st.altair_chart(ui.mapa_calor(m, "valor", "local", ordem_y=ordem, ordem_x=config.ORDEM_VALORES))
    ui.nota("Ex.: como está o local de trabalho Pouso Alegre? E Jandira?")

with aba3:
    m = analise.media(resp, pess, ["area", "local"])
    ordem_y = sorted(pess["area"].unique())
    ordem_x = sorted(pess["local"].unique())
    st.altair_chart(ui.mapa_calor(m, "local", "area", ordem_y=ordem_y, ordem_x=ordem_x))

ui.nota(f"Células vazias: menos de {config.GRUPO_MIN} pessoas. A média Biolab geral é "
        f"{bench['geral']:.2f}.")
