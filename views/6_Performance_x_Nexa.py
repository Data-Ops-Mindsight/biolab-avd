import altair as alt
import streamlit as st

import brand
import nexa
import ui

user, dados, bench = ui.contexto(
    "Performance × Nexa",
    "Futuríveis que passaram pelo Nexa: onde o resultado foge do esperado para a performance.")
st.warning("ILUSTRATIVO (v0): resultados do Nexa fictícios.")

pess, resp = ui.filtrar(dados, "nx", rodada=True, nivel=True, area=True, local=True)
d = nexa.fora_da_curva(pess)
if len(d) < 8:
    st.info("Poucos futuríveis com Nexa neste recorte para desenhar a análise.")
    st.stop()

c = st.columns(3)
c[0].metric("Futuríveis com Nexa", f"{len(d)}")
c[1].metric("Fora da curva", f"{int(d['fora_da_curva'].sum())}")
c[2].metric("Critério", f"≥ {nexa.LIMITE_Z} desvio")

d["Situação"] = d["fora_da_curva"].map({True: "Fora da curva", False: "Dentro da curva"})
pontos = alt.Chart(d).mark_circle(size=110, opacity=.9).encode(
    x=alt.X("media_geral:Q", scale=alt.Scale(domain=[1, 4]), title="Performance (média 1–4)"),
    y=alt.Y("nexa_score:Q", scale=alt.Scale(domain=[0, 100]), title="Nexa (0–100)"),
    color=alt.Color("Situação:N", title=None, scale=alt.Scale(
        domain=["Dentro da curva", "Fora da curva"], range=[brand.APOIO1, brand.CINZA_ESCURO])),
    shape=alt.Shape("Situação:N", legend=None),
    tooltip=["nome", "area", "local", alt.Tooltip("media_geral:Q", format=".2f"),
             alt.Tooltip("nexa_score:Q", format=".0f")])
linha = alt.Chart(d).transform_regression("media_geral", "nexa_score").mark_line(
    color=brand.CINZA, strokeDash=[4, 4]).encode(x="media_geral:Q", y="nexa_score:Q")
st.altair_chart(pontos + linha)

st.subheader("Pontos fora da curva por local")
u = nexa.por_local(d)
st.dataframe(u.rename(columns={"local": "Local de trabalho", "futuriveis": "Futuríveis", "fora": "Fora da curva",
                               "pct_fora": "% fora"}), hide_index=True)
ui.nota("Com poucos futuríveis por local, o percentual oscila muito; olhe sempre o número de pessoas.")

fora = d[d["fora_da_curva"]][["nome", "nivel", "area", "local", "media_geral", "nexa_score", "sentido"]]
if len(fora):
    fora = fora.rename(columns={"nome": "Nome", "nivel": "Nível", "area": "Área",
                                "local": "Local de trabalho", "media_geral": "Performance",
                                "nexa_score": "Nexa", "sentido": "Leitura"})
    fora["Nível"] = fora["Nível"].astype(str)
    st.dataframe(fora, hide_index=True,
                 column_config={"Performance": st.column_config.NumberColumn(format="%.2f"),
                                "Nexa": st.column_config.NumberColumn(format="%.0f")})

st.divider()
if st.checkbox("Mostrar matriz 3×3 (nine box) – ainda a decidir com o cliente", value=False):
    m = nexa.matriz(d)
    if m.empty:
        st.caption("Poucos dados para a matriz.")
    else:
        ordem = ["Baixo", "Médio", "Alto"]
        base = alt.Chart(m).encode(x=alt.X("performance:N", sort=ordem, title="Performance"),
                                   y=alt.Y("nexa:N", sort=ordem[::-1], title="Nexa"))
        st.altair_chart(base.mark_rect(color=brand.AZUL_MUITO_CLARO) +
                        base.mark_text(fontSize=18).encode(text="pessoas:Q"))
