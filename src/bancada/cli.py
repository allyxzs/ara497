"""CLI do ARA 497 Bancada: demo, run, serve, grafico, help."""
import json
import sys
from pathlib import Path

from .core import executar_colecao, rodar_demo
from .grafico import grafico_demo
from .report import formatar
from .server import serve

AJUDA = """ARA 497 · Bancada — testador de API local
Injete um sinal na sua API e leia a resposta no osciloscópio.

Uso:
  ara497 demo                 roda a coleção demo contra um servidor local
                              efêmero em 127.0.0.1 (offline, determinística)
  ara497 run <colecao.json>   executa uma coleção sua [--var nome=valor ...]
                              (só chama as URLs que estão no arquivo)
  ara497 serve [--porta N]    bancada web em http://127.0.0.1:4970
  ara497 grafico [arquivo]    gera o SVG do osciloscópio (padrão: assets/grafico.svg)
  ara497 help                 esta ajuda

Coleção (JSON): {"nome": "...", "variaveis": {"base": "http://127.0.0.1:8000"},
  "requisicoes": [{"nome": "Saúde", "metodo": "GET", "url": "{{base}}/saude",
    "cabecalhos": {}, "corpo": null, "extrair": {"token": "$.token"},
    "assercoes": [{"tipo": "status", "esperado": 200},
                  {"tipo": "json_igual", "caminho": "$.status", "esperado": "ok"}]}]}
Tipos de asserção: status, corpo_contem, cabecalho_contem, json_igual,
json_contem, json_tipo, json_existe, tempo_max_ms.
"""


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    comando = argv[0] if argv else "help"
    resto = argv[1:]
    try:
        if comando == "demo":
            resultado = rodar_demo()
            print(formatar(resultado), end="")
            return 0 if resultado["ok"] else 1
        if comando == "run":
            if not resto:
                print("uso: ara497 run <colecao.json> [--var nome=valor ...]",
                      file=sys.stderr)
                return 2
            caminho, variaveis, i = resto[0], {}, 1
            while i < len(resto):
                if resto[i] == "--var" and i + 1 < len(resto) and "=" in resto[i + 1]:
                    nome, valor = resto[i + 1].split("=", 1)
                    variaveis[nome] = valor
                    i += 2
                else:
                    print(f"argumento não reconhecido: {resto[i]}", file=sys.stderr)
                    return 2
            colecao = json.loads(Path(caminho).read_text(encoding="utf-8"))
            resultado = executar_colecao(colecao, variaveis_extra=variaveis or None)
            print(formatar(resultado), end="")
            return 0 if resultado["ok"] else 1
        if comando == "serve":
            porta = 4970
            if "--porta" in resto:
                porta = int(resto[resto.index("--porta") + 1])
            serve(porta)
            return 0
        if comando == "grafico":
            destino = Path(resto[0]) if resto else Path("assets/grafico.svg")
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(grafico_demo(), encoding="utf-8")
            print(f"gráfico escrito em {destino}")
            return 0
        if comando in ("help", "--help", "-h"):
            print(AJUDA, end="")
            return 0
        print(f"comando desconhecido: {comando}\n\n{AJUDA}", file=sys.stderr, end="")
        return 2
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
