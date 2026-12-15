#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) a partir da demo real.

Roda `./bin/ara497 demo`, captura a saída e desenha a bancada com PIL:
gerador à esquerda, osciloscópio à direita, linhas da demo aparecendo
quadro a quadro no GIF. Sem latência nem porta efêmera no texto.
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
LARG, ALT = 820, 460
FONTE = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONTE_NEGRITO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def fonte(tamanho, negrito=False):
    return ImageFont.truetype(FONTE_NEGRITO if negrito else FONTE, tamanho)


def saida_demo():
    proc = subprocess.run([str(RAIZ / "bin" / "ara497"), "demo"],
                          capture_output=True, text=True, check=True)
    return [l for l in proc.stdout.splitlines() if l.strip()]


def quadro(linhas_visiveis, total):
    img = Image.new("RGB", (LARG, ALT), (23, 25, 29))
    d = ImageDraw.Draw(img)
    # chassi da bancada
    d.rounded_rectangle([14, 14, LARG - 14, ALT - 14], 16,
                        fill=(46, 50, 58), outline=(16, 18, 22), width=2)
    for x, y in [(30, 30), (LARG - 30, 30), (30, ALT - 30), (LARG - 30, ALT - 30)]:
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(140, 146, 154),
                  outline=(43, 46, 52))
        d.line([x - 5, y + 4, x + 5, y - 4], fill=(43, 46, 52), width=2)
    d.text((44, 34), "497 BANCADA", font=fonte(27, True), fill=(232, 227, 213))
    d.text((44, 68), "injete um sinal na sua API e leia a resposta",
           font=fonte(13), fill=(154, 163, 173))
    d.rounded_rectangle([612, 36, 776, 62], 4, fill=(201, 162, 39))
    d.text((626, 41), "127.0.0.1:4970", font=fonte(14, True), fill=(14, 15, 17))
    # tela do osciloscópio
    d.rounded_rectangle([44, 98, 776, 252], 14, fill=(58, 63, 71))
    d.rounded_rectangle([56, 110, 764, 240], 9, fill=(11, 31, 20))
    for i in range(1, 10):
        gx = 56 + (764 - 56) * i // 10
        d.line([gx, 110, gx, 240], fill=(29, 77, 51))
    for i in range(1, 4):
        gy = 110 + (240 - 110) * i // 4
        d.line([56, gy, 764, gy], fill=(29, 77, 51))
    # onda: degraus dos 7 status da demo (200,200,200,200,200,201,404)
    status = [200, 200, 200, 200, 200, 201, 404]
    mostrados = max(1, min(7, linhas_visiveis - 2)) if linhas_visiveis > 2 else 1
    pontos = []
    passo = (764 - 56) / 7
    for i, s in enumerate(status[:mostrados]):
        frac = min(max((s - 100) / 400, 0), 1)
        y = 240 - 22 - frac * (240 - 110 - 44)
        xa, xb = 56 + i * passo + 10, 56 + (i + 1) * passo - 10
        pontos += [(xa, y), (xb, y)]
        cor = (87, 255, 138)
        d.ellipse([(xa + xb) / 2 - 5, y - 5, (xa + xb) / 2 + 5, y + 5], fill=cor)
        d.text(((xa + xb) / 2 - 16, y - 26), str(s),
               font=fonte(14, True), fill=(184, 255, 208))
    if len(pontos) > 1:
        d.line(pontos, fill=(87, 255, 138), width=3)
    # LEDs
    feito = linhas_visiveis >= total
    d.ellipse([44, 264, 58, 278], fill=(87, 255, 138) if feito else (58, 63, 71))
    d.text((64, 264), "PASSOU", font=fonte(11), fill=(154, 163, 173))
    d.ellipse([150, 264, 164, 278], fill=(58, 63, 71))
    d.text((170, 264), "FALHOU", font=fonte(11), fill=(154, 163, 173))
    d.ellipse([256, 264, 270, 278],
              fill=(58, 63, 71) if feito else (255, 212, 121))
    d.text((276, 264), "MEDINDO", font=fonte(11), fill=(154, 163, 173))
    return img, d


def main():
    linhas = saida_demo()
    total = len(linhas)
    quadros = []
    for visiveis in range(1, total + 1):
        img, d = quadro(visiveis, total)
        y = 292
        for linha in linhas[:visiveis][-7:]:
            cor = (184, 255, 208) if "PASSOU" in linha else \
                  (255, 212, 121) if "Resumo" in linha else (201, 207, 214)
            d.text((44, y), linha[:88], font=fonte(14), fill=cor)
            y += 20
        quadros.append(img)
    # segura o quadro final
    quadros += [quadros[-1]] * 6
    destino = RAIZ / "assets"
    destino.mkdir(exist_ok=True)
    quadros[-1].save(destino / "print.png")
    duracoes = [800] * (len(quadros) - 1) + [2200]
    quadros[0].save(destino / "demo.gif", save_all=True,
                    append_images=quadros[1:], duration=duracoes, loop=0)
    print(f"print.png e demo.gif gerados ({LARG}x{ALT}, "
          f"{len(quadros)} quadros, demo com {total} linhas)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
