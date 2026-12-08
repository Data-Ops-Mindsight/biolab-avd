"""v0: gera uma população 100% FICTÍCIA (pessoas, notas, futuríveis, Nexa).

Só os NOMES de áreas, níveis de cargo e locais de trabalho imitam o cadastro da Biolab;
nenhuma pessoa nem nota é real. Padrões plantados de propósito para exercitar os recortes:
COMERCIAL VET com muitos futuríveis e ATITUDE alta; INDUSTRIAL com SIMPLICIDADE baixa;
mais pontos fora da curva do Nexa em JANDIRA.

Uso: python dados_demo.py --gerar
"""
import json
import sys
from datetime import timedelta

import numpy as np

import config
import db

AREAS = [
    "ADM FINANCEIRO", "ADM FINANCEIRO - COORD", "ADMINISTRATIVE", "COMERCIAL VENDAS", "COMERCIAL VET",
    "DEMANDA & NON RETAIL", "DIRETORIA DE COMUNICAÇÃO E IMPACTO", "DIRETORIA DE RELAÇÕES INSTITUCIONAIS",
    "DIRETORIA DE RELAÇÕES INSTITUCIONAIS - COORD", "DIRETORIA DE RELAÇÕES INSTITUCIONAIS - EXEC",
    "DIRETORIA DE RELAÇÕES INSTITUCIONAIS - GER", "DIRETORIA INOVAÇÃO", "DIRETORIA MEDICA",
    "DIRETORIA MEDICA - COORD", "DIRETORIA MEDICA - EQU ANDREA", "DIRETORIA MEDICA - EQU ARTHUR",
    "DIRETORIA MEDICA - GER", "DIRETORIA QUALIDADE", "DIRETOS FILIPE", "DIRETOS GUILHERME PITTOLI",
    "ENG NOVOS PROJETOS - OBRA", "ENGENHARIA NOVOS PROJETOS", "GENERICOS", "GENTE & GESTAO",
    "GER TREINAMENTO", "INDUSTRIAL", "INTEGRIDADE CORPORATIVA", "INTELIGÊNCIA CORPORATIVA", "JURIDICO",
    "MARKETING", "NOVOS NEGÓCIOS", "NOVOS NEGÓCIOS | GER", "OPERACOES", "PD&I", "PDI SOFTGEL",
    "PET NUTRITION", "PMO", "PMP", "POUSO ALEGRE", "PRESIDÊNCIA", "PRESIDENCIA - CEO - CA",
    "PRESIDENCIA-CEO", "PRESIDENCIA-COO", "PRESIDENCIA-CSO", "SUPPLY CHAIN", "TI", "TI - COORD", "TI - GER",
]
ESPECIAIS = {"TESTE": 3, "OPERCAOES": 6}   # exercitam areas_excluir e areas_alias
FORCA_DE_VENDAS = {"COMERCIAL VENDAS", "COMERCIAL VET"}
AREAS_FABRIS = {"INDUSTRIAL", "OPERACOES", "OPERCAOES", "POUSO ALEGRE", "PDI SOFTGEL", "GENERICOS",
                "SUPPLY CHAIN", "ENGENHARIA NOVOS PROJETOS", "ENG NOVOS PROJETOS - OBRA", "PD&I",
                "DIRETORIA QUALIDADE", "DEMANDA & NON RETAIL"}
LOCAIS = ["SÃO PAULO", "POUSO ALEGRE", "BRAGANÇA PAULISTA", "TABOÃO DA SERRA", "JANDIRA",
          "ITAPECERICA DA SERRA"]
LOCAIS_FABRIS = ["POUSO ALEGRE", "JANDIRA", "BRAGANÇA PAULISTA", "TABOÃO DA SERRA", "ITAPECERICA DA SERRA"]
P_LOCAIS_FABRIS = [.32, .26, .16, .14, .12]

# nível: (quantidade, efeito sobre a nota, vem de áreas de fábrica?)
NIVEIS = {"Aprendiz": (40, -.1, True), "Operacional": (450, -.1, True), "Assistentes": (220, -.05, False),
          "Profissional": (400, 0, False), "Especialista": (150, .1, False),
          "Coordenadores": (80, .1, False), "Gerente": (60, .15, False), "Diretor": (14, .25, False),
          "Presidente": (3, .3, False)}
SUFIXO_NIVEL = {" - COORD": "Coordenadores", " - GER": "Gerente", " - EXEC": "Diretor"}

FORTES = {
    "Colaboração": ["Atua de forma colaborativa e integra equipes de outras áreas.",
                    "Joga junto e facilita o trabalho entre times."],
    "Foco no cliente": ["Demonstra foco no cliente e entrega com qualidade.",
                        "Entende a necessidade de quem usa o produto e prioriza o cliente."],
    "Resultado": ["Entrega resultados acima da meta com senso de urgência.",
                  "Faz acontecer e supera os resultados combinados."],
    "Aprendizado": ["Aprende rápido e busca feedback com frequência.",
                    "Assume desafios novos e aplica o aprendizado."],
    "Comunicação": ["Comunica de forma clara e objetiva para diferentes públicos.",
                    "Explica decisões com transparência."],
    "Inovação": ["Propõe melhorias e soluções inovadoras nos processos.",
                 "Traz ideias novas que geram avanços concretos."],
}
MELHORIAS = {
    "Priorização": ["Precisa priorizar melhor o essencial e reduzir dispersão.",
                    "Pode concentrar esforços no que gera mais valor."],
    "Delegação": ["Pode delegar mais e dar autonomia ao time.",
                  "Precisa distribuir melhor as entregas."],
    "Comunicação": ["Pode comunicar com mais clareza o contexto das decisões.",
                    "Precisa alinhar melhor as expectativas com o time."],
    "Visão do todo": ["Deve considerar mais o impacto nas outras áreas antes de agir.",
                      "Precisa ampliar a visão do todo."],
    "Escuta": ["Pode ouvir mais quem pensa diferente.",
               "Precisa reavaliar a posição quando há ideia melhor."],
    "Desenvolvimento do time": ["Pode desafiar mais as pessoas e apoiar o desenvolvimento.",
                                "Precisa dar feedback com mais frequência."],
}


def _efeito_valor(area: str, nivel: str, valor: str) -> float:
    e = 0.0
    if area == "COMERCIAL VET" and valor == "ATITUDE":
        e += .25
    if area == "INDUSTRIAL" and valor == "SIMPLICIDADE":
        e -= .2
    if nivel in ("Operacional", "Aprendiz") and valor == "EVOLUÇÃO":
        e -= .2
    if area.startswith("ADM FINANCEIRO") and valor == "RESPONSABILIDADE":
        e += .15
    return e


def _local(area: str, rng) -> str:
    if area in AREAS_FABRIS:
        if area == "POUSO ALEGRE":
            return "POUSO ALEGRE"
        return str(rng.choice(LOCAIS_FABRIS, p=P_LOCAIS_FABRIS))
    return "SÃO PAULO" if rng.random() < .88 else str(rng.choice(LOCAIS))


def _plano(rng) -> list:
    """Lista (area, nivel) de todas as pessoas: áreas com sufixo têm nível fixo; o resto sorteia."""
    plano = []
    for area in AREAS:
        for suf, nivel in SUFIXO_NIVEL.items():
            if area.endswith(suf):
                plano += [(area, nivel)] * int(rng.integers(4, 11))
    plano.append(("PRESIDENCIA-CEO", "Presidente"))
    contados = {}
    for _, n in plano:
        contados[n] = contados.get(n, 0) + 1
    livres = [a for a in AREAS if not any(a.endswith(s) for s in SUFIXO_NIVEL) and a != "PRESIDENCIA-CEO"]
    peso = rng.lognormal(0, .7, len(livres))
    peso[livres.index("INDUSTRIAL")] *= 4
    peso[livres.index("COMERCIAL VENDAS")] *= 3
    peso[livres.index("COMERCIAL VET")] *= 2
    fabris = [i for i, a in enumerate(livres) if a in AREAS_FABRIS]
    escritorio = [i for i, a in enumerate(livres) if a not in AREAS_FABRIS]
    for nivel, (qtd, _, fabril) in NIVEIS.items():
        falta = max(qtd - contados.get(nivel, 0), 0)
        idx = fabris if fabril else escritorio
        p = peso[idx] / peso[idx].sum()
        for k in rng.choice(idx, falta, p=p):
            plano.append((livres[k], nivel))
    for area, qtd in ESPECIAIS.items():
        plano += [(area, "Profissional")] * qtd
    return plano


def gerar(seed: int = 2026, verbose: bool = True) -> None:
    """Recria o banco de demonstração (nenhum dado real)."""
    rng = np.random.default_rng(seed)
    if config.DB_PATH.exists():
        config.DB_PATH.unlink()
    conn = db.conectar()
    hoje = db.agora().date()
    efeito_area = {a: rng.normal(0, .12) for a in list(AREAS) + list(ESPECIAIS)}

    pessoas, respostas, destaque, nexa = [], [], [], []
    for i, (area, nivel) in enumerate(_plano(rng), start=1):
        local = _local(area, rng)
        fv = area in FORCA_DE_VENDAS
        anos = float(np.clip(rng.gamma(2.0, 3.0), .2, 25))
        lider = nivel in config.LIDERANCA
        tags = [nivel.lower()] + (["lideranca"] if lider else []) + (["forca_de_vendas"] if fv else [])
        pid = f"p{i:04d}"
        pessoas.append((pid, f"Colaborador {i:04d}", nivel, nivel, area, local,
                        (hoje - timedelta(days=int(anos * 365))).isoformat(),
                        json.dumps(tags), 27 if fv else 26, int(lider)))

        base = 2.9 + NIVEIS[nivel][1] + efeito_area[area] + rng.normal(0, .35)
        notas = []
        for valor, info in config.VALORES.items():
            for comp in info["comportamentos"]:
                extra = bool(comp.get("so_lideranca"))
                if extra and not lider:
                    continue
                nota = int(np.clip(round(base + _efeito_valor(area, nivel, valor) + rng.normal(0, .4)), 1, 4))
                ids = comp["ids"]
                qid = ids[-1] if (lider and len(ids) > 1) else ids[0]
                qset = "PESSOAS | Gestor" if (lider and valor == "PESSOAS") else valor
                respostas.append((pid, "gestor", "escolha", qset, qid, comp["nome"], valor, nota, None, int(extra)))
                if not extra:
                    notas.append(nota)
        media = float(np.mean(notas))

        tf = rng.choice(list(FORTES), 2, replace=False)
        tm = rng.choice(list(MELHORIAS), 2, replace=False)
        forte = " ".join(f"{n + 1}) {rng.choice(FORTES[t])}" for n, t in enumerate(tf))
        melh = " ".join(f"{n + 1}) {rng.choice(MELHORIAS[t])}" for n, t in enumerate(tm))
        respostas.append((pid, "gestor", "aberta", "Feedbacks", 2, None, None, None, forte, 0))
        respostas.append((pid, "gestor", "aberta", "Feedbacks", 3, None, None, None, melh, 0))

        p = 0.5 / (1 + np.exp(-4 * (media - 3.3)))
        p *= 0.15 if nivel in ("Operacional", "Aprendiz") else 1
        p *= 2.2 if area == "COMERCIAL VET" else 1
        fut = rng.random() < min(p, .9)
        destaque.append((pid, "Sim" if fut else "Não",
                         "Cresce com os outros e busca desafios." if fut else None, "demo"))
        if fut:
            score = 50 + 18 * (media - 3.0) + rng.normal(0, 6)
            if rng.random() < (.22 if local == "JANDIRA" else .1):
                score += rng.choice([-1, 1]) * rng.normal(26, 4)
            nexa.append((pid, float(np.clip(score, 0, 100)), hoje.isoformat()))

    conn.executemany("INSERT INTO pessoas VALUES (?,?,?,?,?,?,?,?,?,?)", pessoas)
    conn.executemany(
        "INSERT INTO respostas(pessoa_id,papel,tipo,question_set,question_id,comportamento,"
        "valor,nota,texto,extra) VALUES (?,?,?,?,?,?,?,?,?,?)", respostas)
    conn.executemany("INSERT INTO destaque_futuro VALUES (?,?,?,?)", destaque)
    conn.executemany("INSERT INTO nexa VALUES (?,?,?)", nexa)
    conn.execute("INSERT INTO meta VALUES ('atualizado_em', ?)", (db.agora().isoformat(),))
    conn.commit()
    conn.close()
    if verbose:
        print(f"Banco fictício gerado: {config.DB_PATH} ({len(pessoas)} pessoas)")


def garantir() -> None:
    """Gera o banco de demonstração se ainda não existir."""
    if config.MODO_DEMO and not config.DB_PATH.exists():
        gerar(verbose=False)


if __name__ == "__main__":
    if "--gerar" in sys.argv:
        gerar()
    else:
        print("uso: python dados_demo.py --gerar")
