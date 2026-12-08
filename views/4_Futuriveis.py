import altair as alt
import streamlit as st

import analise
import brand
import config
import ui

user, dados, bench = ui.contexto(
    "Futuríveis",
    "Pessoas com bom desempenho que a Biolab quer observar para o futuro (pergunta \"Destaque para o Futuro\").")
pess, resp = ui.filtrar(dados, "fu", rodada=True, nivel=True, area=True, local=True, tag=True)

if pess.empty:
    st.info("Nenhuma pessoa nos filtros escolhidos.")
    st.stop()

fut = pess[pess["futurivel"]]
c = st.columns(3)
c[0].metric("Futuríveis", f"{len(fut)}")
c[1].metric("% das pessoas no recorte", f"{len(fut) / len(pess) * 100:.1f}%")
c[2].metric("Tempo de casa médio", f"{fut['tempo_casa_anos'].mean():.1f} anos" if len(fut) else "–")
ui.nota("Critérios da pergunta: cresce na complexidade, quer crescer, cresce com os outros "
        "(só é futurível se os 3 forem positivos). Fonte a decidir: Mindsight ou base externa de calibração.")

recortes = {"Área": "area", "Local de trabalho": "local", "Nível de cargo": "nivel",
            "Tempo de casa": "faixa_tempo_casa"}
cols = st.columns(2)
for i, (titulo, col) in enumerate(recortes.items()):
    g = analise.distribuicao_futuriveis(pess, col)
    g[col] = g[col].astype(str)
    ordem = (analise.FAIXAS_TEMPO if col == "faixa_tempo_casa"
             else config.NIVEIS if col == "nivel" else None)
    ch = alt.Chart(g).mark_bar(color=brand.AZUL).encode(
        y=alt.Y(f"{col}:N", sort=ordem or "-x", title=None),
        x=alt.X("pct:Q", title="% de futuríveis"),
        tooltip=[col, "pessoas", "futuriveis", "pct"])
    with cols[i % 2]:
        st.markdown(f"**Por {titulo.lower()}**")
        st.altair_chart(ch)
ui.nota("Passe o mouse para ver quantas pessoas há em cada grupo: percentuais de grupos pequenos oscilam muito.")

tags = {}
for r in fut.itertuples():
    for t in r.tags:
        tags[t] = tags.get(t, 0) + 1
if tags:
    st.markdown("**Tags mais frequentes entre os futuríveis**")
    st.dataframe([{"Tag": k, "Futuríveis": v} for k, v in sorted(tags.items(), key=lambda x: -x[1])],
                 hide_index=True)

st.subheader("Lista")
lista = fut.sort_values("media_geral", ascending=False)[
    ["nome", "nivel", "area", "local", "tempo_casa_anos", "media_geral"]].rename(columns={
        "nome": "Nome", "nivel": "Nível", "area": "Área", "local": "Local de trabalho",
        "tempo_casa_anos": "Tempo de casa (anos)", "media_geral": "Média"})
lista["Nível"] = lista["Nível"].astype(str)
st.dataframe(lista, hide_index=True,
             column_config={"Média": st.column_config.NumberColumn(format="%.2f")})
