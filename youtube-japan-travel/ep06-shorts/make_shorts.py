#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP06 쇼츠 (1080x1920 · 30fps · ~30초) — v3 스타일을 세로 화면으로

  · 배경: 공용 ../bg/(밤 상점가·드럭스토어 진열대, 이 폴더 bg/가 있으면 우선) 원본을 9:16으로 세로 크롭 + Ken Burns 줌인(1.00→1.06)
  · 패널·스크림·비네트 없음 — 원본 색감 유지, 글자만 두꺼운 검은 외곽선 + 2겹 그림자
  · 상단: 시리즈 배지 + `일본 쇼핑 3문장 🛍` + 진행 점
  · 하단: 문장 장면은 💡 한 줄 팁, 엔딩은 `전체 20문장은 본편에서! 👆`
  · 오디오는 synth_audio_shorts.py 결과(audio/shorts_audio.wav)

usage:
  python3 make_shorts.py --preview            # 장면별 카드 PNG
  python3 make_shorts.py --still 12.0         # 특정 시각 1프레임
  python3 make_shorts.py --render             # 전체 렌더 + 오디오 입히기
"""
import argparse, json, os, subprocess, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg

import sys
BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
from sentences_shorts import (SELECTED, TIPS, BG_SHORTS, BADGE_TEXT, TITLE_TEXT,
                              TITLE_EMOJI, FOOT_TEXT, FOOT_EMOJI, NOTE_MAIN)

AUD = os.path.join(BASE, "audio")
BGDIR = os.path.join(BASE, "bg")
CARDS = os.path.join(BASE, "cards")
FRAMES = os.path.join(BASE, "frames")
OUT_MP4 = os.path.join(BASE, "work", "ep06_shorts_shopping.mp4")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

W, H = 1080, 1920
FPS = 30
HS = int(H * 1.10)          # 세로 크롭 여유(팬·줌)를 위해 10% 크게 준비
TOTAL_N = len(SELECTED)

def _first(*cands):
    """있는 폰트 파일 중 첫 번째 (클라우드 Linux · 노트북 Windows · Mac 순으로 찾음)"""
    for c in cands:
        if os.path.exists(c):
            return c
    raise SystemExit("[폰트 없음] " + " / ".join(cands))


F_KO = _first("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
              "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "C:/Windows/Fonts/malgun.ttf", "/System/Library/Fonts/AppleSDGothicNeo.ttc")
F_JA = _first("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",
              "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
              "C:/Windows/Fonts/msgothic.ttc", "C:/Windows/Fonts/YuGothM.ttc",
              "/System/Library/Fonts/ヒラギノ角ゴシック W4.ttc")
F_EMOJI = next((c for c in ("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf",
                            "C:/Windows/Fonts/seguiemj.ttf",
                            "/System/Library/Fonts/Apple Color Emoji.ttc")
                if os.path.exists(c)), "")

GOLD = (255, 213, 79)
SKY = (125, 211, 252)
WHITE = (255, 255, 255)
CREAM = (255, 236, 179)

# ---- 레이아웃 ----
BADGE_CY, BADGE_FS = 152, 30
TITLE_CY, TITLE_FS = 252, 58
DOTS_CY = 344
BLOCK_CY = 965            # 문장 묶음 세로 중심
FOOT_CY, FOOT_FS = 1522, 38
TEXT_MAXW = 860           # 좌우 여백 110
KO_FS, KO_MIN = 96, 64
JA_FS, JA_MIN = 112, 78
PRON_FS, PRON_MIN = 68, 50

XF_BG = 0.5
XF_IN = 0.28
XF_OUT = 0.40
ZOOM_FROM, ZOOM_TO = 1.00, 1.06


# ------------------------------------------------------------------ text
def font(path, size):
    return ImageFont.truetype(path, int(size))


def ink_shift(text, f, bold=0.0):
    w = int(f.getlength(text)) + 80
    h = int(f.size * 2.2)
    tmp = Image.new("L", (w, h), 0)
    ImageDraw.Draw(tmp).text((40, h // 2), text, font=f, fill=255, anchor="lm",
                             stroke_width=int(round(bold)), stroke_fill=255)
    bb = tmp.getbbox()
    if not bb:
        return 0.0
    layout_center = 40 + f.getlength(text) / 2
    return layout_center - (bb[0] + bb[2]) / 2


def draw_text(img, xy, text, f, fill, anchor="mm", bold=0.0,
              stroke=None, shadow=True, outline_alpha=245):
    x, y = xy
    shift = ink_shift(text, f, bold)
    if anchor == "mm":
        x += shift
        ink_cx = xy[0]
    elif anchor == "rm":
        ink_cx = xy[0] - f.getlength(text) / 2 - shift
    else:
        ink_cx = xy[0] + f.getlength(text) / 2 - shift

    if stroke is None:
        stroke = max(4, int(round(f.size * 0.085)))

    if shadow:
        pad = int(stroke + f.size * 0.55) + 24
        tw = int(f.getlength(text)) + pad * 2
        th = int(f.size * 1.9) + pad * 2
        m = Image.new("L", (tw, th), 0)
        ImageDraw.Draw(m).text((tw / 2, th / 2), text, font=f, fill=255,
                               anchor="mm", stroke_width=stroke, stroke_fill=255)
        far = m.filter(ImageFilter.GaussianBlur(max(10, f.size * 0.20))).point(lambda v: int(v * 0.52))
        lay = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        lay.putalpha(far)
        img.paste(lay, (int(ink_cx - tw / 2), int(y - th / 2 + f.size * 0.10)), lay)
        near = m.filter(ImageFilter.GaussianBlur(max(3, f.size * 0.055))).point(lambda v: int(v * 0.66))
        lay2 = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        lay2.putalpha(near)
        img.paste(lay2, (int(ink_cx - tw / 2), int(y - th / 2 + f.size * 0.035)), lay2)

    d = ImageDraw.Draw(img, "RGBA")
    d.text((x, y), text, font=f, fill=fill, anchor=anchor,
           stroke_width=stroke, stroke_fill=(0, 0, 0, outline_alpha))
    if bold > 0:
        d.text((x, y), text, font=f, fill=fill, anchor=anchor,
               stroke_width=int(round(bold)), stroke_fill=fill)


def draw_emoji(img, center, ch, size, alpha=1.0):
    """컬러 이모지(Noto Color Emoji)를 원하는 크기로 붙인다."""
    try:
        f = ImageFont.truetype(F_EMOJI, 109)
    except Exception:
        return 0
    tile = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    ImageDraw.Draw(tile).text((75, 75), ch, font=f, anchor="mm", embedded_color=True)
    bb = tile.getbbox()
    if not bb:
        return 0
    tile = tile.crop(bb)
    k = size / max(tile.width, tile.height)
    tile = tile.resize((max(1, int(tile.width * k)), max(1, int(tile.height * k))), Image.LANCZOS)
    if alpha < 0.999:
        a = tile.split()[3].point(lambda v: int(v * alpha))
        tile.putalpha(a)
    img.paste(tile, (int(center[0] - tile.width / 2), int(center[1] - tile.height / 2)), tile)
    return tile.width


def emoji_width(ch, size):
    try:
        f = ImageFont.truetype(F_EMOJI, 109)
    except Exception:
        return 0
    tile = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    ImageDraw.Draw(tile).text((75, 75), ch, font=f, anchor="mm", embedded_color=True)
    bb = tile.getbbox()
    if not bb:
        return 0
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    return int(max(w, h) * size / max(w, h) * (w / max(w, h)))


# 일본어 줄바꿈: 조사(は·が·を·に·で·と·も·まで·から …) 뒤에서 끊고,
# です·ます·ください 같은 어미는 절대 쪼개지 않는다.
JA_BREAK_AFTER = set("はがをにでとものへやかねよな")
JA_NO_BREAK_BEFORE = set("すせ。、っゃゅょ」』)）")
JA_NO_BREAK_PAIR = {"です", "ます", "ませ", "くさ", "てく", "して", "った", "んで", "いで", "した"}


def split_points(text):
    """허용되는 줄바꿈 위치(문자 인덱스) 목록"""
    pts = []
    for i in range(1, len(text)):
        nxt, prv = text[i], text[i - 1]
        if nxt in JA_NO_BREAK_BEFORE or nxt in " \u3000":
            continue
        if prv + nxt in JA_NO_BREAK_PAIR:
            continue
        pts.append(i)
    return pts


def choose_split(text, f, maxw, natural=True):
    """폭·균형을 만족하는 가장 자연스러운 2줄 분할점"""
    cands = split_points(text)
    ok = [i for i in cands
          if f.getlength(text[:i]) <= maxw and f.getlength(text[i:]) <= maxw]
    if not ok:
        return None
    mid = len(text) / 2
    if natural:
        if " " in text:
            # 한국어·발음: 띄어쓰기 뒤에서 끊는다 ("수건은 어디에 / 두면 되나요?")
            ok = [i for i in ok if text[i - 1] == " "]
        else:
            # 일본어: 조사·구두점 뒤에서 끊는다. '置けば' 같은 동사 중간은 피한다.
            ok = [i for i in ok if text[i - 1] in JA_BREAK_AFTER or text[i - 1] in "。、"]
        if not ok:
            return None
    return min(ok, key=lambda i: abs(i - mid)) if ok else None


def wrap(text, fpath, size_max, size_min, maxw=TEXT_MAXW, max_lines=2,
         one_line_min=0.78):
    """한 줄에 살짝만 모자라면 글자를 줄여 한 줄로, 많이 모자라면 두 줄로 나눈다."""
    f0 = font(fpath, size_max)
    w0 = f0.getlength(text)
    if w0 <= maxw:
        return [text], f0
    need = size_max * maxw / w0
    if need >= size_max * one_line_min:
        for s in range(int(size_max), int(size_min) - 1, -2):
            f = font(fpath, s)
            if f.getlength(text) <= maxw:
                return [text], f
    # 두 줄: 자연스러운 분할점(조사·띄어쓰기)을 지키기 위해 글자를 조금씩 줄여 가며 찾는다.
    for s in range(int(size_max), int(size_min) - 1, -2):
        f = font(fpath, s)
        if f.getlength(text) <= maxw:
            return [text], f
        if max_lines >= 2:
            i = choose_split(text, f, maxw, natural=True)
            if i:
                return [text[:i].rstrip(), text[i:].lstrip()], f
    # 자연스러운 자리로는 안 되면 최소 크기에서 아무 데서나 나눈다.
    f = font(fpath, size_min)
    if max_lines >= 2:
        i = choose_split(text, f, maxw, natural=False)
        if i:
            return [text[:i].rstrip(), text[i:].lstrip()], f
    return [text], f


def block(img, lines, f, color, cy, bold, stroke, lh=1.24):
    step = f.size * lh
    y = cy - step * (len(lines) - 1) / 2
    for ln in lines:
        draw_text(img, (W / 2, y), ln, f, color, anchor="mm", bold=bold, stroke=stroke)
        y += step


def rule(img, y, w=200, alpha=200):
    d = ImageDraw.Draw(img, "RGBA")
    sh = Image.new("L", (w + 60, 40), 0)
    ImageDraw.Draw(sh).rectangle([30, 18, 30 + w, 21], fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    img.paste(Image.new("RGBA", sh.size, (0, 0, 0, 255)),
              (int(W / 2 - w / 2) - 30, int(y) - 17), sh)
    d.rectangle([W / 2 - w / 2, y, W / 2 + w / 2, y + 3], fill=(255, 213, 79, alpha))


def soft_pill(size, radius, blur, alpha, pad):
    w, h = size
    lay = Image.new("L", (w + pad * 2, h + pad * 2), 0)
    ImageDraw.Draw(lay).rounded_rectangle([pad, pad, pad + w, pad + h], radius=radius, fill=alpha)
    return lay.filter(ImageFilter.GaussianBlur(blur))


# ------------------------------------------------------------------ chrome
def series_badge(im, d):
    f = font(F_KO, BADGE_FS)
    txt = BADGE_TEXT
    pad_x, h, dot_r = 24, 54, 6
    w = pad_x * 2 + dot_r * 2 + 12 + f.getlength(txt)
    x, cy = W / 2 - w / 2, BADGE_CY
    sh = soft_pill((int(w), h), h / 2, 10, 115, 20)
    im.paste(Image.new("RGBA", sh.size, (0, 0, 0, 255)),
             (int(x) - 20, int(cy - h / 2) - 15), sh)
    d.rounded_rectangle([x, cy - h / 2, x + w, cy + h / 2], radius=h / 2,
                        fill=(8, 13, 22, 165), outline=(255, 255, 255, 46), width=2)
    d.ellipse([x + pad_x, cy - dot_r, x + pad_x + dot_r * 2, cy + dot_r * 2], fill=GOLD)
    d.text((x + pad_x + dot_r * 2 + 12, cy), txt, font=f, fill=(240, 244, 249), anchor="lm")


def title_line(im, fs=TITLE_FS, cy=TITLE_CY):
    f = font(F_KO, fs)
    ew = emoji_width(TITLE_EMOJI, fs * 0.86) or int(fs * 0.86)
    gap = 20
    total = f.getlength(TITLE_TEXT) + gap + ew
    x = W / 2 - total / 2
    draw_text(im, (x, cy), TITLE_TEXT, f, WHITE, anchor="lm", bold=1.0, stroke=6)
    draw_emoji(im, (x + f.getlength(TITLE_TEXT) + gap + ew / 2, cy - 2),
               TITLE_EMOJI, fs * 0.86)


def dots(im, cur, total=TOTAL_N, all_gold=False):
    n = total
    gap = 30
    x0 = W / 2 - gap * (n - 1) / 2
    d = ImageDraw.Draw(im, "RGBA")
    for i in range(n):
        cx, cy = x0 + i * gap, DOTS_CY
        r = 9 if (all_gold or i + 1 == cur) else 6
        fill = (GOLD + (255,)) if (all_gold or i + 1 <= cur) else (255, 255, 255, 130)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)


def footer(im, alpha=1.0):
    f = font(F_KO, FOOT_FS)
    ew = emoji_width(FOOT_EMOJI, FOOT_FS * 1.0) or int(FOOT_FS)
    gap = 12
    tw = f.getlength(FOOT_TEXT)
    total = tw + gap + ew
    x = W / 2 - total / 2
    draw_text(im, (x, FOOT_CY), FOOT_TEXT, f, (238, 244, 250), anchor="lm",
              bold=0.6, stroke=5)
    draw_emoji(im, (x + tw + gap + ew / 2, FOOT_CY - 2), FOOT_EMOJI, FOOT_FS * 1.15, alpha)


def tip_line(im, text, alpha=1.0):
    """문장 장면 하단 💡 한 줄 팁 — 시리즈의 차별점."""
    f = font(F_KO, 36)
    ew = emoji_width("💡", 40) or 40
    gap = 14
    tw = f.getlength(text)
    total = tw + gap + ew
    x = W / 2 - total / 2
    draw_text(im, (x, FOOT_CY), text, f, (255, 236, 179), anchor="lm",
              bold=0.6, stroke=5)
    draw_emoji(im, (x + tw + gap + ew / 2, FOOT_CY - 2), "💡", 40, alpha)


# ------------------------------------------------------------------ cards
def sentence_card(disp, cat, ko, ja, pron):
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(card, "RGBA")

    # 번호 + 카테고리 필
    f_num, f_cat = font(F_KO, 46), font(F_KO, 40)
    num_txt, cat_txt = f"{disp:02d}", f"[{cat}]"
    h, gap = 76, 18
    w_num = f_num.getlength(num_txt) + 66
    w_cat = f_cat.getlength(cat_txt) + 54
    item_w = w_num + gap + w_cat
    ko_lines, ko_f = wrap(ko, F_KO, KO_FS, KO_MIN, max_lines=2, one_line_min=0.86)
    ja_lines, ja_f = wrap(ja, F_JA, JA_FS, JA_MIN, max_lines=2)
    pr_lines, pr_f = wrap(pron, F_KO, PRON_FS, PRON_MIN, maxw=780, max_lines=2,
                          one_line_min=0.90)

    # 묶음 높이 계산
    ko_step = ko_f.size * 1.24
    ja_step = ja_f.size * 1.20
    pr_step = pr_f.size * 1.24
    h_pill = h
    h_ko = ko_step * len(ko_lines)
    h_ja = ja_step * len(ja_lines)
    h_pr = pr_step * len(pr_lines)
    total = h_pill + 62 + h_ko + 44 + h_ja + 40 + 4 + 40 + h_pr
    y = BLOCK_CY - total / 2

    cy_pill = y + h / 2
    x = W / 2 - item_w / 2
    sh = soft_pill((int(item_w), h), h / 2, 11, 125, 22)
    card.paste(Image.new("RGBA", sh.size, (0, 0, 0, 255)),
               (int(x) - 22, int(cy_pill - h / 2) - 16), sh)
    d.rounded_rectangle([x, cy_pill - h / 2, x + w_num, cy_pill + h / 2], radius=h / 2, fill=GOLD)
    d.text((x + w_num / 2, cy_pill), num_txt, font=f_num, fill=(14, 20, 32), anchor="mm")
    x2 = x + w_num + gap
    d.rounded_rectangle([x2, cy_pill - h / 2, x2 + w_cat, cy_pill + h / 2], radius=h / 2,
                        outline=(255, 213, 79, 200), width=3)
    draw_text(card, (x2 + w_cat / 2, cy_pill), cat_txt, f_cat, (253, 230, 138),
              anchor="mm", bold=0.6, stroke=4)

    y += h_pill + 62
    block(card, ko_lines, ko_f, WHITE, y + h_ko / 2, 1.5, int(ko_f.size * 0.085))
    y += h_ko + 44
    block(card, ja_lines, ja_f, GOLD, y + h_ja / 2, 2.4, int(ja_f.size * 0.09))
    y += h_ja + 40
    rule(card, y + 2, w=210)
    y += 4 + 40
    block(card, pr_lines, pr_f, SKY, y + h_pr / 2, 1.2, int(pr_f.size * 0.085))
    tip_line(card, TIPS[disp])   # 💡 한 줄 팁 — 문장과 함께 페이드되도록 카드에 넣는다
    return card


def opening_card():
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    t1, t2, t3 = "일본 편의점·드럭스토어", "실전 3문장", "한국어 1번 → 일본어 2번"
    l1, f1 = wrap(t1, F_KO, 88, 64, max_lines=1)
    block(card, l1, f1, WHITE, 790, 1.5, int(f1.size * 0.085))
    l2, f2 = wrap(t2, F_KO, 112, 78, max_lines=1)
    block(card, l2, f2, GOLD, 930, 2.0, int(f2.size * 0.09))
    rule(card, 1042, w=230)
    block(card, [t3], font(F_KO, 44), (216, 226, 238), 1122, 0.6, 4)
    return card


def ending_card():
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    t1, t2, t3 = "전체 20문장은", "본편에서 만나요", "저장해 두고 쇼핑할 때 꺼내 보세요"
    l1, f1 = wrap(t1, F_KO, 98, 74, max_lines=1)
    block(card, l1, f1, WHITE, 790, 1.6, int(f1.size * 0.085))
    l2, f2 = wrap(t2, F_KO, 112, 80, max_lines=1)
    block(card, l2, f2, GOLD, 925, 2.0, int(f2.size * 0.09))
    rule(card, 1040, w=230)
    block(card, [t3], font(F_KO, 42), (216, 226, 238), 1130, 0.6, 4)
    return card


def chrome_layer(kind, cur=0):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    series_badge(im, d)
    if kind != "opening":
        title_line(im)
    if kind == "sentence":
        dots(im, cur)
    if kind == "ending":
        footer(im)
    if kind == "ending":
        dots(im, TOTAL_N, all_gold=True)   # 마지막에 세 점 모두 채워 '완주' 표시
    return im


# ------------------------------------------------------------------ background
_PREP = {}


def prep_bg(name):
    if name in _PREP:
        return _PREP[name]
    # 배경은 이 폴더 bg/ 를 먼저 보고, 없으면 공용 폴더(../bg)의 그림을 그대로 쓴다.
    p = os.path.join(BGDIR, name)
    if not os.path.exists(p):
        p = os.path.join(BASE, "..", "bg", name)
    im = Image.open(p).convert("RGB")
    k = HS / im.height
    im = im.resize((int(round(im.width * k)), HS), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.4, percent=85, threshold=2))
    _PREP[name] = im
    return im


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


class Scene:
    def __init__(self, meta, chrome, card, bg, i):
        self.m, self.chrome, self.card, self.bg, self.i = meta, chrome, card, bg, i
        self.start = 0.0
        self.dur = meta["dur"]
        self.pan = 1 if i % 2 == 0 else -1
        self.last = False

    def bg_frame(self, t):
        u = max(0.0, min(1.0, t / self.dur))
        p = smooth(u)
        z = ZOOM_FROM + (ZOOM_TO - ZOOM_FROM) * p
        bw, bh = W / z, H / z
        cx = self.m["cx"] * self.bg.width + self.pan * 30 * (p - 0.5) * 2
        cy = 0.5 * self.bg.height - 10 * (p - 0.5) * 2
        x0 = max(0.0, min(self.bg.width - bw, cx - bw / 2))
        y0 = max(0.0, min(self.bg.height - bh, cy - bh / 2))
        return self.bg.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + bw, y0 + bh))

    def card_alpha(self, t):
        a = 1.0
        el = t - self.start
        if el < XF_IN and self.i > 0:
            a = min(a, smooth(el / XF_IN))
        rem = (self.start + self.dur) - t
        if rem < XF_OUT and not self.last:
            a = min(a, smooth(rem / XF_OUT))
        return a


def paste_alpha(im, layer, k):
    if k >= 0.999:
        im.paste(layer, (0, 0), layer)
        return
    arr = np.array(layer)
    arr[..., 3] = (arr[..., 3].astype(np.float32) * k).astype(np.uint8)
    tmp = Image.fromarray(arr, "RGBA")
    im.paste(tmp, (0, 0), tmp)


def wav_dur(p):
    import wave
    with wave.open(p, "rb") as w:
        return w.getnframes() / float(w.getframerate())


PREVIEW_OK = False   # --preview 일 때만 True: 음성 없이도 글자 배치를 볼 수 있게


def _estimate_plan():
    """audio_plan.json이 없을 때(--preview 전용) 글자 수로 장면 길이를 어림한다."""
    info = []
    for disp, src, cat, ko, ja, pron in SELECTED:
        ko_s, ja_s, ja2_s = 0.4 + 0.13 * len(ko), 0.4 + 0.17 * len(ja), 0.4 + 0.145 * len(ja)
        info.append(dict(disp=disp, src=src, ko=ko, ja=ja, pron=pron, cat=cat,
                         scene=round(ko_s + 0.35 + ja_s + 0.45 + ja2_s + 0.45 + 0.55, 3)))
    return dict(info=info, t_open=2.2, t_end=1.8)


def plan():
    pp = os.path.join(BASE, "audio_plan.json")
    if not os.path.exists(pp) and not PREVIEW_OK:
        raise SystemExit("[음성 없음] synth_audio_shorts.py를 먼저 실행하세요")
    meta = json.load(open(pp, encoding="utf-8")) if os.path.exists(pp) else _estimate_plan()
    scenes_meta = [dict(kind="opening", dur=meta["t_open"], key=0)]
    for row in meta["info"]:
        scenes_meta.append(dict(kind="sentence", dur=row["scene"], key=row["disp"],
                                disp=row["disp"], cat=row["cat"], ko=row["ko"],
                                ja=row["ja"], pron=row["pron"]))
    scenes_meta.append(dict(kind="ending", dur=meta["t_end"], key=99))
    return scenes_meta


def build_scenes(cards_only=False):
    metas = plan()
    scenes = []
    for i, m in enumerate(metas):
        card = (opening_card() if m["kind"] == "opening" else
                ending_card() if m["kind"] == "ending" else
                sentence_card(m["disp"], m["cat"], m["ko"], m["ja"], m["pron"]))
        chrome = chrome_layer(m["kind"], m.get("disp", 0))
        if cards_only:
            name = ("00_opening" if m["kind"] == "opening" else
                    "99_ending" if m["kind"] == "ending" else f"{m['disp']:02d}_sentence")
            card.save(os.path.join(CARDS, name + "_card.png"))
            chrome.save(os.path.join(CARDS, name + "_chrome.png"))
        info = BG_SHORTS[m["key"]]
        scenes.append(Scene(dict(dur=m["dur"], cx=info["cx"]), chrome, card,
                            prep_bg(info["bg"]), i))
    t = 0.0
    for s in scenes:
        s.start = t
        t += s.dur
    scenes[-1].last = True
    return scenes, t


def make_frame(scenes, tt):
    i = max(k for k, s in enumerate(scenes) if s.start <= tt + 1e-9)
    s = scenes[i]
    im = s.bg_frame(tt - s.start)
    if i + 1 < len(scenes) and tt > scenes[i + 1].start - XF_BG:
        a = smooth((XF_BG - (scenes[i + 1].start - tt)) / XF_BG)
        im = Image.blend(im, scenes[i + 1].bg_frame(max(0.0, tt - scenes[i + 1].start)), a)
    im.paste(s.chrome, (0, 0), s.chrome)
    for j in (i - 1, i):
        if 0 <= j < len(scenes):
            k = scenes[j].card_alpha(tt)
            if k > 0.002:
                paste_alpha(im, scenes[j].card, k)
    return im


def render(scenes, total):
    n_total = int(round(total * FPS))
    tmp_v = os.path.join(BASE, "video_silent.mp4")
    cmd = [FFMPEG, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-profile:v", "high", "-level", "4.1", "-g", "60",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-an", "-movflags", "+faststart", tmp_v]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    t0 = time.time()
    try:
        for n in range(n_total):
            proc.stdin.write(make_frame(scenes, n / FPS).tobytes())
            done = n + 1
            if done % 150 == 0:
                el = time.time() - t0
                print(f"  {done}/{n_total} frames  {el:.1f}s ({done/el:.1f} fps)", flush=True)
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", "replace")
        code = proc.wait()
    if code != 0:
        raise RuntimeError(err[-4000:])
    # 오디오 먹싱
    # 오디오가 영상보다 아주 짧으면 -shortest 가 마지막 프레임을 잘라내므로
    # 영상 길이(N/FPS)에 맞춰 무음으로 채우고(-af apad) 그 길이로 자른다.
    cmd = [FFMPEG, "-y", "-i", tmp_v, "-i", os.path.join(AUD, "shorts_audio.wav"),
           "-map", "0:v", "-map", "1:a", "-c:v", "copy",
           "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
           "-af", "apad", "-t", f"{n_total / FPS:.6f}",
           "-movflags", "+faststart", OUT_MP4]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-3000:])
    return n_total, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--still", type=float, default=None)
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    os.makedirs(CARDS, exist_ok=True)
    os.makedirs(FRAMES, exist_ok=True)

    if args.preview:
        global PREVIEW_OK
        PREVIEW_OK = True
        scenes, total = build_scenes(cards_only=True)
        picks = [("00_open", scenes[0]), ("01_s", scenes[1]), ("02_s", scenes[2]),
                 ("03_s", scenes[3]), ("99_end", scenes[4])]
        out = []
        for name, sc in picks:
            im = sc.bg_frame(sc.dur * 0.5)
            im.paste(sc.chrome, (0, 0), sc.chrome)
            paste_alpha(im, sc.card, 1.0)
            p = os.path.join(FRAMES, f"preview_{name}.png")
            im.save(p)
            out.append(p)
        print(json.dumps(dict(total=round(total, 3), scenes=[
            round(s.dur, 3) for s in scenes], files=out), ensure_ascii=False))
        return

    scenes, total = build_scenes()
    print(json.dumps(dict(total=round(total, 3), frames=int(round(total * FPS)),
                          starts={k: round(s.start, 2) for k, s in enumerate(scenes)}),
                     ensure_ascii=False), flush=True)

    if args.still is not None:
        im = make_frame(scenes, args.still)
        p = os.path.join(FRAMES, f"still_{args.still:06.2f}.png")
        im.save(p)
        print(p)
        return

    if args.render:
        os.makedirs(os.path.dirname(OUT_MP4), exist_ok=True)
        n, secs = render(scenes, total)
        print(json.dumps(dict(frames=n, out=OUT_MP4, enc_s=round(secs, 1),
                              size=os.path.getsize(OUT_MP4)), ensure_ascii=False))


if __name__ == "__main__":
    main()
