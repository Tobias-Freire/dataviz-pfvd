"""Radar de Expansão Digital LatAm: painel Streamlit (rodar com `streamlit run app.py`)."""
import pandas as pd
import streamlit as st

from radar import graficos
from radar.dados import (ANO_REFERENCIA, CODIGOS_API, DESCARTADOS, INDICADORES, MERCADO_CONECTADO,
                         NOMES, PAISES,
                         SnapshotAusente, carregar_metadados, carregar_snapshot, serie_temporal,
                         valor_referencia)
from radar.exportar import csv_ranking
from radar.perfis import DIMENSOES_ORDEM, PERFIL_PADRAO, PERFIL_PERSONALIZADO, PERFIS
from radar.score import (DIMENSOES, ESCALA_LOG, INFLACAO, PesosZerados, calcular_ranking,
                         candidatos, contribuicoes, normalizar_tabela, pesos_efetivos,
                         ranking_por_perfil)

ORIGEM_PADRAO = "BRA"
SEM_ORIGEM = "NENHUM"  # sentinela: o selectbox não lida bem com None como opção
SERIE_INICIO = 2010
PASSO_PESO = 5

st.set_page_config(page_title="Radar de Expansão Digital LatAm", layout="wide")


@st.cache_data
def carregar():
    df = carregar_snapshot()
    return df, valor_referencia(df), carregar_metadados()


def nome_pais(codigo: str | None) -> str:
    return NOMES[codigo] if codigo else "Nenhum (empresa estrangeira)"


# Barra lateral: perfil e pesos ----------------------------------------------

def _chave_peso(dim: str) -> str:
    return f"peso_{dim}"


def _aplicar_perfil():
    perfil = st.session_state["perfil"]
    if perfil in PERFIS:
        for dim, peso in PERFIS[perfil].items():
            st.session_state[_chave_peso(dim)] = peso


def _marcar_personalizado():
    st.session_state["perfil"] = PERFIL_PERSONALIZADO


def barra_lateral() -> tuple[dict[str, float], str | None, str]:
    if "perfil" not in st.session_state:
        st.session_state["perfil"] = PERFIL_PADRAO
        _aplicar_perfil()
    st.sidebar.header("Sua empresa")
    escolha = st.sidebar.selectbox(
        "País de origem (sai do ranking)", PAISES + [SEM_ORIGEM], index=PAISES.index(ORIGEM_PADRAO),
        format_func=lambda c: nome_pais(None if c == SEM_ORIGEM else c))
    origem = None if escolha == SEM_ORIGEM else escolha
    st.sidebar.selectbox("Perfil de empresa", list(PERFIS) + [PERFIL_PERSONALIZADO], key="perfil",
                         on_change=_aplicar_perfil,
                         help="Pesos prontos propostos pela equipe. Mexer num peso muda para Personalizado.")
    st.sidebar.subheader("Peso de cada dimensão")
    pesos = {
        dim: st.sidebar.slider(dim, 0, 100, step=PASSO_PESO, key=_chave_peso(dim),
                               on_change=_marcar_personalizado)
        for dim in DIMENSOES_ORDEM
    }
    total = sum(pesos.values())
    if total:
        st.sidebar.caption("Peso efetivo: " + " · ".join(
            f"{d} {p / total:.0%}" for d, p in pesos.items()))
    return pesos, origem, st.session_state["perfil"]


# Abas -----------------------------------------------------------------------

def aba_visao_geral(ref, pesos, origem, perfil):
    paises = candidatos(origem)
    try:
        ranking = calcular_ranking(ref, pesos, origem)
    except PesosZerados as erro:
        st.warning(str(erro))
        return
    lider = ranking.index[0]
    st.markdown(f"#### Com o perfil **{perfil}**, o melhor destino é **{NOMES[lider]}** "
                f"(score {ranking['score'].iloc[0]:.1f})".replace(".", ","))
    st.caption(f"{len(paises)} países candidatos · origem: {nome_pais(origem)} · "
               f"dados de {ANO_REFERENCIA} ou até 2 anos antes · {graficos.FONTE}")
    col_mapa, col_rank = st.columns([1.1, 1])
    col_mapa.plotly_chart(graficos.mapa_score(ranking, origem), theme=None)
    col_rank.plotly_chart(graficos.ranking_barras(ranking, ANO_REFERENCIA), theme=None)
    if ranking["aviso"].any():
        for pais, aviso in ranking.loc[ranking["aviso"] != "", "aviso"].items():
            st.caption(f"\\* {NOMES[pais]}: {aviso}.")

    st.subheader("De onde vem o score")
    dims = ranking[DIMENSOES_ORDEM]
    st.plotly_chart(graficos.composicao(ranking, contribuicoes(dims, pesos), pesos_efetivos(dims, pesos)), theme=None)
    st.download_button("Baixar ranking (CSV)", data=csv_ranking(ranking, pesos, perfil, nome_pais(origem)),
                       file_name="radar_ranking.csv", mime="text/csv")


def aba_perfil(df, ref, origem):
    pais = st.selectbox("País", PAISES, index=PAISES.index(origem or ORIGEM_PADRAO), format_func=nome_pais,
                        key="pais_perfil")
    comparados = sorted(set(candidatos(origem)) | {pais})
    if pais == origem:
        st.info(f"{NOMES[pais]} é o país de origem (fora do ranking); aparece aqui para comparação.")
    atrasados = [f"{INDICADORES[c].nome}: {ref.anos.loc[pais, c]}" for c in CODIGOS_API
                 if pd.notna(ref.anos.loc[pais, c]) and ref.anos.loc[pais, c] != ANO_REFERENCIA]
    if atrasados:
        st.caption(f"Dados anteriores a {ANO_REFERENCIA}: " + "; ".join(atrasados))
    normalizada = normalizar_tabela(ref, comparados)
    st.plotly_chart(graficos.perfil_dotplot(normalizada, ref.valores, ref.anos, pais), theme=None)
    st.caption("Pontos cinza: demais países. Losango: mediana dos demais. "
               "Passe o mouse para ver o valor bruto e o ano.")

    st.subheader("Evolução no tempo")
    codigos_serie = [c for c in CODIGOS_API if INDICADORES[c].dimensao]
    codigo = st.selectbox("Indicador", codigos_serie, format_func=lambda c: INDICADORES[c].nome,
                          key="indicador_serie")
    serie = serie_temporal(df, codigo, SERIE_INICIO, ANO_REFERENCIA)
    st.plotly_chart(graficos.series_pais(serie, pais, comparados, codigo), theme=None)


def aba_comparador(ref, pesos, origem):
    try:
        ranking = calcular_ranking(ref, pesos, origem)
    except PesosZerados as erro:
        st.warning(str(erro))
        return
    paises = st.multiselect("Países finalistas (2 a 3)", list(ranking.index), default=list(ranking.index[:3]),
                            max_selections=3, format_func=nome_pais, key="finalistas")
    if len(paises) < 2:
        st.info("Escolha pelo menos 2 países para comparar.")
        return
    st.plotly_chart(graficos.comparador(ranking, paises), theme=None)
    st.caption("Score de cada dimensão (0 a 100). Não depende dos pesos: eles só mudam o score final.")
    st.subheader("Indicadores brutos")
    codigos = [c for cods in DIMENSOES.values() for c in cods]
    tabela = pd.DataFrame({
        NOMES[p]: [f"{graficos.formatar(ref.valores.loc[p, c], c)} · {ref.anos.loc[p, c]}" for c in codigos]
        for p in paises
    }, index=[f"{INDICADORES[c].dimensao} · {INDICADORES[c].nome}" for c in codigos])
    st.dataframe(tabela)


def aba_sensibilidade(ref, origem):
    posicoes = ranking_por_perfil(ref, origem)
    lideres = {perfil: NOMES[posicoes[perfil].idxmin()] for perfil in posicoes.columns}
    mudou = len(set(lideres.values())) > 1
    st.markdown("#### O 1º lugar " + ("**muda** conforme o tipo de empresa" if mudou
                                      else "**se mantém** em todos os perfis"))
    st.caption(" · ".join(f"{perfil}: {lider}" for perfil, lider in lideres.items()))
    st.plotly_chart(graficos.bump_perfis(posicoes, PERFIL_PADRAO), theme=None)
    st.caption(f"Cores: os {graficos.DESTAQUES_TOPO} primeiros do perfil {PERFIL_PADRAO}. "
               "Independe dos sliders: usa os pesos fixos de cada perfil.")
    st.dataframe(pd.DataFrame(PERFIS).T.rename_axis("Perfil"), width="content")


def aba_notas(ref, metadados):
    st.markdown(f"**Fonte:** {metadados['fonte']}, coletado em {metadados['coletado_em']}. "
                f"Ano de referência: {ANO_REFERENCIA}; se faltar, usa-se o último valor até 2 anos antes.")
    linhas = []
    for dim, cods in DIMENSOES.items():
        for c in cods:
            anos = ref.anos[c]
            diferentes = [f"{NOMES[p]} ({a})" for p, a in anos.items() if pd.notna(a) and a != ANO_REFERENCIA]
            codigo = "SP.POP.TOTL × IT.NET.USER.ZS" if c == MERCADO_CONECTADO else c
            linhas.append({"Dimensão": dim, "Indicador": INDICADORES[c].nome, "Código": codigo,
                           "Unidade": INDICADORES[c].unidade, "Transformação": _transformacao(c),
                           f"Fora de {ANO_REFERENCIA}": ", ".join(diferentes) or "-"})
    st.dataframe(pd.DataFrame(linhas), hide_index=True)
    st.markdown("""
**Como o score é calculado**
1. Cada indicador é levado à escala 0–100 entre os países candidatos: `(x − mín) / (máx − mín) × 100`. Se todos forem iguais, todos recebem 50.
2. *Mercado conectado* = população × % de usuários de internet. Ele e os servidores seguros usam `log10` antes da escala, porque variam em ordens de grandeza.
3. Inflação: `log10(1 + máx(inflação, 0))`, invertida (menor é melhor), para que a inflação muito alta da Argentina não comprima os demais países.
4. O score de uma dimensão é a média dos seus indicadores; o score final é a média das dimensões ponderada pelos pesos. Se um país não tiver uma dimensão, o peso dela é redistribuído entre as outras e o país é marcado com \\*.
5. Empates são resolvidos pelo maior mercado conectado.
""")
    st.markdown("**Indicadores avaliados e descartados por falta de cobertura**")
    st.dataframe(pd.DataFrame([{"Código": c, "Indicador": n, "Motivo": m} for c, (n, m) in DESCARTADOS.items()]),
                 hide_index=True)
    st.markdown("""
**Limitações**
- Indicadores são médias nacionais e escondem desigualdades internas.
- Não há dados de regulação, impostos, idioma ou concorrência, decisivos numa expansão real.
- Os pesos dos perfis são uma proposta da equipe, não uma referência da literatura.
- A comparação é descritiva, não causal; servidores seguros refletem também onde a infraestrutura é hospedada.
""")


def _transformacao(codigo: str) -> str:
    if codigo == INFLACAO:
        return "log10(1+x), invertida"
    return "log10" if codigo in ESCALA_LOG else "linear"


def main():
    st.title("Radar de Expansão Digital LatAm")
    st.caption("Para qual país da América Latina sua empresa de tecnologia deve expandir?")
    try:
        df, ref, metadados = carregar()
    except SnapshotAusente as erro:
        st.error(f"{erro}. Rode `python scripts/atualizar_dados.py` para baixar os dados do Banco Mundial.")
        st.stop()
    pesos, origem, perfil = barra_lateral()
    abas = st.tabs(["Visão geral", "Perfil do país", "Comparador", "Sensibilidade", "Notas"])
    with abas[0]:
        aba_visao_geral(ref, pesos, origem, perfil)
    with abas[1]:
        aba_perfil(df, ref, origem)
    with abas[2]:
        aba_comparador(ref, pesos, origem)
    with abas[3]:
        aba_sensibilidade(ref, origem)
    with abas[4]:
        aba_notas(ref, metadados)


main()
