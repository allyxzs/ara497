"""Servidor web da Bancada — só em 127.0.0.1:4970, API JSON 200/400/404/405."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from . import __version__
from .core import Historico, colecao_demo, executar_colecao, rodar_demo
from .web import PAGINA

HISTORICO = Historico()

_ROTAS = {
    "/": {"GET"},
    "/api/saude": {"GET"},
    "/api/exemplo": {"GET"},
    "/api/historico": {"GET"},
    "/api/historico/limpar": {"POST"},
    "/api/executar": {"POST"},
    "/api/demo": {"POST"},
}


def _publico(resultado):
    """Resultado sem o corpo gigante: corta cada resposta em 4000 caracteres."""
    copia = dict(resultado)
    copia["resultados"] = [
        {**r, "corpo": (r.get("corpo") or "")[:4000]}
        for r in resultado["resultados"]]
    return copia


class Manipulador(BaseHTTPRequestHandler):
    server_version = "ARA497-Bancada"

    def log_message(self, *args):
        pass

    def _envia(self, status, corpo, tipo="application/json; charset=utf-8"):
        dados = corpo if isinstance(corpo, bytes) else corpo.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def _json(self, status, obj):
        self._envia(status, json.dumps(obj, ensure_ascii=False))

    def _corpo_json(self):
        tamanho = int(self.headers.get("Content-Length") or 0)
        bruto = self.rfile.read(tamanho) if tamanho else b""
        if not bruto:
            return {}
        return json.loads(bruto.decode("utf-8"))

    def _trata(self, metodo):
        rota = urlparse(self.path).path
        if rota not in _ROTAS:
            return self._json(404, {"erro": f"rota não encontrada: {rota}"})
        if metodo not in _ROTAS[rota]:
            return self._json(405, {"erro": f"método {metodo} não permitido em {rota}",
                                    "permitidos": sorted(_ROTAS[rota])})
        try:
            if rota == "/":
                return self._envia(200, PAGINA, "text/html; charset=utf-8")
            if rota == "/api/saude":
                return self._json(200, {"ok": True, "agente": 497,
                                        "nome": "Bancada", "versao": __version__})
            if rota == "/api/exemplo":
                return self._json(200, {"colecao": colecao_demo(
                    "http://127.0.0.1:8000")})
            if rota == "/api/historico":
                return self._json(200, {"historico": HISTORICO.listar()})
            if rota == "/api/historico/limpar":
                HISTORICO.limpar()
                return self._json(200, {"ok": True, "historico": []})
            if rota == "/api/demo":
                resultado = rodar_demo()
                HISTORICO.registrar(resultado)
                return self._json(200, {"resultado": _publico(resultado)})
            # /api/executar
            dados = self._corpo_json()
            colecao = dados.get("colecao", dados)
            if not isinstance(colecao, dict) or not colecao:
                return self._json(400, {"erro": "mande {\"colecao\": {...}} "
                                        "com 'requisicoes'"})
            variaveis = dados.get("variaveis") or None
            if variaveis is not None and not isinstance(variaveis, dict):
                return self._json(400, {"erro": "'variaveis' precisa ser um objeto"})
            resultado = executar_colecao(colecao, variaveis_extra=variaveis)
            HISTORICO.registrar(resultado)
            return self._json(200, {"resultado": _publico(resultado)})
        except (json.JSONDecodeError, UnicodeDecodeError):
            return self._json(400, {"erro": "corpo não é JSON válido"})
        except ValueError as exc:
            return self._json(400, {"erro": str(exc)})

    def do_GET(self):
        self._trata("GET")

    def do_POST(self):
        self._trata("POST")

    def do_PUT(self):
        self._trata("PUT")

    def do_PATCH(self):
        self._trata("PATCH")

    def do_DELETE(self):
        self._trata("DELETE")


def criar_servidor(porta=4970):
    return ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)


def serve(porta=4970):
    servidor = criar_servidor(porta)
    print(f"ARA 497 · Bancada em http://127.0.0.1:{porta} "
          "(só nesta máquina; Ctrl+C para desligar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nBancada desligada.")
    finally:
        servidor.server_close()
