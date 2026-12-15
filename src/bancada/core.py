"""Núcleo do ARA 497 Bancada — testador de APIs HTTP 100% local.

Só chama a URL que o usuário mandar testar. A demo e os testes sobem um
servidor efêmero em 127.0.0.1 dentro do próprio processo: nenhuma rede
externa é tocada sem ordem explícita do usuário.
"""
from __future__ import annotations

import json
import re
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

METODOS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
TIPOS_ASSERCAO = (
    "status", "corpo_contem", "cabecalho_contem", "json_igual",
    "json_contem", "json_tipo", "json_existe", "tempo_max_ms",
)
_VAR = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")
_TIPOS_JSON = {
    "texto": str, "numero": (int, float), "lista": list,
    "objeto": dict, "booleano": bool,
}


def substituir(texto, variaveis):
    """Troca {{nome}} pelos valores de `variaveis`. Erro se faltar alguma."""
    if not isinstance(texto, str):
        return texto

    def troca(m):
        nome = m.group(1)
        if nome not in variaveis:
            raise ValueError(f"variável não definida: {nome}")
        return str(variaveis[nome])

    return _VAR.sub(troca, texto)


def _substituir_obj(obj, variaveis):
    if isinstance(obj, str):
        return substituir(obj, variaveis)
    if isinstance(obj, dict):
        return {k: _substituir_obj(v, variaveis) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_substituir_obj(v, variaveis) for v in obj]
    return obj


def caminho_json(dados, caminho):
    """Lê '$.a.b[0].c'. Levanta KeyError/IndexError/TypeError se não existir."""
    if not isinstance(caminho, str) or not caminho.startswith("$"):
        raise ValueError(f"caminho JSON inválido: {caminho!r} (comece com $)")
    atual = dados
    resto = caminho[1:]
    for token in re.findall(r"\.([A-Za-z_][A-Za-z0-9_]*)|\[(\d+)\]", resto):
        chave, indice = token
        if chave:
            if not isinstance(atual, dict) or chave not in atual:
                raise KeyError(caminho)
            atual = atual[chave]
        else:
            atual = atual[int(indice)]
    if re.sub(r"\.[A-Za-z_][A-Za-z0-9_]*|\[\d+\]", "", resto):
        raise ValueError(f"caminho JSON inválido: {caminho!r}")
    return atual


def avaliar_assercao(assercao, resposta):
    """Avalia uma asserção contra {status, cabecalhos, corpo, json, tempo_ms}."""
    tipo = assercao.get("tipo")
    esperado = assercao.get("esperado")
    passou, detalhe = False, ""
    try:
        if tipo == "status":
            passou = resposta.get("status") == esperado
            detalhe = f"status {resposta.get('status')} (esperado {esperado})"
        elif tipo == "corpo_contem":
            passou = str(esperado) in (resposta.get("corpo") or "")
            detalhe = f"corpo {'contém' if passou else 'não contém'} {esperado!r}"
        elif tipo == "cabecalho_contem":
            nome = str(assercao.get("cabecalho", "")).lower()
            valor = (resposta.get("cabecalhos") or {}).get(nome, "")
            passou = str(esperado) in valor
            detalhe = f"cabeçalho {nome}: {valor!r}"
        elif tipo in ("json_igual", "json_contem", "json_tipo", "json_existe"):
            valor = caminho_json(resposta.get("json"), assercao.get("caminho", "$"))
            if tipo == "json_igual":
                passou = valor == esperado
            elif tipo == "json_contem":
                passou = esperado in valor
            elif tipo == "json_existe":
                passou = True
            else:  # json_tipo
                if esperado == "nulo":
                    passou = valor is None
                elif esperado == "numero":
                    passou = isinstance(valor, (int, float)) and not isinstance(valor, bool)
                else:
                    passou = isinstance(valor, _TIPOS_JSON.get(esperado, ()))
            detalhe = f"{assercao.get('caminho')} = {valor!r}"
        elif tipo == "tempo_max_ms":
            tempo = resposta.get("tempo_ms")
            passou = tempo is not None and tempo <= float(esperado)
            detalhe = f"tempo {tempo} ms (teto {esperado} ms)"
        else:
            detalhe = f"tipo de asserção desconhecido: {tipo!r}"
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        passou, detalhe = False, f"não foi possível avaliar: {exc}"
    descricao = assercao.get("descricao") or _descricao_padrao(assercao)
    return {"tipo": tipo, "descricao": descricao, "passou": bool(passou),
            "detalhe": detalhe}


def _descricao_padrao(assercao):
    tipo = assercao.get("tipo")
    if tipo == "status":
        return f"status é {assercao.get('esperado')}"
    if tipo == "corpo_contem":
        return f"corpo contém {assercao.get('esperado')!r}"
    if tipo == "cabecalho_contem":
        return f"cabeçalho {assercao.get('cabecalho')} contém {assercao.get('esperado')!r}"
    if tipo == "json_igual":
        return f"{assercao.get('caminho')} é {assercao.get('esperado')!r}"
    if tipo == "json_contem":
        return f"{assercao.get('caminho')} contém {assercao.get('esperado')!r}"
    if tipo == "json_tipo":
        return f"{assercao.get('caminho')} é {assercao.get('esperado')}"
    if tipo == "json_existe":
        return f"{assercao.get('caminho')} existe"
    if tipo == "tempo_max_ms":
        return f"responde em até {assercao.get('esperado')} ms"
    return str(tipo)


def validar_requisicao(req, indice=0):
    if not isinstance(req, dict):
        raise ValueError(f"requisição {indice}: precisa ser um objeto JSON")
    metodo = str(req.get("metodo", "GET")).upper()
    if metodo not in METODOS:
        raise ValueError(f"requisição {indice}: método inválido {metodo!r} "
                         f"(use um de {', '.join(METODOS)})")
    url = req.get("url")
    if not isinstance(url, str) or not url.strip():
        raise ValueError(f"requisição {indice}: 'url' é obrigatória")
    cabecalhos = req.get("cabecalhos") or {}
    if not isinstance(cabecalhos, dict):
        raise ValueError(f"requisição {indice}: 'cabecalhos' precisa ser um objeto")
    assercoes = req.get("assercoes") or []
    if not isinstance(assercoes, list):
        raise ValueError(f"requisição {indice}: 'assercoes' precisa ser uma lista")
    for a in assercoes:
        if not isinstance(a, dict) or a.get("tipo") not in TIPOS_ASSERCAO:
            raise ValueError(f"requisição {indice}: asserção inválida {a!r} "
                             f"(tipos: {', '.join(TIPOS_ASSERCAO)})")
    extrair = req.get("extrair") or {}
    if not isinstance(extrair, dict):
        raise ValueError(f"requisição {indice}: 'extrair' precisa ser um objeto")
    return {
        "nome": str(req.get("nome") or f"requisição {indice + 1}"),
        "metodo": metodo,
        "url": url,
        "cabecalhos": {str(k): str(v) for k, v in cabecalhos.items()},
        "corpo": req.get("corpo"),
        "assercoes": assercoes,
        "extrair": {str(k): str(v) for k, v in extrair.items()},
    }


def validar_colecao(obj):
    """Normaliza uma coleção {nome, variaveis, requisicoes} ou 1 requisição solta."""
    if not isinstance(obj, dict):
        raise ValueError("a coleção precisa ser um objeto JSON")
    if "requisicoes" not in obj and "url" in obj:
        obj = {"nome": obj.get("nome", "requisição avulsa"),
               "variaveis": obj.get("variaveis") or {}, "requisicoes": [obj]}
    requisicoes = obj.get("requisicoes")
    if not isinstance(requisicoes, list) or not requisicoes:
        raise ValueError("'requisicoes' precisa ser uma lista com ao menos 1 item")
    variaveis = obj.get("variaveis") or {}
    if not isinstance(variaveis, dict):
        raise ValueError("'variaveis' precisa ser um objeto")
    return {
        "nome": str(obj.get("nome") or "coleção sem nome"),
        "variaveis": {str(k): v for k, v in variaveis.items()},
        "requisicoes": [validar_requisicao(r, i) for i, r in enumerate(requisicoes)],
    }


def executar_requisicao(req, variaveis, timeout=10.0):
    """Dispara UMA requisição (a que o usuário mandou) e avalia as asserções."""
    req = validar_requisicao(req)
    resultado = {"nome": req["nome"], "metodo": req["metodo"], "url": req["url"],
                 "status": None, "tempo_ms": None, "ok": False,
                 "assercoes": [], "corpo": "", "cabecalhos": {}, "erro": None}
    try:
        url = substituir(req["url"], variaveis)
        cabecalhos = {k: substituir(v, variaveis)
                      for k, v in req["cabecalhos"].items()}
        corpo_obj = _substituir_obj(req["corpo"], variaveis)
    except ValueError as exc:
        resultado["erro"] = str(exc)
        resultado["assercoes"] = [avaliar_assercao(a, resultado)
                                  for a in req["assercoes"]]
        return resultado
    resultado["url"] = url
    if urlparse(url).scheme not in ("http", "https"):
        resultado["erro"] = "só http:// e https:// são aceitos"
        resultado["assercoes"] = [avaliar_assercao(a, resultado)
                                  for a in req["assercoes"]]
        return resultado
    dados = None
    if corpo_obj is not None:
        if isinstance(corpo_obj, (dict, list)):
            dados = json.dumps(corpo_obj, ensure_ascii=False).encode("utf-8")
            cabecalhos.setdefault("Content-Type", "application/json")
        else:
            dados = str(corpo_obj).encode("utf-8")
    pedido = urllib.request.Request(url, data=dados, headers=cabecalhos,
                                    method=req["metodo"])
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as resp:
            status, bruto = resp.status, resp.read()
            resp_cab = {k.lower(): v for k, v in resp.headers.items()}
    except urllib.error.HTTPError as exc:  # 4xx/5xx também é resposta válida
        status, bruto = exc.code, exc.read()
        resp_cab = {k.lower(): v for k, v in (exc.headers or {}).items()}
    except (urllib.error.URLError, OSError, ValueError) as exc:
        resultado["erro"] = f"sem resposta: {exc}"
        resultado["tempo_ms"] = round((time.perf_counter() - inicio) * 1000)
        resultado["assercoes"] = [avaliar_assercao(a, resultado)
                                  for a in req["assercoes"]]
        return resultado
    resultado["tempo_ms"] = round((time.perf_counter() - inicio) * 1000)
    resultado["status"] = status
    resultado["cabecalhos"] = resp_cab
    resultado["corpo"] = bruto.decode("utf-8", errors="replace")
    try:
        resultado["json"] = json.loads(resultado["corpo"]) if resultado["corpo"] else None
    except json.JSONDecodeError:
        resultado["json"] = None
    resultado["assercoes"] = [avaliar_assercao(a, resultado)
                              for a in req["assercoes"]]
    for var, caminho in req["extrair"].items():
        try:
            variaveis[var] = caminho_json(resultado["json"], caminho)
        except (KeyError, IndexError, TypeError, ValueError):
            resultado["erro"] = f"não consegui extrair '{var}' de {caminho}"
    if resultado["assercoes"]:
        resultado["ok"] = all(a["passou"] for a in resultado["assercoes"]) \
            and resultado["erro"] is None
    else:
        resultado["ok"] = status is not None and status < 400 \
            and resultado["erro"] is None
    return resultado


def executar_colecao(colecao, variaveis_extra=None, timeout=10.0):
    colecao = validar_colecao(colecao)
    variaveis = dict(colecao["variaveis"])
    if variaveis_extra:
        variaveis.update(variaveis_extra)
    resultados = [executar_requisicao(r, variaveis, timeout=timeout)
                  for r in colecao["requisicoes"]]
    total_ass = sum(len(r["assercoes"]) for r in resultados)
    passaram = sum(1 for r in resultados for a in r["assercoes"] if a["passou"])
    return {
        "nome": colecao["nome"],
        "total_requisicoes": len(resultados),
        "requisicoes_ok": sum(1 for r in resultados if r["ok"]),
        "total_assercoes": total_ass,
        "assercoes_passaram": passaram,
        "ok": all(r["ok"] for r in resultados),
        "resultados": resultados,
        "variaveis": variaveis,
    }


class Historico:
    """Registro em memória das execuções desta sessão (nada vai para disco)."""

    def __init__(self, teto=100):
        self.teto = teto
        self._itens = []
        self._seq = 0
        self._lock = threading.Lock()

    def registrar(self, resultado_colecao):
        with self._lock:
            self._seq += 1
            item = {
                "id": self._seq,
                "hora": time.strftime("%H:%M:%S"),
                "colecao": resultado_colecao["nome"],
                "requisicoes_ok": resultado_colecao["requisicoes_ok"],
                "total_requisicoes": resultado_colecao["total_requisicoes"],
                "assercoes_passaram": resultado_colecao["assercoes_passaram"],
                "total_assercoes": resultado_colecao["total_assercoes"],
                "ok": resultado_colecao["ok"],
                "status": [r["status"] for r in resultado_colecao["resultados"]],
            }
            self._itens.append(item)
            del self._itens[:-self.teto]
            return item

    def listar(self):
        with self._lock:
            return list(reversed(self._itens))

    def limpar(self):
        with self._lock:
            self._itens.clear()


# ---------------------------------------------------------------- demo local
_PRODUTOS = [
    {"id": 7, "nome": "teclado", "preco": 199.9, "estoque": 14},
    {"id": 8, "nome": "mouse", "preco": 89.9, "estoque": 32},
    {"id": 9, "nome": "monitor", "preco": 899.0, "estoque": 5},
]


class _LojaDemo(BaseHTTPRequestHandler):
    """API de mentirinha da demo: dados fixos, só em 127.0.0.1, porta efêmera."""

    def log_message(self, *args):  # silêncio: demo determinística e limpa
        pass

    def _json(self, status, obj, extras=None):
        corpo = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        for k, v in (extras or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def _corpo(self):
        tamanho = int(self.headers.get("Content-Length") or 0)
        bruto = self.rfile.read(tamanho) if tamanho else b""
        try:
            return json.loads(bruto) if bruto else {}
        except json.JSONDecodeError:
            return {}

    def do_GET(self):
        rota = urlparse(self.path).path
        if rota == "/saude":
            self._json(200, {"status": "ok", "servico": "loja-demo", "versao": 3})
        elif rota == "/produtos":
            self._json(200, {"total": len(_PRODUTOS), "produtos": _PRODUTOS})
        elif rota == "/produtos/7":
            self._json(200, _PRODUTOS[0])
        elif rota == "/protegido":
            if self.headers.get("Authorization") == "Bearer demo-token-497":
                self._json(200, {"acesso": "liberado", "usuario": "operador"})
            else:
                self._json(401, {"erro": "sem token"})
        else:
            self._json(404, {"erro": "não encontrado"})

    def do_POST(self):
        rota = urlparse(self.path).path
        dados = self._corpo()
        if rota == "/login":
            self._json(200, {"token": "demo-token-497",
                             "usuario": dados.get("usuario", "operador")})
        elif rota == "/pedidos":
            self._json(201, {"id": 1001, "estado": "criado", "recebido": dados},
                       extras={"X-Pedido": "1001"})
        else:
            self._json(404, {"erro": "não encontrado"})


def colecao_demo(base):
    """Coleção da demo: 7 requisições, 17 asserções, valores fixos."""
    return {
        "nome": "Loja demo",
        "variaveis": {"base": base},
        "requisicoes": [
            {"nome": "Saúde", "metodo": "GET", "url": "{{base}}/saude",
             "assercoes": [
                 {"tipo": "status", "esperado": 200},
                 {"tipo": "json_igual", "caminho": "$.status", "esperado": "ok"},
                 {"tipo": "json_igual", "caminho": "$.versao", "esperado": 3}]},
            {"nome": "Lista produtos", "metodo": "GET", "url": "{{base}}/produtos",
             "assercoes": [
                 {"tipo": "status", "esperado": 200},
                 {"tipo": "json_igual", "caminho": "$.total", "esperado": 3},
                 {"tipo": "json_igual", "caminho": "$.produtos[0].nome",
                  "esperado": "teclado"}]},
            {"nome": "Produto 7", "metodo": "GET", "url": "{{base}}/produtos/7",
             "assercoes": [
                 {"tipo": "status", "esperado": 200},
                 {"tipo": "json_igual", "caminho": "$.estoque", "esperado": 14}]},
            {"nome": "Login", "metodo": "POST", "url": "{{base}}/login",
             "corpo": {"usuario": "operador"},
             "extrair": {"token": "$.token"},
             "assercoes": [
                 {"tipo": "status", "esperado": 200},
                 {"tipo": "json_existe", "caminho": "$.token"}]},
            {"nome": "Área protegida", "metodo": "GET", "url": "{{base}}/protegido",
             "cabecalhos": {"Authorization": "Bearer {{token}}"},
             "assercoes": [
                 {"tipo": "status", "esperado": 200},
                 {"tipo": "json_igual", "caminho": "$.acesso",
                  "esperado": "liberado"}]},
            {"nome": "Cria pedido", "metodo": "POST", "url": "{{base}}/pedidos",
             "corpo": {"produto": 7, "qtd": 2},
             "assercoes": [
                 {"tipo": "status", "esperado": 201},
                 {"tipo": "json_igual", "caminho": "$.id", "esperado": 1001},
                 {"tipo": "cabecalho_contem", "cabecalho": "X-Pedido",
                  "esperado": "1001"}]},
            {"nome": "Rota inexistente", "metodo": "GET", "url": "{{base}}/nada",
             "assercoes": [
                 {"tipo": "status", "esperado": 404},
                 {"tipo": "json_contem", "caminho": "$.erro", "esperado": "não"}]},
        ],
    }


def rodar_demo():
    """Sobe a loja demo em 127.0.0.1 (porta efêmera), roda a coleção e desliga."""
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), _LojaDemo)
    fio = threading.Thread(target=servidor.serve_forever, daemon=True)
    fio.start()
    try:
        base = f"http://127.0.0.1:{servidor.server_address[1]}"
        return executar_colecao(colecao_demo(base))
    finally:
        servidor.shutdown()
        servidor.server_close()
