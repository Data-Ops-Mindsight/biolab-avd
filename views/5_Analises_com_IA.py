import altair as alt
import streamlit as st

import brand
import ia
import ui

user, dados, bench = ui.contexto(
    "Análises com IA",
    "Pontos fortes e de desenvolvimento a partir dos campos abertos, e candidatos a cargos-chave.")

st.warning("ILUSTRATIVO (v0): os temas vêm de contagem por palavra-chave em textos fictícios.")

if not user["pode_ver_texto"]:
    st.info("Esta aba usa campos abertos e não está liberada para o seu perfil.")
    st.stop()

pess, resp = ui.filtrar(dados, "ia", rodada=True, nivel=True, area=True, local=True)
if pess.empty:
    st.info("Nenhuma pessoa nos filtros escolhidos.")
    st.stop()

t = ia.temas(resp)
cols = st.columns(2)
for col, tipo in zip(cols, ["Pontos fortes", "Pontos de melhoria"]):
    d = t[t["tipo"] == tipo]
    with col:
        st.markdown(f"**{tipo}: temas mais citados**")
        if d.empty:
            st.caption("Sem textos no recorte.")
            continue
        ch = alt.Chart(d).mark_bar(color=brand.AZUL if tipo == "Pontos fortes" else brand.CINZA).encode(
            y=alt.Y("tema:N", sort="-x", title=None),
            x=alt.X("pessoas:Q", title="Pessoas que citaram"),
            tooltip=["tema", "pessoas"])
        st.altair_chart(ch)

st.subheader("Candidatos a cargo-chave (exemplo)")
st.caption("Futuríveis de nível Coordenadores, Gerente ou Especialista, com as maiores médias de cada local. "
           "Não é uma projeção estatística: é um esboço do que a aba real pode mostrar.")
ck = ia.cargos_chave(pess)
if ck.empty:
    st.caption("Nenhum candidato no recorte.")
else:
    ck = ck.rename(columns={"nome": "Nome", "nivel": "Nível", "area": "Área",
                            "local": "Local de trabalho", "tempo_casa_anos": "Tempo de casa (anos)",
                            "media_geral": "Média"}).drop(columns="pessoa_id")
    ck["Nível"] = ck["Nível"].astype(str)
    st.dataframe(ck, hide_index=True,
                 column_config={"Média": st.column_config.NumberColumn(format="%.2f")})
