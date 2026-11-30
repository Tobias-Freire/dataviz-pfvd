import json

import pandas as pd
import pytest

from radar.dados import (CODIGOS_API, MERCADO_CONECTADO, PAISES, SnapshotAusente,
                         carregar_snapshot, serie_temporal, valor_referencia)


@pytest.fixture(scope="module")
def snapshot():
    return carregar_snapshot()


def _gravar_snapshot_sintetico(pasta, registros_por_codigo):
    for codigo in CODIGOS_API:
        registros = registros_por_codigo.get(codigo, [
            {"countryiso3code": "BRA", "date": "2024", "value": 1.0}])
        (pasta / f"{codigo}.json").write_text(json.dumps([{"page": 1}, registros]))


def test_snapshot_tem_12_paises_e_10_codigos(snapshot):
    assert sorted(snapshot["pais"].unique()) == PAISES
    assert sorted(snapshot["indicador"].unique()) == sorted(CODIGOS_API)


def test_snapshot_ausente_informa_o_arquivo(tmp_path):
    _gravar_snapshot_sintetico(tmp_path, {})
    (tmp_path / "IT.NET.BBND.P2.json").unlink()
    with pytest.raises(SnapshotAusente, match="IT.NET.BBND.P2.json"):
        carregar_snapshot(tmp_path)


def test_snapshot_corrompido_informa_o_arquivo(tmp_path):
    _gravar_snapshot_sintetico(tmp_path, {})
    (tmp_path / "SP.POP.TOTL.json").write_text("{quebrado")
    with pytest.raises(SnapshotAusente, match="corrompido.*SP.POP.TOTL.json"):
        carregar_snapshot(tmp_path)


def test_snapshot_sem_registros_e_rejeitado(tmp_path):
    _gravar_snapshot_sintetico(tmp_path, {"FP.CPI.TOTL.ZG": []})
    with pytest.raises(SnapshotAusente, match="sem registros"):
        carregar_snapshot(tmp_path)


def test_paraguai_usa_banda_larga_de_2023(snapshot):
    ref = valor_referencia(snapshot, ano_ref=2024)
    assert ref.anos.loc["PRY", "IT.NET.BBND.P2"] == 2023
    assert ref.anos.loc["BRA", "IT.NET.BBND.P2"] == 2024
    assert pd.notna(ref.valores.loc["PRY", "IT.NET.BBND.P2"])


def test_dado_mais_antigo_que_a_janela_fica_vazio():
    df = pd.DataFrame([
        {"pais": "BRA", "ano": 2020, "indicador": "IT.NET.USER.ZS", "valor": 70.0},
        {"pais": "ARG", "ano": 2023, "indicador": "IT.NET.USER.ZS", "valor": 80.0},
    ])
    ref = valor_referencia(df, ano_ref=2024, janela=2)
    assert pd.isna(ref.valores.loc["BRA", "IT.NET.USER.ZS"])
    assert ref.valores.loc["ARG", "IT.NET.USER.ZS"] == 80.0
    assert ref.anos.loc["ARG", "IT.NET.USER.ZS"] == 2023


def test_valor_referencia_prefere_o_ano_mais_recente_da_janela():
    df = pd.DataFrame([
        {"pais": "BRA", "ano": 2022, "indicador": "IT.NET.USER.ZS", "valor": 70.0},
        {"pais": "BRA", "ano": 2024, "indicador": "IT.NET.USER.ZS", "valor": 84.0},
    ])
    assert valor_referencia(df).valores.loc["BRA", "IT.NET.USER.ZS"] == 84.0


def test_mercado_conectado_do_brasil(snapshot):
    ref = valor_referencia(snapshot)
    assert 170e6 <= ref.valores.loc["BRA", MERCADO_CONECTADO] <= 190e6


def test_mercado_conectado_vazio_quando_falta_um_componente():
    df = pd.DataFrame([{"pais": "BRA", "ano": 2024, "indicador": "SP.POP.TOTL", "valor": 1e6}])
    ref = valor_referencia(df)
    assert pd.isna(ref.valores.loc["BRA", MERCADO_CONECTADO])


def test_serie_temporal_tem_anos_nas_linhas_e_paises_nas_colunas(snapshot):
    serie = serie_temporal(snapshot, "IT.NET.USER.ZS", 2010, 2024)
    assert serie.index.min() == 2010 and serie.index.max() == 2024
    assert "BRA" in serie.columns
