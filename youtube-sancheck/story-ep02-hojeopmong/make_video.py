#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""장자의 나비 → 화면 렌더 (story-ep02-hojeopmong)

PLAN.md 4장 사양:
- 1920×1080 · 30fps · H.264 High yuv420p · CRF 21 · faststart / AAC 44.1kHz 스테레오 192kbps
- 배경 8장: 장면 구간마다 Ken Burns 1.00 → 1.06배(아주 느린 줌 + 미세 패닝), 경계 2.5초 크로스페이드
- 하단 자막: 흰 글씨 64px · 검은 외곽선 4px · 한 줄 26자·최대 2줄 · 아래 104px · 0.35초 페이드
- 상단 왼쪽 소제목: 금빛 30px, 처음 1.5초에 0.62로 나타나 8초 뒤 0.30으로 은은하게 유지
- 오프닝 카드(채널명 + 제목) 0.5~8초, 끝은 마지막 8초 동안 검정으로 페이드
- 진행 표시·구독 팝업 없음

audio_plan.json · audio/mix.wav 는 synth_audio.py 가 만든다.
  python make_video.py --preview     # 장면마다 PNG → frames/preview/
  python make_video.py               # 전체 렌더 → story_ep02_hojeopmong_15min.mp4
  python make_video.py --mux-only    # 음성만 다시 만들었을 때(조각 영상 재사용)
"""
import argparse, json, os, subprocess, sys, time
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1920, 1080, 30
with open(os.path.join(BASE, "narration.json"), encoding="utf-8") as _f:
    _N = json.load(_f)
OUT_NAME = _N.get("out_name", "story_ep02_hojeopmong")
OUT = os.path.join(BASE, f"{OUT_NAME}_15min.mp4")
CHUNK_DIR = os.path.join(BASE, "frames", "chunks")
XFADE = 2.5

WHITE = (250, 248, 243)
GOLD = (214, 186, 132)
INK = (8, 8, 10)


def ffmpeg_bin():
    env = os.environ.get("FFMPEG_BIN")
    if env and os.path.exists(env):
        return env
    try:
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


FF = ffmpeg_bin()

# ---------- 폰트 ----------
SANS_CANDIDATES = [
    "C:/Windows/Fonts/malgunbd.ttf", "C:/Windows/Fonts/malgun.ttf",
    "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/System/Library/Fonts/AppleSDGothicNeo.ttc",
]
SERIF_CANDIDATES = [
    "C:/Windows/Fonts/batang.ttc", "C:/Windows/Fonts/NanumMyeongjo.ttf",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
    "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf",
    "/System/Library/Fonts/Supplemental/AppleMyungjo.ttc",
]
F_SANS = next((p for p in SANS_CANDIDATES if os.path.exists(p)), None)
F_SERIF = next((p for p in SERIF_CANDIDATES if os.path.exists(p)), None)
if not (F_SANS and F_SERIF):
    sys.exit("한글 폰트를 찾지 못했습니다: " + ", ".join(SANS_CANDIDATES + SERIF_CANDIDATES))
_FONTS = {}


def font(path, size):
    k = (path, size)
    if k not in _FONTS:
        _FONTS[k] = ImageFont.truetype(path, size)
    return _FONTS[k]


def wrap(text, limit=26):
    """한 줄 limit자, 최대 2줄로 나눈다(띄어쓰기 기준, 없으면 글자 수 기준)."""
    if len(text) <= limit:
        return [text]
    best = None
    for i, ch in enumerate(text):
        if ch != " ":
            continue
        a, b = text[:i].rstrip(), text[i + 1:].lstrip()
        over = max(0, len(a) - limit) + max(0, len(b) - limit)
        score = (over, 0 if a.endswith((",", ".", "요", "다")) else 1, abs(len(a) - len(b)))
        if best is None or score < best[0]:
            best = (score, [a, b])
    if best is None:  # 띄어쓰기가 거의 없는 문장
        mid = len(text) // 2
        return [text[:mid], text[mid:]]
    return best[1]


def text_patch(lines, font_path, size, color, line_h=1.34, stroke=4, tracking=0.0):
    """여러 줄 글자를 가운데 정렬한 RGBA 패치(외곽선 + 부드러운 그림자)."""
    f = font(font_path, size)
    widths = []
    for t in lines:
        w = sum(f.getlength(c) for c in t) + tracking * size * max(0, len(t) - 1)
        widths.append(w)
    pad = 48
    pw = int(max(widths)) + pad * 2
    ph = int(size * line_h * len(lines)) + pad * 2
    patch = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    d = ImageDraw.Draw(patch)
    y = pad
    for t, w in zip(lines, widths):
        x = (pw - w) / 2
        if tracking:
            cx = x
            for ch in t:
                d.text((cx, y), ch, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=INK + (235,))
                cx += f.getlength(ch) + tracking * size
        else:
            d.text((x, y), t, font=f, fill=color + (255,), stroke_width=stroke, stroke_fill=INK + (235,))
        y += int(size * line_h)
    return patch


def fit16x9(im):
    """3:2 로 그려진 삽화를 늘이지 않고 가운데 기준으로 잘라 16:9 에 맞춘다."""
    if im.size == (W, H):
        return im
    iw, ih = im.size
    ar = W / H
    if iw / ih > ar:                      # 너무 넓음 → 좌우를 자름
        nw = int(round(ih * ar))
        box = ((iw - nw) // 2, 0, (iw - nw) // 2 + nw, ih)
    else:                                  # 너무 높음 → 위아래를 자름
        nh = int(round(iw / ar))
        box = (0, (ih - nh) // 2, iw, (ih - nh) // 2 + nh)
    return im.crop(box).resize((W, H), Image.LANCZOS)


def sigmoid(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


# ---------- 타임라인 ----------
def build(plan):
    return plan["sections"]


class Renderer:
    def __init__(self):
        with open(os.path.join(BASE, "audio_plan.json"), encoding="utf-8") as f:
            self.plan = json.load(f)
        self.total = self.plan["total_seconds"]
        self.tl = build(self.plan)
        self.imgs = {}
        for s in self.tl:
            if s["bg"] not in self.imgs:
                im = Image.open(os.path.join(BASE, s["bg"])).convert("RGB")
                im = fit16x9(im)
                self.imgs[s["bg"]] = im
        # 자막 패치 (문장 사이가 짧으면 다음 문장이 시작할 때까지 이전 자막을 들고 있는다 — 읽는 사람 배려)
        self.subs = []
        ln = self.plan["lines"]
        for i, l in enumerate(ln):
            p = text_patch(wrap(l["text"]), F_SANS, 64, WHITE, line_h=1.32, stroke=4)
            nxt = ln[i + 1]["start"] if i + 1 < len(ln) else None
            hold = (nxt is not None and nxt - l["end"] <= 2.6)
            self.subs.append((l["start"], l["end"], p, nxt - 0.12 if hold else None))
        # 상단 소제목 패치(구간별)
        self.titles = []
        for tt in self.plan["titles"]:
            head = f"{tt['label']} · {tt['korean']}" if tt.get("label") else tt.get("korean", "")
            sub = "  ".join(x for x in (tt.get("hanja"), *(tt.get("original") or [])) if x)
            lines = [(head, 34, WHITE, F_SERIF)]
            if sub:
                lines.append((sub, 25, GOLD, F_SERIF))
            self.titles.append((tt["t0"], tt["t1"], self.title_patch(lines)))
        ch = _N.get("channel", "바둑 · 골프 · 고전 산책")
        c1, c2, c3 = _N.get("card", ["", "", ""])
        self.card = self.title_patch([(ch, 30, WHITE, F_SERIF), (c1, 34, GOLD, F_SERIF),
                                      (c2, 96, WHITE, F_SERIF), (c3, 44, WHITE, F_SERIF)], plate=False)
        # 글자 자리용 그라데이션(밝은 그림 위에서도 소제목·자막이 읽히게)
        self.top_shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(self.top_shade)
        for y in range(320):
            d.line([(0, y), (W, y)], fill=(6, 6, 8, int(150 * (1 - y / 320) ** 1.5)))
        self.bot_shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(self.bot_shade)
        for y in range(700, H):
            d.line([(0, y), (W, y)], fill=(6, 6, 8, int(130 * ((y - 700) / (H - 700)) ** 1.4)))
        # 오프닝 카드 판
        pw, ph = self.card.size
        self.card_panel = Image.new("RGBA", (pw + 90, ph + 60), (0, 0, 0, 0))
        ImageDraw.Draw(self.card_panel).rounded_rectangle([0, 0, pw + 89, ph + 59], radius=22, fill=(8, 8, 10, 178),
                                                         outline=(214, 186, 132, 190), width=2)

    def title_patch(self, lines, plate=True):
        """[(글자, 크기, 색, 폰트)] → RGBA 패치 (밝은 그림 위에서도 읽히도록 얇은 어두운 판을 깐다)"""
        pads = 40
        sizes = [s for _, s, _, _ in lines]
        widths = []
        for t, s, _, fp in lines:
            f = font(fp, s)
            widths.append(sum(f.getlength(c) for c in t))
        pw = int(max(widths)) + pads * 2
        heights = [int(s * 1.5) for s in sizes]
        ph = sum(heights) + pads * 2
        patch = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        d = ImageDraw.Draw(patch)
        if plate:
            d.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=12, fill=(10, 10, 12, 178))
        y = pads
        for (t, s, c, fp), w, hh in zip(lines, widths, heights):
            if t:
                d.text(((pw - w) / 2, y), t, font=font(fp, s), fill=c + (255,),
                       stroke_width=4, stroke_fill=INK + (215,))
            y += hh
        return patch

    # Ken Burns: 1.00 → 1.06 줌, 장면마다 방향을 바꿔 미세 패닝
    def bg_frame(self, s, t):
        dur = max(0.001, s["t1"] - s["t0"] + XFADE)
        u = min(1.0, max(0.0, (t - s["t0"] + XFADE / 2) / dur))
        e = sigmoid(u)
        z = 1.0 + 0.06 * e
        mx, my = W * (1 - 1 / z) / 2 * 0.8, H * (1 - 1 / z) / 2 * 0.8
        idx = int(s["key"].split("_")[-1]) if "_" in s["key"] else 0
        mode = idx % 4
        dx = dy = 0.0
        if mode == 0:
            dx = -mx + 2 * mx * e
        elif mode == 1:
            dy = -my + 2 * my * e
        elif mode == 2:
            dx = mx - 2 * mx * u
        else:
            dy = my - 2 * my * u
        cx, cy = W / 2 + dx, H / 2 + dy
        a = 1 / z
        return self.imgs[s["bg"]].transform((W, H), Image.AFFINE, (a, 0, cx - W / 2 * a, 0, a, cy - H / 2 * a),
                                            resample=Image.BILINEAR)

    @staticmethod
    def paste(frame, patch, cx, cy_or_bottom, alpha, bottom=False):
        if alpha <= 0.003:
            return
        pw, ph = patch.size
        x = int(round(cx - pw / 2))
        y = int(round(cy_or_bottom - ph)) if bottom else int(round(cy_or_bottom - ph / 2))
        r, g, b, a = patch.split()
        if alpha < 0.999:
            a = a.point(lambda v, k=alpha: int(v * k + 0.5))
        frame.paste(Image.merge("RGB", (r, g, b)), (x, y), a)

    def frame(self, t):
        tl = self.tl
        i = 0
        for k, s in enumerate(tl):
            if t < s["t1"] or k == len(tl) - 1:
                i = k
                break
        s = tl[i]
        img = self.bg_frame(s, t)
        if i + 1 < len(tl) and t > s["t1"] - XFADE / 2:
            k = (t - (s["t1"] - XFADE / 2)) / XFADE
            img = Image.blend(img, self.bg_frame(tl[i + 1], t), sigmoid(k))
        elif i > 0 and t < s["t0"] + XFADE / 2:
            k = (t - (s["t0"] - XFADE / 2)) / XFADE
            img = Image.blend(self.bg_frame(tl[i - 1], t), img, sigmoid(k))

        # 상하 그라데이션(소제목·자막 자리 확보)
        img = Image.alpha_composite(img.convert("RGBA"), self.top_shade)
        img = Image.alpha_composite(img, self.bot_shade).convert("RGB")
        # 오프닝 카드 (카드가 떠 있는 동안은 배경만 살짝 죽인다 — 글자가 살아나고 얼굴을 덜 가린다)
        card_a = 0.0
        if t < 9.0:
            card_a = min(1.0, max(0.0, (t - 0.5) / 1.5)) * min(1.0, max(0.0, (8.4 - t) / 1.2))
            if card_a > 0.003:
                k = 1 - 0.36 * card_a
                img = Image.eval(img, lambda v, kk=k: int(v * kk + 0.5))
            self.paste(img, self.card_panel, W / 2, H / 2 + 10, card_a)
            self.paste(img, self.card, W / 2, H / 2 - 8, card_a)
        # 상단 왼쪽 소제목: 1.5초에 나타나 9초 뒤 은은하게
        for t0, t1, p in self.titles:
            if t0 + XFADE / 2 - 0.2 <= t <= t1 - XFADE / 2 + 0.2:
                st = t0 + XFADE / 2
                if t < st:
                    a = 0.0
                elif t < st + 1.5:
                    a = 0.95 * (t - st) / 1.5
                elif t < st + 9.0:
                    a = 0.95
                elif t < st + 10.5:
                    a = 0.95 - 0.35 * (t - st - 9.0) / 1.5
                else:
                    a = 0.60
                a *= min(1.0, max(0.0, (t1 - XFADE / 2 - t) / 1.2)) if t1 < self.total else 1.0
                self.paste(img, p, 96 + p.size[0] / 2, 60 + p.size[1] / 2, max(0.0, a))
        # 자막
        for st, en, p, hold_until in self.subs:
            stop = hold_until if hold_until is not None else en + 0.3
            if st - 0.01 <= t <= stop + 0.01:
                if t < st + 0.35:
                    a = (t - st) / 0.35
                elif t > en and hold_until is None:
                    a = 1 - (t - en) / 0.30
                else:
                    a = 1.0
                self.paste(img, p, W / 2, H - 104 + 34, max(0.0, min(1.0, a)), bottom=True)
        # 전체 페이드
        f = min(1.0, max(0.0, t / 2.0)) * min(1.0, max(0.0, (self.total - t) / 8.0))
        if f < 0.999:
            img = Image.eval(img, lambda v, k=f: int(v * k + 0.5)) if f > 0 else Image.new("RGB", (W, H))
        return img


_R = None


def _init():
    global _R
    _R = Renderer()


def render_chunk(args):
    ci, f0, f1 = args
    out = os.path.join(CHUNK_DIR, f"chunk_{ci:03d}.mp4")
    cmd = [FF, "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-tune", "film",
           "-profile:v", "high", "-pix_fmt", "yuv420p", "-g", "150", "-threads", "2", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    for fi in range(f0, f1):
        p.stdin.write(_R.frame(fi / FPS).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError(f"chunk {ci} 인코딩 실패")
    return ci, f1 - f0, time.time() - t0


def preview(r):
    d = os.path.join(BASE, "frames", "preview")
    os.makedirs(d, exist_ok=True)
    shots = [("00_open_card", 4.0)]
    for s in r.tl:
        shots.append((f"sec_{s['key']}", s["t0"] + (s["t1"] - s["t0"]) / 2))
    longest = max(r.plan["lines"], key=lambda l: len(l["text"]))
    shots.append(("zz_longest_line", longest["start"] + 0.6))
    shots.append(("zz_ending", r.total - 12))
    for name, t in shots:
        if 0 <= t < r.total:
            r.frame(t).save(os.path.join(d, f"{name}.png"))
    print(f"미리보기 {len(shots)}장 → {d}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--mux-only", action="store_true")
    ap.add_argument("--jobs", type=int, default=max(2, min(10, (os.cpu_count() or 4) - 2)))
    ap.add_argument("--limit", type=float, default=0, help="처음 N초만 시험 렌더(파이프라인 확인용 → *_test.mp4)")
    args = ap.parse_args()
    if args.preview:
        preview(Renderer())
        return
    r = Renderer()
    out_path = OUT if not args.limit else os.path.join(BASE, f"{OUT_NAME}_test.mp4")
    nframes = int(round((args.limit or r.total) * FPS))
    nframes = min(nframes, int(round(r.total * FPS)))
    os.makedirs(CHUNK_DIR, exist_ok=True)
    n = args.jobs * 2
    edges = [round(nframes * k / n) for k in range(n + 1)]
    t0 = time.time()
    if args.mux_only:
        n = len([f for f in os.listdir(CHUNK_DIR) if f.startswith("chunk_") and f.endswith(".mp4")])
        tasks = []
    else:
        tasks = [(k, edges[k], edges[k + 1]) for k in range(n)]
        print(f"{nframes}프레임 · {n}조각 · 동시 {args.jobs}개")
    with Pool(args.jobs, initializer=_init) as pool:
        for ci, nf, dt in pool.imap_unordered(render_chunk, tasks):
            print(f"  조각 {ci:02d}: {nf}프레임 {dt:.0f}초 ({nf / max(dt, 0.001):.1f}fps) · 경과 {time.time() - t0:.0f}초", flush=True)
    lst = os.path.join(CHUNK_DIR, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for k in range(n):
            f.write(f"file '{os.path.join(CHUNK_DIR, f'chunk_{k:03d}.mp4').replace(os.sep, '/')}'\n")
    mix = os.path.join(BASE, "audio", "mix.wav")
    subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", mix,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
                    "-movflags", "+faststart"] + (["-t", f"{args.limit:.2f}"] if args.limit else []) + [out_path], check=True)
    print(f"완료: {out_path} ({os.path.getsize(out_path) / 1e6:.1f}MB, {time.time() - t0:.0f}초)")


if __name__ == "__main__":
    main()
