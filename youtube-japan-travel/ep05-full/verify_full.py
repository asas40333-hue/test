#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP05 본편 검증 — 규격 / 디코드 무결성 / 프레임 수 / 오디오 시작점 / 장면 프레임 추출

  · 오프닝(제목) → 도입부(내레이션) → 20문장 → 엔딩 순서로 장면 시작 시각을 계산해
    각 장면 +0.45초 프레임을 뽑고, 23장 연락 시트(frames/ep05_full_contact_sheet.png)를 만든다.
  · 오디오 첫 발화는 오프닝 3초 뒤(도입부 시작)에 나와야 한다.
"""
import json, os, re, subprocess
import numpy as np
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
FF = imageio_ffmpeg.get_ffmpeg_exe()
MP4 = os.path.join(BASE, "ep05_japan_travel_20.mp4")
FRAMES = os.path.join(BASE, "frames")


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def frames_of(path, stream="0:v"):
    r = sh([FF, "-hide_banner", "-i", path, "-map", stream, "-f", "null", "-"])
    m = re.findall(r"frame=\s*(\d+)", r.stderr)
    errs = [l for l in r.stderr.splitlines()
            if re.search(r"(?i)(error|invalid data|corrupt)", l)]
    return int(m[-1]) if m else None, errs


def pcm(path):
    r = subprocess.run([FF, "-v", "error", "-i", path, "-ac", "1", "-ar", "16000",
                        "-f", "s16le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0, 16000


def speech_onsets(x, sr, thr=0.01, gap=0.25):
    env = np.abs(x)
    win = int(0.02 * sr)
    e = np.convolve(env, np.ones(win) / win, mode="same")
    on = e > thr
    idx = np.where(on)[0]
    if len(idx) == 0:
        return []
    out, last = [], -10
    for i in idx:
        t = i / sr
        if t - last > gap:
            out.append(round(t, 3))
        last = t
    return out


def main():
    plan = json.load(open(os.path.join(BASE, "audio_plan.json"), encoding="utf-8"))
    txt = sh([FF, "-hide_banner", "-i", MP4]).stderr
    print("== MP4 ==")
    for l in txt.splitlines():
        if "Duration" in l or "Stream #0" in l:
            print("  ", l.strip())
    print("  size MB:", round(os.path.getsize(MP4) / 1e6, 1))

    nv, errs = frames_of(MP4, "0:v")
    print(f"  video frames {nv} ({nv/30:.3f}s)")
    print("  decode errors:", len(errs))
    for e in errs[:3]:
        print("   ", e)

    x, sr = pcm(MP4)
    ons = speech_onsets(x, sr)
    print("  audio dur %.3f s | first speech %.3f s | last speech %.3f s"
          % (len(x) / sr, ons[0] if ons else -1, ons[-1] if ons else -1))

    intro = plan.get("intro", {})
    t = plan["t_open"]
    intro_start = round(t, 3)
    if intro:
        t += intro["scene"]
    rows = []
    for r in plan["info"]:
        rows.append((r["no"], round(t, 3)))
        t += r["scene"]
    end_start = round(t, 3)

    picks = [("00_opening", 0.6)]
    if intro:
        picks.append(("01_intro", intro_start + min(3.0, intro["scene"] * 0.4)))
    for no, st in rows:
        picks.append((f"{no:02d}_scene", st + 0.45))
    picks.append(("22_ending", end_start + 0.6))

    os.makedirs(FRAMES, exist_ok=True)
    made = []
    for name, tt in picks:
        p = os.path.join(FRAMES, f"chk_{name}.png")
        sh([FF, "-y", "-ss", f"{tt:.3f}", "-i", MP4, "-frames:v", "1",
            "-vf", "scale=640:-1", p])
        made.append((name, tt, p))
    print("  extracted", len(made), "frames ->", FRAMES)

    from PIL import Image
    thumbs = [Image.open(p) for _, _, p in made]
    cols, tw, th = 5, 384, 216
    rowsn = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rowsn * th), (10, 12, 16))
    for i, im in enumerate(thumbs):
        im = im.resize((tw, th), Image.LANCZOS)
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    sp = os.path.join(FRAMES, "ep05_full_contact_sheet.png")
    sheet.save(sp)
    print("  contact sheet:", sp)
    print(json.dumps(dict(video_frames=nv, audio_sec=round(len(x) / sr, 3),
                          intro_source=intro.get("source"),
                          intro_start=intro_start, end_start=end_start), ensure_ascii=False))


if __name__ == "__main__":
    main()
