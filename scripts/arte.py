#!/usr/bin/env python3
"""Converte a arte do banner original (assets/banner.jpg) num mosaico SVG.

Roda uma vez só (precisa do Pillow): gera assets/arte-figura.svg, que o scripts/banner.py embute no banner.
Os logos antigos do canto superior esquerdo e todo o texto ficam de fora.
"""
import colorsys
import sys
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
CEL = 4  # tamanho do ladrilho, em pixels da imagem de 1024x440
TONS = ["#465160", "#6b7987", "#92a0ad", "#b6c5d0", "#e6eff2"]


def mosaico(im, caixa, ignorar=()):
    x0, y0, x1, y1 = caixa
    px = im.load()
    linhas = []
    for gy, y in enumerate(range(y0, y1, CEL)):
        linha = []
        for x in range(x0, x1, CEL):
            if any(a <= x < c and b <= y < d for a, b, c, d in ignorar):
                linha.append(None)
                continue
            r = g = b = n = 0
            for yy in range(y, min(y + CEL, y1)):
                for xx in range(x, min(x + CEL, x1)):
                    p = px[xx, yy]
                    r, g, b, n = r + p[0], g + p[1], b + p[2], n + 1
            r, g, b = r / n, g / n, b / n
            h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            lum = 0.3 * r + 0.59 * g + 0.11 * b
            # só a arte em cinza-azulado; texto colorido (laranja, ciano) sai
            if lum < 52 or s > 0.38:
                linha.append(None)
                continue
            nivel = min(len(TONS) - 1, int((lum - 52) / (205 - 52) * len(TONS)))
            linha.append(nivel)
        linhas.append(linha)
    # junta ladrilhos vizinhos de mesmo tom num retângulo só
    rects = []
    for gy, linha in enumerate(linhas):
        gx = 0
        while gx < len(linha):
            t = linha[gx]
            if t is None:
                gx += 1
                continue
            ini = gx
            while gx < len(linha) and linha[gx] == t:
                gx += 1
            rects.append((ini * CEL, gy * CEL, (gx - ini) * CEL, t))
    w, h = x1 - x0, y1 - y0
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">']
    for t, cor in enumerate(TONS):
        out.append(f'<g fill="{cor}">')
        out += [f'<rect x="{x}" y="{y}" width="{rw}" height="{CEL}"/>' for x, y, rw, tt in rects if tt == t]
        out.append("</g>")
    out.append("</svg>")
    return "\n".join(out), len(rects)


def main():
    im = Image.open(RAIZ / "assets" / "banner.jpg").convert("RGB")
    logos = (0, 0, 96, 136)
    texto = (500, 0, 600, 362)
    for nome, caixa, ign in (("arte-figura.svg", (0, 40, 600, 440), (logos, texto)),):
        svg, n = mosaico(im, caixa, ign)
        (RAIZ / "assets" / nome).write_text(svg, encoding="utf-8")
        print(nome, n, "retângulos", len(svg) // 1024, "KB")


if __name__ == "__main__":
    sys.exit(main())
