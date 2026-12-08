"""Componentes de interface: CSS, banner, contexto da página, filtros e gráficos."""
import altair as alt
import pandas as pd
import streamlit as st

import analise
import auth
import brand
import config
import db


def css() -> None:
    st.markdown(f"""
<style>
html, body, [class*="css"], .stMarkdown, .stDataFrame {{ font-family: {brand.FONTE}; }}
h1, h2, h3 {{ font-family: {brand.FONTE_TITULO}; color: {brand.APOIO2}; }}
.biolab-demo {{ background:{brand.SECUNDARIA}; color:{brand.CINZA_ESCURO}; padding:6px 12px;
  border-radius:6px; font-weight:700; font-size:.85rem; margin-bottom:.6rem; }}
.biolab-nota {{ color:{brand.CINZA}; font-size:.85rem; }}
[data-testid="stMetricValue"] {{ color:{brand.AZUL}; }}
</style>""", unsafe_allow_html=True)


def banner() -> None:
    if config.MODO_DEMO:
        st.markdown('<div class="biolab-demo">DADOS FICTÍCIOS – v0. Nenhum número aqui é real; '
                    'serve para validar estrutura, recortes e navegação.</div>',
                    unsafe_allow_html=True)


def nota(texto: str) -> None:
    st.markdown(f'<span class="biolab-nota">{texto}</span>', unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def _dados(perfil: str, areas: tuple, versao: str) -> dict:
    return analise.carregar({"perfil": perfil, "areas": list(areas)})


@st.cache_data(show_spinner=False)
def bench(versao: str) -> dict:
    return analise.benchmark()


def contexto(titulo: str, legenda: str | None = None):
    """Valida a sessão, mostra título e devolve (usuário, dados já no escopo dele)."""
    user = st.session_state.get("user_atual")
    if not user:
        st.stop()
    banner()
    st.title(titulo)
    if legenda:
        nota(legenda)
    dados = _dados(user["perfil"], tuple(user["areas"]), db.versao())
    if dados["pessoas"].empty:
        st.info("Seu acesso ainda não tem nenhuma área liberada. Fale com o RH.")
        st.stop()
    esc = auth.escopo_areas(user)
    if esc is not None:
        nota("Você vê apenas: " + ", ".join(esc))
    return user, dados, bench(db.versao())


def filtrar(dados: dict, chave: str, rodada=True, nivel=False, area=False,
            local=False, tag=False):
    """Filtros em expander. Devolve (pessoas, respostas) filtradas."""
    pess = dados["pessoas"]
    with st.expander("Filtros", expanded=True):
        cols = st.columns(5)
        sel = {}
        if rodada:
            nomes = {r["id"]: r["nome"] for r in config.CFG["rodadas"]}
            sel["rodada"] = cols[0].multiselect(
                "Rodada", sorted(pess["rodada"].unique()), key=f"{chave}_rod",
                format_func=lambda x: nomes.get(x, str(x)))
        if nivel:
            sel["nivel"] = cols[1].multiselect(
                "Nível de cargo", [n for n in config.NIVEIS if n in set(pess["nivel"])],
                key=f"{chave}_niv")
        if area:
            sel["area"] = cols[2].multiselect(
                "Área", sorted(pess["area"].unique()), key=f"{chave}_dir")
        if local:
            sel["local"] = cols[3].multiselect(
                "Local de trabalho", sorted(pess["local"].unique()), key=f"{chave}_uni")
        if tag:
            todas = sorted({t for ts in pess["tags"] for t in ts})
            sel["tag"] = cols[4].multiselect("Tag", todas, key=f"{chave}_tag")
    f = pess
    for col, vals in sel.items():
        if not vals:
            continue
        if col == "tag":
            f = f[f["tags"].apply(lambda ts: any(t in ts for t in vals))]
        else:
            f = f[f[col].isin(vals)]
    resp = dados["resp"][dados["resp"]["pessoa_id"].isin(f["pessoa_id"])]
    return f, resp


# ---------------------------------------------------------------- gráficos
def _escala_nota():
    """Gradiente pelas 4 cores da escala do Mindsight (vermelho, laranja, verde, azul)."""
    return alt.Scale(domain=[1, 2, 3, 4], range=brand.NOTA_ESCALA, interpolate="lab", clamp=True)


def mapa_calor(df: pd.DataFrame, x: str, y: str, ordem_y=None, ordem_x=None, altura=None):
    """Heatmap de média (1–4) com o número escrito; célula vazia = grupo pequeno."""
    d = df.copy()
    d["rotulo"] = d["media"].map(lambda v: "" if pd.isna(v) else f"{v:.2f}")
    linhas = max(int(d[y].nunique()), 1)
    altura = altura or max(150, linhas * 36)
    base = alt.Chart(d).encode(
        x=alt.X(f"{x}:N", sort=ordem_x, title=None,
                axis=alt.Axis(labelAngle=0, labelLimit=220, labelFontSize=12, orient="top")),
        y=alt.Y(f"{y}:N", sort=ordem_y, title=None,
                axis=alt.Axis(labelLimit=320, labelFontSize=12)))
    rect = base.mark_rect(stroke="white", strokeWidth=2).encode(
        color=alt.Color("media:Q", scale=_escala_nota(),
                        legend=alt.Legend(title="Média (1–4)", values=[1, 2, 3, 4], gradientLength=200)),
        tooltip=[x, y, alt.Tooltip("media:Q", format=".2f"), "n"])
    txt = base.mark_text(fontSize=13, fontWeight="bold", color="white").encode(text="rotulo:N")
    return (rect + txt).properties(height=altura)


def barras_comportamento(df: pd.DataFrame, ordem: list):
    """Média por comportamento: barras grossas, agrupadas por valor, com o número ao lado
    e uma linha tracejada em 3 ("Atende plenamente")."""
    d = df.copy()
    d["rotulo"] = d["media"].map(lambda v: f"{v:.2f}")
    altura = max(200, len(d) * 34)
    base = alt.Chart(d).encode(
        y=alt.Y("comportamento:N", sort=ordem, title=None,
                axis=alt.Axis(labelLimit=340, labelFontSize=13, ticks=False, domain=False)),
        x=alt.X("media:Q", scale=alt.Scale(domain=[1, 4]), title="Nota média (1 Não atende · 4 Supera)",
                axis=alt.Axis(values=[1, 2, 3, 4], grid=True)))
    barras = base.mark_bar(size=22).encode(
        color=alt.Color("valor:N", title="Valor", scale=alt.Scale(
            domain=list(brand.COR_VALOR), range=list(brand.COR_VALOR.values()))),
        tooltip=["valor", "comportamento", alt.Tooltip("media:Q", format=".2f"), "n"])
    rotulos = base.mark_text(align="left", dx=6, fontSize=13, fontWeight="bold",
                             color=brand.CINZA_ESCURO).encode(text="rotulo:N")
    regua = alt.Chart(pd.DataFrame({"x": [3]})).mark_rule(
        color=brand.CINZA_ESCURO, strokeDash=[5, 4]).encode(x="x:Q")
    return (barras + rotulos + regua).properties(height=altura)


def pontos_referencia(df: pd.DataFrame):
    """Dot plot: uma linha por valor, um ponto por referência (pessoa, nível, Biolab...)."""
    refs = [r for r in brand.COR_REF if r in set(df["referencia"])]
    return alt.Chart(df.dropna(subset=["nota"])).mark_circle(size=160, opacity=1).encode(
        y=alt.Y("valor:N", sort=config.ORDEM_VALORES, title=None),
        x=alt.X("nota:Q", scale=alt.Scale(domain=[1, 4]), title="Nota média (1–4)"),
        color=alt.Color("referencia:N", title=None,
                        scale=alt.Scale(domain=refs, range=[brand.COR_REF[r] for r in refs])),
        tooltip=["valor", "referencia", alt.Tooltip("nota:Q", format=".2f")])


def barras_h(df: pd.DataFrame, y: str, x: str, cor=None, titulo_x=None, ordem=None):
    enc = dict(y=alt.Y(f"{y}:N", sort=ordem or "-x", title=None),
               x=alt.X(f"{x}:Q", title=titulo_x or x),
               tooltip=list(df.columns))
    if cor:
        enc["color"] = alt.Color(f"{cor}:N", title=None,
                                 scale=alt.Scale(range=[brand.AZUL, brand.CINZA]))
    else:
        enc["color"] = alt.value(brand.AZUL)
    return alt.Chart(df).mark_bar().encode(**enc)
