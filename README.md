<p align="center"><img src="assets/logo.svg" width="140" alt="Logo do ARA 497 Bancada: um osciloscópio de bancada com a onda verde na tela"></p>

<h1 align="center">ARA 497 · Bancada</h1>

<p align="center"><em>Injete um sinal na sua API e leia a resposta no osciloscópio — sem sair da sua máquina.</em></p>

<p align="center"><img src="assets/demo.gif" width="820" alt="Demo do ARA 497 Bancada: a coleção demo roda contra um servidor local efêmero e os 7 status aparecem como degraus no osciloscópio"></p>

A **Bancada** é um testador de APIs HTTP 100% local e privado, em português,
feito só com a biblioteca padrão do Python. Você monta **coleções** de
requisições em JSON — com **variáveis** `{{nome}}`, **extração** de valores da
resposta (o token do login alimenta a requisição seguinte) e **asserções**
sobre status, corpo, cabeçalhos e campos JSON — e dispara tudo contra a API
que você mandar. A interface web é uma bancada de laboratório de eletrônica:
gerador de sinais com botão giratório de método à esquerda, osciloscópio com
a forma de onda dos status à direita, LEDs de passou/falhou/medindo,
conectores BNC e a fita de registro do histórico da sessão.

> **Privacidade, sem letra miúda:** a Bancada só faz rede para a URL que
> *você* digitar e disparar (ou que estiver na coleção que você mandar
> rodar). Nada vai para nuvem nenhuma, não há conta, telemetria nem fonte
> externa, e o histórico vive só na memória da sessão. A demo e os testes são
> 100% offline: sobem um servidor efêmero em `127.0.0.1` dentro do próprio
> processo e desligam ao terminar.

<p align="center"><img src="assets/print.png" width="820" alt="Print da Bancada após a demo: osciloscópio com os status 200, 200, 200, 200, 200, 201 e 404, LED verde aceso e o resumo 7/7 requisições, 17/17 asserções"></p>

## A demo (offline e determinística)

```console
$ ./bin/ara497 demo
ARA 497 · BANCADA — testador de API local
coleção: Loja demo (7 requisições)

● PASSOU  1. Saúde — GET /saude → 200 · 3/3 asserções
● PASSOU  2. Lista produtos — GET /produtos → 200 · 3/3 asserções
● PASSOU  3. Produto 7 — GET /produtos/7 → 200 · 2/2 asserções
● PASSOU  4. Login — POST /login → 200 · 2/2 asserções
● PASSOU  5. Área protegida — GET /protegido → 200 · 2/2 asserções
● PASSOU  6. Cria pedido — POST /pedidos → 201 · 3/3 asserções
● PASSOU  7. Rota inexistente — GET /nada → 404 · 2/2 asserções

Resumo: 7/7 requisições ok · 17/17 asserções passaram
Variáveis em memória ao final: base, token
```

A demo sobe uma "loja" de mentirinha em `127.0.0.1` numa porta efêmera, roda
a coleção contra ela e desliga o servidor. Os valores-âncora são **7
requisições, 17/17 asserções, status `200, 200, 200, 200, 200, 201, 404`** —
incluindo o login que extrai o `token` e o usa no cabeçalho da área
protegida, e a rota inexistente que *passa* justamente porque o 404 era o
esperado. O relatório não mostra latência nem a porta efêmera, então a saída
é byte a byte idêntica em qualquer máquina, inclusive dentro de um clone git.

<p align="center"><img src="assets/grafico.svg" width="820" alt="Gráfico gerado pelo próprio código: a tela do osciloscópio com um degrau por resposta da demo"></p>

## Como rodar

Requer apenas Python 3.10+ (só stdlib, nada para instalar).

```console
./bin/ara497 demo                        # demo offline determinística
./bin/ara497 serve                       # bancada web em http://127.0.0.1:4970
./bin/ara497 run exemplo/colecao.json    # executa a sua coleção
./bin/ara497 run minha.json --var base=http://127.0.0.1:3000
./bin/ara497 grafico                     # regenera assets/grafico.svg
./bin/ara497 help                        # ajuda completa
make test                                # suíte de testes
make check                               # testes + demo + gráfico byte a byte
```

O servidor web escuta **só em `127.0.0.1:4970`** — ninguém na sua rede
alcança a bancada.

## Coleções, variáveis e asserções

Uma coleção é um JSON simples (veja `exemplo/colecao.json`):

```json
{
  "nome": "Minha API local",
  "variaveis": {"base": "http://127.0.0.1:8000"},
  "requisicoes": [
    {"nome": "Saúde", "metodo": "GET", "url": "{{base}}/saude",
     "assercoes": [
       {"tipo": "status", "esperado": 200},
       {"tipo": "json_igual", "caminho": "$.status", "esperado": "ok"}]},
    {"nome": "Login", "metodo": "POST", "url": "{{base}}/login",
     "corpo": {"usuario": "operador"},
     "extrair": {"token": "$.token"},
     "assercoes": [{"tipo": "json_existe", "caminho": "$.token"}]},
    {"nome": "Área protegida", "metodo": "GET", "url": "{{base}}/protegido",
     "cabecalhos": {"Authorization": "Bearer {{token}}"},
     "assercoes": [{"tipo": "status", "esperado": 200}]}
  ]
}
```

- **Variáveis** `{{nome}}` são substituídas em URL, cabeçalhos e corpo.
  `--var nome=valor` na CLI sobrescreve as do arquivo.
- **`extrair`** guarda um campo da resposta JSON (caminho `$.a.b[0].c`) numa
  variável para as requisições seguintes — o clássico login → token → uso.
- **Corpo** objeto/lista vira JSON com `Content-Type: application/json`;
  texto vai como está.
- **8 tipos de asserção:** `status`, `corpo_contem`, `cabecalho_contem`,
  `json_igual`, `json_contem`, `json_tipo` (`texto`, `numero`, `lista`,
  `objeto`, `booleano`, `nulo`), `json_existe` e `tempo_max_ms`.
- Respostas 4xx/5xx são respostas válidas para asserir (esperar um 404 é um
  teste legítimo); só http/https são aceitos como alvo.
- O código de saída do `run`/`demo` é `0` se tudo passou, `1` se alguma
  asserção falhou, `2` para erro de uso — dá para plugar no seu CI local.

## Web e API JSON

Na bancada web (`./bin/ara497 serve`) você gira o botão para trocar o método,
preenche URL, variáveis, cabeçalhos e corpo, define o status esperado e aperta
**DISPARAR SINAL**; o osciloscópio desenha o degrau do status, os LEDs dizem
se passou e a fita de registro guarda o histórico da sessão. O botão da
coleção demo roda as 7 requisições offline sem você precisar de API nenhuma
no ar.

| Rota | Método | O que faz |
| --- | --- | --- |
| `/` | GET | a bancada (HTML, sem CDN nem fontes externas) |
| `/api/saude` | GET | `{"ok": true, "agente": 497, ...}` |
| `/api/exemplo` | GET | a coleção demo como modelo editável |
| `/api/executar` | POST | `{"colecao": {...}, "variaveis": {...}}` → resultado completo |
| `/api/demo` | POST | roda a coleção demo offline e devolve o resultado |
| `/api/historico` | GET | execuções desta sessão (só memória) |
| `/api/historico/limpar` | POST | limpa a fita de registro |

Erros seguem o combinado: `400` para JSON/coleção inválidos, `404` para rota
desconhecida, `405` para método errado na rota certa.

## Testes

```console
$ make test
Ran 22 tests in ...s
OK
```

São 22 testes reais (unittest, só stdlib), todos offline: substituição de
variáveis, caminhos JSON, os 8 tipos de asserção passando e falhando,
validação de coleção, recusa de esquemas que não sejam http/https, os
valores-âncora da demo (7 requisições, 17/17 asserções, status exatos),
determinismo da demo e do `assets/grafico.svg` byte a byte, teto do
histórico e a API do servidor com 200/400/404/405. Os assets visuais
(`assets/demo.gif` de 15 s e `assets/print.png`, ambos 820×460) são gerados
da saída real da demo por `tools/make_assets.py` (PIL).

## Estrutura

```
bin/ara497              lançador (sh → python3 -m bancada.cli)
src/bancada/core.py     coleções, variáveis, asserções, histórico, loja demo
src/bancada/report.py   relatório em texto (sem latência, determinístico)
src/bancada/grafico.py  SVG do osciloscópio gerado dos status da demo
src/bancada/web.py      a bancada-objeto (HTML/CSS/JS à mão, offline)
src/bancada/server.py   servidor 127.0.0.1:4970 e API JSON
src/bancada/cli.py      demo / run / serve / grafico / help
exemplo/colecao.json    coleção de exemplo para a sua API local
tests/test_bancada.py   22 testes offline
tools/make_assets.py    gera demo.gif e print.png da saída real da demo
assets/                 logo.svg, demo.gif, print.png, grafico.svg
```

## Limitações honestas

- É um testador enxuto, não um Postman: sem ambientes salvos em disco, sem
  OAuth interativo, sem scripts pré/pós-requisição além de `extrair`, e o
  histórico some quando o servidor desliga (de propósito: nada seu fica
  gravado).
- A bancada web dispara uma requisição avulsa por vez (com asserção de
  status); coleções completas rodam pela CLI ou por `POST /api/executar`.
- Corpos de resposta são cortados em 4000 caracteres na API JSON, e o tempo
  de resposta é medido mas nunca vira valor-âncora (latência varia; status e
  contagens, não).
- HTTPS usa a verificação de certificado padrão do Python; APIs locais com
  certificado autoassinado vão falhar a conexão — aponte para o http local
  ou ajuste o certificado do seu serviço.

## Licença

MIT © 2026 allyxzs — veja [LICENSE](LICENSE).
