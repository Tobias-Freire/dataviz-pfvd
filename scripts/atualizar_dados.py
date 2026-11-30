"""Baixa os indicadores do Banco Mundial (WDI) e regrava o snapshot em dados/.

Uso: python scripts/atualizar_dados.py

O painel nunca chama a API: ele lê apenas os JSON gravados aqui (spec R5/R6).
Um arquivo só é substituído quando a nova resposta contém dados, para que uma
falha da API não apague um snapshot bom.
"""
import json
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from radar.dados import CODIGOS_API, PAISES, PASTA_DADOS  # noqa: E402

URL = ("https://api.worldbank.org/v2/country/{paises}/indicator/{codigo}"
       "?format=json&date={inicio}:{fim}&per_page=2000")
ANO_INICIO, ANO_FIM = 2000, 2025
TENTATIVAS = 3
TIMEOUT_S = 120


def baixar(codigo: str) -> list:
    url = URL.format(paises=";".join(PAISES), codigo=codigo, inicio=ANO_INICIO, fim=ANO_FIM)
    ultimo_erro = None
    for tentativa in range(1, TENTATIVAS + 1):
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT_S) as resp:
                return json.load(resp)
        except Exception as erro:  # rede, timeout ou JSON inválido: tenta de novo
            ultimo_erro = erro
            time.sleep(2 * tentativa)
    raise RuntimeError(f"{codigo}: falhou após {TENTATIVAS} tentativas ({ultimo_erro})")


def resposta_valida(dados) -> bool:
    return isinstance(dados, list) and len(dados) == 2 and bool(dados[1])


def gravar_atomico(destino: Path, dados: list) -> None:
    temporario = destino.with_suffix(".tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False))
    temporario.replace(destino)


def main() -> int:
    PASTA_DADOS.mkdir(exist_ok=True)
    falhas = []
    for codigo in CODIGOS_API:
        try:
            dados = baixar(codigo)
        except RuntimeError as erro:
            falhas.append(str(erro))
            continue
        if not resposta_valida(dados):
            falhas.append(f"{codigo}: resposta sem dados; arquivo anterior mantido")
            continue
        gravar_atomico(PASTA_DADOS / f"{codigo}.json", dados)
        print(f"ok  {codigo}: {len(dados[1])} registros")

    metadados = {"coletado_em": date.today().isoformat(), "fonte": "Banco Mundial (WDI)",
                 "anos": [ANO_INICIO, ANO_FIM], "falhas": falhas}
    gravar_atomico(PASTA_DADOS / "metadata.json", metadados)
    for falha in falhas:
        print(f"ERRO {falha}", file=sys.stderr)
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
