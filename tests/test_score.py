import numpy as np
import pandas as pd
import pytest

from radar.dados import MERCADO_CONECTADO, PAISES, Referencia, carregar_snapshot, valor_referencia
from radar.perfis import DIMENSOES_ORDEM, PERFIS
from radar.score import (DIMENSOES, PesosZerados, calcular_ranking, candidatos, contribuicoes,
                         normalizar, normalizar_indicador, ranking_por_perfil, score_dimensoes,
                         score_final, transformar_inflacao)

IGUAIS = {d: 20 for d in DIMENSOES_ORDEM}


@pytest.fixture(scope="module")
def ref():
    return valor_referencia(carregar_snapshot())


def _dims(linhas):
    return pd.DataFrame(linhas, columns=DIMENSOES_ORDEM)


# normalizar ---------------------------------------------------------------

def test_normalizar_fica_entre_0_e_100_com_extremos():
    r = normalizar(pd.Series([3.0, 10.0, 7.0]))
    assert r.min() == 0 and r.max() == 100
    assert r.between(0, 100).all()


def test_normalizar_serie_constante_devolve_50():
    assert (normalizar(pd.Series([4.0, 4.0, 4.0])) == 50).all()


def test_normalizar_preserva_ausentes():
    r = normalizar(pd.Series([1.0, np.nan, 3.0]))
    assert pd.isna(r.iloc[1]) and r.iloc[2] == 100


def test_normalizar_invertido_poe_o_menor_em_100():
    r = normalizar(pd.Series([1.0, 5.0]), inverter=True)
    assert list(r) == [100, 0]


def test_log_aumenta_a_mediana_dos_servidores_seguros(ref):
    serie = ref.valores["IT.NET.SECR.P6"]
    assert normalizar(serie, log=True).median() > normalizar(serie).median()


# inflação -----------------------------------------------------------------

def test_deflacao_recebe_a_melhor_nota_de_risco():
    inflacao = pd.Series([-0.5, 0.0, 4.0, 220.0], index=list("abcd"))
    r = normalizar_indicador(inflacao, "FP.CPI.TOTL.ZG")
    assert r["a"] == 100 and r["b"] == 100 and r["d"] == 0


def test_transformar_inflacao_trata_negativo_como_zero():
    assert transformar_inflacao(pd.Series([-3.0])).iloc[0] == 0


def test_argentina_nao_comprime_os_demais_no_topo(ref):
    risco = normalizar_indicador(ref.valores["FP.CPI.TOTL.ZG"], "FP.CPI.TOTL.ZG")
    assert risco["ARG"] == 0
    assert (risco.drop("ARG") > 95).sum() <= 3


# candidatos e perfis ------------------------------------------------------

def test_candidatos_excluem_o_pais_de_origem():
    assert len(candidatos("BRA")) == 11 and "BRA" not in candidatos("BRA")
    assert candidatos(None) == PAISES


def test_cada_perfil_tem_as_5_dimensoes():
    for pesos in PERFIS.values():
        assert set(pesos) == set(DIMENSOES_ORDEM)


def test_todas_as_dimensoes_tem_indicadores():
    assert all(DIMENSOES[d] for d in DIMENSOES_ORDEM)


# score_dimensoes ----------------------------------------------------------

def test_score_dimensoes_ignora_indicador_ausente():
    norm = pd.DataFrame({c: [50.0] for cods in DIMENSOES.values() for c in cods}, index=["X"])
    norm.loc["X", "IT.NET.BBND.P2"] = np.nan
    norm.loc["X", "IT.NET.SECR.P6"] = 80.0
    norm.loc["X", "IT.CEL.SETS.P2"] = 20.0
    assert score_dimensoes(norm).loc["X", "Infraestrutura"] == 50.0


# score_final --------------------------------------------------------------

def test_pesos_proporcionais_dao_o_mesmo_ranking():
    dims = _dims([[10, 90, 50, 30, 70], [80, 20, 40, 60, 10], [50, 50, 50, 50, 50]])
    desempate = pd.Series(0, index=dims.index)
    pesos = {"Mercado": 1, "Poder de compra": 2, "Infraestrutura": 3, "Ecossistema": 0, "Risco": 4}
    dobro = {k: v * 2 for k, v in pesos.items()}
    a, b = score_final(dims, pesos, desempate), score_final(dims, dobro, desempate)
    assert list(a.index) == list(b.index)
    assert np.allclose(a["score"], b["score"])


def test_pesos_zerados_lancam_erro():
    dims = _dims([[10, 20, 30, 40, 50]])
    with pytest.raises(PesosZerados):
        score_final(dims, {d: 0 for d in DIMENSOES_ORDEM}, pd.Series([0]))


def test_peso_negativo_e_rejeitado():
    dims = _dims([[10, 20, 30, 40, 50]])
    with pytest.raises(ValueError):
        score_final(dims, {**IGUAIS, "Risco": -5}, pd.Series([0]))


def test_dimensao_ausente_redistribui_o_peso_e_gera_aviso():
    dims = _dims([[100, 0, np.nan, 0, 0]])
    tabela = score_final(dims, IGUAIS, pd.Series([0]))
    assert tabela["score"].iloc[0] == pytest.approx(25.0)  # 100 / 4 dimensões presentes
    assert "Infraestrutura" in tabela["aviso"].iloc[0]


def test_sem_aviso_quando_a_dimensao_ausente_tem_peso_zero():
    dims = _dims([[100, 0, np.nan, 0, 0]])
    tabela = score_final(dims, {**IGUAIS, "Infraestrutura": 0}, pd.Series([0]))
    assert tabela["aviso"].iloc[0] == ""


def test_empate_e_resolvido_pelo_mercado_conectado():
    dims = _dims([[50] * 5, [50] * 5]).set_axis(["PEQ", "GRD"])
    tabela = score_final(dims, IGUAIS, pd.Series({"PEQ": 1e6, "GRD": 9e6}))
    assert list(tabela.index) == ["GRD", "PEQ"]
    assert list(tabela["posicao"]) == [1, 2]


def test_contribuicoes_somam_o_score():
    dims = _dims([[10, 90, 50, 30, 70], [80, 20, np.nan, 60, 10]])
    pesos = PERFIS["SaaS B2B"]
    tabela = score_final(dims, pesos, pd.Series([0, 0]))
    soma = contribuicoes(dims, pesos).sum(axis=1)
    assert np.allclose(soma.loc[tabela.index], tabela["score"])


# pipeline com dados reais -------------------------------------------------

def test_ranking_real_tem_11_paises_com_score_valido(ref):
    ranking = calcular_ranking(ref, PERFIS["Equilibrado"], origem="BRA")
    assert len(ranking) == 11 and "BRA" not in ranking.index
    assert ranking["score"].between(0, 100).all()
    assert list(ranking["posicao"]) == list(range(1, 12))


def test_ranking_sem_origem_tem_12_paises(ref):
    assert len(calcular_ranking(ref, PERFIS["Equilibrado"], origem=None)) == 12


def test_ranking_por_perfil_e_permutacao_de_posicoes(ref):
    tabela = ranking_por_perfil(ref, origem="BRA")
    assert list(tabela.columns) == list(PERFIS)
    for perfil in tabela.columns:
        assert sorted(tabela[perfil]) == list(range(1, 12))


def test_referencia_sintetica_sem_mercado_conectado_ainda_ranqueia():
    valores = pd.DataFrame(1.0, index=PAISES, columns=[c for cods in DIMENSOES.values() for c in cods])
    valores[MERCADO_CONECTADO] = np.nan
    ref = Referencia(valores, valores.notna().astype(int) * 2024)
    ranking = calcular_ranking(ref, IGUAIS, origem=None)
    assert len(ranking) == 12
