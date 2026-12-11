#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""합본 100문장 검증 — 규격 / 디코드 무결성 / 프레임 수 / 오디오 시작점 / 장면 프레임 107장"""
import json, os, re, subprocess
import numpy as np
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
FF = imageio_ffmpeg.get_ffmpeg_exe()
MP4 = os.path.join(BASE, "japan_travel_100_compilation.mp4")
FRAMES = os.path.join(BASE, "frames")


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def timeline(plan):
    """(이름, 시작 시각) — 오프닝 · 편 시작 카드 · 문장 100개 · 엔딩"""
    t, out, cur = plan["t_open"], [("000_opening", 0.0)], None
    for r in plan["info"]:
        if r["ep"] != cur:
            cur = r["ep"]
            out.append((f"{r['no'] - 1:03d}_part{cur}", t))
            t += plan["t_part"]
        out.append((f"{r['no']:03d}_scene", t))
        t += r["scene"]
    out.append(("999_ending", t))
    return out


def main():
    plan = json.load(open(os.path.join(BASE, "audio_plan.json"), encoding="utf-8"))
    txt = sh([FF, "-hide_banner", "-i", MP4]).stderr
    print("== MP4 ==")
    for l in txt.splitlines():
        if "Duration" in l or "Stream #0" in l:
            print(" ", l.strip())
    print("  size MB:", round(os.path.getsize(MP4) / 1e6, 1))

    r = sh([FF, "-hide_banner", "-i", MP4, "-map", "0:v", "-f", "null", "-"])
    m = re.findall(r"frame=\s*(\d+)", r.stderr)
    nv = int(m[-1]) if m else None
    errs = [l for l in r.stderr.splitlines() if re.search(r"(?i)(error|invalid data|corrupt)", l)]
    print(f"  video frames {nv} ({nv / 30:.3f}s)  · 예상 {round(plan['total'] * 30)}")
    print("  decode errors:", len(errs))

    raw = subprocess.run([FF, "-v", "error", "-i", MP4, "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    e = np.convolve(np.abs(x), np.ones(320) / 320, mode="same")
    idx = np.where(e > 0.01)[0]
    first = idx[0] / 16000 if len(idx) else -1
    last = idx[-1] / 16000 if len(idx) else -1
    print("  audio dur %.3f s | first speech %.3f s | last speech %.3f s" % (len(x) / 16000, first, last))

    os.makedirs(FRAMES, exist_ok=True)
    made = []
    for name, st in timeline(plan):
        p = os.path.join(FRAMES, f"chk_{name}.png")
        sh([FF, "-y", "-ss", f"{st + 0.6:.3f}", "-i", MP4, "-frames:v", "1", "-vf", "scale=384:-1", p])
        made.append(p)
    from PIL import Image
    cols, tw, th = 8, 384, 216
    rows = (len(made) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), (10, 12, 16))
    for i, p in enumerate(made):
        if os.path.exists(p):
            sheet.paste(Image.open(p).resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
    sp = os.path.join(FRAMES, "compilation100_contact_sheet.png")
    sheet.save(sp)
    print("  extracted", len(made), "frames · contact sheet:", sp)
    print(json.dumps(dict(video_frames=nv, decode_errors=len(errs),
                          audio_sec=round(len(x) / 16000, 3), first_speech=round(first, 3)),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
