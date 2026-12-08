"""Configuração: lê config.yaml e valores.yaml."""
from pathlib import Path

import yaml

ROOT = Path(__file__).parent


def _yaml(nome: str) -> dict:
    return yaml.safe_load((ROOT / nome).read_text(encoding="utf-8"))


CFG = _yaml("config.yaml")
VALORES = _yaml("valores.yaml")["valores"]
MODO_DEMO = bool(CFG.get("modo_demo", True))
DB_PATH = ROOT / "data" / ("biolab_demo.db" if MODO_DEMO else "biolab.db")
NIVEIS = CFG["niveis_cargo"]
LIDERANCA = CFG["niveis_lideranca"]
GRUPO_MIN = int(CFG["grupo_minimo"])
ORDEM_VALORES = list(VALORES.keys())
