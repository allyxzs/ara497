"""Gráfico SVG da Bancada: a tela do osciloscópio com o sinal da demo.

Gerado só dos status e das contagens de asserções (nada de latência),
então o arquivo é byte a byte idêntico a cada geração.
"""
import html

from .core import rodar_demo


def gerar_svg(resultado):
    resultados = resultado["resultados"]
    larg, alt = 820, 460
    x0, y0, x1, y1 = 70, 90, 770, 300  # tela do osciloscópio
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{larg}" height="{alt}" '
        f'viewBox="0 0 {larg} {alt}">',
        f'<rect width="{larg}" height="{alt}" fill="#23262b"/>',
        '<text x="70" y="48" font-family="monospace" font-size="24" '
        'fill="#e8e3d5">ARA 497 · BANCADA</text>',
        '<text x="70" y="72" font-family="monospace" font-size="13" '
        'fill="#9aa3ad">sinal da coleção demo: um degrau por resposta HTTP</text>',
        # moldura e tela
        f'<rect x="{x0-14}" y="{y0-14}" width="{x1-x0+28}" height="{y1-y0+28}" '
        'rx="18" fill="#3a3f47"/>',
        f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="10" '
        'fill="#0b1f14"/>',
    ]
    # grade do osciloscópio
    for i in range(1, 10):
        gx = x0 + (x1 - x0) * i // 10
        partes.append(f'<line x1="{gx}" y1="{y0}" x2="{gx}" y2="{y1}" '
                      'stroke="#1d4d33" stroke-width="1"/>')
    for i in range(1, 5):
        gy = y0 + (y1 - y0) * i // 5
        partes.append(f'<line x1="{x0}" y1="{gy}" x2="{x1}" y2="{gy}" '
                      'stroke="#1d4d33" stroke-width="1"/>')
    # forma de onda: altura do degrau = status (200 baixo, 404 alto)
    n = len(resultados)
    passo = (x1 - x0) / max(n, 1)

    def altura(status):
        s = status or 0
        frac = min(max((s - 100) / 400, 0), 1)  # 100→base, 500→topo
        return y1 - 24 - frac * (y1 - y0 - 48)

    pontos = [f"{x0 + 10},{altura(resultados[0]['status']):.0f}"] if n else []
    for i, r in enumerate(resultados):
        xa = x0 + i * passo + 10
        xb = x0 + (i + 1) * passo - 10
        y = altura(r["status"])
        pontos.append(f"{xa:.0f},{y:.0f}")
        pontos.append(f"{xb:.0f},{y:.0f}")
        cor = "#57ff8a" if r["ok"] else "#ff5a4e"
        partes.append(f'<circle cx="{(xa+xb)/2:.0f}" cy="{y:.0f}" r="5" fill="{cor}"/>')
        partes.append(
            f'<text x="{(xa+xb)/2:.0f}" y="{y-14:.0f}" text-anchor="middle" '
            f'font-family="monospace" font-size="14" fill="#b8ffd0">'
            f'{r["status"]}</text>')
        nome = html.escape(r["nome"])
        partes.append(
            f'<text x="{(xa+xb)/2:.0f}" y="{y1+34}" text-anchor="middle" '
            f'font-family="monospace" font-size="11" fill="#c9cfd6">{nome}</text>')
        passaram = sum(1 for a in r["assercoes"] if a["passou"])
        partes.append(
            f'<text x="{(xa+xb)/2:.0f}" y="{y1+52}" text-anchor="middle" '
            f'font-family="monospace" font-size="11" fill="#8b939e">'
            f'{passaram}/{len(r["assercoes"])} asserções</text>')
    if pontos:
        partes.insert(len(partes) - 3 * n,
                      '<polyline fill="none" stroke="#57ff8a" stroke-width="3" '
                      f'points="{" ".join(pontos)}"/>')
    resumo = (f"{resultado['requisicoes_ok']}/{resultado['total_requisicoes']} "
              f"requisições ok · {resultado['assercoes_passaram']}/"
              f"{resultado['total_assercoes']} asserções passaram")
    partes.append(
        f'<text x="70" y="425" font-family="monospace" font-size="15" '
        f'fill="#ffd479">{html.escape(resumo)}</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"


def grafico_demo():
    return gerar_svg(rodar_demo())
