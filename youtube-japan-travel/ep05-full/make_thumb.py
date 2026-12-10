#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP05 본편 썸네일 (1280x720) — 대표님이 직접 찍은 일본 골프장 사진 + 큼직한 노랑/흰 글씨

  ep05_golf_real.jpg(1080x1440 세로 사진)에서 하늘·산·클럽하우스·페어웨이가 함께 남도록
  가로로 잘라 쓰고, 글자는 왼쪽 위에 앉힌다. 사진 위에 패널을 깔지 않고,
  글자가 앉는 왼쪽만 옅은 그라데이션으로 눌러 대비를 만든다(EP04 썸네일과 같은 방식).
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "ep05_thumb.png")
SRC = os.path.join(BASE, "ep05_golf_real.jpg")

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


F_KO = pick_font(FONT_KO_CANDIDATES)
GOLD = (255, 213, 79)
WHITE = (255, 255, 255)

# 크롭 기준 — 세로 사진에서 남길 가로 띠의 위쪽 위치(0=맨 위, 1=맨 아래)
CROP_Y = 0.30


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


def draw(img, xy, text, f, fill, anchor="lm", bold=2.0, stroke=None):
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


def bg():
    im = Image.open(SRC).convert("RGB")
    s = max(FW / im.width, FH / im.height) * 1.02
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    x = (im.width - FW) // 2
    y = int((im.height - FH) * CROP_Y)
    y = max(0, min(im.height - FH, y))
    return im.crop((x, y, x + FW, y + FH))


def main():
    im = bg()
    # 글자가 앉는 왼쪽 위만 옅게 눌러 대비를 만든다 (패널 아님, 그라데이션)
    g = Image.new("L", (FW, FH), 0)
    gd = ImageDraw.Draw(g)
    for i in range(110):
        x = i * 12
        gd.rectangle([x - 12, 0, x, FH], fill=int(70 - i * 0.62))
    g = g.filter(ImageFilter.GaussianBlur(80))
    dark = Image.new("RGB", (FW, FH), (6, 10, 20))
    im = Image.composite(dark, im, g.point(lambda v: int(v * 0.55)))

    L = 56          # 왼쪽 정렬 기준선
    t1 = "5060 일본 자유여행"
    draw(im, (L, 104), t1, fit(58, t1, 620), GOLD, anchor="lm", bold=2.0, stroke=8)

    t2 = "일본 골프장"
    draw(im, (L, 250), t2, fit(140, t2, 1000), WHITE, anchor="lm", bold=2.6, stroke=13)

    t3 = "실전 20문장!"
    draw(im, (L, 402), t3, fit(132, t3, 1060), GOLD, anchor="lm", bold=2.6, stroke=13)

    t4 = "+ 체크인·카트·그늘집"
    draw(im, (L, 556), t4, fit(72, t4, 1060), WHITE, anchor="lm", bold=2.2, stroke=10)

    im.save(OUT)
    print(OUT, im.size)


if __name__ == "__main__":
    main()
