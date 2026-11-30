# Radar de Expansão Digital LatAm

## 1. Resumo

O PFVD (Projeto Final de Visualização de Dados) da equipe é um dashboard interativo em Streamlit + Plotly chamado **Radar de Expansão Digital LatAm**. Ele ajuda uma empresa de tecnologia (startup, SaaS, app) a escolher para qual país da América Latina expandir. O painel combina indicadores abertos do Banco Mundial em cinco dimensões (mercado, poder de compra, infraestrutura, ecossistema e risco macroeconômico) e calcula um score ponderado que o usuário pode ajustar. O projeto continua o ECVD "Tecnologia digital na América Latina" (`/home/tobias/Documents/dv - ecvd/ecvd-tech-latam`) e transforma em produto o painel que a "análise de viabilidade" daquele estudo propunha.

## 2. Contexto e motivação

- O professor definiu o PFVD como "propor produto de visualização com solução aplicada a nicho de mercado", com a mesma estrutura mínima do ECVD: escopo, desafio, projeto de visualização, mapeamento, representação visual, análise dos dados, takeaways e análise de viabilidade. Os entregáveis aceitos são relatórios, laudos automatizados, projetos visuais, dashboards e ideação de gráficos para setores específicos.
- O ECVD foi *informativo*, voltado a um público leigo, e tinha o Brasil como caso estudado. Comparou o Brasil a 11 países em 4 indicadores, com figuras estáticas em matplotlib.
- O professor autorizou a equipe a continuar o mesmo tema. Para não ser uma reedição do ECVD, o PFVD muda:
  - **o público:** um tomador de decisão, e não um leigo;
  - **a pergunta:** "onde expandir?", e não "onde o Brasil está?";
  - **o formato:** dashboard interativo, e não PDF estático;
  - **os dados:** novos indicadores e métricas derivadas;
  - **o método:** score ponderado e configurável.
- **Nicho escolhido:** o responsável por expansão ou estratégia de uma empresa de tecnologia que precisa justificar, com dados, a escolha do próximo mercado latino-americano.

## 3. Objetivos

1. O usuário obtém um ranking dos países candidatos, justificado por indicadores, em menos de 1 minuto de uso.
2. O usuário ajusta o peso de cada dimensão, ou escolhe um perfil de empresa pronto, e vê o ranking mudar imediatamente.
3. O usuário entende **por que** um país está bem ou mal colocado: perfil por dimensão e comparação com a mediana regional.
4. O usuário compara lado a lado os 2 ou 3 países finalistas.
5. O painel é transparente: mostra o ano, a fonte e as lacunas de cada dado.
6. O código do ECVD (coleta da API e cálculo de posições) é reaproveitado e evoluído, não reescrito do zero.

## 4. Fora do escopo

- Indicadores que não vêm do Banco Mundial (Statista, GSMA, Crunchbase, preços de anúncios etc.). Ficam como evolução futura.
- Análise abaixo do nível nacional (estados, cidades).
- Previsões ou modelos causais. O painel é descritivo e comparativo.
- Países fora dos 12 do ECVD: ARG, BOL, BRA, CHL, COL, CRI, DOM, ECU, MEX, PER, PRY, URY.
- Contas de usuário, persistência de configurações no servidor e banco de dados.
- Fatores regulatórios e tributários, porque não há série do Banco Mundial com cobertura adequada. Eles entram só como limitação declarada.

## 5. Requisitos

### Dados

- **R1.** O painel deve usar estes 10 indicadores do Banco Mundial (WDI), cuja cobertura para os 12 países foi verificada em 29/11/2026:

  | Dimensão | Indicador | Código | Cobertura verificada |
  |---|---|---|---|
  | Mercado | População total | `SP.POP.TOTL` | 12/12 até 2025 |
  | Mercado | Usuários de internet (% pop.) | `IT.NET.USER.ZS` | 12/12 até 2024 |
  | Poder de compra | PIB per capita, PPC (US$ internacional) | `NY.GDP.PCAP.PP.CD` | 12/12 até 2025 |
  | Infraestrutura | Banda larga fixa (por 100 hab.) | `IT.NET.BBND.P2` | 12/12 até 2023; 11/12 em 2024 (PRY: 2023) |
  | Infraestrutura | Servidores seguros (por milhão) | `IT.NET.SECR.P6` | 12/12 até 2024 |
  | Infraestrutura | Assinaturas de celular (por 100 hab.) | `IT.CEL.SETS.P2` | 12/12 até 2022; PRY só até 2023 |
  | Ecossistema | Exportações de serviços de TIC (% das exp. de serviços) | `BX.GSR.CCIS.ZS` | 12/12 até 2025 |
  | Ecossistema | Exportações de alta tecnologia (% das exp. industriais) | `TX.VAL.TECH.MF.ZS` | 12/12 até 2024 |
  | Risco | Inflação ao consumidor (% a.a.) | `FP.CPI.TOTL.ZG` | 12/12 até 2024; ARG sem 2025 |
  | Contexto | PIB per capita (US$ correntes) | `NY.GDP.PCAP.CD` | 12/12 até 2025 (só exibição, fora do score) |

- **R2.** Os indicadores abaixo não devem entrar no score, porque não cobrem países inteiros:
  - P&D (`GB.XPD.RSDV.GD.ZS`): sem DOM e ECU;
  - pesquisadores por milhão (`SP.POP.SCIE.RD.P6`): sem BRA, ECU e PER;
  - matrícula no ensino superior (`SE.TER.ENRR`): sem BOL e PRY, e PER só até 2017.

  A exclusão deve aparecer na tela de notas metodológicas.
- **R3.** O ano de referência padrão deve ser **2024**, o ano mais recente com cobertura quase completa. Quando um país não tiver valor no ano de referência, o painel deve usar o último valor disponível até 2 anos antes e marcar o caso (ex.: "PRY: 2023"). Se não houver valor nessa janela, o indicador fica ausente para aquele país (ver R12).
- **R4.** O painel deve calcular a métrica derivada **mercado conectado** = `SP.POP.TOTL` × `IT.NET.USER.ZS` / 100, em número absoluto de pessoas. Esse é o principal indicador novo em relação ao ECVD. Ordem de grandeza esperada: Brasil ≈ 180 milhões, México ≈ 110 milhões, Uruguai ≈ 3 milhões.
- **R5.** Os dados devem vir de um snapshot local em JSON (pasta `dados/`), versionado junto com o projeto, para que o painel abra sem acesso à internet. A API do Banco Mundial levou mais de 3 minutos para responder 13 indicadores nos testes desta etapa.
- **R6.** Deve existir um script separado (`scripts/atualizar_dados.py`) que baixa os indicadores da API (`https://api.worldbank.org/v2/country/{países}/indicator/{código}?format=json&per_page=1000`) e regrava o snapshot. O painel não deve chamar a API durante o uso normal.

### Score

- **R7.** Cada indicador deve ser normalizado para a escala 0–100 entre os países candidatos por min-max, onde 100 é o melhor da região. Para servidores seguros e mercado conectado, a normalização deve ser aplicada sobre `log10`, porque a distribuição é muito assimétrica: Chile ≈ 11.900 e Rep. Dominicana ≈ 180 servidores por milhão.
- **R8.** A inflação deve ser invertida (menor é melhor) e normalizada sobre `log10(1 + max(inflação, 0))`. Assim a Argentina (≈ 220% em 2024) não comprime todos os outros países perto de 100.
- **R9.** O score de cada dimensão deve ser a média simples dos seus indicadores normalizados. O score final deve ser a média das dimensões ponderada pelos pesos do usuário, com os pesos renormalizados para somar 1.
- **R10.** O painel deve oferecer pelo menos 3 perfis de pesos prontos. Pesos iniciais, a calibrar pela equipe:

  | Perfil | Mercado | Poder de compra | Infraestrutura | Ecossistema | Risco |
  |---|---|---|---|---|---|
  | Equilibrado (padrão) | 20 | 20 | 20 | 20 | 20 |
  | App de consumo (B2C) | 35 | 20 | 25 | 5 | 15 |
  | SaaS B2B | 15 | 30 | 20 | 20 | 15 |

- **R11.** O usuário deve poder ajustar o peso de cada dimensão com sliders de 0 a 100, em passos de 5. Mexer em um slider muda o perfil exibido para "Personalizado".
- **R12.** Quando um país não tiver um indicador (R3), a média da dimensão deve usar só os indicadores disponíveis. Se a dimensão inteira faltar, o peso dela deve ser redistribuído entre as demais **para aquele país**, e o país recebe um aviso visível no ranking.
- **R13.** O usuário deve escolher um **país de origem** da empresa, que sai da lista de candidatos. O padrão é Brasil; a opção "Nenhum" mantém os 12 países como candidatos.

### Visualizações e interação

- **R14. Visão geral:** mapa coroplético dos 12 países colorido pelo score final (escala sequencial de uma só cor), ao lado de um ranking em barras horizontais ordenadas, com o valor escrito em cada barra.
- **R15. Composição do score:** barras empilhadas horizontais mostrando quanto cada dimensão contribui (peso × score da dimensão) para o score de cada país.
- **R16. Perfil do país:** para o país selecionado, um dot plot por indicador com o país, a mediana dos demais candidatos e o intervalo mínimo–máximo da região, e as séries temporais (2010–2024) do país contra a mediana. As séries mantêm o padrão visual do ECVD: país em azul `#1E8FFF`, mediana em laranja `#FF9E1E`, demais em cinza `#B8BEC6`.
- **R17. Comparador:** o usuário escolhe de 2 a 3 países e vê small multiples, um painel por dimensão, com os indicadores brutos e normalizados lado a lado.
- **R18. Sensibilidade (obrigatória):** gráfico de inclinação (slope chart) ou bump chart mostrando a posição de cada país em cada perfil pronto (R10). Responde à pergunta "o primeiro lugar muda conforme o tipo de empresa?".
- **R19. Notas:** tela ou seção com a fonte, o código, o ano efetivo usado por país, as fórmulas de normalização, os indicadores descartados (R2) e as limitações.
- **R20.** Todo valor exibido deve ter unidade e ano. Os tooltips do Plotly devem mostrar o valor bruto, o valor normalizado e o ano do dado.
- **R21.** O painel deveria permitir baixar como CSV a tabela do ranking atual (pesos, scores por dimensão e score final).

### Entrega acadêmica

- **R22.** A entrega é uma **apresentação em seminário**. Os slides devem cobrir a estrutura mínima da disciplina (escopo, desafio, projeto de visualização, mapeamento, representação visual, análise dos dados, takeaways e análise de viabilidade) e incluir uma demonstração ao vivo do painel. A análise dos dados deve partir do perfil "Equilibrado" com país de origem Brasil e depois mostrar a troca de perfil.
- **R23.** O painel deve ter um plano B para a apresentação: capturas de tela de cada aba guardadas nos slides, para o caso de o painel não abrir na hora.
- **R24.** O projeto deve ser publicado num repositório no GitHub, com um `README.md` que explique o objetivo, como instalar (`venv` + `requirements.txt`), como rodar o painel, como atualizar os dados, a fonte dos dados e os autores.

## 6. Fluxos do usuário

### Fluxo principal

1. O usuário abre o painel. Aparecem a Visão geral com o perfil "Equilibrado", origem = Brasil, ano de referência 2024, e o ranking de 11 países.
2. Na barra lateral, escolhe o perfil "SaaS B2B". O mapa, as barras e a composição do score são atualizados.
3. Ajusta o slider de Risco para 30. O perfil passa a "Personalizado" e o ranking é recalculado.
4. Clica em um país no ranking, ou o escolhe num seletor, e abre o Perfil do país para ver onde ele está acima ou abaixo da mediana.
5. Abre o Comparador, escolhe os 3 primeiros colocados e confere as diferenças por dimensão.
6. Baixa o CSV do ranking para anexar à apresentação interna.

### Fluxos alternativos

- **Empresa estrangeira:** o usuário escolhe origem = "Nenhum" e o Brasil volta à lista de candidatos.
- **Pergunta de robustez:** o usuário abre a Sensibilidade para ver se o líder se mantém em todos os perfis.

### Fluxos de erro

- **Todos os pesos em 0:** o painel não calcula o ranking e mostra "Defina peso maior que zero em pelo menos uma dimensão".
- **Snapshot ausente ou corrompido:** o painel mostra um erro que diz qual arquivo falta e como rodar `scripts/atualizar_dados.py`. Não deve aparecer um stack trace.
- **API indisponível durante a atualização:** o script avisa qual indicador falhou e mantém o arquivo antigo, sem sobrescrevê-lo com conteúdo vazio.

## 7. Casos de borda

- **Indicador com valor igual em todos os candidatos** (min = max): todos recebem 50, sem divisão por zero.
- **Inflação negativa** (Costa Rica ≈ −0,1% em 2025): tratada como 0 na transformação de R8, ou seja, recebe o melhor score de risco.
- **Inflação extrema** (Argentina ≈ 220%): não pode comprimir os demais. Verificar que os outros países continuam distribuídos entre 0 e 100.
- **Comparador com menos de 2 países:** pedir pelo menos 2. Com mais de 3: bloquear a escolha do quarto.
- **País selecionado no Perfil que é o país de origem:** permitido (o usuário pode querer ver o próprio país). O país aparece com o rótulo "origem" e sem posição no ranking.
- **Empate no score final:** desempatar pelo mercado conectado, do maior para o menor.
- **Paraguai** (banda larga e celular de 2023) e **Argentina** (inflação de 2024 se o ano de referência for 2025): exibir o aviso de ano diferente.

## 8. Abordagem técnica

### Estrutura proposta

```
dv-pfvd/
├── app.py                   # entrada Streamlit (barra lateral + abas)
├── radar/
│   ├── dados.py             # carregar snapshot -> DataFrame longo (pais, ano, indicador, valor)
│   ├── score.py             # valor_referencia(), normalizar(), score_dimensoes(), score_final()
│   ├── perfis.py            # pesos dos perfis prontos (R10)
│   └── graficos.py          # funções que retornam plotly.graph_objects.Figure
├── scripts/
│   └── atualizar_dados.py   # baixa a API do Banco Mundial e regrava dados/
├── dados/                   # snapshot JSON por indicador (+ metadata.json com a data de coleta)
├── tests/                   # pytest para score.py e dados.py
├── apresentacao/            # slides do seminário e capturas do painel (plano B, R23)
├── README.md                # R24
└── requirements.txt
```

### Decisões

- **Streamlit + Plotly**, já previstos na análise de viabilidade do ECVD e alinhados às referências do Módulo 3 (Plotly e Dash aparecem na bibliografia). Alternativa considerada: Dash, que dá mais controle de layout mas pede mais código de callback, o que não compensa para uma equipe de 3 pessoas.
- **Mapa** com `plotly.express.choropleth` e `locationmode="ISO-3"`, que dispensa arquivo GeoJSON.
- **Snapshot local** em vez de consultar a API ao vivo (R5), por causa da lentidão medida.
- **Reaproveitamento do ECVD:** a função `carregar()` de `codigo/gerar_figuras.py` (pivot ano × país a partir do JSON do Banco Mundial), o dicionário `NOMES`, a paleta e o cálculo de posições com `rank()`.
- **Cálculo separado do desenho:** `score.py` não importa Streamlit nem Plotly, o que permite testar o score com pytest.
- **Cache** com `st.cache_data` no carregamento do snapshot.

### Modelo de dados

DataFrame longo com as colunas `pais` (ISO3), `ano` (int), `indicador` (código WDI), `valor` (float). A partir dele, `valor_referencia(df, ano_ref, janela=2)` devolve uma tabela país × indicador com `valor` e `ano_efetivo`.

## 9. Requisitos não funcionais

- **Desempenho:** primeira carga em menos de 3 s e recálculo depois de mexer num slider em menos de 0,5 s, com o snapshot local em notebook comum.
- **Acessibilidade:** o país em destaque é sempre nomeado no gráfico, nunca identificado só pela cor, mantendo a regra do ECVD sobre daltonismo. Escalas sequenciais de uma só cor, sem arco-íris. Contraste mínimo de 4,5:1 nos textos.
- **Idioma:** toda a interface em português do Brasil, com números no formato brasileiro (vírgula decimal, ponto de milhar).
- **Reprodutibilidade:** `requirements.txt` com versões fixadas. O ambiente local hoje não tem `pandas`, `streamlit` nem `plotly`, então será preciso um `venv`.
- **Implantação:** deveria rodar no Streamlit Community Cloud, para ter um link público na apresentação.

## 10. Critérios de aceitação

- [ ] `streamlit run app.py` abre o painel sem internet, usando só `dados/` (R5).
- [ ] Os 10 indicadores de R1 estão no snapshot e os 3 descartados de R2 aparecem nas Notas (R2, R19).
- [ ] Com origem = Brasil, o ranking tem 11 países; com origem = "Nenhum", tem 12 (R13).
- [ ] O mercado conectado do Brasil em 2024 fica entre 170 e 190 milhões (R4).
- [ ] Trocar o perfil ou um slider recalcula o mapa, o ranking e a composição em menos de 0,5 s (R9–R11, R14, R15).
- [ ] Com todos os pesos em 0 aparece a mensagem descrita nos fluxos de erro (seção 6) e nenhum gráfico quebrado (R9).
- [ ] O Paraguai aparece com o aviso "2023" em banda larga (R3).
- [ ] Nenhum score normalizado sai do intervalo [0, 100], e o caso min = max devolve 50 (R7, casos de borda).
- [ ] A Argentina não faz o score de risco de mais de 3 outros países passar de 95 (R8).
- [ ] O Perfil do país mostra o país, a mediana e o intervalo da região, com o país nomeado no gráfico (R16).
- [ ] O Comparador aceita de 2 a 3 países (R17).
- [ ] A Sensibilidade mostra a posição de cada país nos 3 perfis prontos (R18).
- [ ] Os tooltips mostram o valor bruto, o normalizado e o ano (R20).
- [ ] O CSV do ranking pode ser baixado (R21, desejável).
- [ ] Os testes de `score.py` passam com `pytest`.
- [ ] Os slides cobrem as 8 seções da estrutura mínima e têm um momento de demonstração ao vivo (R22).
- [ ] Os slides têm capturas de todas as abas do painel (R23).
- [ ] O repositório no GitHub tem um README que permite clonar, instalar e rodar o painel do zero (R24).

## 11. Premissas e questões em aberto

### Premissas

- A empresa-alvo é brasileira por padrão (origem = Brasil), porque a equipe e o curso são brasileiros. Isso pode ser trocado no painel.
- Os pesos dos perfis em R10 são uma proposta inicial da equipe, não uma referência da literatura. Isso deve ser dito no painel e nos slides.
- O ano de referência fica fixo em 2024 na primeira versão. Um seletor de ano é melhoria opcional.

### Decisões da equipe (29/11/2026)

- A rubrica não orienta as prioridades deste projeto.
- A entrega é a apresentação (R22). O código também vai para um repositório no GitHub (R24).
- Os 3 perfis de R10 bastam.
- A Sensibilidade (R18) é obrigatória.
- Equipe de 4, o máximo permitido. Tobias monta o código, o painel e o material da apresentação. Emanuel, Kaique e Lucas apresentam o seminário.

### Proposta de divisão do seminário

| Apresentador | Seções da estrutura mínima | Conteúdo |
|---|---|---|
| Emanuel | i) escopo, ii) desafio, iii) projeto de visualização | Do ECVD ao PFVD, o nicho (expansão de empresas tech), as 5 perguntas de decisão, os indicadores e o pipeline de dados |
| Kaique | iv) mapeamento, v) representação visual | Canais visuais e paleta, o score (normalização, log, inflação, pesos) e a **demonstração ao vivo** do painel (Visão geral, Composição, Perfil, Comparador) |
| Lucas | vi) análise dos dados, vii) takeaways, viii) viabilidade | Resultados no perfil Equilibrado, a Sensibilidade entre perfis, os takeaways, as limitações e a viabilidade do produto |

A demonstração fica no meio da apresentação, com Kaique, para que Lucas comente os resultados logo depois de o público ver o painel. Tobias deveria estar disponível durante a demo para resolver problemas técnicos.

### Prazo e autoria

- A apresentação é em **01/12/2026**. A spec foi fechada em 29/11/2026, então há cerca de 2 dias.
- Autores: Tobias Freire Numeriano, Everton Emanuel Llarena e Kaique Bezerra Santos (Ciência da Computação), e Lucas Rego Sprakel (Ciência de Dados e Inteligência Artificial). A fonte é a versão mais recente do ECVD, em `~/Downloads/ecvd-tech-latam (1)/ecvd-tech-latam/main.tex`. O código e os dados dessa versão são idênticos aos da cópia em `~/Documents/dv - ecvd`.
