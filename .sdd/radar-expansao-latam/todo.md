# Todo: Radar de Expansão Digital LatAm

## Parte 1: Ambiente e repositório

- [x] Criar o `.venv` e instalar `pandas`, `streamlit`, `plotly` e `pytest` (`requests` foi trocado por `urllib`, da biblioteca padrão)
- [x] Gerar o `requirements.txt` com as versões fixadas
- [x] Criar a estrutura `radar/`, `scripts/`, `tests/`, `dados/`, `apresentacao/`, `app.py` e o esqueleto do `README.md`
- [x] `git init` e `.gitignore` com `.venv/`, `__pycache__/` e `HANDOFF.md`
- [x] Teste de fumaça: `tests/test_smoke.py` importa `radar`
- [x] Check: `.venv/bin/pytest -q` devolve `1 passed`
- [x] Check: `.venv/bin/streamlit run app.py --server.headless true` sobe e mostra o título

## Parte 2: Dados

- [x] Implementar `scripts/atualizar_dados.py` (2000–2025, 12 países, 10 códigos, timeout, 3 tentativas, gravação atômica, `metadata.json`)
- [x] Rodar o script e gerar `dados/*.json`
- [x] Implementar `CODIGOS`, `PAISES` e `NOMES` em `radar/dados.py`
- [x] Implementar `carregar_snapshot()` e a exceção `SnapshotAusente`
- [x] Implementar `valor_referencia(df, ano_ref=2024, janela=2)` com `ano_efetivo`
- [x] Implementar `mercado_conectado()`
- [x] Teste unitário: o snapshot tem 12 países e 10 códigos
- [x] Teste unitário: um JSON ausente lança `SnapshotAusente` com o nome do arquivo
- [x] Teste unitário: PRY em banda larga usa 2023 com `ano_efetivo=2023`
- [x] Teste unitário: um dado mais antigo que a janela fica vazio
- [x] Teste unitário: o mercado conectado do BRA fica entre 170 e 190 milhões
- [x] Check: `ls dados/*.json | wc -l` devolve 11 (10 indicadores + metadata)
- [x] Check: `.venv/bin/pytest tests/test_dados.py -q` passa

## Parte 3: Score

- [x] Implementar `DIMENSOES` e `PERFIS` (`radar/perfis.py`)
- [x] Implementar `normalizar(serie, log, inverter)`, com 50 quando min = max
- [x] Implementar `transformar_inflacao()`
- [x] Implementar `candidatos(origem)`
- [x] Implementar `score_dimensoes()`, ignorando indicadores ausentes
- [x] Implementar `score_final()` (renormalização, redistribuição por país, `aviso`, desempate, `PesosZerados`)
- [x] Teste unitário: `normalizar` fica em [0, 100], com o máximo em 100 e o mínimo em 0
- [x] Teste unitário: uma série constante devolve 50
- [x] Teste unitário: o log aumenta a mediana normalizada dos servidores seguros
- [x] Teste unitário: CRI recebe 100 no risco; no máximo 3 países passam de 95 por causa da ARG
- [x] Teste unitário: pesos proporcionais dão o mesmo ranking
- [x] Teste unitário: todos os pesos em 0 lançam `PesosZerados`
- [x] Teste unitário: uma dimensão ausente redistribui o peso e gera `aviso`
- [x] Teste unitário: o empate é resolvido pelo mercado conectado
- [x] Teste unitário: `candidatos("BRA")` tem 11 e `candidatos(None)` tem 12
- [x] Teste unitário: cada perfil tem as 5 dimensões
- [x] Check: `.venv/bin/pytest tests/test_score.py -q` passa
- [x] Check: o ranking Equilibrado impresso no terminal tem 11 países com scores entre 0 e 100

## Parte 4: Painel: Visão geral

- [x] Barra lateral: seletor de perfil, 5 sliders (0–100, passo 5) e país de origem (padrão Brasil, com "Nenhum")
- [x] Troca para "Personalizado" via `on_change` nos sliders
- [x] Criar as 5 abas (Visão geral, Perfil do país, Comparador, Sensibilidade, Notas)
- [x] Implementar `mapa_score()`, `ranking_barras()` e `composicao()` em `radar/graficos.py`
- [x] Tooltips com valor bruto, normalizado e ano; `separators=",."`
- [x] `st.download_button` com o CSV do ranking
- [x] `st.warning` para `PesosZerados` e `st.error` para `SnapshotAusente`
- [x] `st.cache_data` no carregamento
- [x] Teste unitário: o mapa tem 11 locais com origem BRA
- [x] Teste unitário: o ranking está ordenado de forma decrescente
- [x] Teste unitário: a soma da composição é igual ao score final (±0,01)
- [x] Teste unitário: o hovertemplate do ranking contém o ano
- [x] Check: trocar para "SaaS B2B" muda a ordem do ranking na tela
- [x] Check: zerar os 5 sliders mostra o aviso e nenhum gráfico
- [x] Check: origem "Nenhum" mostra 12 barras
- [x] Check: o CSV baixado tem 11 linhas de dados
- [x] Check: renomear um JSON de `dados/` mostra uma mensagem com o nome do arquivo, sem stack trace

## Parte 5: Painel: Perfil do país e Comparador

- [x] Implementar `perfil_dotplot()` (intervalo da região em cinza, mediana em laranja, país em azul e nomeado)
- [x] Implementar `series_pais()` (2010–2024, padrão visual do ECVD) com seletor de indicador
- [x] Rótulo "origem (fora do ranking)" quando o país escolhido é o de origem
- [x] Implementar `comparador()` em small multiples; `multiselect` com `max_selections=3` e `st.info` com menos de 2
- [x] Teste unitário: o dot plot tem um ponto do país por indicador e o nome do país
- [x] Teste unitário: as séries têm 1 trace do país, 1 da mediana e N−1 cinzas
- [x] Teste unitário: o comparador com 3 países tem 5 subplots e 3 barras cada
- [x] Check: o perfil do PRY mostra "2023" em banda larga
- [x] Check: o comparador não aceita o 4º país
- [x] Check: com 1 país aparece a mensagem pedindo pelo menos 2

## Parte 6: Painel: Sensibilidade e Notas

- [x] Implementar `ranking_por_perfil()` em `radar/score.py`
- [x] Implementar `bump_perfis()`, com os 3 primeiros destacados e nomeados e os demais em cinza
- [x] Aba Notas: tabela de indicadores com o ano efetivo por país, fórmulas, indicadores descartados (R2), limitações e data da coleta
- [x] Teste unitário: cada coluna de `ranking_por_perfil` é uma permutação de 1..11
- [x] Teste unitário: `bump_perfis` tem um trace por país
- [x] Check: a aba Sensibilidade mostra 11 linhas e 3 perfis
- [x] Check: a aba Notas lista P&D, pesquisadores e ensino superior como descartados, e PRY = 2023

## Parte 7: README e publicação

- [x] README: objetivo, captura, instalação, como rodar, atualização dos dados, fonte e os 4 autores com nome completo
- [x] Teste de desempenho: os 3 perfis são calculados em menos de 0,5 s
- [x] Revisar se o país em destaque está nomeado em todos os gráficos
- [x] Check: `.venv/bin/pytest -q` passa por completo
- [x] Check: `git ls-files dados/ | wc -l` devolve 11
- [x] Check: um clone numa pasta temporária segue o README e o painel sobe (simulado: cópia só com os arquivos versionáveis, 57 testes passaram; o clone real depende do push)
- [ ] Tobias: criar o repositório no GitHub e fazer o push (ação externa, fica com o Tobias)

## Parte 8: Apresentação

- [x] Capturas das 5 abas (Equilibrado, origem Brasil) e da Visão geral no perfil SaaS B2B, em `apresentacao/capturas/`
- [x] Definir a ferramenta dos slides: `.pptx`, mesmo visual do ECVD, fonte Arial
- [x] Slides do Emanuel: escopo, desafio, projeto de visualização
- [x] Slides do Kaique: mapeamento, representação visual, slide "DEMO" e capturas como plano B
- [x] Slides do Lucas: análise dos dados, takeaways, viabilidade
- [x] `apresentacao/roteiro.md` com tópicos de fala e tempo por apresentador
- [x] Check: os slides contêm as 8 seções da estrutura mínima, na ordem
- [x] Check: existe uma captura para cada uma das 5 abas
- [x] Check: cada número citado nos slides confere com o painel
- [ ] Check: ensaio cronometrado em 01/12 de manhã (equipe)
