#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sleep-ep01 썸네일 (스토리텔링 v2) → {out_name}_thumb.png (1280×720)

v2: bg3 처마 등불(밤늦게 돌아온 집 · 함곡관의 등잔불) 배경을 1.25배 밝게, 왼쪽만 어둡게 눌러 글자 자리 확보.
  작은 글씨 `잠들기 전 듣는 노자 이야기`(미색)
  큰 글씨   `푸른 소를 타고`(미색) / `떠난 밤`(금빛)
  아래 띠   `30분 · 갑옷을 벗는 시간`(금빛, 작게)
상편·하편(15분 미만 2편, split_parts.py): `--part 1|2` → 아래 띠 대신 금테 「상편」·「하편」 표찰, 30분 문구 없음
  → {out_name}_part1_상편_thumb.png / {out_name}_part2_하편_thumb.png
(v1 썸네일은 bg1 대숲·달 + `잠들기 전` / `노자 도덕경 30분` — git 기록 참고)
  python make_thumb.py            # 30분 원본용
  python make_thumb.py --part 1   # 상편 / --part 2 하편
"""
import os, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
from make_video import draw_line, text_width, IVORY, GOLD, BASE, OUT_NAME

TW, TH = 1280, 720
OUT = os.path.join(BASE, f"{OUT_NAME}_thumb.png")
BG = os.path.join(BASE, "bg", "sleep_bg3_lantern_eaves.png")


PART = int(sys.argv[sys.argv.index("--part") + 1]) if "--part" in sys.argv else 0
PART_LABEL = {1: "상편", 2: "하편"}
if PART:
    OUT = os.path.join(BASE, f"{OUT_NAME}_part{PART}_{PART_LABEL[PART]}_thumb.png")


def main():
    bg = Image.open(BG).convert("RGB").resize((TW, TH), Image.LANCZOS)
    bg = ImageEnhance.Brightness(bg).enhance(1.25)
    bg = ImageEnhance.Contrast(bg).enhance(1.08)
    # 왼쪽(글자 자리)만 어둡게 — 오른쪽 처마 등불은 그대로 살린다
    shade = Image.new("L", (TW, TH), 0)
    ds = ImageDraw.Draw(shade)
    for x in range(TW):
        u = max(0.0, 1.0 - x / (TW * 0.62))
        ds.line([(x, 0), (x, TH)], fill=int(u ** 1.1 * 175))
    bg = Image.composite(Image.new("RGB", (TW, TH), (8, 10, 16)), bg, shade)
    # 등불 주변에 아주 옅은 금빛 번짐(클릭 유도용 포인트)
    glow = Image.new("L", (TW, TH), 0)
    ImageDraw.Draw(glow).ellipse([880, 250, 1020, 390], fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(40))
    bg = Image.composite(Image.new("RGB", (TW, TH), (235, 190, 110)), bg, glow)

    lines = [("잠들기 전 듣는 노자 이야기", 50, IVORY, 0),
             ("푸른 소를 타고", 112, IVORY, 34),
             ("떠난 밤", 140, GOLD, 30),
             ("30분 · 갑옷을 벗는 시간", 40, GOLD, 34)]
    if PART:
        lines = lines[:3]
    x0, y = 72, 150
    shadow = Image.new("L", (TW, TH), 0)
    txt = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    dsh, dt = ImageDraw.Draw(shadow), ImageDraw.Draw(txt)
    for t, s, c, gap in lines:
        y += gap + s
        draw_line(dsh, x0 + 3, y + 5, t, s, 255, 0.02)
        for dx in (-2, 0, 2):            # 외곽선 최소(2px 어두운 테)
            for dy in (-2, 0, 2):
                if dx or dy:
                    draw_line(dt, x0 + dx, y + dy, t, s, (10, 10, 14, 200), 0.02)
        draw_line(dt, x0, y, t, s, c + (255,), 0.02)
    if PART:   # 금테 표찰: 상편 / 하편
        t, fs = PART_LABEL[PART], 66
        tw = text_width(t, fs, 0.12)
        bx0, by0 = x0, y + 52
        bx1, by1 = bx0 + tw + 64, by0 + fs + 40
        dt.rounded_rectangle([bx0, by0, bx1, by1], radius=10, fill=(12, 12, 16, 150), outline=GOLD + (235,), width=4)
        dsh.rounded_rectangle([bx0 + 3, by0 + 5, bx1 + 3, by1 + 5], radius=10, fill=180)
        draw_line(dt, bx0 + 32, by0 + 20 + fs, t, fs, GOLD + (255,), 0.12)
    # 큰 제목 위 짧은 금빛 선
    dt.line([(x0, 150), (x0 + 90, 150)], fill=GOLD + (220,), width=3)
    shadow = shadow.filter(ImageFilter.GaussianBlur(8))
    sh = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    sh.putalpha(shadow.point(lambda v: int(v * 0.85)))
    out = Image.alpha_composite(Image.alpha_composite(bg.convert("RGBA"), sh), txt).convert("RGB")
    out.save(OUT, optimize=True)
    print("완료:", OUT, f"({os.path.getsize(OUT) / 1e6:.2f}MB)")


if __name__ == "__main__":
    main()
