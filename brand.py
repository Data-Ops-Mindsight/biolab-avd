"""Paleta e tipografia Biolab.

CMYK do cliente: Azul C100 M25 Y10 K0; secundária C30 M0 Y100 K0; apoio C60 M0 Y0 K0 e
C100 M25 Y0 K50. Os HEX abaixo são APROXIMAÇÕES PROVISÓRIAS: validar com o manual da marca.
"""
AZUL = "#0088C9"
SECUNDARIA = "#B3D235"      # baixo contraste sobre branco: só preenchimento, nunca texto
APOIO1 = "#5CC4EE"
APOIO2 = "#00577F"
CINZA_ESCURO = "#1F2A33"
CINZA = "#5F6B73"
CINZA_CLARO = "#D5DADD"
CINZA_FUNDO = "#F3F5F6"
AZUL_MUITO_CLARO = "#E3F3FB"

FONTE = "'Kyrial Sans Pro', 'Kyrial Pro', Calibri, sans-serif"
FONTE_TITULO = "'Kyrial Display Pro', 'Kyrial Pro', Calibri, sans-serif"

# Escala de notas 1–4 igual à do Mindsight. O valor sempre aparece escrito na célula.
# Cores das opções 1–4 no Mindsight (planilha de perguntas, aba "Opções de resposta").
NOTA_COR = {1: "#CF1322", 2: "#FA541C", 3: "#389E0D", 4: "#402ECB"}
NOTA_ESCALA = [NOTA_COR[n] for n in (1, 2, 3, 4)]
NOTA_ROTULO = {1: "Não atende", 2: "Atende parcialmente", 3: "Atende plenamente", 4: "Supera"}

COR_VALOR = {
    "PESSOAS": AZUL,
    "ATITUDE": SECUNDARIA,
    "RESPONSABILIDADE": APOIO2,
    "EVOLUÇÃO": APOIO1,
    "SIMPLICIDADE": CINZA,
}
COR_REF = {
    "Pessoa": CINZA_ESCURO,
    "Escopo": AZUL,
    "Média da área": AZUL,
    "Média do nível": APOIO1,
    "Média Biolab": SECUNDARIA,
}
