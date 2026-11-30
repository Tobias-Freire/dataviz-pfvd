"""Figuras Plotly do painel. Cada função recebe dados prontos e devolve um go.Figure."""
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from radar.dados import INDICADORES, MERCADO_CONECTADO, NOMES
from radar.perfis import DIMENSOES_ORDEM
from radar.score import DIMENSOES, ESCALA_LOG

# Paleta herdada do ECVD: um destaque cromático, referência em laranja, resto em cinza.
AZUL, LARANJA, CINZA, CINZA_ESC = "#1E8FFF", "#FF9E1E", "#B8BEC6", "#4A5560"
# Okabe-Ito: categórica segura para daltonismo (dimensões e países comparados).
CATEGORICAS = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9"]
COR_DIMENSAO = dict(zip(DIMENSOES_ORDEM, CATEGORICAS))
DESTAQUES_TOPO = 3
FONTE = "Fonte: Banco Mundial (WDI); elaboração dos autores."


MARGEM_ROTULOS = 130  # px à esquerda para nomes de países/indicadores no eixo y


def _layout_base(fig: go.Figure, altura: int, margem_esq: int = MARGEM_ROTULOS) -> go.Figure:
    fig.update_layout(
        height=altura, separators=",.", margin=dict(l=margem_esq, r=10, t=40, b=40),
        font=dict(size=13, color=CINZA_ESC), plot_bgcolor="white", paper_bgcolor="white",
        hoverlabel=dict(bgcolor="white"), legend=dict(traceorder="normal"),
    )
    return fig


def formatar(valor: float, codigo: str) -> str:
    """Número no padrão brasileiro, com a unidade do indicador."""
    if pd.isna(valor):
        return "sem dado"
    if codigo in (MERCADO_CONECTADO, "SP.POP.TOTL"):
        texto = f"{valor / 1e6:,.1f} mi"
    elif abs(valor) >= 1000:
        texto = f"{valor:,.0f}"
    else:
        texto = f"{valor:,.1f}"
    texto = texto.replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{texto} ({INDICADORES[codigo].unidade})"


# Visão geral ---------------------------------------------------------------

def mapa_score(ranking: pd.DataFrame, origem: str | None) -> go.Figure:
    """Coroplético do score final; o país de origem aparece em cinza, fora da escala (R14)."""
    fig = go.Figure(go.Choropleth(
        locations=ranking.index, z=ranking["score"], locationmode="ISO-3",
        colorscale="Blues", zmin=0, zmax=100, marker_line_color="white",
        colorbar=dict(title="Score", thickness=12, len=0.6),
        customdata=list(zip([NOMES[p] for p in ranking.index], ranking["posicao"])),
        hovertemplate="<b>%{customdata[0]}</b><br>Score: %{z:.1f}<br>Posição: %{customdata[1]}º<extra></extra>",
        name="Score",
    ))
    if origem:
        fig.add_trace(go.Choropleth(
            locations=[origem], z=[0], locationmode="ISO-3", showscale=False,
            colorscale=[[0, CINZA], [1, CINZA]], marker_line_color="white",
            hovertemplate=f"<b>{NOMES[origem]}</b><br>País de origem (fora do ranking)<extra></extra>",
            name="Origem",
        ))
    fig.update_geos(lonaxis_range=[-118, -32], lataxis_range=[-56, 33], visible=False,
                    showcountries=True, countrycolor="white", showland=True, landcolor="#EEF0F2",
                    projection_type="mercator")
    return _layout_base(fig, 520, margem_esq=10)


def ranking_barras(ranking: pd.DataFrame, ano_ref: int) -> go.Figure:
    """Barras horizontais ordenadas; os 3 primeiros em destaque (R14, R20)."""
    nomes = [NOMES[p] + (" *" if aviso else "") for p, aviso in zip(ranking.index, ranking["aviso"])]
    cores = [AZUL if pos <= DESTAQUES_TOPO else CINZA for pos in ranking["posicao"]]
    fig = go.Figure(go.Bar(
        x=ranking["score"], y=nomes, orientation="h", marker_color=cores,
        text=[f"{s:.1f}".replace(".", ",") for s in ranking["score"]], textposition="outside",
        customdata=ranking["posicao"],
        hovertemplate=("<b>%{y}</b><br>Score: %{x:.1f} de 100<br>Posição: %{customdata}º"
                       f"<br>Dados de {ano_ref} (ou até 2 anos antes)<extra></extra>"),
    ))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(range=[0, 108], showgrid=False, title="Score (0 a 100)")
    return _layout_base(fig, 520)


def composicao(ranking: pd.DataFrame, contribs: pd.DataFrame, pesos_ef: pd.DataFrame) -> go.Figure:
    """Barras empilhadas: quanto cada dimensão soma ao score de cada país (R15)."""
    ordem = ranking.index
    nomes = [NOMES[p] for p in ordem]
    fig = go.Figure()
    for dim in DIMENSOES_ORDEM:
        fig.add_trace(go.Bar(
            x=contribs.loc[ordem, dim], y=nomes, orientation="h", name=dim,
            marker_color=COR_DIMENSAO[dim],
            customdata=list(zip(ranking.loc[ordem, dim], pesos_ef.loc[ordem, dim] * 100)),
            hovertemplate=(f"<b>%{{y}}</b> · {dim}<br>Score da dimensão: %{{customdata[0]:.1f}}"
                           "<br>Peso: %{customdata[1]:.0f}%<br>Contribuição: %{x:.1f} pontos<extra></extra>"),
        ))
    fig.update_layout(barmode="stack", legend=dict(orientation="h", y=1.08, x=0))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(range=[0, 100], title="Pontos no score final", showgrid=False)
    return _layout_base(fig, 480)


# Perfil do país ------------------------------------------------------------

def _rotulo_indicador(codigo: str) -> str:
    return f"{INDICADORES[codigo].dimensao} · {INDICADORES[codigo].nome}"


def perfil_dotplot(normalizada: pd.DataFrame, valores: pd.DataFrame, anos: pd.DataFrame,
                   pais: str) -> go.Figure:
    """País vs. mediana dos demais e a distribuição da região, por indicador normalizado (R16)."""
    codigos = [c for cods in DIMENSOES.values() for c in cods]
    rotulos = [_rotulo_indicador(c) for c in codigos]
    demais = normalizada.drop(index=pais)
    # Um ponto cinza por país vizinho: mostra a distribuição (o intervalo min-max é sempre 0-100).
    pontos = demais[codigos].stack().rename("x").reset_index()
    pontos.columns = ["pais", "codigo", "x"]
    fig = go.Figure(go.Scatter(
        x=pontos["x"], y=[_rotulo_indicador(c) for c in pontos["codigo"]], mode="markers",
        marker=dict(size=9, color=CINZA, line=dict(color="white", width=1)), name="Demais países",
        customdata=[NOMES[p] for p in pontos["pais"]],
        hovertemplate="%{customdata}: %{x:.1f}<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=demais[codigos].median(), y=rotulos, mode="markers", name="Mediana dos demais",
        marker=dict(symbol="diamond", size=11, color=LARANJA),
        hovertemplate="Mediana dos demais: %{x:.1f}<extra></extra>"))
    hover = [f"{formatar(valores.loc[pais, c], c)}<br>Ano: {anos.loc[pais, c]}" for c in codigos]
    textos = [NOMES[pais]] + [""] * (len(codigos) - 1)
    fig.add_trace(go.Scatter(
        x=normalizada.loc[pais, codigos], y=rotulos, mode="markers+text", name=NOMES[pais],
        text=textos, textposition="top center", textfont=dict(color=AZUL, size=13),
        marker=dict(size=14, color=AZUL), customdata=hover,
        hovertemplate=f"<b>{NOMES[pais]}</b><br>%{{customdata}}<br>Normalizado: %{{x:.1f}}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(range=[-3, 103], title="Posição na região (0 = pior, 100 = melhor)", showgrid=True,
                     gridcolor="#EEF0F2")
    fig.update_layout(legend=dict(orientation="h", y=1.08, x=0))
    return _layout_base(fig, 520, margem_esq=290)


def series_pais(serie: pd.DataFrame, pais: str, comparados: list[str], codigo: str) -> go.Figure:
    """Evolução do país contra a mediana dos demais, demais em cinza (padrão do ECVD) (R16)."""
    outros = [p for p in comparados if p != pais and p in serie.columns]
    fig = go.Figure()
    for p in outros:
        fig.add_trace(go.Scatter(
            x=serie.index, y=serie[p], mode="lines", line=dict(color=CINZA, width=1),
            name=NOMES[p], showlegend=False,
            hovertemplate=f"{NOMES[p]} %{{x}}: %{{y:,.1f}}<extra></extra>"))
    mediana = serie[outros].median(axis=1)
    fig.add_trace(go.Scatter(
        x=serie.index, y=mediana, mode="lines", line=dict(color=LARANJA, width=2.5, dash="dash"),
        name="Mediana dos demais", hovertemplate="Mediana %{x}: %{y:,.1f}<extra></extra>"))
    fig.add_trace(go.Scatter(
        x=serie.index, y=serie.get(pais), mode="lines", line=dict(color=AZUL, width=3.5),
        name=NOMES[pais], hovertemplate=f"<b>{NOMES[pais]}</b> %{{x}}: %{{y:,.1f}}<extra></extra>"))
    ultimo = serie[pais].dropna() if pais in serie.columns else pd.Series(dtype=float)
    if not ultimo.empty:
        fig.add_annotation(x=ultimo.index[-1], y=ultimo.iloc[-1], text=f"<b>{NOMES[pais]}</b>",
                           xanchor="left", xshift=6, showarrow=False, font=dict(color=AZUL))
    fig.update_yaxes(title=INDICADORES[codigo].unidade, showgrid=True, gridcolor="#EEF0F2",
                     type="log" if codigo in ESCALA_LOG else "linear")
    fig.update_xaxes(showgrid=False, dtick=2)
    fig.update_layout(legend=dict(orientation="h", y=1.1, x=0))
    return _layout_base(fig, 420, margem_esq=60)


# Comparador ----------------------------------------------------------------

def comparador(ranking: pd.DataFrame, paises: list[str]) -> go.Figure:
    """Small multiples: um painel por dimensão, uma barra por país escolhido (R17)."""
    fig = make_subplots(rows=1, cols=len(DIMENSOES_ORDEM), shared_yaxes=True,
                        subplot_titles=DIMENSOES_ORDEM, horizontal_spacing=0.03)
    nomes = [NOMES[p] for p in paises]
    cores = CATEGORICAS[:len(paises)]
    for col, dim in enumerate(DIMENSOES_ORDEM, start=1):
        valores = ranking.loc[paises, dim]
        fig.add_trace(go.Bar(
            x=valores, y=nomes, orientation="h", marker_color=cores, showlegend=False,
            text=[f"{v:.0f}" for v in valores], textposition="outside",
            hovertemplate=f"<b>%{{y}}</b><br>{dim}: %{{x:.1f}}<extra></extra>"), row=1, col=col)
        fig.update_xaxes(range=[0, 120], showticklabels=False, showgrid=False, row=1, col=col)
    fig.update_yaxes(autorange="reversed")
    return _layout_base(fig, 120 + 60 * len(paises))


# Sensibilidade -------------------------------------------------------------

def bump_perfis(posicoes: pd.DataFrame, referencia: str) -> go.Figure:
    """Posição de cada país em cada perfil; os 3 primeiros do perfil de referência em destaque (R18)."""
    perfis = list(posicoes.columns)
    ordem = posicoes.sort_values(referencia).index
    destaque = dict(zip(ordem[:DESTAQUES_TOPO], CATEGORICAS))
    fig = go.Figure()
    for pais in reversed(ordem):  # destaques desenhados por último, por cima
        cor = destaque.get(pais, CINZA)
        largura = 4 if pais in destaque else 1.5
        fig.add_trace(go.Scatter(
            x=perfis, y=posicoes.loc[pais], mode="lines+markers", name=NOMES[pais],
            line=dict(color=cor, width=largura), marker=dict(size=10 if pais in destaque else 6, color=cor),
            showlegend=False, hovertemplate=f"<b>{NOMES[pais]}</b><br>%{{x}}: %{{y}}º<extra></extra>"))
        fig.add_annotation(x=perfis[-1], y=posicoes.loc[pais, perfis[-1]], text=NOMES[pais],
                           xanchor="left", xshift=10, showarrow=False,
                           font=dict(color=cor if pais in destaque else CINZA_ESC,
                                     size=13 if pais in destaque else 11))
    fig.update_yaxes(autorange="reversed", dtick=1, title="Posição no ranking", showgrid=True,
                     gridcolor="#EEF0F2")
    fig.update_xaxes(showgrid=False)
    _layout_base(fig, 520, margem_esq=60)
    fig.update_layout(margin=dict(r=140))  # espaço para os nomes à direita
    return fig
