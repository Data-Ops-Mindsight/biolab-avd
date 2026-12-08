"""Entrada: login + menu. O conteúdo das páginas fica em views/."""
import streamlit as st

import auth
import config
import dados_demo
import db
import ui

st.set_page_config(page_title="Biolab – Performance (v0)", layout="wide")
ui.css()
dados_demo.garantir()


def _usuarios_secrets() -> list:
    """Blocos [[usuarios]] dos Secrets (ou []), sem derrubar o app se não houver Secrets."""
    try:
        return [dict(u) for u in st.secrets.get("usuarios", [])]
    except Exception:
        return []


def _sincronizar_acessos() -> None:
    conn = db.conectar()
    try:
        if not auth.sincronizar_usuarios(conn, _usuarios_secrets()):
            auth.garantir_usuario_local(conn)
    finally:
        conn.close()


_sincronizar_acessos()


def _login() -> None:
    ui.banner()
    st.title("Biolab – Dashboard de Performance")
    st.caption("Acesso restrito ao corpo diretivo, BPs e CEO.")
    with st.form("login"):
        usuario = st.text_input("Usuário")
        senha = st.text_input("Senha", type="password")
        enviar = st.form_submit_button("Entrar")
    if (config.DB_PATH.parent / "usuarios_demo.txt").exists():
        ui.nota("Ambiente local: usuário e senha de teste em data/usuarios_demo.txt.")
    if enviar:
        conn = db.conectar()
        try:
            user, erro = auth.autenticar(conn, usuario, senha)
        finally:
            conn.close()
        if erro:
            st.error(erro)
        else:
            st.session_state["user_atual"] = user
            st.session_state["ultimo_ts"] = db.agora()
            st.rerun()


def _revalidar():
    """A cada interação: sessão não expirou e o usuário continua ativo (revogação imediata)."""
    user = st.session_state.get("user_atual")
    if not user:
        return None
    if auth.sessao_expirada(st.session_state.get("ultimo_ts")):
        st.session_state.clear()
        st.warning("Sessão expirada. Entre novamente.")
        return None
    conn = db.conectar()
    try:
        atual = auth.obter_usuario(conn, user["usuario"])
    finally:
        conn.close()
    if not atual:
        st.session_state.clear()
        st.error("Acesso revogado ou expirado.")
        return None
    st.session_state["user_atual"] = atual
    st.session_state["ultimo_ts"] = db.agora()
    return atual


user = _revalidar()
if not user:
    _login()
    st.stop()

paginas = [
    st.Page("views/0_Inicio.py", title="Início", default=True),
    st.Page("views/0_Visao_Biolab.py", title="Visão Biolab"),
    st.Page("views/1_Niveis_de_cargo.py", title="Níveis de cargo"),
    st.Page("views/2_Areas_e_locais.py", title="Áreas e locais"),
    st.Page("views/3_Pessoas.py", title="Pessoas"),
    st.Page("views/4_Futuriveis.py", title="Futuríveis"),
    st.Page("views/5_Analises_com_IA.py", title="Análises com IA"),
    st.Page("views/6_Performance_x_Nexa.py", title="Performance × Nexa"),
]

with st.sidebar:
    st.write(f"**{user['nome']}** ({user['perfil']})")
    if st.button("Sair"):
        conn = db.conectar()
        try:
            auth.registrar(conn, user["usuario"], "logout")
        finally:
            conn.close()
        st.session_state.clear()
        st.rerun()

st.navigation(paginas).run()
