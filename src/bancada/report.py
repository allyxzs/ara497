"""Relatório em texto da Bancada — sem latência nem porta efêmera,
para a demo ser byte a byte determinística em qualquer máquina."""
from urllib.parse import urlparse


def formatar(resultado):
    linhas = [
        "ARA 497 · BANCADA — testador de API local",
        f"coleção: {resultado['nome']} "
        f"({resultado['total_requisicoes']} requisições)",
        "",
    ]
    for i, r in enumerate(resultado["resultados"], 1):
        led = "● PASSOU" if r["ok"] else "○ FALHOU"
        caminho = urlparse(r["url"]).path or "/"
        status = r["status"] if r["status"] is not None else "sem resposta"
        passaram = sum(1 for a in r["assercoes"] if a["passou"])
        linhas.append(
            f"{led}  {i}. {r['nome']} — {r['metodo']} {caminho} → {status} · "
            f"{passaram}/{len(r['assercoes'])} asserções")
        for a in r["assercoes"]:
            if not a["passou"]:
                linhas.append(f"        ✗ {a['descricao']} ({a['detalhe']})")
        if r.get("erro"):
            linhas.append(f"        erro: {r['erro']}")
    linhas += [
        "",
        f"Resumo: {resultado['requisicoes_ok']}/{resultado['total_requisicoes']} "
        f"requisições ok · {resultado['assercoes_passaram']}/"
        f"{resultado['total_assercoes']} asserções passaram",
    ]
    extraidas = [k for k in resultado.get("variaveis", {}) if k != "base"]
    if extraidas:
        linhas.append("Variáveis em memória ao final: "
                      + ", ".join(sorted(resultado["variaveis"])))
    return "\n".join(linhas) + "\n"
