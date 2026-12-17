#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""5060 일본 자유여행 · EP06 본편 「쇼핑·편의점·드럭스토어 실전 20문장」 — EP01 스타일 계승

 EP02에서 이어받음:
  · 카드 하단 '💡 현지 실전 한 줄 팁' (sentences.TIPS)
  · 일본어 1회차 -15% / 2회차 +0% — 장면 길이에 s{n}_ja2_t.wav 길이를 반영

 v3 그대로:
  · 가운데 패널/스크림/비네트 없음 — 배경 원본 색감 유지
  · 두꺼운 검은 외곽선 + 2겹 그림자 (한국어 흰색 / 일본어 #FFD54F / 발음 #7DD3FC)
  · 상단 고정 크롬: `● 5060 일본 자유여행` 배지 + `n / 20` 금색 진행 바
  · Ken Burns 1.0→1.06 + 배경 디졸브 + 글자 페이드
  · 오디오는 synth_audio.py 결과(audio/) 재사용

usage:
  python3 make_video_full.py --preview           # 장면별 카드 미리보기 PNG
  python3 make_video_full.py --still 12.0        # 특정 시각 1프레임
  python3 make_video_full.py --from 0 --to 900 --out seg00.mp4   # 프레임 구간 렌더(무음)
  python3 make_video_full.py --mux               # 세그먼트 이어붙이고 오디오 입히기
"""
import argparse, json, os, subprocess, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg

from sentences import SENTENCES, BG, TIPS

BASE = os.path.dirname(os.path.abspath(__file__))
AUD = os.path.join(BASE, "audio")
# EP03~: 배경은 공용 폴더 youtube-japan-travel/bg/ 에서 읽는다 (없으면 이 폴더의 bg/)
BGDIR = next(p for p in (os.path.join(BASE, "..", "bg"), os.path.join(BASE, "bg"))
             if os.path.isdir(p))
CARDS = os.path.join(BASE, "cards")
FRAMES = os.path.join(BASE, "frames")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

W, H = 1920, 1080
FPS = 30
SW, SH = 2112, 1188

# ------------------------------------------------------------------ fonts
# 한글·일본어 폰트는 OS마다 설치 위치가 달라서, 후보 중 "실제로 있는 첫 파일"을 쓴다.
#  · Linux(피클 작업 환경): 원래 쓰던 경로가 1순위 → 결과물이 기존과 똑같이 나온다.
#  · Windows(클전무 노트북): 맑은 고딕(malgunbd/malgun) · MS 고딕(msgothic)으로 자동 폴백.
#  · Mac: Apple SD Gothic Neo · 히라기노(ヒラギノ角ゴシック)로 자동 폴백.
# 다른 폰트를 쓰고 싶으면 아래 두 목록 맨 앞에 경로를 추가하면 된다.
FONT_KO_CANDIDATES = (
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",   # Linux (피클)
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",   # Linux (noto-cjk)
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",         # Linux (nanum)
    "C:/Windows/Fonts/malgunbd.ttf",                           # Windows 10/11 맑은 고딕 Bold
    "C:/Windows/Fonts/malgun.ttf",                             # Windows 10/11 맑은 고딕
    "C:/Windows/Fonts/gulim.ttc",                              # Windows 구형 굴림
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",              # macOS
    "/Library/Fonts/AppleGothic.ttf",                          # macOS (구버전)
)
FONT_JA_CANDIDATES = (
    "/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf",       # Linux (피클)
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",   # Linux (noto-cjk)
    "C:/Windows/Fonts/msgothic.ttc",                           # Windows MS 고딕
    "C:/Windows/Fonts/YuGothR.ttc",                            # Windows 유 고딕
    "C:/Windows/Fonts/meiryo.ttc",                             # Windows 메이리오
    "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",          # macOS
    "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc",
    "/Library/Fonts/Arial Unicode.ttf",                        # macOS 최후 폴백
)


def pick_font(candidates, what):
    """후보 경로 중 처음으로 존재하는 파일을 돌려준다. 없으면 안내 후 종료."""
    for p in candidates:
        if os.path.exists(p):
            return p
    raise SystemExit(
        f"[폰트 없음] {what} 파일을 찾지 못했습니다.\n"
        "아래 중 하나를 설치하거나, make_video_full.py 위쪽 목록에 경로를 추가하세요.\n  "
        + "\n  ".join(candidates))


F_KO = pick_font(FONT_KO_CANDIDATES, "한글")   # 예전: /usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf
F_JA = pick_font(FONT_JA_CANDIDATES, "일본어")  # 예전: /usr/share/fonts/opentype/ipafont-gothic/ipag.ttf
# 💡 이모지(컬러) — 없으면 금색 "TIP" 글자로 대신한다
F_EMOJI = next((p for p in ("C:/Windows/Fonts/seguiemj.ttf",
                            "/System/Library/Fonts/Apple Color Emoji.ttc",
                            "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf")
                if os.path.exists(p)), None)

GOLD = (255, 213, 79)
SKY = (125, 211, 252)
WHITE = (255, 255, 255)

T_OPEN = 3.0
GAP_KO_JA = 0.6
GAP_JA_JA = 0.8
GAP_JA_END = 1.0
HOLD_EXTRA = 1.9
T_END = 3.0
TOTAL_N = len(SENTENCES)

XF_BG = 0.55
XF_OUT = 0.24
XF_IN = 0.30
ZOOM_FROM, ZOOM_TO = 1.0, 1.06

TX_LEFT, TX_RIGHT = 200, 1720
TEXT_MAXW = TX_RIGHT - TX_LEFT
# EP02: 하단 팁 줄이 들어갈 자리를 만들려고 본문을 조금 위로 올렸다 (EP01: 452/566/700/848/1000)
PILL_CY = 428
KO_CY = 540
JA_CY = 672
RULE_Y = 754
PRON_CY = 814
TIP_CY = 916
FOOT_Y = 1024
BADGE_CY = 118
BADGE_X = 255

NOTE_MAIN = "한국어 1회 → 일본어 천천히 1회 → 실제 속도 1회, 따라 말해 보세요"
TIP_COLOR = (255, 241, 204)


# ------------------------------------------------------------------ text utils
def font(path, size):
    return ImageFont.truetype(path, int(size))


def fit(path, size, text, max_w, min_size=30):
    s = int(size)
    while s > min_size:
        f = font(path, s)
        if f.getlength(text) <= max_w:
            return f
        s -= 2
    return font(path, min_size)


def ink_shift(text, f, bold=0.0):
    w = int(f.getlength(text)) + 80
    h = int(f.size * 2.2)
    tmp = Image.new("L", (w, h), 0)
    td = ImageDraw.Draw(tmp)
    td.text((40, h // 2), text, font=f, fill=255, anchor="lm",
            stroke_width=int(round(bold)), stroke_fill=255)
    bb = tmp.getbbox()
    if not bb:
        return 0.0
    layout_center = 40 + f.getlength(text) / 2
    return layout_center - (bb[0] + bb[2]) / 2


def draw_text(img, xy, text, f, fill, anchor="mm", bold=0.0,
              stroke=None, shadow=True, outline_alpha=240):
    x, y = xy
    shift = ink_shift(text, f, bold)
    if anchor == "mm":
        x += shift
        ink_cx = xy[0]
    elif anchor == "rm":
        ink_cx = xy[0] - f.getlength(text) / 2 - shift
    elif anchor == "lm":
        ink_cx = xy[0] + f.getlength(text) / 2 - shift
    else:
        ink_cx = xy[0]

    if stroke is None:
        stroke = max(4, int(round(f.size * 0.08)))

    if shadow:
        pad = int(stroke + f.size * 0.55) + 24
        tw = int(f.getlength(text)) + pad * 2
        th = int(f.size * 1.9) + pad * 2
        m = Image.new("L", (tw, th), 0)
        ImageDraw.Draw(m).text((tw / 2, th / 2), text, font=f, fill=255,
                               anchor="mm", stroke_width=stroke, stroke_fill=255)
        far = m.filter(ImageFilter.GaussianBlur(max(10, f.size * 0.20)))
        far = far.point(lambda v: int(v * 0.52))
        lay = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        lay.putalpha(far)
        img.paste(lay, (int(ink_cx - tw / 2), int(y - th / 2 + f.size * 0.10)), lay)
        near = m.filter(ImageFilter.GaussianBlur(max(3, f.size * 0.055)))
        near = near.point(lambda v: int(v * 0.66))
        lay2 = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        lay2.putalpha(near)
        img.paste(lay2, (int(ink_cx - tw / 2), int(y - th / 2 + f.size * 0.035)), lay2)

    d = ImageDraw.Draw(img, "RGBA")
    d.text((x, y), text, font=f, fill=fill, anchor=anchor,
           stroke_width=stroke, stroke_fill=(0, 0, 0, outline_alpha))
    if bold > 0:
        d.text((x, y), text, font=f, fill=fill, anchor=anchor,
               stroke_width=int(round(bold)), stroke_fill=fill)


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------ background
_PREP = {}


def prep_bg(name):
    if name in _PREP:
        return _PREP[name]
    im = Image.open(os.path.join(BGDIR, name)).convert("RGB")
    s = max(SW / im.width, SH / im.height)
    im = im.resize((int(round(im.width * s)), int(round(im.height * s))), Image.LANCZOS)
    x, y = (im.width - SW) // 2, (im.height - SH) // 2
    im = im.crop((x, y, x + SW, y + SH))
    _PREP[name] = im
    return im


def soft_pill(size, radius, blur, alpha, pad):
    w, h = size
    lay = Image.new("L", (w + pad * 2, h + pad * 2), 0)
    ImageDraw.Draw(lay).rounded_rectangle([pad, pad, pad + w, pad + h],
                                          radius=radius, fill=alpha)
    return lay.filter(ImageFilter.GaussianBlur(blur))


# ------------------------------------------------------------------ chrome
def channel_badge(img, d):
    f = font(F_KO, 37)
    txt = "5060 일본 자유여행"
    pad_x, h, dot_r = 30, 64, 7
    w = pad_x * 2 + dot_r * 2 + 14 + f.getlength(txt)
    x, cy = BADGE_X, BADGE_CY
    sh = soft_pill((int(w), h), h / 2, 12, 120, 24)
    img.paste(Image.new("RGBA", sh.size, (0, 0, 0, 255)),
              (int(x) - 24, int(cy - h / 2) - 18), sh)
    d.rounded_rectangle([x, cy - h / 2, x + w, cy + h / 2], radius=h / 2,
                        fill=(8, 13, 22, 168), outline=(255, 255, 255, 44), width=2)
    d.ellipse([x + pad_x, cy - dot_r, x + pad_x + dot_r * 2, cy + dot_r * 2], fill=GOLD)
    d.text((x + pad_x + dot_r * 2 + 14, cy), txt, font=f,
           fill=(240, 244, 249), anchor="lm")


def progress_bar(img, d, cur, total=TOTAL_N):
    f = font(F_KO, 38)
    label = f"{cur} / {total}"
    lw = f.getlength(label)
    rx = 1665
    bw, bh, cy = 236, 9, BADGE_CY
    bx1 = rx - lw - 22
    bx0 = bx1 - bw
    d.rounded_rectangle([bx0 - 2, cy - bh / 2 - 2, bx1 + 2, cy + bh / 2 + 2],
                        radius=(bh + 4) / 2, fill=(6, 10, 16, 120))
    d.rounded_rectangle([bx0, cy - bh / 2, bx1, cy + bh / 2], radius=bh / 2,
                        fill=(255, 255, 255, 96))
    frac = max(0.0, min(1.0, cur / total))
    if frac > 0:
        d.rounded_rectangle([bx0, cy - bh / 2, bx0 + max(bh, bw * frac), cy + bh / 2],
                            radius=bh / 2, fill=GOLD + (255,))
    draw_text(img, (rx, BADGE_CY - 2), label, f, (255, 236, 179), anchor="rm",
              bold=0.8, stroke=4)


def footer_note(img, text):
    f = font(F_KO, 30)
    draw_text(img, (W / 2, FOOT_Y), text, f, (235, 241, 248), anchor="mm",
              bold=0.4, stroke=4)


def rule(img, d, y, w=260, alpha=170):
    sh = Image.new("L", (w + 60, 40), 0)
    ImageDraw.Draw(sh).rectangle([30, 18, 30 + w, 22], fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    img.paste(Image.new("RGBA", sh.size, (0, 0, 0, 255)),
              (int(W / 2 - w / 2) - 30, int(y) - 18), sh)
    d.rectangle([W / 2 - w / 2, y, W / 2 + w / 2, y + 4], fill=(255, 213, 79, alpha))


# ------------------------------------------------------------------ layers
def make_layers(kind, **kw):
    chrome = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(chrome, "RGBA")
    channel_badge(chrome, d)
    d = ImageDraw.Draw(chrome, "RGBA")
    progress_bar(chrome, d, kw.get("prog", 0))

    card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(card, "RGBA")
    if kind == "sentence":
        sentence_body(card, d, kw["idx"], kw["cat"], kw["ko"], kw["ja"], kw["pron"])
        tip_line(card, kw.get("tip"))
    elif kind == "opening":
        opening_body(card, d)
    else:
        ending_body(card, d)
    footer_note(card, kw["note"])
    return chrome, card


def pills(card, d, idx, cat, fs=(42, 38)):
    f_num, f_badge = font(F_KO, fs[0]), font(F_KO, fs[1])
    num_txt, place_txt = f"{idx:02d}", f"[{cat}]"
    h, gap = 78, 20
    w_num = f_num.getlength(num_txt) + 74
    w_place = f_badge.getlength(place_txt) + 62
    x = W / 2 - (w_num + gap + w_place) / 2
    cy = PILL_CY
    sh = soft_pill((int(w_num + gap + w_place), h), h / 2, 12, 130, 24)
    card.paste(Image.new("RGBA", sh.size, (0, 0, 0, 255)),
               (int(x) - 24, int(cy - h / 2) - 18), sh)
    d.rounded_rectangle([x, cy - h / 2, x + w_num, cy + h / 2], radius=h / 2, fill=GOLD)
    d.text((x + w_num / 2, cy), num_txt, font=f_num, fill=(14, 20, 32), anchor="mm")
    x2 = x + w_num + gap
    d.rounded_rectangle([x2, cy - h / 2, x2 + w_place, cy + h / 2], radius=h / 2,
                        outline=(255, 213, 79, 190), width=3)
    draw_text(card, (x2 + w_place / 2, cy), place_txt, f_badge, (253, 230, 138),
              anchor="mm", bold=0.6, stroke=4)


def sentence_body(card, d, idx, cat, ko, ja, pron):
    pills(card, d, idx, cat)
    draw_text(card, (W / 2, KO_CY), ko, fit(F_KO, 88, ko, TEXT_MAXW), WHITE,
              bold=1.4, stroke=7)
    draw_text(card, (W / 2, JA_CY), ja, fit(F_JA, 122, ja, min(TEXT_MAXW, 1440)), GOLD,
              bold=2.4, stroke=9)
    draw_text(card, (W / 2, PRON_CY), pron, fit(F_KO, 68, pron, TEXT_MAXW), SKY,
              bold=1.2, stroke=6)


def tip_line(card, tip):
    """카드 하단 '💡 한 줄 팁' — 아이콘 + 크림색 글씨, 다른 글자와 같은 외곽선·그림자"""
    if not tip:
        return
    icon_w, gap = 50, 16
    f = fit(F_KO, 44, tip, TEXT_MAXW - icon_w - gap, min_size=32)
    tw = f.getlength(tip)
    x0 = W / 2 - (icon_w + gap + tw) / 2
    if F_EMOJI:
        ef = ImageFont.truetype(F_EMOJI, 109 if "NotoColor" in F_EMOJI else 44)
        em = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ImageDraw.Draw(em).text((80, 80), "💡", font=ef, anchor="mm", embedded_color=True)
        bb = em.getbbox()
        if bb:
            em = em.crop(bb)
            s = icon_w / max(em.width, em.height)
            em = em.resize((max(1, int(em.width * s)), max(1, int(em.height * s))), Image.LANCZOS)
            sh = em.split()[3].filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.8))
            ox, oy = int(x0 + (icon_w - em.width) / 2), int(TIP_CY - em.height / 2)
            card.paste(Image.new("RGBA", em.size, (0, 0, 0, 255)), (ox, oy + 2), sh)
            card.paste(em, (ox, oy), em)
    else:
        draw_text(card, (x0 + icon_w / 2, TIP_CY), "TIP", font(F_KO, 30), GOLD,
                  bold=0.6, stroke=4)
    draw_text(card, (x0 + icon_w + gap, TIP_CY), tip, f, TIP_COLOR, anchor="lm",
              bold=0.6, stroke=5)


def opening_body(card, d):
    t1 = "쇼핑·편의점·드럭스토어 실전 20문장"
    draw_text(card, (W / 2, 470), t1, fit(F_KO, 92, t1, 1400, min_size=56), WHITE,
              bold=1.5, stroke=7)
    t2 = "편의점 · 드럭스토어 · 기념품 · 면세"
    draw_text(card, (W / 2, 610), t2, fit(F_KO, 124, t2, 1400), GOLD,
              bold=2.2, stroke=10)
    rule(card, ImageDraw.Draw(card, "RGBA"), 706)
    draw_text(card, (W / 2, 782), "일본어는 천천히 한 번, 실제 속도로 한 번",
              font(F_KO, 48), (214, 224, 236), bold=0.6, stroke=5)


def ending_body(card, d):
    t1 = "시청해 주셔서 감사합니다"
    draw_text(card, (W / 2, 470), t1, fit(F_KO, 86, t1, 1360, min_size=54), WHITE,
              bold=1.4, stroke=7)
    t2 = "다음 편에서 만나요"
    draw_text(card, (W / 2, 610), t2, fit(F_KO, 110, t2, 1300), GOLD,
              bold=2.0, stroke=9)
    rule(card, ImageDraw.Draw(card, "RGBA"), 706)
    draw_text(card, (W / 2, 782), "구독과 좋아요는 큰 힘이 됩니다",
              font(F_KO, 46), (214, 224, 236), bold=0.6, stroke=5)


# ------------------------------------------------------------------ plan
def wav_dur(p):
    import wave
    with wave.open(p, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def _est(text, per_char):
    """음성 파일이 아직 없을 때(--preview 전용) 대략 길이 — 글자 수 기준"""
    return 0.4 + per_char * len(text)


def seg_dur(name, text, per_char):
    p = os.path.join(AUD, name)
    if os.path.exists(p):
        return wav_dur(p)
    if not PREVIEW_OK:
        raise SystemExit(f"[음성 없음] {p} — synth_audio.py를 먼저 실행하세요")
    return _est(text, per_char)


PREVIEW_OK = False   # --preview 일 때만 True: 음성 없이도 글자 배치를 볼 수 있게


def plan():
    metas = [dict(kind="opening", dur=T_OPEN, bg=BG[0], prog=0,
                  note="문장마다 현지 실전 한 줄 팁까지 챙겨 가세요")]
    for no, cat, ko, ja, pron in SENTENCES:
        d_ko = seg_dur(f"s{no}_ko_t.wav", ko, 0.13)
        d_ja = seg_dur(f"s{no}_ja_t.wav", ja, 0.17)     # 1회차 -15%
        d_ja2 = seg_dur(f"s{no}_ja2_t.wav", ja, 0.145)  # 2회차 +0%
        dur = d_ko + GAP_KO_JA + d_ja + GAP_JA_JA + d_ja2 + GAP_JA_END + HOLD_EXTRA
        metas.append(dict(kind="sentence", dur=dur, bg=BG[no], prog=no,
                          note=NOTE_MAIN, idx=no, cat=cat, ko=ko, ja=ja, pron=pron,
                          tip=TIPS.get(no)))
    metas.append(dict(kind="ending", dur=T_END, bg=BG[99], prog=TOTAL_N,
                      note="EP06 · 쇼핑·편의점·드럭스토어 실전 20문장 · 편의점 · 드럭스토어 · 기념품 · 면세"))
    return metas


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
        cx = 0.5 + self.pan * 0.008 * (p - 0.5) * 2
        cy = 0.5 - 0.006 * (p - 0.5) * 2
        bw, bh = SW / z, SH / z
        x0 = max(0.0, min(SW - bw, cx * SW - bw / 2))
        y0 = max(0.0, min(SH - bh, cy * SH - bh / 2))
        return self.bg.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + bw, y0 + bh))

    def card_alpha(self, t):
        a = 1.0
        el = t - self.start
        if el < XF_IN and self.i > 0:          # 첫 장면은 바로 보이게 (첫 프레임 = 제목)
            a = min(a, smooth(el / XF_IN))
        rem = (self.start + self.dur) - t
        if rem < XF_OUT and not self.last:     # 마지막 장면은 끝까지 유지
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


def build_scenes(cards_only=False):
    metas = plan()
    scenes = []
    for i, m in enumerate(metas):
        kw = {k: v for k, v in m.items() if k not in ("kind", "dur", "bg")}
        chrome, card = make_layers(m["kind"], **kw)
        if cards_only:
            name = ("00_opening" if m["kind"] == "opening" else
                    "99_ending" if m["kind"] == "ending" else f"{m['idx']:02d}_sentence")
            card.save(os.path.join(CARDS, name + "_card.png"))
            chrome.save(os.path.join(CARDS, name + "_chrome.png"))
        scenes.append(Scene(m, chrome, card, prep_bg(m["bg"]), i))
    t = 0.0
    for s in scenes:
        s.start = t
        t += s.dur
    scenes[-1].last = True
    return scenes, t


def render_range(scenes, total, f_from, f_to, out_path):
    """프레임 [f_from, f_to) 구간을 무음 영상으로 인코딩"""
    cmd = [FFMPEG, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-profile:v", "high", "-level", "4.0", "-g", "60",
           "-pix_fmt", "yuv420p", "-r", str(FPS), "-an",
           "-movflags", "+faststart", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    t0 = time.time()
    try:
        for n in range(f_from, f_to):
            tt = n / FPS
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
            proc.stdin.write(im.tobytes())
            done = n - f_from + 1
            if done % 150 == 0:
                el = time.time() - t0
                print(f"  {done}/{f_to-f_from} frames  {el:.1f}s  ({done/el:.1f} fps)", flush=True)
    finally:
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", "replace")
        code = proc.wait()
    if code != 0:
        raise RuntimeError(err[-4000:])
    return time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--still", type=float, default=None)
    ap.add_argument("--from", dest="f_from", type=int, default=None)
    ap.add_argument("--to", dest="f_to", type=int, default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    os.makedirs(CARDS, exist_ok=True)
    os.makedirs(FRAMES, exist_ok=True)

    if args.preview:
        global PREVIEW_OK
        PREVIEW_OK = True
        scenes, total = build_scenes(cards_only=True)
        # EP02: 팁 줄 길이가 문장마다 달라서 22장면 전부 미리보기로 뽑는다
        picks = [("00_open", scenes[0])] +                 [(f"{i:02d}_s{i}", scenes[i]) for i in range(1, len(scenes) - 1)] +                 [("99_end", scenes[-1])]
        out = []
        for name, sc in picks:
            im = sc.bg_frame(sc.dur * 0.5)
            im.paste(sc.chrome, (0, 0), sc.chrome)
            paste_alpha(im, sc.card, 1.0)
            p = os.path.join(FRAMES, f"preview_{name}.png")
            im.save(p)
            out.append(p)
        print(json.dumps(dict(total=round(total, 3), files=out), ensure_ascii=False))
        return

    scenes, total = build_scenes()
    n_total = int(round(total * FPS))

    if args.still is not None:
        tt = args.still
        i = max(k for k, s in enumerate(scenes) if s.start <= tt + 1e-9)
        s = scenes[i]
        im = s.bg_frame(tt - s.start)
        im.paste(s.chrome, (0, 0), s.chrome)
        k = s.card_alpha(tt)
        if k > 0:
            paste_alpha(im, s.card, k)
        p = os.path.join(FRAMES, f"still_{tt:06.2f}.png")
        im.save(p)
        print(p)
        return

    if args.f_from is None:
        print(json.dumps(dict(total=round(total, 3), frames=n_total),
                         ensure_ascii=False))
        return

    f_to = args.f_to if args.f_to is not None else n_total
    secs = render_range(scenes, total, args.f_from, f_to, args.out)
    print(json.dumps(dict(f_from=args.f_from, f_to=f_to, enc_s=round(secs, 1),
                          out=args.out), ensure_ascii=False))


if __name__ == "__main__":
    main()
