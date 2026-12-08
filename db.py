"""SQLite: schema e conexão."""
import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS pessoas(
  pessoa_id TEXT PRIMARY KEY, nome TEXT, cargo TEXT, nivel TEXT, area TEXT, local TEXT,
  data_admissao TEXT, tags TEXT, rodada INTEGER, is_lideranca INTEGER);
CREATE TABLE IF NOT EXISTS respostas(
  id INTEGER PRIMARY KEY AUTOINCREMENT, pessoa_id TEXT, papel TEXT, tipo TEXT, question_set TEXT,
  question_id INTEGER, comportamento TEXT, valor TEXT, nota REAL, texto TEXT, extra INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS destaque_futuro(
  pessoa_id TEXT PRIMARY KEY, resposta TEXT, comentario TEXT, origem TEXT);
CREATE TABLE IF NOT EXISTS nexa(pessoa_id TEXT PRIMARY KEY, nexa_score REAL, data TEXT);
CREATE TABLE IF NOT EXISTS usuarios(
  usuario TEXT PRIMARY KEY, nome TEXT, perfil TEXT, hash_senha TEXT, areas TEXT,
  pode_ver_texto INTEGER DEFAULT 0, expira_em TEXT, ativo INTEGER DEFAULT 1, origem TEXT);
CREATE TABLE IF NOT EXISTS tentativas_login(usuario TEXT, ts TEXT, ok INTEGER);
CREATE TABLE IF NOT EXISTS log_acesso(usuario TEXT, ts TEXT, evento TEXT);
CREATE TABLE IF NOT EXISTS meta(chave TEXT PRIMARY KEY, valor TEXT);
"""


def agora() -> datetime:
    return datetime.now(ZoneInfo("America/Sao_Paulo"))


def conectar() -> sqlite3.Connection:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.executescript(SCHEMA)
    return conn


def versao() -> str:
    """Muda quando o banco é regenerado; usado como chave de cache."""
    try:
        return str(config.DB_PATH.stat().st_mtime_ns)
    except FileNotFoundError:
        return "0"
