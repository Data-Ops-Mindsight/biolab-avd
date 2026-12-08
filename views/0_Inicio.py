import streamlit as st

import brand
import config
import ui

user, dados, bench = ui.contexto(
    "Dashboard de Performance Biolab",
    "Ciclo de Pessoas 2026 (rodada 26) e Força de Vendas 2026 (rodada 27).")

st.markdown(
    "Este painel mostra como a Biolab está em relação aos **5 valores** e aos comportamentos de cada "
    "um, a partir da avaliação do gestor. Serve para a liderança definir prioridades de desenvolvimento "
    "e para as BPs prepararem conversas com cada diretoria.")
if config.MODO_DEMO:
    st.warning("Esta versão usa **dados fictícios**: áreas, níveis e locais imitam o cadastro da Biolab, "
               "mas pessoas e notas são inventadas.")

st.header("Como ler os números")
st.markdown(
    "- **Nota:** de 1 a 4. " + " · ".join(f"**{n}** {r}" for n, r in brand.NOTA_ROTULO.items()) + ".\n"
    "- **Média:** média das notas dadas pelo gestor no recorte escolhido. Quanto mais para o azul, "
    "melhor; vermelho e laranja indicam notas baixas. O número sempre aparece escrito.\n"
    f"- **Células vazias:** o recorte tem menos de **{config.GRUPO_MIN} pessoas**. Nesses casos a "
    "média não é exibida, para não identificar ninguém.\n"
    "- **n:** número de pessoas por trás de uma média. Está no balão que abre ao passar o mouse.\n"
    "- **Escopo:** você vê só o que seu acesso permite. A média Biolab é sempre a da empresa toda.")
cores = st.columns(4)
for col, (n, cor) in zip(cores, brand.NOTA_COR.items()):
    col.markdown(
        f'<div style="background:{cor};color:white;padding:8px;border-radius:6px;text-align:center;'
        f'font-weight:700">{n} – {brand.NOTA_ROTULO[n]}</div>', unsafe_allow_html=True)

st.header("O que tem em cada aba")
abas = [
    ("Visão Biolab", "Média por valor e por comportamento, com a média Biolab como referência."),
    ("Níveis de cargo", "Cada nível (Aprendiz a Presidente) comparado com a média Biolab; mostra onde "
                        "cada nível está abaixo e é candidato a prioridade."),
    ("Áreas e locais", "Mapas de calor por área e por local de trabalho, para conversar com cada "
                       "diretoria e comparar unidades."),
    ("Pessoas", "Filtros por nível, área, local e tag. Compara uma pessoa com a média da área, do nível "
                "e da Biolab, e mostra nota por comportamento."),
    ("Futuríveis", "Quem foi apontado como destaque para o futuro e como eles se distribuem por área, "
                   "local, nível e tempo de casa."),
    ("Análises com IA", "Temas dos pontos fortes e de desenvolvimento nos campos abertos e candidatos a "
                        "cargos-chave. Só para quem tem permissão de ver textos. Ilustrativa nesta versão."),
    ("Performance × Nexa", "Cruza a performance dos futuríveis com o resultado do Nexa e destaca "
                           "pontos fora da curva. Ilustrativa nesta versão."),
]
for nome, desc in abas:
    st.markdown(f"**{nome}.** {desc}")

st.header("Conceitos usados")
conceitos = [
    ("Valores e comportamentos", "Os 5 valores da Biolab, cada um com comportamentos que o gestor avalia "
     "de 1 a 4. A média de um valor é a média das notas dos seus comportamentos (tabela abaixo)."),
    ("Média comparável", "Os líderes têm um comportamento a mais em Pessoas (Desafiar para desenvolver). "
     "Ele aparece na ficha da pessoa, mas fica fora das médias, para que líderes e não líderes sejam "
     "comparáveis."),
    ("Rodada", "Ciclo de avaliação. 26 = Ciclo de Pessoas 2026; 27 = Força de Vendas 2026 (áreas "
     "Comercial). Os dois usam os mesmos valores."),
    ("Nível de cargo", "Aprendiz, Operacional, Assistentes, Profissional, Especialista, Coordenadores, "
     "Gerente, Diretor e Presidente. A ordem é provisória."),
    ("Área e local de trabalho", "Área é o campo do cadastro (ex.: INDUSTRIAL, JURIDICO, TI - COORD). "
     "Local de trabalho é onde a pessoa atua (ex.: São Paulo, Pouso Alegre, Jandira). Grafias duplicadas "
     "e áreas de teste são tratadas antes de calcular."),
    ("Tag", "Marcação do cadastro usada em filtros, como o nível, liderança ou força de vendas."),
    ("Tempo de casa", "Anos desde a admissão, agrupados em faixas (menos de 1 ano, 1 a 3, 3 a 5, 5 a 10 e "
     "mais de 10)."),
    ("Futurível", "Pessoa com bom desempenho que a Biolab quer observar para o futuro, às vezes em "
     "pipeline de sucessão. Vem da pergunta \"Destaque para o Futuro\" (cresce na complexidade, quer "
     "crescer e cresce com os outros)."),
    ("Nexa", "Avaliação aplicada aos futuríveis depois do ciclo. Aqui é cruzada com a performance."),
    ("Fora da curva", "Futurível cujo Nexa está 1,5 desvio ou mais acima ou abaixo do esperado para a "
     "sua performance. É um convite a olhar de perto, não uma conclusão."),
    ("Pessoa × área × nível × Biolab", "Comparação de uma pessoa com a média da sua área, do seu nível "
     "e da empresa, por valor."),
]
for nome, desc in conceitos:
    with st.expander(nome):
        st.markdown(desc)

st.header("Os 5 valores e seus comportamentos")
for valor, info in config.VALORES.items():
    comps = "".join(
        f"<li>{c['nome']}{' <i>(só liderança)</i>' if c.get('so_lideranca') else ''}</li>"
        for c in info["comportamentos"])
    st.markdown(f"**{valor.title()}** · {info['descricao']}<ul>{comps}</ul>", unsafe_allow_html=True)
