"""Cálculo do score de atratividade (spec R7-R13). Sem dependência de Streamlit ou Plotly."""
import numpy as np
import pandas as pd

from radar.dados import (INDICADORES, MERCADO_CONECTADO, PAISES, Referencia)
from radar.perfis import DIMENSOES_ORDEM, PERFIS

ESCALA_MAX = 100.0
VALOR_EMPATE = 50.0  # quando todos os candidatos têm o mesmo valor (min = max)

# Indicadores do score, agrupados por dimensão, na ordem de exibição.
DIMENSOES = {
    dim: [cod for cod, ind in INDICADORES.items() if ind.dimensao == dim]
    for dim in DIMENSOES_ORDEM
}
ESCALA_LOG = {MERCADO_CONECTADO, "IT.NET.SECR.P6"}  # distribuições muito assimétricas (R7)
INFLACAO = "FP.CPI.TOTL.ZG"


class PesosZerados(ValueError):
    """Nenhuma dimensão recebeu peso maior que zero."""


def candidatos(origem: str | None) -> list[str]:
    """Países candidatos: todos, exceto o país de origem da empresa (R13)."""
    return [p for p in PAISES if p != origem]


def transformar_inflacao(serie: pd.Series) -> pd.Series:
    """log10(1 + inflação), com deflação tratada como 0 (R8)."""
    return np.log10(1 + serie.clip(lower=0))


def normalizar(serie: pd.Series, log: bool = False, inverter: bool = False) -> pd.Series:
    """Min-max para 0-100 entre os valores presentes; 100 é o melhor (R7)."""
    valores = np.log10(serie) if log else serie
    minimo, maximo = valores.min(), valores.max()
    if pd.isna(minimo):
        return valores
    if maximo == minimo:
        return valores.where(valores.isna(), VALOR_EMPATE)
    escala = (valores - minimo) / (maximo - minimo) * ESCALA_MAX
    return ESCALA_MAX - escala if inverter else escala


def normalizar_indicador(serie: pd.Series, codigo: str) -> pd.Series:
    if codigo == INFLACAO:
        return normalizar(transformar_inflacao(serie), inverter=True)
    return normalizar(serie, log=codigo in ESCALA_LOG)


def normalizar_tabela(ref: Referencia, paises: list[str]) -> pd.DataFrame:
    """Indicadores do score normalizados entre os países candidatos (país × indicador)."""
    codigos = [c for cods in DIMENSOES.values() for c in cods]
    valores = ref.valores.loc[paises, codigos]
    return pd.DataFrame({c: normalizar_indicador(valores[c], c) for c in codigos})


def score_dimensoes(normalizada: pd.DataFrame) -> pd.DataFrame:
    """Média dos indicadores presentes em cada dimensão (país × dimensão)."""
    return pd.DataFrame({dim: normalizada[cods].mean(axis=1) for dim, cods in DIMENSOES.items()})


def pesos_efetivos(dims: pd.DataFrame, pesos: dict[str, float]) -> pd.DataFrame:
    """Pesos renormalizados por país; dimensão sem dados tem o peso redistribuído (R9, R12)."""
    if any(p < 0 for p in pesos.values()):
        raise ValueError("Pesos não podem ser negativos")
    if sum(pesos.values()) <= 0:
        raise PesosZerados("Defina peso maior que zero em pelo menos uma dimensão")
    brutos = pd.DataFrame({d: dims[d].notna() * pesos.get(d, 0) for d in dims.columns}).astype(float)
    total = brutos.sum(axis=1)
    return brutos.div(total.where(total > 0), axis=0)


def contribuicoes(dims: pd.DataFrame, pesos: dict[str, float]) -> pd.DataFrame:
    """Parcela de cada dimensão no score final (país × dimensão); a soma da linha é o score."""
    return pesos_efetivos(dims, pesos) * dims.fillna(0)


def _avisos(dims: pd.DataFrame, pesos: dict[str, float]) -> pd.Series:
    def aviso(linha):
        faltantes = [d for d in dims.columns if pd.isna(linha[d]) and pesos.get(d, 0) > 0]
        return f"Sem dados de {', '.join(faltantes)}; peso redistribuído" if faltantes else ""
    return dims.apply(aviso, axis=1)


def score_final(dims: pd.DataFrame, pesos: dict[str, float], desempate: pd.Series) -> pd.DataFrame:
    """Ranking com scores por dimensão, score final, posição e aviso (R9, R12).

    Empates são resolvidos pelo maior valor de `desempate` (mercado conectado).
    """
    tabela = dims.copy()
    tabela["score"] = contribuicoes(dims, pesos).sum(axis=1, min_count=1)
    tabela["aviso"] = _avisos(dims, pesos)
    tabela["_desempate"] = desempate.reindex(tabela.index)
    tabela = tabela.sort_values(["score", "_desempate"], ascending=False, na_position="last")
    tabela["posicao"] = range(1, len(tabela) + 1)
    return tabela.drop(columns="_desempate")


def calcular_ranking(ref: Referencia, pesos: dict[str, float], origem: str | None) -> pd.DataFrame:
    """Pipeline completo: candidatos -> normalização -> dimensões -> ranking."""
    paises = candidatos(origem)
    dims = score_dimensoes(normalizar_tabela(ref, paises))
    return score_final(dims, pesos, ref.valores[MERCADO_CONECTADO])


def ranking_por_perfil(ref: Referencia, origem: str | None) -> pd.DataFrame:
    """Posição de cada país em cada perfil pronto (país × perfil), para a Sensibilidade (R18)."""
    return pd.DataFrame({
        nome: calcular_ranking(ref, pesos, origem)["posicao"] for nome, pesos in PERFIS.items()
    })
