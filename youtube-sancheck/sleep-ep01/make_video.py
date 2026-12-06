#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""잠들기 전 듣는 《노자 도덕경》 30분 산책 — 화면 렌더 + 합치기 (sleep-ep01)

PLAN.md 4장 규칙:
- 1920×1080 · 30fps · H.264 High yuv420p · CRF 21 · faststart / AAC 44.1kHz 스테레오 192kbps
- 배경: narration.json 의 장별 bg, Ken Burns 1.05↔1.10배 + 아주 느린 패닝, 장 경계 3초 크로스페이드(검정·흰 플래시 없음)
- 하단 자막: 미색 #EAE3D2 56px, 그림자만(패널 없음), 아래 120px, 한 줄 24자·최대 2줄, 0.4초 페이드 인/아웃
- 상단 장 제목: 금빛 #C8A96A 34px, 투명도 0.75 → 5초 뒤 0.28 유지 (+ 원문 작게)
- 오프닝: 검정에서 2초 페이드 인, 채널명·제목 카드 6초 뒤 사라짐
- 끝: 마지막 문장 뒤 여백 동안 검정으로 페이드, 마지막 3초는 완전 검정
- 진행 표시·구독 팝업 없음

audio_plan.json · audio/mix.wav 는 synth_audio.py 가 만든다.
  python make_video.py --preview     # 장마다 PNG 2장 → frames/
  python make_video.py               # 전체 렌더 → {out_name}_30min.mp4 (v2: sleep_ep01_v2_storytelling_30min.mp4)
  python make_video.py --mux-only    # 음성만 다시 만들었을 때(조각 영상 재사용)
"""
import argparse, json, math, os, subprocess, sys, time
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1920, 1080, 30
with open(os.path.join(BASE, "narration.json"), encoding="utf-8") as _f:
    OUT_NAME = json.load(_f).get("out_name", "sleep_ep01_dodeokgyeong")   # v2: sleep_ep01_v2_storytelling
OUT = os.path.join(BASE, f"{OUT_NAME}_30min.mp4")
CHUNK_DIR = os.path.join(BASE, "frames", "chunks")
XFADE = 3.0

IVORY = (0xEA, 0xE3, 0xD2)
GOLD = (0xC8, 0xA9, 0x6A)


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
SERIF_CANDIDATES = [
    "C:/Windows/Fonts/batang.ttc", "C:/Windows/Fonts/NanumMyeongjo.ttf",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
    "/usr/share/fonts/truetype/nanum/NanumMyeongjo.ttf",
    "/System/Library/Fonts/Supplemental/AppleMyungjo.ttc",
    "C:/Windows/Fonts/malgun.ttf",
]
HANJA_CANDIDATES = [
    "C:/Windows/Fonts/simsun.ttc", "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
    "C:/Windows/Fonts/mingliub.ttc", "/System/Library/Fonts/Supplemental/Songti.ttc",
]
F_SERIF = next((p for p in SERIF_CANDIDATES if os.path.exists(p)), None)
F_HANJA = next((p for p in HANJA_CANDIDATES if os.path.exists(p)), None)
if not F_SERIF:
    sys.exit("한글 명조 폰트를 찾지 못했습니다: " + ", ".join(SERIF_CANDIDATES))
_FONTS, _GLYPH = {}, {}


def font(path, size):
    k = (path, size)
    if k not in _FONTS:
        _FONTS[k] = ImageFont.truetype(path, size)
    return _FONTS[k]


def has_glyph(path, ch):
    k = (path, ch)
    if k not in _GLYPH:
        f = font(path, 48)
        a, b = f.getmask(ch), f.getmask("\U000F0000")
        _GLYPH[k] = not (a.size == b.size and bytes(a) == bytes(b))
    return _GLYPH[k]


def runs(text):
    """주 폰트에 없는 글자(예: 強)만 한자 보조 폰트로 — (글자들, 폰트경로) 묶음"""
    out = []
    for ch in text:
        p = F_SERIF
        if F_HANJA and ch.strip() and not has_glyph(F_SERIF, ch):
            p = F_HANJA
        if out and out[-1][1] == p:
            out[-1][0] += ch
        else:
            out.append([ch, p])
    return out


def text_width(text, size, tracking=0.0):
    w = 0.0
    for s, p in runs(text):
        f = font(p, size)
        w += f.getlength(s) + tracking * size * len(s)
    return w


def draw_line(draw, x, y, text, size, fill, tracking=0.0):
    """기준선 맞춰 한 줄 그리기(자간 tracking em)"""
    for s, p in runs(text):
        f = font(p, size)
        if tracking:
            for ch in s:
                draw.text((x, y), ch, font=f, fill=fill, anchor="ls")
                x += f.getlength(ch) + tracking * size
        else:
            draw.text((x, y), s, font=f, fill=fill, anchor="ls")
            x += f.getlength(s)
    return x


def text_patch(lines, size, color, line_h=1.45, tracking=0.02, shadow=True, gap_sizes=None):
    """여러 줄 가운데 정렬 글자 + 그림자(0 2px 10px rgba(0,0,0,.9)) → RGBA 패치.
    lines: [(text, size, color)] 또는 문자열 목록"""
    items = [(l, size, color) if isinstance(l, str) else l for l in lines]
    pad = 36
    widths = [text_width(t, s, tracking) for t, s, _ in items]
    pw = int(max(widths)) + pad * 2
    heights = [int(s * line_h) for _, s, _ in items]
    ph = sum(heights) + pad * 2
    txt = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    sh = Image.new("L", (pw, ph), 0)
    dt, ds = ImageDraw.Draw(txt), ImageDraw.Draw(sh)
    y = pad
    for (t, s, c), w, hgt in zip(items, widths, heights):
        base = y + int(hgt * 0.5 + s * 0.36)
        x = (pw - w) / 2
        draw_line(dt, x, base, t, s, c + (255,), tracking)
        draw_line(ds, x, base + 2, t, s, 255, tracking)
        y += hgt
    out = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    if shadow:
        sh = sh.filter(ImageFilter.GaussianBlur(5)).point(lambda v: int(v * 0.9))
        shadow_img = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
        shadow_img.putalpha(sh)
        out = Image.alpha_composite(out, shadow_img)
    return Image.alpha_composite(out, txt)


def wrap24(text, limit=24):
    if len(text) <= limit:
        return [text]
    best = None
    for i, ch in enumerate(text):
        if ch != " ":
            continue
        a, b = text[:i].rstrip(), text[i + 1:].lstrip()
        over = max(0, len(a) - limit) + max(0, len(b) - limit)
        score = (over, 0 if a.endswith((",", ".")) else 1, abs(len(a) - len(b)))
        if best is None or score < best[0]:
            best = (score, [a, b])
    return best[1]


def is_cjk(s):
    return any("\u4e00" <= c <= "\u9fff" for c in s)


# ---------- 타임라인 ----------
def build(plan, narr):
    total = plan["total_seconds"]
    segs = plan["segments"]
    bgs = {"opening": narr["opening"]["bg"], "ending": narr["ending"]["bg"]}
    chap = {}
    for c in narr["chapters"]:
        k = f"ch{c['no']:02d}"
        bgs[k] = c["bg"]
        if c.get("label"):   # v2: "제1부 · 푸른 소를 타고 함곡관을 넘다"
            title = f"{c['label']} · {c['korean']}"
        else:
            hanja = c["korean"] if is_cjk(c["korean"]) else c["hanja"]
            reading = c["hanja"] if is_cjk(c["korean"]) else c["korean"]
            title = f"제{c['no']}장 · {hanja} / {reading}"
        chap[k] = {"no": c["no"], "title": title,
                   "original": [s.strip() for s in c["original"].split(" / ")]}
    # 구간 경계 = 앞 구간 마지막 문장 끝과 다음 구간 첫 문장 시작의 가운데
    bounds = [0.0]
    for a, b in zip(segs, segs[1:]):
        bounds.append((a["last_line_end"] + b["first_line_start"]) / 2)
    bounds.append(total)
    tl = []
    for i, s in enumerate(segs):
        tl.append({"key": s["key"], "t0": bounds[i], "t1": bounds[i + 1], "bg": bgs[s["key"]],
                   "first": s["first_line_start"], "chap": chap.get(s["key"]), "idx": i})
    return tl


class Renderer:
    def __init__(self):
        with open(os.path.join(BASE, "audio_plan.json"), encoding="utf-8") as f:
            self.plan = json.load(f)
        with open(os.path.join(BASE, "narration.json"), encoding="utf-8") as f:
            self.narr = json.load(f)
        self.total = self.plan["total_seconds"]
        self.tl = build(self.plan, self.narr)
        self.imgs = {}
        for s in self.tl:
            if s["bg"] not in self.imgs:
                im = Image.open(os.path.join(BASE, s["bg"])).convert("RGB")
                if im.size != (W, H):
                    im = im.resize((W, H), Image.LANCZOS)
                self.imgs[s["bg"]] = im
        # 자막 패치
        self.subs = []
        for l in self.plan["lines"]:
            p = text_patch(wrap24(l["text"]), 56, IVORY)
            self.subs.append((l["start"], l["end"], p))
        # 상단 장 제목 패치
        self.titles = {}
        for s in self.tl:
            c = s["chap"]
            if c:
                lines = [(c["title"], 34, GOLD)] + [(o, 26, GOLD) for o in c["original"]]
                self.titles[s["key"]] = text_patch(lines, 34, GOLD, line_h=1.6, tracking=0.04)
        ch = self.narr.get("channel", "바둑 · 골프 · 고전 산책")
        c1, c2, c3 = self.narr.get("card", ["잠들기 전 듣는", "노자 도덕경", "30분 산책"])
        self.card = text_patch([(ch, 28, IVORY), ("", 20, IVORY), (c1, 34, IVORY),
                                (c2, 92, GOLD), (c3, 44, IVORY)], 34, IVORY, line_h=1.5, tracking=0.03)

    # Ken Burns: 구간마다 방향을 바꿔 1.05↔1.10 줌 + 좌우/상하 패닝 (smoothstep)
    def bg_frame(self, s, t):
        dur = s["t1"] - s["t0"] + XFADE
        u = min(1.0, max(0.0, (t - s["t0"] + XFADE / 2) / dur))
        e = u * u * (3 - 2 * u)
        mode = s["idx"] % 4
        z = 1.05 + 0.05 * (e if mode in (0, 2) else 1 - e)
        mx, my = W * (1 - 1 / z) / 2 * 0.8, H * (1 - 1 / z) / 2 * 0.8
        dx = dy = 0.0
        if mode == 0:
            dx = -mx + 2 * mx * e
        elif mode == 1:
            dy = -my + 2 * my * e
        elif mode == 2:
            dx = mx - 2 * mx * e
        else:
            dy = my - 2 * my * e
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
        i = next(k for k, s in enumerate(tl) if t < tl[k]["t1"] or k == len(tl) - 1)
        s = tl[i]
        img = self.bg_frame(s, t)
        # 크로스페이드 (경계 앞뒤 1.5초)
        if i + 1 < len(tl) and t > s["t1"] - XFADE / 2:
            k = (t - (s["t1"] - XFADE / 2)) / XFADE
            img = Image.blend(img, self.bg_frame(tl[i + 1], t), k * k * (3 - 2 * k))
        elif i > 0 and t < s["t0"] + XFADE / 2:
            k = (t - (s["t0"] - XFADE / 2)) / XFADE
            img = Image.blend(self.bg_frame(tl[i - 1], t), img, k * k * (3 - 2 * k))

        # 오프닝 카드: 0.5~2.5초 나타남, 6~8초 사라짐
        if t < 8.5:
            a = min(1, max(0, (t - 0.5) / 2.0)) * min(1, max(0, (8.0 - t) / 2.0))
            self.paste(img, self.card, W / 2, H / 2 - 40, a)
        # 상단 장 제목: 구간 시작 후 1.5초 동안 0→0.75, 5초 뒤 2초 동안 0.28로, 구간 끝 1.5초 동안 사라짐
        for seg in tl[max(0, i - 1): i + 2]:
            if seg["key"] in self.titles and seg["t0"] - 0.1 <= t <= seg["t1"] + 0.1:
                ts = seg["t0"] + XFADE / 2
                if t < ts:
                    a = 0
                elif t < ts + 1.5:
                    a = 0.75 * (t - ts) / 1.5
                elif t < ts + 6.5:
                    a = 0.75
                elif t < ts + 8.5:
                    a = 0.75 - 0.47 * (t - ts - 6.5) / 2
                else:
                    a = 0.28
                a *= min(1.0, max(0.0, (seg["t1"] - XFADE / 2 - t) / 1.5))
                self.paste(img, self.titles[seg["key"]], W / 2, 70 + self.titles[seg["key"]].size[1] / 2, a)
        # 자막: 시작 0.4초 페이드 인, 끝 0.4초 뒤까지 페이드 아웃
        for st, en, p in self.subs:
            if st - 0.01 <= t <= en + 0.4:
                a = min(1, (t - st) / 0.4) if t < st + 0.4 else (1 - (t - en) / 0.4 if t > en else 1)
                self.paste(img, p, W / 2, H - 120 + 36, max(0.0, a), bottom=True)  # 패치 아래 여백 36 보정
        # 전체 페이드: 시작 2초 검정→, 끝 18초 전부터 15초 동안 → 검정, 마지막 3초 검정
        f_in = min(1.0, t / 2.0)
        f_out = min(1.0, max(0.0, (self.total - 3.0 - t) / 15.0))
        f = f_in * f_out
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
    shots = [("open_card", 4.0)]
    for s in r.tl:
        shots.append((f"{s['key']}_a", s["first"] + 1.0))
        shots.append((f"{s['key']}_b", (s["t0"] + s["t1"]) / 2))
    longest = max(r.plan["lines"], key=lambda l: len(l["text"]))
    shots.append(("longest_line", longest["start"] + 1.0))
    for name, t in shots:
        r.frame(t).save(os.path.join(d, f"{name}.png"))
    print(f"미리보기 {len(shots)}장 → {d}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--mux-only", action="store_true", help="렌더 없이 frames/chunks 조각 + audio/mix.wav 만 다시 합치기")
    ap.add_argument("--jobs", type=int, default=max(2, min(10, (os.cpu_count() or 4) - 2)))
    args = ap.parse_args()
    ap_mux = args.mux_only
    if args.preview:
        preview(Renderer())
        return
    r = Renderer()
    nframes = int(round(r.total * FPS))
    os.makedirs(CHUNK_DIR, exist_ok=True)
    n = args.jobs * 2
    edges = [round(nframes * k / n) for k in range(n + 1)]
    t0 = time.time()
    if ap_mux:   # 오디오만 바꿨을 때: 이미 만든 조각 영상에 새 mix.wav 만 다시 합친다
        n = len([f for f in os.listdir(CHUNK_DIR) if f.startswith("chunk_") and f.endswith(".mp4")])
        tasks = []
    if not ap_mux:
        tasks = [(k, edges[k], edges[k + 1]) for k in range(n)]
        print(f"{nframes}프레임 · {n}조각 · 동시 {args.jobs}개")
    with Pool(args.jobs, initializer=_init) as pool:
        for ci, nf, dt in pool.imap_unordered(render_chunk, tasks):
            print(f"  조각 {ci:02d}: {nf}프레임 {dt:.0f}초 ({nf / dt:.1f}fps) · 경과 {time.time() - t0:.0f}초", flush=True)
    lst = os.path.join(CHUNK_DIR, "list.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for k in range(n):
            f.write(f"file '{os.path.join(CHUNK_DIR, f'chunk_{k:03d}.mp4').replace(os.sep, '/')}'\n")
    mix = os.path.join(BASE, "audio", "mix.wav")
    subprocess.run([FF, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-i", mix,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
                    "-movflags", "+faststart", OUT], check=True)
    print(f"완료: {OUT} ({os.path.getsize(OUT) / 1e6:.1f}MB, {time.time() - t0:.0f}초)")


if __name__ == "__main__":
    main()
