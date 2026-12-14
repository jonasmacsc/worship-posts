#!/usr/bin/env python3
"""Gera um story 9:16 (1080x1920) no estilo da @jonas_maciel_worship.

Uso: python3 -I tools/make_story.py SAIDA.jpg "Texto principal" ["Referência"] ["RÓTULO"] ["TEMA"]
- Texto principal: use \\n para forçar quebra de linha (opcional).
- Referência: ex. "Salmos 46:10" (omita ou deixe vazio para mensagens sem versículo).
- RÓTULO: pequeno texto acima da cruz, ex. "VERSÍCULO DO DIA" (opcional).
- TEMA: dourado, amanhecer, oceano, montes, estrelas ou vinho (opcional). Sem ele, o tema
  muda a cada dia conforme a data AAAA-MM-DD do caminho de SAIDA.
"""
import datetime
import math
import random
import re
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
# Áreas seguras de story: evita ~250px no topo e ~340px na base.
SERIF_B = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
# nome: (cor do topo, cor da base, brilho, destaque, enfeite de fundo)
THEMES = {
    "dourado": ((14, 22, 48), (120, 72, 38), (255, 214, 140), (255, 226, 170), None),
    "amanhecer": ((46, 24, 78), (184, 86, 72), (255, 170, 150), (255, 214, 190), "raios"),
    "oceano": ((6, 30, 58), (16, 112, 118), (140, 226, 230), (178, 240, 232), "ondas"),
    "montes": ((12, 38, 34), (112, 112, 56), (214, 236, 160), (226, 240, 176), "montes"),
    "estrelas": ((8, 8, 30), (58, 46, 122), (170, 170, 255), (206, 206, 255), "estrelas"),
    "vinho": ((40, 8, 28), (142, 48, 74), (255, 172, 190), (255, 208, 214), "bokeh"),
}
FIRST_DAY = datetime.date(2026, 12, 14)  # dia do tema "dourado"; a rotação segue a ordem acima
HANDLE = "@jonas_maciel_worship"


def pick_theme(out):
    found = re.search(r"\d{4}-\d{2}-\d{2}", out)
    if not found:
        return "dourado"
    names = list(THEMES)
    return names[(datetime.date.fromisoformat(found.group()) - FIRST_DAY).days % len(names)]


def gradient(top, bot):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / (H - 1)
        d.line((0, y, W, y), fill=tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    return img


def decorate(img, kind, glow, cy):
    """Enfeite suave atrás da cruz e do texto."""
    if not kind:
        return
    rnd = random.Random(kind)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if kind == "raios":
        for i in range(18):
            a = math.radians(i * 20)
            b = a + math.radians(7)
            d.polygon([(W / 2, cy)] + [(W / 2 + 1500 * math.cos(v), cy + 1500 * math.sin(v)) for v in (a, b)],
                      fill=glow + (22,))
        layer = layer.filter(ImageFilter.GaussianBlur(6))
    elif kind == "ondas":
        for n, base in enumerate((1590, 1680, 1770)):
            pts = [(x, base + 34 * math.sin(x / 150 + n * 2)) for x in range(0, W + 20, 20)]
            d.polygon(pts + [(W, H), (0, H)], fill=glow + (30,))
    elif kind == "montes":
        for base, shade, alpha in ((1590, (40, 70, 52), 150), (1680, (20, 46, 36), 190), (1780, (8, 26, 22), 230)):
            pts = [(x, base + rnd.randint(-70, 60)) for x in range(0, W + 180, 180)]
            d.polygon(pts + [(W + 180, H), (0, H)], fill=shade + (alpha,))
    elif kind == "estrelas":
        for _ in range(260):
            x, y, r = rnd.randrange(W), rnd.randrange(H), rnd.choice((1, 1, 2, 2, 3))
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rnd.randint(60, 190)))
    elif kind == "bokeh":
        for _ in range(46):
            x, y, r = rnd.randrange(W), rnd.randrange(H), rnd.randint(18, 90)
            d.ellipse((x - r, y - r, x + r, y + r), fill=glow + (rnd.randint(14, 34),))
        layer = layer.filter(ImageFilter.GaussianBlur(7))
    img.paste(layer, (0, 0), layer)


def wrap(d, text, font, max_w):
    lines = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split():
            test = (cur + " " + word).strip()
            if d.textlength(test, font=font) <= max_w:
                cur = test
            else:
                if cur:
                    lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


def main():
    out = sys.argv[1]
    text = sys.argv[2].replace("\\n", "\n")
    ref = sys.argv[3] if len(sys.argv) > 3 else ""
    label = sys.argv[4] if len(sys.argv) > 4 else ""

    theme = sys.argv[5] if len(sys.argv) > 5 else pick_theme(out)
    top, bot, glow, accent, kind = THEMES[theme]

    img = gradient(top, bot)
    d = ImageDraw.Draw(img, "RGBA")

    # brilho suave atrás da cruz
    cy = 640
    for r in range(620, 0, -8):
        d.ellipse((W / 2 - r, cy - r, W / 2 + r, cy + r), fill=glow + (int(26 * (1 - r / 620)),))

    decorate(img, kind, glow, cy)

    def center(t, y, font, fill):
        w = d.textlength(t, font=font)
        d.text(((W - w) / 2, y), t, font=font, fill=fill)

    # rótulo
    if label:
        center(label, 330, ImageFont.truetype(SANS_B, 32), accent + (230,))

    # cruz branca com sombra
    def cross(fill, off=0):
        d.rectangle((W / 2 - 11 + off, 460 + off, W / 2 + 11 + off, 760 + off), fill=fill)
        d.rectangle((W / 2 - 90 + off, 545 + off, W / 2 + 90 + off, 567 + off), fill=fill)
    cross((0, 0, 0, 110), 7)
    cross((255, 255, 255, 255))

    # texto principal: reduz a fonte até caber em no máximo 5 linhas
    manual = text.count("\n") + 1  # respeita as quebras manuais: encolhe a fonte até caberem
    size = 84
    while True:
        f = ImageFont.truetype(SERIF_B, size)
        lines = wrap(d, text, f, W - 160)
        if (len(lines) <= max(manual, 1) if manual > 1 else len(lines) <= 5) or size <= 52:
            break
        size -= 4
    lh = int(size * 1.35)
    y = 900
    for ln in lines:
        center(ln, y, f, (255, 255, 255, 255))
        y += lh

    if ref:
        d.line((W / 2 - 90, y + 30, W / 2 + 90, y + 30), fill=accent, width=3)
        center(ref, y + 62, ImageFont.truetype(SERIF, 48), accent)

    center(HANDLE, 1500, ImageFont.truetype(SANS, 32), (255, 255, 255, 200))
    img.save(out, "JPEG", quality=92)


if __name__ == "__main__":
    main()
