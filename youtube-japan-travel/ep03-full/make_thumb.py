#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP03 본편 썸네일 (1280x720) — 밤 이자카야 골목 + 큼직한 노랑/흰 글씨"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
# EP03: 배경은 공용 폴더 youtube-japan-travel/bg/ 에서 읽는다 (없으면 이 폴더의 bg/)
BGDIR = next(p for p in (os.path.join(BASE, "..", "bg"), os.path.join(BASE, "bg"))
             if os.path.isdir(p))
OUT = os.path.join(BASE, "ep03_thumb.png")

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
    cx = x if anchor == "mm" else x
    img.paste(lay, (int(cx - tw / 2), int(y - th / 2 + f.size * 0.07)), lay)

    d = ImageDraw.Draw(img, "RGBA")
    d.text((x, y), text, font=f, fill=fill, anchor=anchor,
           stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    d.text((x, y), text, font=f, fill=fill, anchor=anchor,
           stroke_width=int(round(bold)), stroke_fill=fill)


def bg():
    im = Image.open(os.path.join(BGDIR, "bg_izakaya_alley.png")).convert("RGB")
    s = max(FW / im.width, FH / im.height) * 1.08
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    # 오른쪽 큰 등불·노렌을 살리고, 글자는 왼쪽 골목 쪽에 앉도록 크롭
    x = int((im.width - FW) * 0.70)
    y = int((im.height - FH) * 0.35)
    return im.crop((x, y, x + FW, y + FH))


def main():
    im = bg()
    # 글자가 앉는 왼쪽 영역만 아주 옅게 눌러 대비를 만든다 (패널 아님, 그라데이션)
    g = Image.new("L", (FW, FH), 0)
    gd = ImageDraw.Draw(g)
    for i in range(90):
        gd.rectangle([40 + i * 12, 0, 40 + i * 12 + 12, FH], fill=int(8 + i * 1.0))
    g = g.filter(ImageFilter.GaussianBlur(90))
    dark = Image.new("RGB", (FW, FH), (6, 10, 20))
    im = Image.composite(dark, im, g.point(lambda v: int(v * 0.50)))

    d = ImageDraw.Draw(im, "RGBA")

    t1 = "5060 일본 자유여행"
    draw(im, (64, 104), t1, fit(64, t1, 720), GOLD, anchor="lm", bold=2.0, stroke=8)

    t2 = "식당·이자카야"
    draw(im, (64, 236), t2, fit(128, t2, 830), WHITE, anchor="lm", bold=2.6, stroke=13)

    t3 = "실전 20문장!"
    draw(im, (64, 386), t3, fit(128, t3, 830), GOLD, anchor="lm", bold=2.6, stroke=13)

    t4 = "+ 현지 매너 팁까지"
    draw(im, (64, 540), t4, fit(84, t4, 830), WHITE, anchor="lm", bold=2.2, stroke=10)

    im.save(OUT)
    print(OUT, im.size)


if __name__ == "__main__":
    main()
