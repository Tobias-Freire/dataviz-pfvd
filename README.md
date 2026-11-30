# Radar de Expansão Digital LatAm

Painel interativo que ajuda uma empresa de tecnologia (startup, SaaS, app) a escolher para qual país da América Latina expandir. Ele compara 12 países em cinco dimensões (mercado, poder de compra, infraestrutura, ecossistema e risco) com dados abertos do Banco Mundial, e calcula um score cujos pesos o usuário ajusta conforme o tipo de empresa.

![Visão geral do painel](apresentacao/capturas/01_visao_geral_equilibrado.jpg)

Projeto Final (PFVD) da disciplina **Visualização de Dados (GDCOC0096)**, UFPB, prof. Gustavo Oliveira. Ele continua o Estudo de Caso (ECVD) *Tecnologia digital na América Latina: onde o Brasil se destaca e onde perde terreno*, transformando em produto o painel que aquele estudo propunha na análise de viabilidade.

## O que o painel mostra

| Aba | Pergunta que responde |
|---|---|
| Visão geral | Qual país é o melhor destino com os pesos escolhidos? (mapa, ranking e composição do score) |
| Perfil do país | Onde um país está acima ou abaixo dos vizinhos, e como evoluiu desde 2010? |
| Comparador | Como 2 ou 3 finalistas se comparam em cada dimensão? |
| Sensibilidade | O 1º lugar muda conforme o tipo de empresa? |
| Notas | De onde vêm os dados, como o score é calculado e quais as limitações |

Na barra lateral escolhe-se o **país de origem** da empresa, que sai do ranking, e um **perfil** (Equilibrado, App de consumo B2C ou SaaS B2B), ou ajustam-se os pesos de cada dimensão livremente.

## Como rodar

Requer Python 3.12.

```bash
git clone <url-do-repositório>
cd dv-pfvd
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py
```

O painel abre em `http://localhost:8501` e funciona sem internet, porque lê os dados da pasta `dados/`.

## Atualizar os dados

```bash
.venv/bin/python scripts/atualizar_dados.py
```

O script baixa os 10 indicadores da API do Banco Mundial (2000–2025) e regrava `dados/`. Ele pode levar alguns minutos, porque a API é lenta. Se um indicador falhar, o arquivo anterior é mantido e a falha aparece na saída e em `dados/metadata.json`.

## Testes

```bash
.venv/bin/pytest -q
```

Cobrem o carregamento e o ano de referência dos dados, o score (normalização, pesos, casos de borda), os gráficos e a interface do painel, esta última pelo `AppTest` do Streamlit.

## Dados e método

- **Fonte:** Banco Mundial, *World Development Indicators*. Ano de referência 2024; se faltar, usa-se o último valor até 2 anos antes, e o painel avisa.
- **Países:** Argentina, Bolívia, Brasil, Chile, Colômbia, Costa Rica, Equador, México, Paraguai, Peru, Rep. Dominicana e Uruguai.
- **Dimensões e indicadores:**
  - **Mercado:** mercado conectado (população × % de usuários de internet) e % de usuários de internet.
  - **Poder de compra:** PIB per capita em PPC.
  - **Infraestrutura:** banda larga fixa, servidores seguros e assinaturas de celular.
  - **Ecossistema:** exportações de serviços de TIC e de alta tecnologia.
  - **Risco:** inflação.
- **Score:**
  - cada indicador vai para a escala 0–100 entre os candidatos (min-max);
  - mercado conectado e servidores seguros passam por `log10`, e a inflação por `log10(1+x)`, invertida;
  - o score de uma dimensão é a média dos seus indicadores, e o score final é a média ponderada das dimensões.
- **Limitações:** são médias nacionais, sem dados de regulação, impostos ou concorrência. Os pesos dos perfis são uma proposta da equipe, e a comparação é descritiva, não causal.

## Estrutura

```
app.py                  painel Streamlit
radar/dados.py          snapshot, ano de referência e mercado conectado
radar/score.py          normalização, dimensões, pesos e ranking
radar/perfis.py         pesos dos perfis prontos
radar/graficos.py       figuras Plotly
radar/exportar.py       CSV do ranking
scripts/atualizar_dados.py
dados/                  JSON do Banco Mundial + metadata.json
tests/                  pytest
apresentacao/           slides e capturas do painel
.sdd/                   especificação, plano e checklist do projeto
```

## Autores

- Tobias Freire Numeriano (Ciência da Computação)
- Everton Emanuel Llarena (Ciência da Computação)
- Kaique Bezerra Santos (Ciência da Computação)
- Lucas Rego Sprakel (Ciência de Dados e Inteligência Artificial)
