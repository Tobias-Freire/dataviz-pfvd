import io

import pandas as pd
import plotly.graph_objects as go
import pytest

from radar import graficos
from radar.dados import (MERCADO_CONECTADO, NOMES, carregar_snapshot, serie_temporal,
                         valor_referencia)
from radar.exportar import csv_ranking
from radar.perfis import DIMENSOES_ORDEM, PERFIS
from radar.score import (DIMENSOES, calcular_ranking, candidatos, contribuicoes, normalizar_tabela,
                         pesos_efetivos, ranking_por_perfil)

PESOS = PERFIS["SaaS B2B"]


@pytest.fixture(scope="module")
def df():
    return carregar_snapshot()


@pytest.fixture(scope="module")
def ref(df):
    return valor_referencia(df)


@pytest.fixture(scope="module")
def ranking(ref):
    return calcular_ranking(ref, PESOS, "BRA")


def test_formatar_usa_padrao_brasileiro():
    assert graficos.formatar(6941.17, "IT.NET.SECR.P6").startswith("6.941 ")
    assert graficos.formatar(84.46, "IT.NET.USER.ZS").startswith("84,5 ")
    assert graficos.formatar(179.1e6, MERCADO_CONECTADO).startswith("179,1 mi")
    assert graficos.formatar(float("nan"), "IT.NET.USER.ZS") == "sem dado"


def test_mapa_tem_11_candidatos_e_a_origem_separada(ranking):
    fig = graficos.mapa_score(ranking, "BRA")
    assert len(fig.data[0].locations) == 11 and "BRA" not in fig.data[0].locations
    assert list(fig.data[1].locations) == ["BRA"]


def test_mapa_sem_origem_tem_um_trace(ref):
    fig = graficos.mapa_score(calcular_ranking(ref, PESOS, None), None)
    assert len(fig.data) == 1 and len(fig.data[0].locations) == 12


def test_ranking_barras_ordenado_e_com_ano_no_tooltip(ranking):
    fig = graficos.ranking_barras(ranking, 2024)
    scores = list(fig.data[0].x)
    assert scores == sorted(scores, reverse=True)
    assert "2024" in fig.data[0].hovertemplate
    assert fig.data[0].marker.color[0] == graficos.AZUL and fig.data[0].marker.color[-1] == graficos.CINZA


def test_ranking_barras_marca_pais_com_aviso(ranking):
    com_aviso = ranking.copy()
    com_aviso.iloc[0, com_aviso.columns.get_loc("aviso")] = "Sem dados de Risco"
    assert graficos.ranking_barras(com_aviso, 2024).data[0].y[0].endswith(" *")


def test_composicao_soma_o_score_final(ranking):
    dims = ranking[DIMENSOES_ORDEM]
    fig = graficos.composicao(ranking, contribuicoes(dims, PESOS), pesos_efetivos(dims, PESOS))
    assert [t.name for t in fig.data] == DIMENSOES_ORDEM
    soma = pd.DataFrame([list(t.x) for t in fig.data]).sum()
    assert soma.round(2).tolist() == ranking["score"].round(2).tolist()


def test_perfil_dotplot_tem_ponto_e_nome_do_pais(ref):
    comparados = candidatos("BRA") + ["BRA"]
    fig = graficos.perfil_dotplot(normalizar_tabela(ref, comparados), ref.valores, ref.anos, "BRA")
    pais = fig.data[-1]
    n_indicadores = sum(len(c) for c in DIMENSOES.values())
    assert len(pais.x) == n_indicadores
    assert "Brasil" in pais.text and "text" in pais.mode
    assert fig.data[-2].name == "Mediana dos demais"


def test_series_pais_tem_pais_mediana_e_cinzas(df):
    serie = serie_temporal(df, "IT.NET.USER.ZS", 2010, 2024)
    comparados = sorted(NOMES)
    fig = graficos.series_pais(serie, "BRA", comparados, "IT.NET.USER.ZS")
    cinzas = [t for t in fig.data if t.line.color == graficos.CINZA]
    assert len(cinzas) == len(comparados) - 1
    assert fig.data[-1].name == "Brasil" and fig.data[-2].name == "Mediana dos demais"


def test_series_servidores_usam_eixo_log(df):
    serie = serie_temporal(df, "IT.NET.SECR.P6", 2010, 2024)
    fig = graficos.series_pais(serie, "BRA", sorted(NOMES), "IT.NET.SECR.P6")
    assert fig.layout.yaxis.type == "log"


def test_comparador_com_3_paises_tem_5_paineis_de_3_barras(ranking):
    fig = graficos.comparador(ranking, list(ranking.index[:3]))
    assert len(fig.data) == 5
    assert all(len(t.y) == 3 for t in fig.data)


def test_bump_tem_um_trace_por_pais_e_destaca_os_3_primeiros(ref):
    posicoes = ranking_por_perfil(ref, "BRA")
    fig = graficos.bump_perfis(posicoes, "Equilibrado")
    assert len(fig.data) == 11
    coloridos = [t for t in fig.data if t.line.color != graficos.CINZA]
    assert len(coloridos) == graficos.DESTAQUES_TOPO


def test_todas_as_figuras_sao_plotly(ref, ranking):
    assert isinstance(graficos.mapa_score(ranking, "BRA"), go.Figure)


def test_csv_ranking_tem_uma_linha_por_pais(ranking):
    conteudo = csv_ranking(ranking, PESOS, "SaaS B2B", "Brasil").decode("utf-8-sig")
    tabela = pd.read_csv(io.StringIO(conteudo), sep=";", decimal=",")
    assert len(tabela) == 11
    assert {"país", "score", "posição", "peso Mercado", "perfil", "origem"} <= set(tabela.columns)
    assert tabela["score"].between(0, 100).all()
