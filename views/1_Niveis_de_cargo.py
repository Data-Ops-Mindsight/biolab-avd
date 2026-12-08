import streamlit as st

import analise
import config
import ui

user, dados, bench = ui.contexto(
    "Níveis de cargo", "Cada nível comparado com a média Biolab, para apontar prioridades de desenvolvimento.")
pess, resp = ui.filtrar(dados, "nv", area=True, local=True)

if pess.empty:
    st.info("Nenhuma pessoa nos filtros escolhidos.")
    st.stop()

niveis = [n for n in config.NIVEIS if n in set(pess["nivel"])]

st.subheader("Média por nível e valor")
m = analise.media(resp, pess, ["nivel", "valor"])
m["nivel"] = m["nivel"].astype(str)
st.altair_chart(ui.mapa_calor(m, "valor", "nivel", ordem_y=niveis, ordem_x=config.ORDEM_VALORES))
ui.nota(f"Células vazias: nível com menos de {config.GRUPO_MIN} pessoas no recorte.")

st.subheader("Diferença para a média Biolab")
d = analise.prioridades_por_nivel({"resp": resp, "pessoas": pess}, bench)
tab = d.pivot(index="nivel", columns="valor", values="delta").reindex(niveis)
tab = tab[[v for v in config.ORDEM_VALORES if v in tab.columns]]
st.dataframe(tab.round(2).style.format("{:+.2f}", na_rep="–"))
st.caption("Negativo = abaixo da média Biolab (candidato a prioridade). Positivo = acima.")

st.subheader("Prioridades por nível")
linhas = []
for n in niveis:
    x = d[(d["nivel"].astype(str) == n)].dropna(subset=["delta"]).sort_values("delta")
    if len(x):
        linhas.append({"Nível": n, "Pessoas": int(x["n"].max()),
                       "Menor em relação à Biolab": ", ".join(
                           f"{r.valor.title()} ({r.delta:+.2f})" for r in x.head(2).itertuples())})
if linhas:
    st.dataframe(linhas, hide_index=True)
