#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sleep-ep01 썸네일 (PLAN.md 8장): bg1 대숲·달 배경 1.2배 밝게 + 큰 글씨 두 줄
`잠들기 전`(미색) / `노자 도덕경 30분`(금빛), 외곽선 최소 → sleep_ep01_thumb.png (1280×720)
  python make_thumb.py
"""
import os
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from make_video import F_SERIF, font, draw_line, text_width, IVORY, GOLD, BASE

TW, TH = 1280, 720
OUT = os.path.join(BASE, "sleep_ep01_thumb.png")


def main():
    bg = Image.open(os.path.join(BASE, "bg", "sleep_bg1_bamboo_moon.png")).convert("RGB").resize((TW, TH), Image.LANCZOS)
    bg = ImageEnhance.Brightness(bg).enhance(1.2)
    # 글자 쪽(왼쪽)만 살짝 어둡게 눌러 대비 확보
    shade = Image.new("L", (TW, TH), 0)
    ds = ImageDraw.Draw(shade)
    for y in range(TH):                 # 아래쪽(글자 자리)만 살짝 어둡게 — 달은 그대로 밝게
        ds.line([(0, y), (TW, y)], fill=int(max(0.0, (y - TH * 0.45) / (TH * 0.55)) ** 1.2 * 130))
    bg = Image.composite(Image.new("RGB", (TW, TH), (8, 10, 16)), bg, shade)

    lines = [("잠들기 전", 92, IVORY), ("노자 도덕경 30분", 118, GOLD)]
    x0, y = 70, 500
    shadow = Image.new("L", (TW, TH), 0)
    txt = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    dsh, dt = ImageDraw.Draw(shadow), ImageDraw.Draw(txt)
    for t, s, c in lines:
        draw_line(dsh, x0 + 3, y + 5, t, s, 255, 0.02)
        for dx in (-2, 0, 2):            # 외곽선 최소(2px 어두운 테)
            for dy in (-2, 0, 2):
                if dx or dy:
                    draw_line(dt, x0 + dx, y + dy, t, s, (10, 10, 14, 200), 0.02)
        draw_line(dt, x0, y, t, s, c + (255,), 0.02)
        y += 150
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    sh = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    sh.putalpha(shadow.point(lambda v: int(v * 0.85)))
    out = Image.alpha_composite(Image.alpha_composite(bg.convert("RGBA"), sh), txt).convert("RGB")
    out.save(OUT)
    print("완료:", OUT)


if __name__ == "__main__":
    main()
