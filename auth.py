"""Acesso: hash de senha, login com bloqueio, escopo por area e log.

Perfis: rh e ceo veem tudo; area e bp só veem as areas_permitidas
(lista vazia = não vê ninguém).
"""
import base64
import hashlib
import hmac
import json
import secrets
import sys
from datetime import datetime, timedelta

import config
import db

try:  # bcrypt é o preferido; pbkdf2 é o fallback
    import bcrypt
except ImportError:  # pragma: no cover
    bcrypt = None

PERFIS = ("rh", "ceo", "area", "bp")
_ITER = 200_000


def gerar_hash(senha: str) -> str:
    if bcrypt is not None:
        return "bcrypt$" + bcrypt.hashpw(senha.encode(), bcrypt.gensalt()).decode()
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt, _ITER)
    return f"pbkdf2${_ITER}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verificar_hash(senha: str, hash_senha: str) -> bool:
    try:
        tipo, resto = hash_senha.split("$", 1)
        if tipo == "bcrypt":
            return bcrypt is not None and bcrypt.checkpw(senha.encode(), resto.encode())
        if tipo == "pbkdf2":
            it, salt, dk = resto.split("$")
            novo = hashlib.pbkdf2_hmac("sha256", senha.encode(), base64.b64decode(salt), int(it))
            return hmac.compare_digest(novo, base64.b64decode(dk))
    except Exception:
        return False
    return False


def _linha_para_usuario(row) -> dict:
    usuario, nome, perfil, _hash, areas, ver_texto, expira, ativo, origem = row
    return {
        "usuario": usuario, "nome": nome, "perfil": perfil,
        "areas": json.loads(areas or "[]"),
        "pode_ver_texto": bool(ver_texto) or perfil == "rh", "expira_em": expira,
        "ativo": bool(ativo), "origem": origem,
    }


def obter_usuario(conn, usuario: str):
    """Usuário válido (ativo e não expirado) ou None. Chamado a cada interação,
    então a revogação vale na hora."""
    row = conn.execute("SELECT * FROM usuarios WHERE usuario=?", (usuario,)).fetchone()
    if not row:
        return None
    u = _linha_para_usuario(row)
    if not u["ativo"]:
        return None
    if u["expira_em"] and db.agora().date().isoformat() > u["expira_em"]:
        return None
    return u


def _bloqueado(conn, usuario: str) -> bool:
    desde = (db.agora() - timedelta(minutes=config.CFG["login_janela_min"])).isoformat()
    falhas = conn.execute(
        "SELECT COUNT(*) FROM tentativas_login WHERE usuario=? AND ok=0 AND ts>=?",
        (usuario, desde)).fetchone()[0]
    return falhas >= config.CFG["login_max_falhas"]


def autenticar(conn, usuario: str, senha: str):
    """Retorna (usuario_dict | None, mensagem_de_erro | None)."""
    usuario = (usuario or "").strip().lower()
    if _bloqueado(conn, usuario):
        return None, "Muitas tentativas. Aguarde alguns minutos."
    row = conn.execute("SELECT * FROM usuarios WHERE usuario=?", (usuario,)).fetchone()
    ok = bool(row) and verificar_hash(senha or "", row[3])
    conn.execute("INSERT INTO tentativas_login VALUES (?,?,?)",
                 (usuario, db.agora().isoformat(), int(ok)))
    conn.commit()
    if not ok:
        return None, "Usuário ou senha inválidos."
    u = obter_usuario(conn, usuario)
    if not u:
        return None, "Acesso inativo ou expirado."
    registrar(conn, usuario, "login")
    return u, None


def sincronizar_usuarios(conn, definicoes: list) -> int:
    """Recria os usuários vindos dos Secrets (origem='secrets') a cada execução:
    remover o bloco [[usuarios]] revoga o acesso. Retorna quantos foram carregados."""
    conn.execute("DELETE FROM usuarios WHERE origem='secrets'")
    n = 0
    for d in definicoes or []:
        usuario = str(d.get("usuario", "")).strip().lower()
        perfil = str(d.get("perfil", "")).strip().lower()
        hash_senha = str(d.get("hash_senha", ""))
        if not usuario or perfil not in PERFIS or not hash_senha:
            continue  # bloco incompleto ou perfil inválido: ignora (nunca abre acesso)
        areas = [str(a).strip().upper() for a in (d.get("areas_permitidas") or [])]
        conn.execute(
            "INSERT OR REPLACE INTO usuarios VALUES (?,?,?,?,?,?,?,?,?)",
            (usuario, d.get("nome") or usuario, perfil, hash_senha, json.dumps(areas, ensure_ascii=False),
             int(bool(d.get("pode_ver_texto", False))), d.get("expira_em") or None,
             int(bool(d.get("ativo", True))), "secrets"))
        n += 1
    conn.commit()
    return n


def garantir_usuario_local(conn) -> None:
    """Só para desenvolvimento local, sem Secrets: cria rh.demo com senha aleatória
    gravada em data/usuarios_demo.txt (fora do Git). Não roda se já houver usuários."""
    if conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]:
        return
    senha = secrets.token_urlsafe(9)
    conn.execute("INSERT INTO usuarios VALUES (?,?,?,?,?,?,?,?,?)",
                 ("rh.demo", "RH Demo", "rh", gerar_hash(senha), "[]", 1, None, 1, "local"))
    conn.commit()
    (config.DB_PATH.parent / "usuarios_demo.txt").write_text(f"rh.demo\t{senha}\n", encoding="utf-8")


def registrar(conn, usuario: str, evento: str) -> None:
    conn.execute("INSERT INTO log_acesso VALUES (?,?,?)", (usuario, db.agora().isoformat(), evento))
    conn.commit()


def sessao_expirada(ultimo_ts) -> bool:
    if not ultimo_ts:
        return True
    return db.agora() - ultimo_ts > timedelta(minutes=config.CFG["sessao_expira_min"])


def escopo_areas(user: dict):
    """None = todas as areas; lista = só essas (vazia = nenhuma)."""
    if user["perfil"] in ("rh", "ceo"):
        return None
    return list(user.get("areas") or [])


def bloco_toml(usuario, nome, perfil, areas, pode_ver_texto, senha) -> str:
    """Bloco [[usuarios]] para colar nos Secrets (o hash nunca revela a senha)."""
    dirs = ", ".join(json.dumps(d, ensure_ascii=False) for d in areas)
    return (
        "[[usuarios]]\n"
        f'usuario = "{usuario}"\nnome = "{nome}"\nperfil = "{perfil}"\n'
        f'hash_senha = "{gerar_hash(senha)}"\n'
        f"areas_permitidas = [{dirs}]\n"
        f"pode_ver_texto = {'true' if pode_ver_texto else 'false'}\nativo = true\n"
    )


if __name__ == "__main__":
    import getpass
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "gerar-hash":
        print(gerar_hash(getpass.getpass("Senha: ")))
    elif cmd == "gerar-bloco" and len(sys.argv) >= 4:
        # python auth.py gerar-bloco rh.demo "RH Demo"  -> bloco [[usuarios]] para os Secrets
        print(bloco_toml(sys.argv[2], sys.argv[3], "rh", [], True, getpass.getpass("Senha: ")))
    else:
        print('uso: python auth.py gerar-hash | gerar-bloco <usuario> "<Nome>"')
