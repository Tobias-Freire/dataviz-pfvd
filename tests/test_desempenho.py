import time

from radar.dados import carregar_snapshot, valor_referencia
from radar.perfis import PERFIS
from radar.score import calcular_ranking, ranking_por_perfil

LIMITE_S = 0.5  # spec, seção 9: recálculo após mexer num slider


def test_recalculo_dos_3_perfis_cabe_no_limite():
    ref = valor_referencia(carregar_snapshot())
    inicio = time.perf_counter()
    for pesos in PERFIS.values():
        calcular_ranking(ref, pesos, "BRA")
    ranking_por_perfil(ref, "BRA")
    assert time.perf_counter() - inicio < LIMITE_S
