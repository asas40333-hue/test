#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP06 배경 2장을 코드로 그린다 (사진·AI 이미지 없이 Pillow만 사용).

  python make_bg.py
    → ../bg/bg_shopping_street_night.png  (밤 상점가 아케이드 — 기념품·옷 가게, 오프닝·엔딩)
    → ../bg/bg_drugstore_aisle.png        (밝은 편의점·드럭스토어 진열대 통로)

글자가 올라가는 화면이라 일부러 초점이 나간(흐린) 느낌으로 그린다.
나중에 실사 배경이 생기면 같은 이름으로 ../bg/에 덮어쓰거나 sentences.py의 BG만 바꾸면 된다.
"""
import os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(BASE, "..", "bg")
W, H = 1920, 1080
VX, VY = W // 2, 430          # 소실점


def vgrad(top, bot, h=H):
    t = np.linspace(0, 1, h)[:, None]
    a = np.array(top)[None, :] * (1 - t) + np.array(bot)[None, :] * t
    return Image.fromarray(np.repeat(a[:, None, :], W, axis=1).astype("uint8"), "RGB")


def lerp(a, b, t):
    return a + (b - a) * t


def glow_layer(size, pts, blur):
    """(x, y, r, color, alpha) 원들을 그려 흐리게 — 빛 번짐·보케"""
    lay = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for x, y, r, c, a in pts:
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (a,))
    return lay.filter(ImageFilter.GaussianBlur(blur))


# ------------------------------------------------------------------ 밤 상점가
def shopping_street():
    rnd = random.Random(6)
    im = vgrad((22, 24, 52), (12, 10, 22))
    d = ImageDraw.Draw(im, "RGBA")

    # 아케이드 지붕 (위쪽 반투명 천장 + 갈빗대)
    d.polygon([(0, 0), (W, 0), (VX + 260, VY - 150), (VX - 260, VY - 150)], fill=(38, 36, 62))
    for k in range(14):
        t = (k / 13) ** 1.7
        y = lerp(0, VY - 150, t)
        half = lerp(W / 2, 260, t)
        d.line([(VX - half, y), (VX + half, y)], fill=(90, 84, 120, 160), width=max(1, int(9 * (1 - t)) + 1))

    # 바닥 (젖은 돌바닥 느낌의 어두운 사다리꼴)
    d.polygon([(0, H), (W, H), (VX + 300, VY + 120), (VX - 300, VY + 120)], fill=(30, 26, 34))

    # 양쪽 가게 — 앞쪽(가장자리)일수록 크게
    warm = [(255, 196, 120), (255, 170, 90), (255, 222, 160), (250, 150, 110), (200, 230, 255), (255, 120, 120)]
    sign = [(220, 40, 50), (240, 200, 60), (40, 150, 230), (250, 120, 30), (60, 190, 120), (240, 240, 240)]
    glows = []
    for side in (-1, 1):
        n = 9
        for k in range(n):
            t0 = (k / n) ** 1.6
            t1 = ((k + 1) / n) ** 1.6
            # 가장자리(x=0) → 소실점 근처(x=VX∓300)
            xa = lerp(0 if side < 0 else W, VX + side * 300, t0)
            xb = lerp(0 if side < 0 else W, VX + side * 300, t1)
            topa, topb = lerp(-40, VY - 150, t0), lerp(-40, VY - 150, t1)
            bota, botb = lerp(H + 40, VY + 120, t0), lerp(H + 40, VY + 120, t1)
            gap = (xb - xa) * 0.06
            xa2, xb2 = xa + gap, xb - gap
            # 가게 진열창(따뜻한 빛)
            c = rnd.choice(warm)
            ya = lerp(topa, bota, 0.30); yb = lerp(topb, botb, 0.30)
            yc = lerp(topb, botb, 0.86); yd = lerp(topa, bota, 0.86)
            d.polygon([(xa2, ya), (xb2, yb), (xb2, yc), (xa2, yd)], fill=c + (215,))
            # 진열 상품 실루엣(가로줄)
            for s in range(4):
                tt = 0.40 + s * 0.12
                d.line([(xa2, lerp(ya, yd, tt)), (xb2, lerp(yb, yc, tt))],
                       fill=(60, 40, 30, 120), width=max(1, int(abs(xb2 - xa2) * 0.05)))
            # 간판
            sc = rnd.choice(sign)
            sa = lerp(topa, bota, 0.17); sb = lerp(topb, botb, 0.17)
            sa2 = lerp(topa, bota, 0.27); sb2 = lerp(topb, botb, 0.27)
            d.polygon([(xa2, sa), (xb2, sb), (xb2, sb2), (xa2, sa2)], fill=sc + (235,))
            cx, cy = (xa2 + xb2) / 2, (sa + sb + sa2 + sb2) / 4
            r = abs(xb2 - xa2) * 0.9
            glows.append((cx, cy, r, sc, 90))
            glows.append(((xa2 + xb2) / 2, (ya + yd) / 2, r * 1.1, c, 70))
            # 바닥 반사
            glows.append(((xa2 + xb2) / 2, lerp((yc + yd) / 2, H, 0.45), r * 0.7, c, 45))

    # 처마 등불(붉은 초롱) 줄
    for k in range(12):
        t = (k / 12) ** 1.5
        for side in (-1, 1):
            x = lerp(VX + side * 760, VX + side * 200, t)
            y = lerp(150, VY - 110, t)
            r = lerp(30, 7, t)
            d.ellipse([x - r * 0.8, y - r, x + r * 0.8, y + r], fill=(235, 70, 50, 255))
            glows.append((x, y, r * 3.2, (255, 120, 70), 120))

    im = im.convert("RGBA")
    im.alpha_composite(glow_layer((W, H), glows, 38))
    im = im.convert("RGB").filter(ImageFilter.GaussianBlur(5))

    # 앞쪽 큰 보케
    bok = [(rnd.uniform(0, W), rnd.uniform(80, H * 0.75), rnd.uniform(18, 70),
            rnd.choice(warm + sign), rnd.randint(40, 90)) for _ in range(60)]
    im = im.convert("RGBA")
    im.alpha_composite(glow_layer((W, H), bok, 6))
    im = im.convert("RGB")
    return vignette(im, 0.55)


# ------------------------------------------------------------------ 드럭스토어 통로
def drugstore_aisle():
    rnd = random.Random(16)
    im = vgrad((236, 238, 240), (205, 206, 210))
    d = ImageDraw.Draw(im, "RGBA")
    VY2 = 470
    # 바닥(밝은 타일 + 반사)
    d.polygon([(0, H), (W, H), (VX + 180, VY2 + 70), (VX - 180, VY2 + 70)], fill=(214, 214, 218))
    for k in range(18):
        t = (k / 17) ** 2
        y = lerp(H, VY2 + 70, t)
        half = lerp(W / 2, 180, t)
        d.line([(VX - half, y), (VX + half, y)], fill=(190, 190, 196), width=2)
    # 천장 + 조명 띠
    d.polygon([(0, 0), (W, 0), (VX + 180, VY2 - 160), (VX - 180, VY2 - 160)], fill=(244, 245, 247))
    glows = []
    for k in range(9):
        t = (k / 9) ** 1.6
        y = lerp(40, VY2 - 170, t)
        half = lerp(380, 40, t)
        hh = lerp(26, 4, t)
        d.rectangle([VX - half, y - hh, VX + half, y + hh], fill=(255, 255, 255))
        glows.append((VX, y, half * 0.9, (255, 255, 250), 110))

    # 양쪽 진열대 — 칸마다 알록달록한 상품 상자
    prod = [(230, 60, 70), (40, 120, 220), (250, 200, 40), (60, 180, 110), (245, 130, 40),
            (180, 80, 200), (240, 240, 240), (30, 170, 200), (250, 110, 160), (120, 200, 60)]
    for side in (-1, 1):
        ex = 0 if side < 0 else W
        ix = VX + side * 180
        top_e, bot_e = -20, H + 20
        top_i, bot_i = VY2 - 160, VY2 + 70
        cols = 26
        shelves = 6
        for c in range(cols):
            t0 = (c / cols) ** 1.5
            t1 = ((c + 1) / cols) ** 1.5
            xa, xb = lerp(ex, ix, t0), lerp(ex, ix, t1)
            ta, tb = lerp(top_e, top_i, t0), lerp(top_e, top_i, t1)
            ba, bb = lerp(bot_e, bot_i, t0), lerp(bot_e, bot_i, t1)
            for s in range(shelves):
                u0 = 0.12 + s * 0.13
                u1 = u0 + 0.105
                col = rnd.choice(prod)
                # 상품 상자
                d.polygon([(xa, lerp(ta, ba, u0)), (xb, lerp(tb, bb, u0)),
                           (xb, lerp(tb, bb, u1)), (xa, lerp(ta, ba, u1))], fill=col + (255,))
                # 선반 판(흰 띠) + 가격표 줄
                d.polygon([(xa, lerp(ta, ba, u1)), (xb, lerp(tb, bb, u1)),
                           (xb, lerp(tb, bb, u1 + 0.02)), (xa, lerp(ta, ba, u1 + 0.02))],
                          fill=(250, 250, 250, 255))
                if rnd.random() < 0.35:
                    d.polygon([(xa, lerp(ta, ba, u1 + 0.004)), (xb, lerp(tb, bb, u1 + 0.004)),
                               (xb, lerp(tb, bb, u1 + 0.014)), (xa, lerp(ta, ba, u1 + 0.014))],
                              fill=(250, 220, 40, 255))
            # 진열대 윗단 POP 간판(빨강·노랑)
            if c % 4 == 0:
                pc = (225, 35, 45) if (c // 4) % 2 == 0 else (250, 205, 30)
                d.polygon([(xa, lerp(ta, ba, 0.03)), (xb, lerp(tb, bb, 0.03)),
                           (xb, lerp(tb, bb, 0.10)), (xa, lerp(ta, ba, 0.10))], fill=pc + (255,))
    im = im.convert("RGBA")
    im.alpha_composite(glow_layer((W, H), glows, 40))
    im = im.convert("RGB").filter(ImageFilter.GaussianBlur(7))
    # 글자 대비를 위해 전체를 조금 어둡게 + 따뜻하게
    a = np.asarray(im).astype("float32")
    a = a * np.array([0.72, 0.70, 0.68])
    im = Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    return vignette(im, 0.45)


def vignette(im, k):
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    m = 1 - k * np.clip(r - 0.35, 0, 1) ** 1.4
    a = np.asarray(im).astype("float32") * m[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    for name, fn in (("bg_shopping_street_night.png", shopping_street),
                     ("bg_drugstore_aisle.png", drugstore_aisle)):
        p = os.path.join(OUTDIR, name)
        fn().save(p, optimize=True)
        print(p)


if __name__ == "__main__":
    main()
