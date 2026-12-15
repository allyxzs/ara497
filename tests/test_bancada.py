"""Testes do ARA 497 Bancada — tudo offline, servidores só em 127.0.0.1."""
import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bancada.core import (  # noqa: E402
    Historico, avaliar_assercao, caminho_json, colecao_demo,
    executar_colecao, executar_requisicao, rodar_demo, substituir,
    validar_colecao,
)
from bancada.grafico import gerar_svg, grafico_demo  # noqa: E402
from bancada.report import formatar  # noqa: E402
from bancada.server import criar_servidor  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]


def chamar(url, metodo="GET", corpo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    pedido = urllib.request.Request(
        url, data=dados, method=metodo,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(pedido, timeout=5) as resp:
            return resp.status, resp.read().decode()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode()


class TestVariaveisECaminhos(unittest.TestCase):
    def test_substituir(self):
        self.assertEqual(substituir("{{base}}/x/{{ id }}",
                                    {"base": "http://a", "id": 7}),
                         "http://a/x/7")

    def test_substituir_faltando(self):
        with self.assertRaises(ValueError):
            substituir("{{nada}}", {})

    def test_caminho_json(self):
        dados = {"a": {"b": [{"c": 42}]}}
        self.assertEqual(caminho_json(dados, "$.a.b[0].c"), 42)
        self.assertEqual(caminho_json(dados, "$"), dados)

    def test_caminho_json_invalido(self):
        with self.assertRaises((ValueError, KeyError)):
            caminho_json({"a": 1}, "a")
        with self.assertRaises(KeyError):
            caminho_json({"a": 1}, "$.z")


class TestAssercoes(unittest.TestCase):
    RESP = {"status": 201, "cabecalhos": {"x-pedido": "1001"},
            "corpo": '{"id": 1001, "nome": "teclado", "tags": ["a"]}',
            "json": {"id": 1001, "nome": "teclado", "tags": ["a"],
                     "preco": 9.5, "ativo": True, "extra": None},
            "tempo_ms": 12}

    def test_todos_os_tipos_passando(self):
        casos = [
            {"tipo": "status", "esperado": 201},
            {"tipo": "corpo_contem", "esperado": "teclado"},
            {"tipo": "cabecalho_contem", "cabecalho": "X-Pedido",
             "esperado": "1001"},
            {"tipo": "json_igual", "caminho": "$.id", "esperado": 1001},
            {"tipo": "json_contem", "caminho": "$.nome", "esperado": "tecla"},
            {"tipo": "json_contem", "caminho": "$.tags", "esperado": "a"},
            {"tipo": "json_tipo", "caminho": "$.preco", "esperado": "numero"},
            {"tipo": "json_tipo", "caminho": "$.ativo", "esperado": "booleano"},
            {"tipo": "json_tipo", "caminho": "$.extra", "esperado": "nulo"},
            {"tipo": "json_existe", "caminho": "$.nome"},
            {"tipo": "tempo_max_ms", "esperado": 100},
        ]
        for caso in casos:
            with self.subTest(caso=caso):
                self.assertTrue(avaliar_assercao(caso, self.RESP)["passou"])

    def test_falhas(self):
        self.assertFalse(avaliar_assercao(
            {"tipo": "status", "esperado": 200}, self.RESP)["passou"])
        self.assertFalse(avaliar_assercao(
            {"tipo": "json_igual", "caminho": "$.id", "esperado": 2},
            self.RESP)["passou"])
        self.assertFalse(avaliar_assercao(
            {"tipo": "json_existe", "caminho": "$.sumiu"}, self.RESP)["passou"])
        self.assertFalse(avaliar_assercao(
            {"tipo": "tempo_max_ms", "esperado": 1}, self.RESP)["passou"])


class TestValidacao(unittest.TestCase):
    def test_colecao_vazia(self):
        with self.assertRaises(ValueError):
            validar_colecao({"requisicoes": []})

    def test_metodo_invalido(self):
        with self.assertRaises(ValueError):
            validar_colecao({"requisicoes": [
                {"metodo": "VOAR", "url": "http://127.0.0.1/x"}]})

    def test_assercao_invalida(self):
        with self.assertRaises(ValueError):
            validar_colecao({"requisicoes": [
                {"url": "http://127.0.0.1/x",
                 "assercoes": [{"tipo": "magia"}]}]})

    def test_requisicao_solta_vira_colecao(self):
        colecao = validar_colecao({"url": "http://127.0.0.1/x"})
        self.assertEqual(len(colecao["requisicoes"]), 1)
        self.assertEqual(colecao["requisicoes"][0]["metodo"], "GET")

    def test_esquema_recusado_sem_rede(self):
        resultado = executar_requisicao(
            {"url": "file:///etc/passwd"}, {})
        self.assertFalse(resultado["ok"])
        self.assertIn("http", resultado["erro"])


class TestDemo(unittest.TestCase):
    def test_demo_valores_ancora(self):
        resultado = rodar_demo()
        self.assertTrue(resultado["ok"])
        self.assertEqual(resultado["total_requisicoes"], 7)
        self.assertEqual(resultado["requisicoes_ok"], 7)
        self.assertEqual(resultado["total_assercoes"], 17)
        self.assertEqual(resultado["assercoes_passaram"], 17)
        self.assertEqual([r["status"] for r in resultado["resultados"]],
                         [200, 200, 200, 200, 200, 201, 404])
        self.assertEqual(resultado["variaveis"]["token"], "demo-token-497")

    def test_demo_deterministica(self):
        self.assertEqual(formatar(rodar_demo()), formatar(rodar_demo()))

    def test_relatorio_sem_porta_nem_latencia(self):
        texto = formatar(rodar_demo())
        self.assertIn("7/7 requisições ok · 17/17 asserções passaram", texto)
        self.assertNotIn("127.0.0.1:", texto)
        self.assertNotIn(" ms", texto)

    def test_grafico_byte_a_byte(self):
        esperado = (RAIZ / "assets" / "grafico.svg").read_text(encoding="utf-8")
        self.assertEqual(grafico_demo(), esperado)
        self.assertEqual(gerar_svg(rodar_demo()), esperado)

    def test_falha_de_assercao_e_detectada(self):
        colecao = colecao_demo("http://127.0.0.1:9")  # porta fechada
        resultado = executar_colecao(colecao, timeout=2)
        self.assertFalse(resultado["ok"])
        self.assertEqual(resultado["requisicoes_ok"], 0)


class TestHistorico(unittest.TestCase):
    def test_registra_e_limpa(self):
        hist = Historico(teto=2)
        resultado = rodar_demo()
        for _ in range(3):
            hist.registrar(resultado)
        itens = hist.listar()
        self.assertEqual(len(itens), 2)  # teto respeitado
        self.assertEqual(itens[0]["status"], [200, 200, 200, 200, 200, 201, 404])
        hist.limpar()
        self.assertEqual(hist.listar(), [])


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = criar_servidor(0)
        cls.base = f"http://127.0.0.1:{cls.servidor.server_address[1]}"
        cls.fio = threading.Thread(target=cls.servidor.serve_forever,
                                   daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()

    def test_pagina_e_saude(self):
        status, corpo = chamar(self.base + "/")
        self.assertEqual(status, 200)
        self.assertIn("BANCADA", corpo)
        self.assertIn("Osciloscópio", corpo)
        status, corpo = chamar(self.base + "/api/saude")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(corpo)["agente"], 497)

    def test_demo_pela_api_e_historico(self):
        chamar(self.base + "/api/historico/limpar", "POST", {})
        status, corpo = chamar(self.base + "/api/demo", "POST", {})
        self.assertEqual(status, 200)
        resultado = json.loads(corpo)["resultado"]
        self.assertEqual(resultado["assercoes_passaram"], 17)
        status, corpo = chamar(self.base + "/api/historico")
        self.assertEqual(len(json.loads(corpo)["historico"]), 1)

    def test_executar_colecao_invalida_400(self):
        status, _ = chamar(self.base + "/api/executar", "POST",
                           {"colecao": {"requisicoes": []}})
        self.assertEqual(status, 400)
        status, _ = chamar(self.base + "/api/executar", "POST", {})
        self.assertEqual(status, 400)

    def test_404_e_405(self):
        self.assertEqual(chamar(self.base + "/nada")[0], 404)
        self.assertEqual(chamar(self.base + "/api/saude", "PUT", {})[0], 405)
        self.assertEqual(chamar(self.base + "/api/executar")[0], 405)

    def test_exemplo(self):
        status, corpo = chamar(self.base + "/api/exemplo")
        self.assertEqual(status, 200)
        colecao = json.loads(corpo)["colecao"]
        self.assertEqual(len(colecao["requisicoes"]), 7)


if __name__ == "__main__":
    unittest.main()
