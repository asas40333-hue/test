#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""바둑·골프·고전 산책 EP04 쇼츠(장자 양생주편 · 포정해우) — 약 45초 (1080x1920 · 30fps)

내레이션: 대표님 목소리 파일 pojeong.wav 그대로(TTS 없음) — prepare_voice.py 가 만든
audio/shorts_audio.wav 와 audio_plan.json(말소리 13구간 = 자막 13장) 사용

· 배경: bg/sancheck_banner.png (동양 산수화) — 9:16 세로 크롭 + 한지 질감
        전체 구간에 걸친 아주 느린 좌→우 패닝 + 줌 (Ken Burns)
· 글자: 한지 패널 위 짙은 먹색 명조체, 주색(朱色)·금빛 포인트
        (Linux Noto Serif CJK KR → Windows 바탕·맑은 고딕 → Mac AppleMyungjo 자동 폴백)
· 상단: 작은 제목 `고전 · 바둑 · 골프 산책` (3편부터)

usage:
  python make_shorts.py --preview       # 장면별 정지 카드 PNG (빠른 확인)
  python make_shorts.py --still 12.0    # 특정 시각 1프레임
  python make_shorts.py --render        # 전체 렌더 + 오디오 먹싱
        [--out sancheck_ep04_shorts_pojeong.mp4] [--plan audio_plan.json]
"""
import argparse, json, os, subprocess, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))


def _ffmpeg_bin():
    """ffmpeg 실행 파일 — 환경변수 FFMPEG_BIN → imageio 번들 → PATH 순서"""
    env = os.environ.get("FFMPEG_BIN")
    if env and os.path.exists(env):
        return env
    try:
        p = imageio_ffmpeg.get_ffmpeg_exe()
        if p and os.path.exists(p):
            return p
    except Exception:
        pass
    return "ffmpeg"


def find_bg():
    """배경 이미지 — 이 폴더의 bg/ 우선(첫 번째 이미지), 없으면 피클 작업환경 원본 경로"""
    cand = os.path.join(BASE, "bg", "sancheck_banner.png")
    if os.path.exists(cand):
        return cand
    d = os.path.join(BASE, "bg")
    if os.path.isdir(d):
        imgs = sorted(f for f in os.listdir(d)
                      if f.lower().endswith((".png", ".jpg", ".jpeg", ".webp")))
        if imgs:
            return os.path.join(d, imgs[0])
    alt = "/workspace/downloads/yt_sancheck_banner_raw.png"
    if os.path.exists(alt):
        return alt
    raise SystemExit("[배경 없음] bg/sancheck_banner.png 를 찾지 못했습니다.\n"
                     "  이 폴더의 bg/ 안에 배경 이미지(세로로 길게 쓰는 산수화)를 넣어 주세요.")


SRC = find_bg()
AUD = os.path.join(BASE, "audio", "shorts_audio.wav")
PLAN_DEFAULT = os.path.join(BASE, "audio_plan.json")
FRAMES = os.path.join(BASE, "frames")
CARDS = os.path.join(BASE, "cards")
OUT = os.path.join(BASE, "sancheck_ep04_shorts_pojeong.mp4")
FFMPEG = _ffmpeg_bin()

W, H = 1080, 1920
FPS = 30
BG_H = 2496                      # 배경 준비 높이(줌·팬 여유 30%)
CONTENT_CY = 980                 # 본문 중심
PANEL_MAXW = 880                 # 세로 쇼츠 우측 버튼 영역 회피

# 자막 폰트 — 명조 계열을 우선하고, 없으면 있는 것 중 첫 파일을 쓴다.
#   Linux  : 피클 작업환경(Noto Serif CJK KR) — 1번이면 1편과 결과가 픽셀 단위로 같다
#   Windows: 바탕(batang.ttc) → 나눔명조 → 맑은 고딕 → 굴림
#   macOS  : AppleMyungjo → 나눔명조 → Apple SD 고딕
FONT_CANDIDATES = [
    "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.otf",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSerifCJKkr-Regular.otf",
    "/usr/share/fonts/truetype/nanum/NanumMyeongjo.ttf",
    "/usr/share/fonts/truetype/nanum/NanumMyeongjoBold.ttf",
    "C:/Windows/Fonts/batang.ttc",
    "C:/Windows/Fonts/batangbd.ttc",
    "C:/Windows/Fonts/NanumMyeongjo.ttf",
    "C:/Windows/Fonts/malgun.ttf",
    "C:/Windows/Fonts/malgunbd.ttf",
    "C:/Windows/Fonts/gulim.ttc",
    "/System/Library/Fonts/Supplemental/AppleMyungjo.ttc",
    "/System/Library/Fonts/AppleMyungjo.ttc",
    "/Library/Fonts/NanumMyeongjo.ttf",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
]


def pick_font(cands=None):
    for p in (cands or FONT_CANDIDATES):
        if os.path.exists(p):
            print(f"[폰트] {p}")
            return p
    raise SystemExit(
        "[폰트 없음] 한글·한자 폰트를 찾지 못했습니다.\n"
        "아래 중 하나를 설치하거나, make_shorts.py 위쪽 FONT_CANDIDATES 에 경로를 추가하세요.\n  "
        + "\n  ".join(cands or FONT_CANDIDATES))


F_SERIF = pick_font()

# 한자 보조 폰트 — Windows 바탕·맑은 고딕에는 強(U+5F37) 같은 글자가 없어 □로 나온다.
# 주 폰트에 없는 글자만 아래 명조(송체) 계열 중 처음 있는 폰트로 그린다(있는 글자는 그대로).
HANJA_FALLBACK_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
    "C:/Windows/Fonts/simsun.ttc",          # Windows 송체(명조 계열)
    "C:/Windows/Fonts/mingliub.ttc",
    "C:/Windows/Fonts/YuGothR.ttc",
    "/System/Library/Fonts/Supplemental/Songti.ttc",
]
F_HANJA = next((p for p in HANJA_FALLBACK_CANDIDATES if os.path.exists(p)), None)
_GLYPH_OK = {}


def has_glyph(path, ch):
    """폰트에 글자가 있는지 — 없는 글자(□, notdef)와 모양이 같으면 없다고 본다"""
    key = (path, ch)
    if key not in _GLYPH_OK:
        f = ImageFont.truetype(path, 48)
        a, b = f.getmask(ch), f.getmask("󰀀")
        _GLYPH_OK[key] = not (a.size == b.size and bytes(a) == bytes(b))
    return _GLYPH_OK[key]


def font_for(ch, size):
    """그 글자를 그릴 폰트(주 폰트 우선, 없으면 한자 보조 폰트)"""
    if F_HANJA and ch.strip() and not has_glyph(F_SERIF, ch):
        return ImageFont.truetype(F_HANJA, int(round(size)))
    return font(size)


def needs_fallback(text):
    return bool(F_HANJA) and any(c.strip() and not has_glyph(F_SERIF, c) for c in text)

INK = (33, 28, 23)
INK_SOFT = (74, 63, 51)
INK_LIGHT = (104, 90, 74)
CINNABAR = (154, 43, 28)
GOLD = (140, 103, 40)
PAPER = (247, 240, 225)


def font(size):
    return ImageFont.truetype(F_SERIF, int(round(size)))


# --------------------------------------------------------------- 배경
def load_bg():
    im = Image.open(SRC).convert("RGB")
    k = BG_H / im.height
    im = im.resize((int(round(im.width * k)), BG_H), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=70, threshold=3))
    # 살짝 따뜻한 한지 톤
    a = np.asarray(im).astype(np.float32)
    a[..., 0] *= 1.012
    a[..., 2] *= 0.982
    a = a * 0.985 + 12
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def make_grain():
    """한지 섬유 질감(정적): 고운 입자 + 큰 얼룩"""
    rng = np.random.default_rng(11)
    fine = rng.normal(0, 1, (H // 2, W // 2))
    fine = np.asarray(Image.fromarray(((fine * 40) + 128).clip(0, 255).astype(np.uint8))
                      .resize((W, H), Image.BILINEAR)).astype(np.float32)
    coarse = rng.normal(0, 1, (H // 24, W // 24))
    coarse = np.asarray(Image.fromarray(((coarse * 40) + 128).clip(0, 255).astype(np.uint8))
                        .resize((W, H), Image.BICUBIC)).astype(np.float32)
    g = (fine - 128) * 0.55 + (coarse - 128) * 0.34
    # 섬유 가닥(가로로 긴 결)
    fib = Image.new("L", (W, H), 128)
    d = ImageDraw.Draw(fib)
    rng2 = np.random.default_rng(7)
    for _ in range(2600):
        x, y = rng2.integers(0, W), rng2.integers(0, H)
        ln = int(rng2.integers(6, 42))
        v = int(rng2.integers(120, 137))
        d.line([x, y, x + ln, y + int(rng2.integers(-1, 2))], fill=v, width=1)
    fib = fib.filter(ImageFilter.GaussianBlur(1.1))
    g = g + (np.asarray(fib).astype(np.float32) - 128) * 0.50
    return g


GRAIN = None
GRAIN_IMG = None
VIG_RGB = None
VIG_MASK = None


def _init_paper():
    global GRAIN, GRAIN_IMG, VIG_RGB, VIG_MASK
    if GRAIN_IMG is not None:
        return
    if GRAIN is None:
        GRAIN = make_grain()
    g = np.clip(128 + GRAIN, 0, 255).astype(np.uint8)
    GRAIN_IMG = Image.fromarray(np.repeat(g[..., None], 3, axis=2), "RGB")
    yy, xx = np.mgrid[0:H, 0:W]
    d = np.sqrt(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H * 0.46) / (H * 0.72)) ** 2)
    v = np.clip((d - 0.55) / 0.85, 0, 1) ** 1.6
    VIG_MASK = Image.fromarray((v * 34).astype(np.uint8), "L")
    VIG_RGB = Image.new("RGB", (W, H), (24, 18, 12))


def apply_paper(im):
    """한지 질감(overlay) + 은은한 비네트 — 모두 C 속도 연산"""
    _init_paper()
    from PIL import ImageChops
    out = Image.blend(im, ImageChops.overlay(im, GRAIN_IMG), 0.20)
    return Image.composite(VIG_RGB, out, VIG_MASK)


# --------------------------------------------------------------- 텍스트
def ink_edge(img, layer_alpha=52):
    """먹 번짐: 글자 레이어를 살짝 번지게 깐다"""
    blur = img.filter(ImageFilter.GaussianBlur(2.2))
    a = blur.split()[3].point(lambda v: int(v * layer_alpha / 255))
    blur.putalpha(a)
    return blur


def draw_runs(layer, runs, size, cy, tracking=0.0, stroke=0.0, color_default=INK, alpha=255):
    """한 줄 = [(글자, 색|None), ...] 가운데 정렬"""
    f = font(size)
    widths = [f.getlength(t) + (tracking * max(0, len(t) - 1)) for t, _ in runs]
    total = sum(widths)
    x = W / 2 - total / 2
    d = ImageDraw.Draw(layer, "RGBA")
    for (t, col), wd in zip(runs, widths):
        c = col or color_default
        fill = tuple(c) + (alpha,)
        if needs_fallback(t):
            # 주 폰트에 없는 한자가 섞인 줄: 글자마다 폰트를 골라 그린다(가로 폭은 같은 규칙)
            xx = x + (wd - sum(font_for(c, size).getlength(c) for c in t)) / 2
            for c in t:
                fc = font_for(c, size)
                d.text((xx, cy), c, font=fc, fill=fill, anchor="lm",
                       stroke_width=int(round(stroke)), stroke_fill=fill)
                xx += fc.getlength(c)
        elif tracking:
            # 자간이 있는 줄은 글자마다 띄워 그린다(폭 계산과 같게 — 가운데 정렬 유지)
            xx = x
            for c in t:
                d.text((xx, cy), c, font=f, fill=fill, anchor="lm")
                xx += f.getlength(c) + tracking
        else:
            if stroke > 0:
                d.text((x, cy), t, font=f, fill=fill, anchor="lm",
                       stroke_width=int(round(stroke)), stroke_fill=fill)
            d.text((x, cy), t, font=f, fill=fill, anchor="lm")
        x += wd
    return total


def layout_block(layer, lines, gap_default=26, alpha=255):
    """lines: [dict(runs, size, gap)] — 세로 중앙 정렬 후 텍스트 bbox 반환"""
    n = len(lines)
    heights = [ln["size"] * 1.16 for ln in lines]
    gaps = [ln.get("gap", gap_default) for ln in lines]
    total = sum(heights) + sum(gaps[:-1]) if n > 1 else heights[0]
    y = CONTENT_CY - total / 2
    for i, ln in enumerate(lines):
        cy = y + heights[i] / 2
        draw_runs(layer, ln["runs"], ln["size"], cy, tracking=ln.get("tracking", 0),
                  stroke=ln.get("stroke", 0), color_default=ln.get("color", INK), alpha=alpha)
        y += heights[i] + (gaps[i] if i < n - 1 else 0)
    return layer.getbbox()


# --------------------------------------------------------------- 한지 패널
_PATCH = None


def paper_patch(w, h):
    """산수화 하늘 부분에서 떠온 한지 결"""
    global _PATCH
    if _PATCH is None:
        src = Image.open(SRC).convert("RGB")
        sw, sh = src.size
        # 잡티 없는 하늘 부분(원본 1536x1024 기준 720,15~1180,215) — 다른 크기 배경도 같은 자리에서 뜬다
        _PATCH = src.crop((round(sw * (720 / 1536)), round(sh * (15 / 1024)),
                           round(sw * (1180 / 1536)), round(sh * (215 / 1024))))
    p = _PATCH.resize((max(8, w), max(8, h)), Image.LANCZOS)
    g = np.asarray(p.convert("L")).astype(np.float32)
    g = (g - g.mean()) * 0.34 + 250                  # 대비 낮춘 한지 결
    arr = np.array(PAPER, np.float32)[None, None, :] * (g / 250.0)[..., None]
    arr = np.clip(arr, 0, 255)
    return Image.fromarray(arr.astype(np.uint8)).convert("RGBA")


def make_panel(card, box, radius=26, alpha=236):
    x0, y0, x1, y1 = box
    w, h = int(x1 - x0), int(y1 - y0)
    # 그림자
    sh = Image.new("L", (w + 120, h + 120), 0)
    ImageDraw.Draw(sh).rounded_rectangle([60, 60, 60 + w, 60 + h], radius=radius, fill=95)
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    card.paste(Image.new("RGBA", sh.size, (30, 22, 14, 255)), (int(x0) - 60, int(y0) - 60 + 10), sh)
    # 한지 면
    pan = paper_patch(w, h)
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=alpha)
    mask = mask.filter(ImageFilter.GaussianBlur(1.2))
    card.paste(pan, (int(x0), int(y0)), mask)
    # 테두리(가는 금빛 선)
    d = ImageDraw.Draw(card, "RGBA")
    d.rounded_rectangle([x0, y0, x1 - 1, y1 - 1], radius=radius,
                        outline=(150, 118, 66, 78), width=2)
    d.rounded_rectangle([x0 + 7, y0 + 7, x1 - 8, y1 - 8], radius=radius - 6,
                        outline=(150, 118, 66, 34), width=1)


def seal(size, glyph, angle=0.0):
    """붉은 낙관 — 살짝 거친 테두리와 종이색 글자"""
    S = size * 3
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = int(S * 0.10)
    d.rounded_rectangle([6, 6, S - 6, S - 6], radius=r, fill=CINNABAR + (255,))
    d.rounded_rectangle([int(S * 0.10), int(S * 0.10), S - int(S * 0.10), S - int(S * 0.10)],
                        radius=int(r * 0.7), outline=(250, 243, 229, 235),
                        width=max(2, int(S * 0.022)))
    f = font_for(glyph, S * 0.50)
    d.text((S / 2, S / 2 + S * 0.01), glyph, font=f, fill=(251, 245, 232, 250), anchor="mm")
    # 거친 결
    rng = np.random.default_rng(int(size) + ord(glyph))
    n = (rng.random((S // 3, S // 3)) > 0.72).astype(np.uint8) * 255
    m = Image.fromarray(n).resize((S, S), Image.NEAREST).filter(ImageFilter.GaussianBlur(1.0))
    a = np.asarray(im)[..., 3].astype(np.float32)
    a *= (1 - 0.20 * (np.asarray(m).astype(np.float32) / 255))
    im.putalpha(Image.fromarray(a.clip(0, 255).astype(np.uint8)))
    im = im.resize((int(size), int(size)), Image.LANCZOS)
    if angle:
        im = im.rotate(angle, resample=Image.BICUBIC, expand=True)
    return im


# --------------------------------------------------------------- 카드
def text_block(lines):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layout_block(layer, lines)
    bb = layer.getbbox()
    return layer, bb


def make_card(lines, extra=None, pad=(78, 62), seal_glyph=None, seal_pos=None):
    layer, bb = text_block(lines)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    # 폭이 넘치면 글자 레이어를 줄인다
    if tw + pad[0] * 2 > PANEL_MAXW:
        k = (PANEL_MAXW - pad[0] * 2) / tw
        nw, nh = int(W * k), int(H * k)
        layer = layer.resize((nw, nh), Image.LANCZOS)
        ox, oy = (W - nw) // 2, int((H - nh) * (CONTENT_CY / H))
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh.paste(layer, (ox, oy), layer)
        layer = sh
        bb = layer.getbbox()
        tw, th = bb[2] - bb[0], bb[3] - bb[1]

    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    box = (W / 2 - tw / 2 - pad[0], bb[1] - pad[1], W / 2 + tw / 2 + pad[0], bb[3] + pad[1])
    make_panel(card, box)
    if extra == "ending":
        y = box[3] + 34
        d = ImageDraw.Draw(card, "RGBA")
        d.line([W / 2 - 110, y, W / 2 + 110, y], fill=(150, 118, 66, 130), width=2)
        draw_runs(card, [(CHANNEL_NAME, None)], 40, y + 52, tracking=3,
                  color_default=INK_SOFT)
        s = seal(58, "水")
        card.paste(s, (int(W / 2 + 232), int(y + 26)), s)
        card.paste(seal(52, "德", -4), (int(W / 2 - 284), int(y + 28)), seal(52, "德", -4))
    if seal_glyph and seal_pos:
        s = seal(74, seal_glyph, -3)
        card.paste(s, (int(seal_pos[0]), int(seal_pos[1])), s)

    # 먹 번짐을 글자 아래에 깔고 본 글자를 올린다
    card = Image.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 0)),
                                 Image.new("RGBA", (W, H), (0, 0, 0, 0)))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out = Image.alpha_composite(out, card)
    # 글자만 따로 번짐 처리
    txt_only = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    txt_only.paste(layer, (0, 0), layer)
    if extra == "ending":
        pass
    return out, txt_only


def open_card():
    lines = [
        dict(runs=[("노자 · 도덕경", None)], size=42, color=CINNABAR, tracking=7, gap=54),
        dict(runs=[("제 8 장", None)], size=54, color=INK_LIGHT, tracking=10, gap=36),
        dict(runs=[("상선약수", None)], size=152, color=INK, tracking=22, gap=30),
        dict(runs=[("上 善 若 水", None)], size=54, color=GOLD, tracking=10),
    ]
    return lines


def body(lines_spec):
    return lines_spec


# EP04 — 장자 《양생주》 포정해우(庖丁解牛) · 대표님 목소리(pojeong.wav) 낭독
#   자막 13장 = 말소리 구간 13개(prepare_voice.py SCENES와 key 동일). 카드마다 주색은 한 곳만
CHANNEL_NAME = "바둑 · 골프 · 고전 산책"
TOP_LABEL = "고전 · 바둑 · 골프 산책"
EP_LABEL = "장자 양생주편 · 포정해우"
END_SEAL = "庖"
S, M, L = 80, 92, 108          # 자막 글자 크기(작은 줄 / 본문 / 강조 줄) — 큰 글씨
SCENE_SPECS = {
    "open": dict(lines=[
        dict(runs=[("안녕하세요", None)], size=S, color=INK_SOFT, gap=30),
        dict(runs=[("바둑 · 골프 · 고전 산책", None)], size=62, color=INK, tracking=2, gap=64),
        dict(runs=[("장자 · 양생주편", None)], size=42, color=CINNABAR, tracking=6, gap=30),
        dict(runs=[("포정해우", None)], size=136, color=INK, tracking=22, gap=26),
        dict(runs=[("庖 丁 解 牛", None)], size=50, color=GOLD, tracking=12),
    ], seal=("庖",)),
    "s02": dict(lines=[
        dict(runs=[("열아홉 해 동안", None)], size=M, color=INK_SOFT, gap=34),
        dict(runs=[("칼날", CINNABAR), (" 한 번", INK)], size=L, gap=34),
        dict(runs=[("안 갈았다는 백정", None)], size=M, color=INK),
    ]),
    "s03": dict(lines=[
        dict(runs=[("포정", CINNABAR), ("의 이야기가", INK)], size=L, gap=40),
        dict(runs=[("나옵니다", None)], size=M, color=INK_SOFT),
    ]),
    "s04": dict(lines=[
        dict(runs=[("남들이 열두 번", None)], size=M, color=INK_SOFT, gap=40),
        dict(runs=[("칼", CINNABAR), ("을 바꿀 때", INK)], size=L),
    ]),
    "s05": dict(lines=[
        dict(runs=[("소의 뼈와 살 사이", None)], size=M, color=INK_SOFT, gap=34),
        dict(runs=[("빈틈", CINNABAR), ("만 따라", INK)], size=L, gap=34),
        dict(runs=[("칼을 놀렸다고 합니다", None)], size=S, color=INK),
    ]),
    "s06": dict(lines=[
        dict(runs=[("우리 삶도", None)], size=M, color=INK_SOFT, gap=34),
        dict(runs=[("현장", CINNABAR), ("도", INK)], size=L, gap=34),
        dict(runs=[("마찬가지입니다", None)], size=M, color=INK),
    ]),
    "s07": dict(lines=[
        dict(runs=[("인테리어 일을", None)], size=M, color=INK_SOFT, gap=34),
        dict(runs=[("서른 해", CINNABAR), (" 넘게", INK)], size=L, gap=34),
        dict(runs=[("하다 보면", None)], size=M, color=INK_SOFT),
    ]),
    "s08": dict(lines=[
        dict(runs=[("유독 까다로운 고객이나", None)], size=S, color=INK_SOFT, gap=34),
        dict(runs=[("막히는 순간", CINNABAR), ("을", INK)], size=L, gap=34),
        dict(runs=[("만납니다", None)], size=M, color=INK),
    ]),
    "s09": dict(lines=[
        dict(runs=[("그럴 때마다", None)], size=M, color=INK_SOFT, gap=34),
        dict(runs=[("부딪치려", CINNABAR)], size=L, gap=34),
        dict(runs=[("들지 않고", None)], size=M, color=INK),
    ]),
    "s10": dict(lines=[
        dict(runs=[("그분의 마음을", None)], size=M, color=INK, gap=34),
        dict(runs=[("먼저 살피며", None)], size=M, color=INK_SOFT, gap=34),
        dict(runs=[("결", CINNABAR), ("을 따라가면", INK)], size=L),
    ]),
    "s11": dict(lines=[
        dict(runs=[("오히려 일이", None)], size=M, color=INK_SOFT, gap=40),
        dict(runs=[("술술", CINNABAR), (" 풀리곤 합니다", INK)], size=L),
    ]),
    "s12": dict(lines=[
        dict(runs=[("오늘 하루도", None)], size=M, color=INK_SOFT, gap=40),
        dict(runs=[("억지로 ", INK), ("힘", CINNABAR), ("주기보다", INK)], size=L),
    ]),
    "end": dict(extra="ending", lines=[
        dict(runs=[("잠깐 숨 고르며", None)], size=M, color=INK_SOFT, gap=34),
        dict(runs=[("빈틈과 결", CINNABAR), ("을", INK)], size=L, gap=34),
        dict(runs=[("먼저 보시는 건 어떨까요", None)], size=S, color=INK),
    ]),
}


def build_card(key):
    spec = SCENE_SPECS[key]
    layer, bb = text_block(spec["lines"])
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    if tw + 156 > PANEL_MAXW:
        k = (PANEL_MAXW - 156) / tw
        # 다시 그리기(스케일 대신 글자 크기 축소가 더 선명)
        lines = []
        for ln in spec["lines"]:
            ln = dict(ln)
            ln["size"] = ln["size"] * k
            ln["gap"] = ln.get("gap", 26) * k
            lines.append(ln)
        layer, bb = text_block(lines)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]

    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    box = (W / 2 - tw / 2 - 76, bb[1] - 58, W / 2 + tw / 2 + 76, bb[3] + 58)
    make_panel(card, box)

    if spec.get("extra") == "ending":
        # 아래로 갈수록 한지로 스러지는 두루마리 마감
        fade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fade, "RGBA")
        y0, y1 = 1300, H
        for yy in range(y0, y1):
            a = int(238 * ((yy - y0) / (y1 - y0)) ** 1.35)
            fd.line([0, yy, W, yy], fill=PAPER + (a,))
        card = Image.alpha_composite(card, fade)
        d = ImageDraw.Draw(card, "RGBA")
        d.line([W / 2 - 118, 1400, W / 2 + 118, 1400], fill=(150, 118, 66, 140), width=2)
        ch_w = draw_runs(card, [(CHANNEL_NAME, None)], 42, 1470, tracking=4,
                         color_default=INK_SOFT)
        sl = seal(58, END_SEAL, -5)
        card.paste(sl, (int(W / 2 + ch_w / 2 + 24), int(1470 - 29)), sl)
        draw_runs(card, [(EP_LABEL, None)], 30, 1546, tracking=3, color_default=INK_LIGHT)
    if spec.get("seal"):
        s = seal(76, spec["seal"][0], -3)
        card.paste(s, (int(box[2] - 96), int(box[3] - 108)), s)

    # 먹 번짐(흐린 사본) + 본 글자
    blur = layer.filter(ImageFilter.GaussianBlur(2.4))
    ba = blur.split()[3].point(lambda v: int(v * 0.30))
    blur.putalpha(ba)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out = Image.alpha_composite(out, card)
    out = Image.alpha_composite(out, blur)
    out = Image.alpha_composite(out, layer)
    return out


# --------------------------------------------------------------- 상단 크롬
def chrome():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im, "RGBA")
    # 위쪽 한지 스크림
    for i in range(300):
        a = int(150 * (1 - i / 300) ** 1.5)
        d.line([0, i, W, i], fill=(250, 244, 231, a))
    # 아래쪽 아주 옅은 스크림(아래로 갈수록 진하게, 위쪽은 0에서 시작)
    for i in range(300):
        a = int(80 * (i / 300) ** 1.7)
        d.line([0, H - 1 - i, W, H - 1 - i], fill=(248, 241, 226, a))
    txt = TOP_LABEL
    f = font(33)
    tr = 4
    wdt = f.getlength(txt) + tr * (len(txt) - 1)
    x = W / 2 - wdt / 2 + 18
    xx = x
    for ch in txt:
        d.text((xx, 152), ch, font=f, fill=INK_SOFT + (238,), anchor="lm")
        xx += f.getlength(ch) + tr
    s = seal(46, "道", -2)
    im.paste(s, (int(x - 66), int(152 - 23)), s)
    d.line([W / 2 - 78, 196, W / 2 + 78, 196], fill=(150, 118, 66, 110), width=2)
    return im


# --------------------------------------------------------------- 장면
def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


class Scene:
    def __init__(self, key, dur, card, bg):
        self.key, self.dur, self.card, self.bg = key, dur, card, bg
        self.start = 0.0
        self.last = False

    def paste(self, im, k):
        if k <= 0.002:
            return im
        if k >= 0.999:
            return Image.alpha_composite(im, self.card)
        arr = np.asarray(self.card).copy()
        arr[..., 3] = (arr[..., 3].astype(np.float32) * k).astype(np.uint8)
        tmp = Image.fromarray(arr, "RGBA")
        return Image.alpha_composite(im, tmp)


def frame(scenes, bg, tt, total):
    i = max(k for k, s in enumerate(scenes) if s.start <= tt + 1e-9)
    s = scenes[i]
    p = smooth(min(1.0, max(0.0, tt / total)))
    z = 1.02 + 0.10 * p
    bw, bh = W / z, H / z
    bw_px, bh_px = bw, bh                      # 배경 준비본은 이미 1920 높이 기준
    cx = (0.315 + 0.375 * p) * bg.width
    cy = (0.50 + 0.035 * p) * bg.height
    x0 = max(0.0, min(bg.width - bw_px, cx - bw_px / 2))
    y0 = max(0.0, min(bg.height - bh_px, cy - bh_px / 2))
    im = bg.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + bw_px, y0 + bh_px)).convert("RGBA")
    im = apply_paper(im.convert("RGB")).convert("RGBA")
    im = Image.alpha_composite(im, CHROME)
    # 장면 전환: 카드는 먼저 사라졌다가(0.26s) 다음 카드가 떠오른다(0.34s)
    #  → 두 카드가 겹쳐 글자가 겹쳐 보이는 일 없이, 배경만 연속으로 흐른다
    XF_OUT, XF_IN = 0.26, 0.34
    a = 1.0
    if i + 1 < len(scenes):
        a = smooth(min(1.0, (scenes[i + 1].start - tt) / XF_OUT))
    a *= smooth(min(1.0, (tt - s.start) / XF_IN))
    return s.paste(im, a)


CHROME = None
BG = None


def build(plan_path=None):
    global CHROME, BG
    CHROME = chrome()
    BG = load_bg()
    plan_path = plan_path or PLAN_DEFAULT
    if not os.path.exists(plan_path):
        raise SystemExit(f"[계획 없음] {os.path.basename(plan_path)} 가 없습니다.\n"
                         "  먼저 synth_audio.py 를 실행하면 음성과 audio_plan.json 이 만들어집니다.")
    plan = json.load(open(plan_path, encoding="utf-8"))
    scenes = []
    for row in plan["scenes"]:
        card = build_card(row["key"])
        card.save(os.path.join(CARDS, f"{row['key']}.png"))
        scenes.append(Scene(row["key"], row["dur"], card, BG))
    t = 0.0
    for s in scenes:
        s.start = t
        t += s.dur
    scenes[-1].last = True
    return scenes, t


def render(scenes, total, out=None):
    out = out or OUT
    n_total = int(round(total * FPS))
    tmp = os.path.join(BASE, "video_silent.mp4")
    cmd = [FFMPEG, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium",
           "-crf", "21", "-profile:v", "high", "-level", "4.1", "-g", "60",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-an", "-movflags", "+faststart", tmp]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE)
    t0 = time.time()
    try:
        for n in range(n_total):
            proc.stdin.write(frame(scenes, BG, n / FPS, total).convert("RGB").tobytes())
            if (n + 1) % 150 == 0:
                el = time.time() - t0
                print(f"  {n+1}/{n_total}  {el:.0f}s ({((n+1)/el):.1f} fps)", flush=True)
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", "replace")
        code = proc.wait()
    if code != 0:
        raise RuntimeError(err[-3000:])
    cmd = [FFMPEG, "-y", "-i", tmp, "-i", AUD, "-map", "0:v", "-map", "1:a",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
           "-shortest", "-movflags", "+faststart", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-2500:])
    return n_total, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--still", type=float, default=None)
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--plan", default=PLAN_DEFAULT, help="audio_plan.json 경로")
    ap.add_argument("--out", default=OUT, help="완성 mp4 경로")
    a = ap.parse_args()
    os.makedirs(FRAMES, exist_ok=True)
    os.makedirs(CARDS, exist_ok=True)
    scenes, total = build(a.plan)
    print(json.dumps(dict(total=round(total, 2), scenes=[(s.key, round(s.dur, 2)) for s in scenes]),
                     ensure_ascii=False))
    if a.preview:
        for s in scenes:
            p = os.path.join(FRAMES, f"preview_{s.key}.png")
            frame(scenes, BG, s.start + s.dur * 0.55, total).convert("RGB").save(p)
            print(p)
    if a.still is not None:
        p = os.path.join(FRAMES, f"still_{a.still:06.2f}.png")
        frame(scenes, BG, a.still, total).convert("RGB").save(p)
        print(p)
    if a.render:
        n, sec = render(scenes, total, a.out)
        print(json.dumps(dict(frames=n, out=a.out, enc_s=round(sec, 1),
                              mb=round(os.path.getsize(a.out) / 1048576, 2)), ensure_ascii=False))


if __name__ == "__main__":
    main()
