# Changelog

## 1.0.0 — 2026-12-14

- Primeira versão do ARA 497 Bancada: testador de APIs HTTP 100% local
  (Python, só stdlib, porta 4970).
- Coleções JSON com variáveis `{{nome}}`, extração de valores da resposta
  para as requisições seguintes e 8 tipos de asserção (status, corpo,
  cabeçalho, JSON igual/contém/tipo/existe e tempo máximo).
- Bancada web-objeto: gerador de sinais com botão giratório de método,
  osciloscópio com a forma de onda dos status, LEDs e fita de histórico.
- Demo offline determinística: loja de mentirinha em 127.0.0.1 (porta
  efêmera), 7 requisições e 17 asserções, sem depender de latência.
- API JSON com 200/400/404/405, CLI `demo`/`run`/`serve`/`grafico`/`help`.
