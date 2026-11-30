"""Carregamento do snapshot do Banco Mundial e seleção do valor no ano de referência."""
import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

PASTA_DADOS = Path(__file__).resolve().parent.parent / "dados"
ANO_REFERENCIA = 2024
JANELA_ANOS = 2


@dataclass(frozen=True)
class Indicador:
    nome: str
    unidade: str
    dimensao: str | None  # None = só exibição, fora do score


CODIGOS = {
    "SP.POP.TOTL": Indicador("População", "habitantes", None),
    "IT.NET.USER.ZS": Indicador("Usuários de internet", "% da população", "Mercado"),
    "NY.GDP.PCAP.PP.CD": Indicador("PIB per capita (PPC)", "US$ internacionais", "Poder de compra"),
    "IT.NET.BBND.P2": Indicador("Banda larga fixa", "assinaturas por 100 hab.", "Infraestrutura"),
    "IT.NET.SECR.P6": Indicador("Servidores seguros", "por milhão de hab.", "Infraestrutura"),
    "IT.CEL.SETS.P2": Indicador("Celulares", "assinaturas por 100 hab.", "Infraestrutura"),
    "BX.GSR.CCIS.ZS": Indicador("Exportações de serviços de TIC", "% das exp. de serviços", "Ecossistema"),
    "TX.VAL.TECH.MF.ZS": Indicador("Exportações de alta tecnologia", "% das exp. industriais", "Ecossistema"),
    "FP.CPI.TOTL.ZG": Indicador("Inflação", "% ao ano", "Risco"),
    "NY.GDP.PCAP.CD": Indicador("PIB per capita", "US$ correntes", None),
}
CODIGOS_API = list(CODIGOS)

MERCADO_CONECTADO = "MERCADO_CONECTADO"
INDICADORES = {
    **CODIGOS,
    MERCADO_CONECTADO: Indicador("Mercado conectado", "pessoas online", "Mercado"),
}

# Indicadores avaliados e descartados por falta de cobertura (spec R2).
DESCARTADOS = {
    "GB.XPD.RSDV.GD.ZS": ("Gasto em P&D (% do PIB)", "sem dados para Rep. Dominicana e Equador"),
    "SP.POP.SCIE.RD.P6": ("Pesquisadores em P&D (por milhão)", "sem dados para Brasil, Equador e Peru"),
    "SE.TER.ENRR": ("Matrícula no ensino superior (% bruta)", "sem dados para Bolívia e Paraguai; Peru só até 2017"),
}

NOMES = {"BRA": "Brasil", "ARG": "Argentina", "MEX": "México", "COL": "Colômbia",
         "CHL": "Chile", "PER": "Peru", "URY": "Uruguai", "ECU": "Equador",
         "CRI": "Costa Rica", "PRY": "Paraguai", "BOL": "Bolívia",
         "DOM": "Rep. Dominicana"}
PAISES = sorted(NOMES)


class SnapshotAusente(FileNotFoundError):
    """Um arquivo do snapshot em dados/ não existe ou está ilegível."""


@dataclass(frozen=True)
class Referencia:
    """Valores no ano de referência (país × indicador) e o ano efetivamente usado."""
    valores: pd.DataFrame
    anos: pd.DataFrame


def _ler_json(arquivo: Path):
    if not arquivo.exists():
        raise SnapshotAusente(f"Arquivo ausente: dados/{arquivo.name}")
    try:
        return json.loads(arquivo.read_text())
    except json.JSONDecodeError as erro:
        raise SnapshotAusente(f"Arquivo corrompido: dados/{arquivo.name}") from erro


def carregar_snapshot(pasta: Path = PASTA_DADOS) -> pd.DataFrame:
    """Lê os JSON do Banco Mundial e devolve uma tabela longa (pais, ano, indicador, valor)."""
    linhas = []
    for codigo in CODIGOS_API:
        dados = _ler_json(pasta / f"{codigo}.json")
        if len(dados) < 2 or not dados[1]:
            raise SnapshotAusente(f"Arquivo sem registros: dados/{codigo}.json")
        linhas += [
            {"pais": r["countryiso3code"], "ano": int(r["date"]), "indicador": codigo, "valor": r["value"]}
            for r in dados[1]
            if r["value"] is not None and r["countryiso3code"] in NOMES
        ]
    return pd.DataFrame(linhas, columns=["pais", "ano", "indicador", "valor"])


def carregar_metadados(pasta: Path = PASTA_DADOS) -> dict:
    return _ler_json(pasta / "metadata.json")


def valor_referencia(df: pd.DataFrame, ano_ref: int = ANO_REFERENCIA,
                     janela: int = JANELA_ANOS) -> Referencia:
    """Último valor de cada país/indicador entre ano_ref - janela e ano_ref (spec R3)."""
    recorte = df[df["ano"].between(ano_ref - janela, ano_ref)]
    ultimos = recorte.sort_values("ano").groupby(["pais", "indicador"]).last()
    valores = ultimos["valor"].unstack().reindex(index=PAISES, columns=CODIGOS_API)
    anos = ultimos["ano"].unstack().reindex(index=PAISES, columns=CODIGOS_API).astype("Int64")
    return _com_mercado_conectado(Referencia(valores, anos))


def _com_mercado_conectado(ref: Referencia) -> Referencia:
    """Acrescenta população × % internet (spec R4); o ano é o mais antigo dos dois."""
    valores, anos = ref.valores.copy(), ref.anos.copy()
    valores[MERCADO_CONECTADO] = valores["SP.POP.TOTL"] * valores["IT.NET.USER.ZS"] / 100
    anos[MERCADO_CONECTADO] = anos[["SP.POP.TOTL", "IT.NET.USER.ZS"]].min(axis=1, skipna=False)
    return Referencia(valores, anos)


def serie_temporal(df: pd.DataFrame, indicador: str, inicio: int, fim: int) -> pd.DataFrame:
    """Tabela ano × país de um indicador entre inicio e fim."""
    recorte = df[(df["indicador"] == indicador) & df["ano"].between(inicio, fim)]
    return recorte.pivot(index="ano", columns="pais", values="valor").sort_index()
