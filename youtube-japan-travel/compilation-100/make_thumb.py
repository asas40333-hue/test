#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""합본 100문장 썸네일 (1280x720) — 5편 배경을 세로 띠 5칸으로 + 가운데 큼직한 글씨"""
import os
import numpy as np
from sentences import BG, BG_CROP
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "compilation100_thumb.png")

FW, FH = 1280, 720

# 한글 폰트: OS마다 설치 위치가 달라서 후보 중 "실제로 있는 첫 파일"을 쓴다.
#  · Linux(피클): 원래 쓰던 경로가 1순위 → 결과물이 기존과 동일.
#  · Windows(클전무): 맑은 고딕, macOS: Apple SD Gothic Neo로 자동 폴백.
FONT_KO_CANDIDATES = (
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",   # Linux (피클)
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",   # Linux (noto-cjk)
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",         # Linux (nanum)
    "C:/Windows/Fonts/malgunbd.ttf",                           # Windows 10/11 맑은 고딕 Bold
    "C:/Windows/Fonts/malgun.ttf",
    "C:/Windows/Fonts/gulim.ttc",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",              # macOS
    "/Library/Fonts/AppleGothic.ttf",
)


def pick_font(candidates, what="한글"):
    for p in candidates:
        if os.path.exists(p):
            return p
    raise SystemExit(
        f"[폰트 없음] {what} 폰트 파일을 찾지 못했습니다.\n"
        "아래 중 하나를 설치하거나, make_thumb.py 위쪽 FONT_KO_CANDIDATES에 경로를 추가하세요.\n  "
        + "\n  ".join(candidates))


F_KO = pick_font(FONT_KO_CANDIDATES)   # 예전: /usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf
GOLD = (255, 213, 79)
WHITE = (255, 255, 255)


def font(size):
    return ImageFont.truetype(F_KO, int(size))


def fit(size, text, max_w, min_size=40):
    s = int(size)
    while s > min_size:
        f = font(s)
        if f.getlength(text) <= max_w:
            return f
        s -= 3
    return font(min_size)


def ink_shift(text, f, bold=0.0):
    w = int(f.getlength(text)) + 80
    h = int(f.size * 2.2)
    tmp = Image.new("L", (w, h), 0)
    ImageDraw.Draw(tmp).text((40, h // 2), text, font=f, fill=255, anchor="lm",
                             stroke_width=int(round(bold)), stroke_fill=255)
    bb = tmp.getbbox()
    if not bb:
        return 0.0
    return 40 + f.getlength(text) / 2 - (bb[0] + bb[2]) / 2


def draw(img, xy, text, f, fill, anchor="mm", bold=2.0, stroke=None):
    x, y = xy
    if anchor == "mm":
        x += ink_shift(text, f, bold)
    if stroke is None:
        stroke = max(6, int(round(f.size * 0.105)))
    pad = int(stroke + f.size * 0.5) + 20
    tw = int(f.getlength(text)) + pad * 2
    th = int(f.size * 1.9) + pad * 2
    m = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(m).text((tw / 2, th / 2), text, font=f, fill=255, anchor="mm",
                           stroke_width=stroke * 2, stroke_fill=255)
    far = m.filter(ImageFilter.GaussianBlur(max(8, f.size * 0.16)))
    far = far.point(lambda v: int(v * 0.72))
    lay = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    lay.putalpha(far)
    cx = x if anchor == "mm" else (x - f.getlength(text) / 2 if anchor == "rm" else x + f.getlength(text) / 2)
    img.paste(lay, (int(cx - tw / 2), int(y - th / 2 + f.size * 0.07)), lay)

    d = ImageDraw.Draw(img, "RGBA")
    d.text((x, y), text, font=f, fill=fill, anchor=anchor,
           stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    d.text((x, y), text, font=f, fill=fill, anchor=anchor,
           stroke_width=int(round(bold)), stroke_fill=fill)


# 띠 5칸: (배경 키, 아래 라벨) — 각 편을 대표하는 배경
# (배경 키, 라벨, 가로 크롭 기준 0~1)
STRIPS = [(1, "공항", 0.62), (21, "온천", 0.5), (41, "식당", 0.5), (71, "교통", 0.24), (89, "골프장", 0.5)]


def strip(path, w, h, cx=None):
    im = Image.open(path).convert("RGB")
    s = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    ax, ay = BG_CROP.get(path, (0.5, 0.5))
    x = int((im.width - w) * (ax if cx is None else cx))
    y = int((im.height - h) * ay)
    return im.crop((x, y, x + w, y + h))


def main():
    sw = FW // len(STRIPS)
    im = Image.new("RGB", (FW, FH))
    for k, (key, _, cx) in enumerate(STRIPS):
        im.paste(strip(BG[key], sw, FH, cx), (k * sw, 0))
    # 가운데 글자 자리만 아래위로 옅게 눌러 대비를 만든다 (패널 아님, 그라데이션)
    g = Image.new("L", (FW, FH), 0)
    gd = ImageDraw.Draw(g)
    for y in range(FH):
        v = max(0.0, 1 - abs(y - 330) / 330)
        gd.line([(0, y), (FW, y)], fill=int(255 * (0.08 + 0.42 * v)))
    dark = Image.new("RGB", (FW, FH), (6, 10, 20))
    im = Image.composite(dark, im, g)
    d = ImageDraw.Draw(im, "RGBA")
    for k in range(1, len(STRIPS)):                 # 띠 사이 금색 가는 선
        d.rectangle([k * sw - 2, 0, k * sw + 1, FH], fill=(255, 213, 79, 200))

    draw(im, (FW / 2, 92), "5060 일본 자유여행 · 합본", fit(58, "5060 일본 자유여행 · 합본", 900),
         GOLD, bold=2.0, stroke=8)
    draw(im, (FW / 2, 230), "일본 여행 회화", fit(132, "일본 여행 회화", 1100), WHITE,
         bold=2.6, stroke=13)
    draw(im, (FW / 2, 395), "100문장 한 번에!", fit(150, "100문장 한 번에!", 1180), GOLD,
         bold=3.0, stroke=14)
    for k, (_, label, _cx) in enumerate(STRIPS):
        draw(im, (k * sw + sw / 2, 640), label, font(62), WHITE, bold=1.6, stroke=9)

    im.save(OUT)
    print(OUT, im.size)


if __name__ == "__main__":
    main()
