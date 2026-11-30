# Roteiro do seminário: Radar de Expansão Digital LatAm

Apresentação em 01/12/2026. Duração estimada: cerca de 16 minutos e meio, mais perguntas. As falas completas estão nas notas do apresentador de cada slide, em `PFVD Radar de Expansão Digital LatAm.pptx`.

| Apresentador | Slides | Seções da estrutura mínima | Tempo |
|---|---|---|---|
| Emanuel | 1 a 4 | i) escopo, ii) desafio, iii) projeto de visualização | 4:00 |
| Kaique | 5 a 7 | iv) mapeamento, v) representação visual, demonstração ao vivo | 5:30 |
| Lucas | 8 a 13 | vi) análise dos dados, vii) takeaways, viii) viabilidade | 7:00 |

Os slides 14 a 17 são o plano B, com capturas do painel. Só entram se a demonstração falhar.

## Antes de começar

1. No notebook da apresentação: `.venv/bin/streamlit run app.py` e abrir `http://localhost:8501`.
2. Deixar o painel na Visão geral, com o perfil **Equilibrado** e a origem **Brasil**.
3. Deixar o navegador e os slides lado a lado, ou em telas separadas, para trocar rápido.

## Emanuel (slides 1 a 4)

| Slide | Mensagem principal | Tempo |
|---|---|---|
| 1. Capa | O ECVD mostrou onde o Brasil está; o PFVD vira produto para uma pergunta de negócio. | 0:30 |
| 2. Do estudo de caso ao produto | Muda o público, a pergunta, os dados e o formato. O ECVD propunha o painel; aqui ele existe. | 1:00 |
| 3. Escopo e desafio | Usuário: quem decide a expansão. Cinco perguntas de decisão viram cinco dimensões. | 1:15 |
| 4. Projeto de visualização | Entrada → tratamento → score → painel. A tabela liga dimensões a indicadores. | 1:15 |

Passa a palavra: "Agora o Kaique explica o mapeamento e mostra o painel."

## Kaique (slides 5 a 7)

| Slide | Mensagem principal | Tempo |
|---|---|---|
| 5. Mapeamento | Uma representação por pergunta; mesma codificação de cores do ECVD. | 1:15 |
| 6. Como o score é calculado | Normalizar (com log), tratar a inflação da Argentina, ponderar pelos perfis. | 1:15 |
| 7. Demonstração ao vivo | Seguir os 5 passos do slide no painel. | 3:00 |

Passos da demonstração:

1. Visão geral (Equilibrado, origem Brasil): o Uruguai lidera com 70,8.
2. Trocar para **App de consumo (B2C)**: o Chile assume com 74,7.
3. Mexer no slider de **Risco**: o perfil vira Personalizado e o ranking muda.
4. **Perfil do país** com o Brasil: maior mercado conectado, PIB per capita abaixo da mediana.
5. **Comparador** com Uruguai, Costa Rica e Chile.

Se o painel não abrir, avançar para os slides 8 a 11, que já mostram as capturas, e usar os slides 14 a 17 se precisar.

Passa a palavra: "Agora o Lucas analisa os resultados."

## Lucas (slides 8 a 13)

| Slide | Mensagem principal | Tempo |
|---|---|---|
| 8. Perfil Equilibrado | Uruguai 70,8, Costa Rica 70,0 e Chile 67,3; o México vem 13,5 pontos atrás. | 1:15 |
| 9. Cada líder vence por um motivo | Uruguai: poder de compra e infraestrutura. Costa Rica: ecossistema e risco. Chile: mercado. | 1:15 |
| 10. Sensibilidade | O Chile lidera no B2C, e o Uruguai no SaaS B2B. O trio do topo não muda. | 1:15 |
| 11. E o Brasil? | Para empresa estrangeira seria 4º (55,9): 179 mi online, mas PIB per capita PPC de 22,4 mil. | 1:00 |
| 12. Takeaways | Sem vencedor único; trio robusto; tamanho não basta; Brasil seria 4º. | 1:00 |
| 13. Viabilidade e limitações | Produto implementado e testado; limitações de dados e método. Abrir para perguntas. | 1:15 |

## Perguntas: quem responde

- **Emanuel:** escopo, nicho e origem dos dados.
- **Kaique:** cálculo do score, escolha das representações e funcionamento do painel.
- **Lucas:** resultados, interpretação e limitações.
- **Tobias** (presente, não apresenta): detalhes de código, se precisarem.

Perguntas prováveis:

- **"Por que esses pesos?"** São uma proposta da equipe; o painel permite ajustá-los, e a aba Sensibilidade mostra que o trio do topo não depende deles.
- **"Por que não usar P&D ou pesquisadores?"** Faltam países inteiros: P&D não tem Rep. Dominicana nem Equador, e pesquisadores não tem Brasil, Equador nem Peru (aba Notas).
- **"Por que log?"** O mercado conectado vai de 3 a 179 milhões de pessoas e os servidores seguros de 181 a 11.913 por milhão; em escala linear, um país comprimiria todos os outros.
- **"O dado é de quando?"** De 2024, ou até 2 anos antes quando faltar. O Paraguai usa 2023 em banda larga e celulares.
