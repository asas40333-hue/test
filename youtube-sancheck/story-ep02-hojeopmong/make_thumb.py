#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""story-ep02 장자의 나비 — 유튜브 썸네일 1280×720

bg/02.png(나비 들판)를 살짝 밝게 하고, 왼쪽·아래를 어둡게 눌러 글자 자리를 만든다.
  위 작은 글씨  `고전 산책 · 장자  |  호접몽`
  큰 금빛 글씨  `"장자의 나비"는`
  큰 흰 글씨    `꿈 이야기가 아니었습니다`
  python make_thumb.py
"""
import os
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from make_video import F_SANS, BASE, OUT_NAME, fit16x9

TW, TH = 1280, 720
OUT = os.path.join(BASE, f"hojeopmong_thumb.png")
BG = os.path.join(BASE, "bg", "02.png")

GOLD = (243, 200, 96)
IVORY = (250, 247, 240)
INK = (10, 10, 12)


def draw(d, xy, text, size, fill, stroke=0, stroke_fill=None, tracking=0.0):
    from PIL import ImageFont
    f = ImageFont.truetype(F_SANS, size)
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
        x += f.getlength(ch) + tracking * size
    return x


def width(text, size, tracking=0.0):
    from PIL import ImageFont
    f = ImageFont.truetype(F_SANS, size)
    return sum(f.getlength(c) for c in text) + tracking * size * max(0, len(text) - 1)


def main():
    bg = Image.open(BG).convert("RGB")
    bg = fit16x9(bg).resize((TW, TH), Image.LANCZOS) if bg.size != (TW, TH) else bg
    bg = ImageEnhance.Brightness(bg).enhance(1.10)
    bg = ImageEnhance.Contrast(bg).enhance(1.07)
    bg = ImageEnhance.Color(bg).enhance(1.06)

    # 왼쪽 → 오른쪽, 아래 → 위 어둡게(오른쪽 나비는 살린다)
    shade = Image.new("L", (TW, TH), 0)
    ds = ImageDraw.Draw(shade)
    for x in range(TW):
        u = max(0.0, 1.0 - x / (TW * 0.78))
        ds.line([(x, 0), (x, TH)], fill=int(u ** 1.25 * 196))
    low = Image.new("L", (TW, TH), 0)
    dl = ImageDraw.Draw(low)
    for y in range(TH):
        u = max(0.0, (y - TH * 0.42) / (TH * 0.58))
        dl.line([(0, y), (TW, y)], fill=int(u ** 1.4 * 150))
    shade = Image.composite(shade, Image.new("L", (TW, TH), 0), Image.new("L", (TW, TH), 255))
    shade = Image.fromarray(
        __import__("numpy").maximum(__import__("numpy").asarray(shade), __import__("numpy").asarray(low)))
    bg = Image.composite(Image.new("RGB", (TW, TH), (9, 10, 14)), bg, shade)

    layer = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0 = 66
    # 위 작은 글씨 + 금빛 선
    draw(d, (x0, 74), "고전 산책 · 장자", 34, GOLD + (255,), 2, INK + (200,), 0.04)
    d.line([(x0, 132), (x0 + 78, 132)], fill=GOLD + (230,), width=3)
    # 큰 글씨
    s1 = 92
    y1 = 178 + s1
    draw(d, (x0, y1 - s1), "‘장자의 나비’는", s1, GOLD + (255,), 5, (12, 8, 4, 235), 0.01)
    s2 = 82
    y2 = y1 + 34 + s2
    draw(d, (x0, y2 - s2), "꿈 이야기가 아니었습니다", s2, IVORY + (255,), 5, INK + (240,), 0.0)
    # 아래 작은 띠
    draw(d, (x0, TH - 62), "호접몽 · 제물론 · 물화   |   15분 이야기", 28, (226, 216, 198, 235), 2, INK + (190,), 0.03)

    shadow = layer.filter(ImageFilter.GaussianBlur(3))
    out = Image.alpha_composite(bg.convert("RGBA"), shadow)
    out = Image.alpha_composite(out, layer).convert("RGB")
    out.save(OUT, optimize=True)
    print("완료:", OUT, f"({os.path.getsize(OUT) / 1e6:.2f}MB)")


if __name__ == "__main__":
    main()
