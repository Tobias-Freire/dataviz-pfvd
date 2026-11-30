"""Exportação do ranking em CSV (spec R21), no formato que o Excel em português abre direto."""
import pandas as pd

from radar.dados import NOMES


def csv_ranking(ranking: pd.DataFrame, pesos: dict[str, float], perfil: str, origem: str) -> bytes:
    tabela = ranking.rename(columns={"posicao": "posição"}).copy()
    tabela.insert(0, "país", [NOMES[p] for p in tabela.index])
    for dim, peso in pesos.items():
        tabela[f"peso {dim}"] = peso
    tabela["perfil"], tabela["origem"] = perfil, origem
    return tabela.round(2).to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig")
