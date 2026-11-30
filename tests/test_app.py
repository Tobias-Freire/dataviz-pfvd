"""Testes de interface com o AppTest do Streamlit (roda o painel sem navegador)."""
import json
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from radar.perfis import DIMENSOES_ORDEM, PERFIS

APP = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT_S = 30


@pytest.fixture
def app():
    at = AppTest.from_file(APP, default_timeout=TIMEOUT_S)
    at.run()
    assert not at.exception, at.exception
    return at


def _slider(at, dim):
    return next(s for s in at.sidebar.slider if s.label == dim)


def _graficos(at):
    return at.get("plotly_chart")


def test_abre_com_perfil_equilibrado_e_5_abas(app):
    assert app.sidebar.selectbox[1].value == "Equilibrado"
    assert [t.label for t in app.tabs] == ["Visão geral", "Perfil do país", "Comparador", "Sensibilidade", "Notas"]
    assert [_slider(app, d).value for d in DIMENSOES_ORDEM] == list(PERFIS["Equilibrado"].values())


def test_trocar_perfil_aplica_os_pesos(app):
    app.sidebar.selectbox[1].set_value("SaaS B2B").run()
    assert [_slider(app, d).value for d in DIMENSOES_ORDEM] == list(PERFIS["SaaS B2B"].values())
    assert "SaaS B2B" in app.markdown[0].value


def test_mexer_num_slider_vira_personalizado(app):
    _slider(app, "Risco").set_value(30).run()
    assert app.sidebar.selectbox[1].value == "Personalizado"


def test_pesos_zerados_mostram_aviso_sem_erro(app):
    for dim in DIMENSOES_ORDEM:
        _slider(app, dim).set_value(0)
    app.run()
    assert not app.exception
    assert any("peso maior que zero" in w.value for w in app.warning)


def test_origem_nenhum_tem_12_barras(app):
    app.sidebar.selectbox[0].set_value("NENHUM").run()
    barras = json.loads(_graficos(app)[1].proto.spec)["data"][0]
    assert len(barras["y"]) == 12 and "Brasil" in barras["y"]


def test_snapshot_ausente_mostra_erro_amigavel(tmp_path, monkeypatch):
    import radar.dados as dados
    monkeypatch.setattr(dados, "PASTA_DADOS", tmp_path)
    monkeypatch.setattr(dados.carregar_snapshot, "__defaults__", (tmp_path,))
    st.cache_data.clear()  # senão o snapshot real, já em cache, mascara a falha
    at = AppTest.from_file(APP, default_timeout=TIMEOUT_S)
    at.run()
    st.cache_data.clear()
    assert not at.exception
    assert any("atualizar_dados.py" in e.value for e in at.error)


def test_comparador_pede_pelo_menos_2_paises(app):
    app.multiselect[0].set_value(["URY"]).run()
    assert any("pelo menos 2" in i.value for i in app.info)


def test_perfil_do_paraguai_avisa_dado_de_2023(app):
    app.selectbox(key="pais_perfil").set_value("PRY").run()
    assert any("2023" in c.value for c in app.caption)


def test_notas_listam_os_descartados(app):
    texto = " ".join(str(d.value) for d in app.dataframe)
    assert "SP.POP.SCIE.RD.P6" in texto and "SE.TER.ENRR" in texto
