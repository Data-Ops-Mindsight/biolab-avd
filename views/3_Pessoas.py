import streamlit as st

import analise
import brand
import ia
import ui

user, dados, bench = ui.contexto(
    "Pessoas", "Filtre por nível, área, local ou tag e compare uma pessoa com a área, o nível e a Biolab.")
pess, resp = ui.filtrar(dados, "pe", nivel=True, area=True, local=True, tag=True)

if pess.empty:
    st.info("Nenhuma pessoa nos filtros escolhidos.")
    st.stop()

st.subheader(f"{len(pess)} pessoas")
tabela = pess.sort_values("media_geral", ascending=False)[
    ["pessoa_id", "nome", "nivel", "area", "local", "tempo_casa_anos",
     "media_geral", "futurivel", "nexa_score"]].rename(columns={
        "pessoa_id": "ID", "nome": "Nome", "nivel": "Nível", "area": "Área",
        "local": "Local de trabalho", "tempo_casa_anos": "Tempo de casa (anos)",
        "media_geral": "Média", "futurivel": "Futurível", "nexa_score": "Nexa"})
tabela["Nível"] = tabela["Nível"].astype(str)
st.dataframe(tabela, hide_index=True, height=280,
             column_config={"Média": st.column_config.NumberColumn(format="%.2f"),
                            "Nexa": st.column_config.NumberColumn(format="%.0f")})

st.subheader("Pessoa × area × nível × Biolab")
rotulos = {r.pessoa_id: f"{r.nome} – {r.nivel} – {r.area}" for r in pess.itertuples()}
escolhida = st.selectbox("Pessoa", list(rotulos), format_func=lambda x: rotulos[x])
comp = analise.comparativo_pessoa(dados, bench, escolhida)
st.altair_chart(ui.pontos_referencia(comp))

det = resp[(resp["pessoa_id"] == escolhida) & (resp["tipo"] == "escolha")]
det = det[["valor", "comportamento", "nota", "extra"]].copy()
det["Leitura"] = det["nota"].map(lambda n: f"{int(n)} – {brand.NOTA_ROTULO[int(n)]}")
det["Comparável"] = det["extra"].map({0: "Sim", 1: "Não (só liderança)"})
st.dataframe(det[["valor", "comportamento", "Leitura", "Comparável"]].rename(
    columns={"valor": "Valor", "comportamento": "Comportamento"}),
    hide_index=True)

if user["pode_ver_texto"]:
    st.subheader("Campos abertos")
    for r in ia.textos_pessoa(resp, escolhida).itertuples():
        st.markdown(f"**{r.tipo}:** {r.texto}")
else:
    ui.nota("Campos abertos não liberados para o seu perfil.")
