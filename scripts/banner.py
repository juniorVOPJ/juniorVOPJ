#!/usr/bin/env python3
"""Gera o banner do perfil a partir de perfil.json.

Uso:
    GH_TOKEN=... python3 scripts/banner.py [saída.svg]

Só biblioteca padrão. Sem token, os números do GitHub aparecem como "—".
O texto é SVG de verdade (não imagem), então tudo vem do perfil.json:
para acrescentar algo, edite o JSON e rode de novo (o workflow faz isso sozinho).
"""
import json
import os
import re
import sys
import textwrap
import urllib.request
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BRT = timezone(timedelta(hours=-3))
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")

LARGURA = 1280
FONTE = 15
CHAR = FONTE * 0.6          # largura de um caractere monoespaçado
LINHA = 22
X_TEXTO = 660
CHAVE = 12                  # largura da coluna de chaves, em caracteres

COR = {
    "fundo": "#1a1d26",
    "chave": "#f0a04b",
    "valor": "#70d8e8",
    "apagado": "#5b6774",
    "claro": "#dfe9ee",
    "ouro": "#B8860B",
}


# ---------------------------------------------------------------- dados


def api(url, corpo=None):
    cab = {"User-Agent": "perfil-banner", "Accept": "application/vnd.github+json"}
    if TOKEN:
        cab["Authorization"] = f"bearer {TOKEN}"
    req = urllib.request.Request(url, data=json.dumps(corpo).encode() if corpo else None, headers=cab)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def numeros(usuario):
    n = {"repos": "—", "seguidores": "—", "contribuicoes": "—"}
    try:
        u = api(f"https://api.github.com/users/{usuario}")
        n["repos"], n["seguidores"] = str(u["public_repos"]), str(u["followers"])
    except Exception as e:  # sem rede ou limite da API: o banner sai mesmo assim
        print("aviso:", e, file=sys.stderr)
    if TOKEN:
        try:
            q = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions}}}}"
            d = api("https://api.github.com/graphql", {"query": q, "variables": {"u": usuario}})
            total = d["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
            n["contribuicoes"] = f"{total:,}".replace(",", ".")
        except Exception as e:
            print("aviso:", e, file=sys.stderr)
    return n


def uptime(desde, hoje):
    ano, mes = (int(x) for x in desde.split("-")[:2])
    meses = (hoje.year - ano) * 12 + hoje.month - mes
    anos, meses = divmod(meses, 12)
    return f"{anos} years, {meses} months" if meses else f"{anos} years"


# ---------------------------------------------------------------- desenho


def logo_zyfr(x, y, d):
    """Marca da ZYFR: círculo escuro, ZY em cima, FR embaixo com o F dourado."""
    r = d / 2
    f = d * 0.3
    return (
        f'<g transform="translate({x} {y})">'
        f'<circle cx="{r}" cy="{r}" r="{r - 1}" fill="#141414" stroke="{COR["ouro"]}" stroke-opacity=".55" stroke-width="1.5"/>'
        f'<g font-family="-apple-system,\'Segoe UI\',Helvetica,Arial,sans-serif" font-weight="700" '
        f'font-size="{f:.1f}" text-anchor="middle" letter-spacing="{f * 0.06:.1f}">'
        f'<text x="{r}" y="{r - f * 0.12:.1f}" fill="#f6f5f2">ZY</text>'
        f'<text x="{r}" y="{r + f * 0.92:.1f}"><tspan fill="{COR["ouro"]}">F</tspan><tspan fill="#f6f5f2">R</tspan></text>'
        f"</g></g>"
    )


def linhas_do_perfil(perfil, valores):
    """Monta as linhas no estilo neofetch: lista de (tipo, chave, valor)."""
    largura_valor = int((LARGURA - 40 - X_TEXTO) / CHAR) - CHAVE - 2
    out = []
    for i, sec in enumerate(perfil["secoes"]):
        if i:
            out.append(("vazio", "", ""))
        out.append(("titulo", sec["titulo"], ""))
        for chave, valor in sec["itens"]:
            valor = valor.format(**valores)
            partes = textwrap.wrap(valor, largura_valor) or [""]
            out.append(("item", chave, partes[0]))
            out += [("cont", "", p) for p in partes[1:]]
    return out


def desenhar(perfil, valores, agora):
    linhas = linhas_do_perfil(perfil, valores)
    y0 = 82
    fim_texto = y0 + len(linhas) * LINHA
    altura = max(520, fim_texto + 140)
    escala = min(1.5, altura / 400)
    larg_arte, alt_arte = 600 * escala, 400 * escala

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {LARGURA} {altura}" width="{LARGURA}" height="{altura}" '
        f'role="img" aria-label="{escape(perfil["usuario"])}: perfil" '
        f'font-family="SFMono-Regular,Menlo,Consolas,&apos;Liberation Mono&apos;,monospace" font-size="{FONTE}">',
        "<defs>",
        '<linearGradient id="fade" x1="0" x2="1"><stop offset=".7" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>',
        f'<mask id="m"><rect width="{min(larg_arte, X_TEXTO + 24):.0f}" height="{alt_arte:.0f}" fill="url(#fade)"/></mask>',
        '<pattern id="grade" width="4.8" height="4.8" patternUnits="userSpaceOnUse">'
        f'<path d="M4.8 0H0V4.8" fill="none" stroke="{COR["fundo"]}" stroke-width="1"/></pattern>',
        '<radialGradient id="brilho" cx=".3" cy=".55" r=".6"><stop offset="0" stop-color="#2a3140"/>'
        f'<stop offset="1" stop-color="{COR["fundo"]}"/></radialGradient>',
        "<style>",
        f".k{{fill:{COR['chave']}}}.v{{fill:{COR['valor']}}}.a{{fill:{COR['apagado']}}}.c{{fill:{COR['claro']}}}",
        ".cur{animation:pisca 1.1s steps(1) infinite}@keyframes pisca{50%{opacity:0}}",
        ".fig{animation:liga 2.4s ease-out both}@keyframes liga{0%{opacity:0}8%{opacity:.6}10%{opacity:.1}14%{opacity:.8}100%{opacity:1}}",
        "@media (prefers-reduced-motion:reduce){.cur,.fig{animation:none}}",
        "</style>",
        "</defs>",
        f'<rect width="{LARGURA}" height="{altura}" fill="url(#brilho)"/>',
    ]

    # arte (mosaico) ancorada embaixo, à esquerda, esmaecendo para a direita
    arte = (RAIZ / "assets" / "arte-figura.svg").read_text(encoding="utf-8")
    miolo = re.sub(r"^<svg[^>]*>|</svg>\s*$", "", arte.strip())
    out.append(
        f'<g class="fig" transform="translate(-30 {altura - alt_arte:.0f})" mask="url(#m)">'
        f'<g transform="scale({escala:.3f})">{miolo}</g>'
        f'<rect width="{larg_arte:.0f}" height="{alt_arte:.0f}" fill="url(#grade)" opacity=".5"/></g>'
    )

    out.append(logo_zyfr(36, 30, 76))

    # cabeçalho
    out.append(
        f'<text x="{X_TEXTO}" y="46" class="a" font-size="13">Last login: '
        f'{agora.strftime("%a %b %d %H:%M")} on ttys001 from 127.0.0.1</text>'
    )

    # bloco neofetch
    y = y0
    for tipo, chave, valor in linhas:
        if tipo == "titulo":
            out.append(f'<text x="{X_TEXTO}" y="{y}" class="k">[<tspan class="c">{escape(chave)}</tspan>]</text>')
        elif tipo == "item":
            pontos = "." * max(1, CHAVE - len(chave))
            out.append(
                f'<text x="{X_TEXTO}" y="{y}" xml:space="preserve"><tspan class="k">{escape(chave)}</tspan>'
                f'<tspan class="a">{pontos}</tspan><tspan class="k">: </tspan>'
                f'<tspan class="v">{escape(valor)}</tspan></text>'
            )
        elif tipo == "cont":
            out.append(f'<text x="{X_TEXTO + (CHAVE + 2) * CHAR:.0f}" y="{y}" class="v">{escape(valor)}</text>')
        y += LINHA

    # prompt com cursor
    y += 8
    out.append(
        f'<text x="{X_TEXTO}" y="{y}"><tspan class="k">{escape(perfil["usuario"])}@zyfr</tspan>'
        f'<tspan class="c">:~$ </tspan><tspan class="cur v">▍</tspan></text>'
    )

    # citação e 127.0.0.1 no canto inferior direito
    cit = textwrap.wrap(f'"{perfil["citacao"]}"', 32)
    yc = fim_texto + 24
    for i, l in enumerate(cit):
        out.append(f'<text x="{LARGURA - 300}" y="{yc + i * 16}" class="c" font-size="12" opacity=".8">{escape(l)}</text>')
    out.append(
        f'<text x="{LARGURA - 36}" y="{altura - 18}" text-anchor="end" font-size="72" font-weight="700" '
        f'fill="#237c87" opacity=".75" letter-spacing="4">127.0.0.1</text>'
    )
    out.append("</svg>")
    return "\n".join(out)


def main():
    saida = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "dist" / "banner.svg"
    perfil = json.loads((RAIZ / "perfil.json").read_text(encoding="utf-8"))
    agora = datetime.now(BRT)
    valores = numeros(perfil["usuario"])
    valores["uptime"] = uptime(perfil["uptime_desde"], agora)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(desenhar(perfil, valores, agora), encoding="utf-8")
    print(saida, valores)


if __name__ == "__main__":
    main()
