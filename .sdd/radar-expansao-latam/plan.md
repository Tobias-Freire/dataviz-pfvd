# Plano: Radar de Expansão Digital LatAm

Este plano divide a [spec](spec.md) em 8 partes. Cada parte só depende das anteriores. A ordem é: base (ambiente e dados), cálculo do score, telas do painel e, por último, README e slides.

**Prazo:** Tobias conclui todas as partes em 29/11/2026. A equipe refina e ensaia em 30/11, e a apresentação é em 01/12/2026. Se o tempo apertar, o que dá para cortar está na seção "Plano de corte"; os requisitos obrigatórios não entram nesse corte.

| Parte | Nome | Entrega | Requisitos |
|---|---|---|---|
| 1 | Ambiente e repositório | `venv`, dependências, estrutura de pastas, git | R24 (parcial), NFR reprodutibilidade |
| 2 | Dados | Snapshot JSON, script de atualização, carregamento e ano de referência | R1–R6 |
| 3 | Score | Normalização, dimensões, pesos, perfis, país de origem | R7–R13 |
| 4 | Painel: Visão geral | Barra lateral, mapa, ranking, composição, CSV, erros | R11, R13–R15, R20, R21 |
| 5 | Painel: Perfil e Comparador | Dot plot com séries temporais e small multiples | R16, R17, R20 |
| 6 | Painel: Sensibilidade e Notas | Bump chart entre perfis e notas metodológicas | R2, R18, R19 |
| 7 | README e publicação | README completo, testes de desempenho, push no GitHub | R24, NFRs |
| 8 | Apresentação | Slides com a estrutura mínima, capturas e roteiro por apresentador | R22, R23 |

---

## Parte 1: Ambiente e repositório

- **Objetivo:** deixar um projeto que roda do zero em qualquer máquina com Python 3.12.
- **Cobre:** R24 (parcial), NFR de reprodutibilidade.
- **Depende de:** nenhuma.
- **Arquivos e componentes:** `requirements.txt`, `.gitignore`, `radar/__init__.py`, `scripts/`, `tests/`, `dados/`, `apresentacao/`, `README.md` (esqueleto), `app.py` (placeholder).
- **Abordagem:**
  - Criar o `.venv` com `python3 -m venv .venv`.
  - Fixar as versões de `pandas`, `streamlit`, `plotly`, `requests` e `pytest` no `requirements.txt`, usando as que o `pip install` resolver hoje.
  - Rodar `git init`. O `.gitignore` deve cobrir `.venv/`, `__pycache__/` e `HANDOFF.md`; `.sdd/` fica versionado, porque documenta o processo.
  - O `app.py` inicial só mostra o título, para validar que o Streamlit sobe.
- **Testes:** nenhum de lógica. Um `tests/test_smoke.py` que importa `radar` garante que o pytest está configurado.
- **Verificação:** `.venv/bin/pytest -q` passa, e `.venv/bin/streamlit run app.py --server.headless true` sobe sem erro.
- **Riscos:**
  - Sem rede para o `pip install`. Detecta-se quando o comando falha; a alternativa é tentar de novo mais tarde, porque não há outro caminho.

## Parte 2: Dados

- **Objetivo:** ter um snapshot local dos 10 indicadores e uma função que devolve, por país e indicador, o valor no ano de referência e o ano efetivamente usado.
- **Cobre:** R1, R2, R3, R4, R5, R6.
- **Depende de:** Parte 1.
- **Arquivos e componentes:** `scripts/atualizar_dados.py`, `dados/*.json`, `dados/metadata.json`, `radar/dados.py`, `tests/test_dados.py`.
- **Abordagem:**
  - **`scripts/atualizar_dados.py`:**
    - Para cada código de R1, baixar 2000–2025 dos 12 países, com timeout e 3 tentativas.
    - Gravar primeiro num arquivo temporário e só trocar o definitivo se a resposta tiver dados, para não sobrescrever o arquivo bom com um vazio (fluxo de erro da seção 6).
    - Gravar `metadata.json` com a data da coleta.
    - Os JSON já baixados nesta conversa podem servir de ponto de partida, mas só cobrem 2015–2025. As séries temporais de R16 precisam de 2010–2024, então é preciso baixar de novo a partir de 2000.
  - **`radar/dados.py`:**
    - `CODIGOS` com dimensão, nome em português e unidade de cada indicador; `PAISES` com os 12 países e `NOMES` (reaproveitado do ECVD).
    - `carregar_snapshot(pasta) -> DataFrame longo (pais, ano, indicador, valor)`. Se faltar um arquivo, lança `SnapshotAusente` com o nome do arquivo.
    - `valor_referencia(df, ano_ref=2024, janela=2) -> DataFrame (pais × indicador)` com as colunas `valor` e `ano_efetivo`.
    - `mercado_conectado(tabela)`: população × internet / 100, acrescentado como indicador derivado `MERCADO_CONECTADO`.
- **Testes (unitários):**
  - `carregar_snapshot` devolve 12 países e os 10 códigos de R1.
  - `carregar_snapshot` lança `SnapshotAusente` com o nome do arquivo quando um JSON falta.
  - `valor_referencia` usa 2023 para PRY em banda larga e marca `ano_efetivo=2023`.
  - `valor_referencia` deixa o valor vazio quando o último dado é mais antigo que a janela (fixture sintética).
  - `mercado_conectado` do Brasil fica entre 170 e 190 milhões.
- **Verificação:**
  - `.venv/bin/python scripts/atualizar_dados.py` termina e cria os 10 JSON e o `metadata.json`.
  - `.venv/bin/pytest tests/test_dados.py -q` passa.
- **Riscos:**
  - A API é lenta (mais de 3 minutos para 13 indicadores). Rodar o script em segundo plano. Se ele falhar, usar os JSON já baixados e aceitar séries a partir de 2015, ajustando o eixo de R16.

## Parte 3: Score

- **Objetivo:** calcular os scores por dimensão e o score final de cada país para qualquer conjunto de pesos.
- **Cobre:** R7, R8, R9, R10, R11 (lógica), R12, R13, casos de borda.
- **Depende de:** Parte 2.
- **Arquivos e componentes:** `radar/score.py`, `radar/perfis.py`, `tests/test_score.py`.
- **Abordagem:**
  - `DIMENSOES`: mapa dimensão → indicadores. Mercado = mercado conectado + internet %; Poder de compra = PIB per capita PPC; Infraestrutura = banda larga + servidores + celular; Ecossistema = serviços de TIC + alta tecnologia; Risco = inflação.
  - `normalizar(serie, log=False, inverter=False) -> Series 0–100`. Quando min = max, devolve 50.
  - `transformar_inflacao(serie)` = `log10(1 + max(x, 0))`, com inversão depois.
  - `score_dimensoes(tabela, candidatos) -> DataFrame pais × dimensão`. A média ignora os indicadores ausentes.
  - `score_final(dims, pesos) -> DataFrame` com o score, a posição e uma coluna `aviso`. Os pesos são renormalizados; se uma dimensão faltar para um país, o peso dela é redistribuído só para aquele país. Desempate pelo mercado conectado. Se todos os pesos forem 0, lança `PesosZerados`.
  - `candidatos(origem)` exclui o país de origem; com `None`, mantém os 12.
  - `perfis.py`: `PERFIS = {"Equilibrado": {...}, "App de consumo (B2C)": {...}, "SaaS B2B": {...}}` com os pesos de R10.
  - Nenhum import de Streamlit ou Plotly neste módulo.
- **Testes (unitários):**
  - `normalizar` devolve valores em [0, 100], com o máximo em 100 e o mínimo em 0.
  - `normalizar` devolve 50 para todos quando a série é constante.
  - `normalizar(log=True)` dá a servidores seguros uma distribuição menos concentrada que a escala linear (a mediana normalizada sobe).
  - A inflação negativa (CRI) recebe 100 no risco, e a ARG (≈ 220%) não leva mais de 3 países acima de 95.
  - `score_final` com pesos que não somam 100 dá o mesmo ranking que os pesos equivalentes normalizados.
  - `score_final` com todos os pesos em 0 lança `PesosZerados`.
  - Um país sem uma dimensão inteira tem o peso redistribuído e recebe um `aviso`.
  - O empate é resolvido pelo mercado conectado.
  - `candidatos("BRA")` tem 11 países; `candidatos(None)` tem 12.
  - Cada perfil de `PERFIS` tem as 5 dimensões.
- **Verificação:**
  - `.venv/bin/pytest tests/test_score.py -q` passa.
  - `.venv/bin/python -c "from radar import ...; print(ranking)"` imprime 11 países ordenados, com scores entre 0 e 100.
- **Riscos:**
  - Um ranking estranho, por exemplo a Bolívia em 1º, revela um erro de sinal ou de log. Conferir a ordem com o mapa de calor do ECVD (Uruguai, Brasil e Chile no topo, embora a métrica seja diferente).

## Parte 4: Painel: Visão geral

- **Objetivo:** ter a primeira tela utilizável: barra lateral de controle, mapa, ranking, composição do score e download.
- **Cobre:** R11, R13, R14, R15, R20, R21; fluxos de erro (pesos zerados, snapshot ausente).
- **Depende de:** Parte 3.
- **Arquivos e componentes:** `app.py`, `radar/graficos.py`, `tests/test_graficos.py`.
- **Abordagem:**
  - **Barra lateral:** seletor de perfil, 5 sliders de 0 a 100 em passos de 5 e seletor de país de origem (padrão Brasil, com a opção "Nenhum"). Mexer num slider troca o perfil para "Personalizado", controlado por `st.session_state`.
  - **Abas** com `st.tabs`: Visão geral | Perfil do país | Comparador | Sensibilidade | Notas. As abas das partes seguintes começam com "Em construção".
  - **`graficos.py`** com cada função devolvendo um `go.Figure`:
    - `mapa_score(df)`: `px.choropleth` com `locationmode="ISO-3"`, escala sequencial de uma só cor e foco geográfico na América Latina.
    - `ranking_barras(df)`: barras horizontais ordenadas, com o valor escrito em cada barra.
    - `composicao(df, pesos)`: barras empilhadas de peso × score por dimensão.
  - **Tooltips** com o valor bruto, o normalizado e o ano (R20). Números no formato brasileiro (`separators=",."` no layout do Plotly).
  - **Botões e erros:**
    - `st.download_button` com o CSV do ranking.
    - `PesosZerados` mostra `st.warning` e esconde os gráficos.
    - `SnapshotAusente` mostra `st.error` com o comando `scripts/atualizar_dados.py`.
  - **Cache:** `st.cache_data` no carregamento.
- **Testes (unitários):**
  - `mapa_score` devolve uma figura com 11 locais quando a origem é BRA.
  - `ranking_barras` ordena do maior score para o menor.
  - `composicao` tem um trace por dimensão, e a soma das barras de cada país é igual ao score final (tolerância 0,01).
  - O hovertemplate do ranking contém o ano.
- **Verificação (manual, com `streamlit run app.py`):**
  - Trocar o perfil para "SaaS B2B" muda o ranking.
  - Zerar os 5 sliders mostra o aviso, sem gráfico quebrado.
  - Origem = "Nenhum" deixa 12 barras.
  - O CSV baixado abre com 11 linhas.
  - Renomear temporariamente um JSON de `dados/` mostra a mensagem de erro, sem stack trace.
- **Riscos:**
  - A troca automática do perfil para "Personalizado" com `session_state` pode entrar em loop de rerun. Usar `on_change` nos sliders e não comparar valores a cada rerun.
  - O mapa pode mostrar o mundo inteiro. Fixar `geo.lonaxis` e `geo.lataxis`, ou usar `fitbounds="locations"`.

## Parte 5: Painel: Perfil do país e Comparador

- **Objetivo:** explicar por que um país está onde está e comparar os finalistas.
- **Cobre:** R16, R17, R20; casos de borda (país de origem no perfil, 2 a 3 países no comparador).
- **Depende de:** Parte 4.
- **Arquivos e componentes:** `radar/graficos.py`, `app.py`, `tests/test_graficos.py`.
- **Abordagem:**
  - `perfil_dotplot(tabela, pais)`: uma linha por indicador normalizado, com o intervalo mínimo–máximo da região em cinza, a mediana dos demais candidatos em laranja `#FF9E1E` e o país em azul `#1E8FFF`, nomeado no gráfico.
  - `series_pais(df, pais, indicador)`: série de 2010–2024 do país contra a mediana, com os demais países em cinza `#B8BEC6` (mesmo padrão do ECVD). Um seletor de indicador evita que a tela fique carregada demais.
  - O país de origem pode ser escolhido no perfil e aparece com o rótulo "origem (fora do ranking)".
  - `comparador(dims, paises)`: small multiples, um subplot por dimensão, com barras dos países escolhidos. O `st.multiselect` usa `max_selections=3`; com menos de 2 países, aparece `st.info`.
- **Testes (unitários):**
  - `perfil_dotplot` tem um ponto do país por indicador e o nome do país num trace de texto.
  - `series_pais` tem 1 trace do país, 1 da mediana e N−1 cinzas.
  - `comparador` com 3 países gera 5 subplots com 3 barras cada.
- **Verificação (manual):**
  - Escolher o Paraguai no perfil mostra o aviso "2023" em banda larga.
  - O comparador bloqueia o 4º país.
  - Com 1 país, aparece a mensagem pedindo pelo menos 2.
- **Riscos:**
  - Muitos indicadores com escalas diferentes no dot plot. Por isso ele usa o valor normalizado no eixo e o valor bruto no tooltip.

## Parte 6: Painel: Sensibilidade e Notas

- **Objetivo:** mostrar se o líder muda com o perfil de empresa e documentar a metodologia dentro do painel.
- **Cobre:** R2, R18 (obrigatório), R19.
- **Depende de:** Parte 3 (lógica) e Parte 4 (abas).
- **Arquivos e componentes:** `radar/graficos.py`, `radar/score.py` (função `ranking_por_perfil`), `app.py`, testes.
- **Abordagem:**
  - `ranking_por_perfil(tabela, origem) -> DataFrame pais × perfil (posição)`.
  - `bump_perfis(df)`: um eixo x com os 3 perfis e uma linha por país com a posição (1 no topo, eixo y invertido). Os 3 primeiros do perfil Equilibrado ficam coloridos e nomeados; os demais ficam em cinza.
  - **Aba Notas**, em `st.markdown` com tabelas:
    - a tabela de R1 com código, fonte e ano efetivo por país (gerada de `valor_referencia`);
    - as fórmulas de normalização;
    - os indicadores descartados de R2 e o motivo;
    - as limitações (agregados nacionais, nada regulatório, pesos propostos pela equipe);
    - a data da coleta (`metadata.json`).
- **Testes (unitários):**
  - `ranking_por_perfil` tem uma coluna por perfil, e cada coluna é uma permutação de 1..11.
  - `bump_perfis` tem um trace por país.
- **Verificação (manual):** a aba Sensibilidade mostra 11 linhas; a aba Notas lista os 3 indicadores descartados e o ano efetivo do PRY.
- **Riscos:**
  - Com 11 linhas cruzando, o gráfico pode ficar confuso. A mitigação é destacar só os 3 primeiros, o mesmo princípio do ECVD: um destaque cromático e o resto em cinza.

## Parte 7: README e publicação

- **Objetivo:** permitir que qualquer pessoa clone o repositório e rode o painel, e confirmar os requisitos não funcionais.
- **Cobre:** R24, NFRs (desempenho, acessibilidade, idioma).
- **Depende de:** Partes 1–6.
- **Arquivos e componentes:** `README.md`, `tests/test_desempenho.py`.
- **Abordagem:**
  - **README:** objetivo, captura do painel, instalação (`python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`), como rodar, como atualizar os dados, fonte (Banco Mundial/WDI), autores (os 4 nomes completos) e o vínculo com a disciplina e o ECVD.
  - **Desempenho:** `score_final` + `ranking_por_perfil` devem levar menos de 0,5 s.
  - **Revisão de acessibilidade:** o país em destaque nomeado em todos os gráficos e a escala do mapa de uma só cor.
  - **Publicação:** Tobias cria o repositório no GitHub e faz o push. O passo é dele, porque é uma ação externa.
- **Testes:** `test_desempenho`: o cálculo completo dos 3 perfis termina em menos de 0,5 s.
- **Verificação:**
  - Clonar o repositório numa pasta temporária, seguir o README do zero e conseguir rodar o painel.
  - `.venv/bin/pytest -q` passa por completo.
- **Riscos:**
  - Esquecer arquivos de `dados/` no commit. Conferir com `git ls-files dados/ | wc -l` (esperado: 11).

## Parte 8: Apresentação

- **Objetivo:** ter os slides do seminário prontos, com o plano B e um roteiro para os 3 apresentadores.
- **Cobre:** R22, R23.
- **Depende de:** Partes 4–6 (as capturas exigem o painel pronto).
- **Arquivos e componentes:** `apresentacao/capturas/*.png`, slides (ferramenta em aberto, ver Riscos), `apresentacao/roteiro.md`.
- **Abordagem:**
  - **Capturas** de cada aba no perfil Equilibrado com origem Brasil, e da Visão geral no perfil SaaS B2B.
  - **Estrutura dos slides**, seguindo a divisão da spec:
    - **Emanuel:** escopo, desafio, projeto de visualização (do ECVD ao PFVD, nicho, perguntas, indicadores e pipeline).
    - **Kaique:** mapeamento e representação visual (canais, paleta, score) e a **demo ao vivo**, com um slide-âncora "DEMO" seguido das capturas como plano B.
    - **Lucas:** análise dos dados, takeaways e viabilidade (resultados, sensibilidade, limitações e próximos passos do produto).
  - **Números da análise** tirados do painel, não escritos de memória.
  - **`roteiro.md`:** tópicos de fala por slide e o tempo de cada apresentador.
- **Testes:** não se aplica (sem lógica).
- **Verificação:**
  - Os slides têm as 8 seções da estrutura mínima, na ordem.
  - Existe uma captura para cada uma das 5 abas.
  - Todo número citado nos slides confere com o painel.
  - Ensaio cronometrado.
- **Riscos:**
  - O prazo: esta parte começa no máximo em 30/11 à noite.
  - A ferramenta dos slides ainda não foi definida. O ECVD usou `.pptx`; manter o mesmo formato reduz o atrito com a equipe.

---

## Plano de corte (se faltar tempo)

1. O CSV de R21, que é desejável.
2. A implantação no Streamlit Community Cloud, também desejável: a apresentação roda local.
3. O seletor de indicador nas séries de R16: mostrar só internet e banda larga.

A Sensibilidade (R18), o plano B (R23) e o README (R24) **não** entram no corte.
