#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP02 본편 검증 — 규격 / 디코드 무결성 / 프레임 수 / 오디오 시작점 / 장면 프레임 추출"""
import json, os, re, subprocess
import numpy as np
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
FF = imageio_ffmpeg.get_ffmpeg_exe()
MP4 = os.path.join(BASE, "ep02_japan_travel_20.mp4")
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
    plan = json.load(open(os.path.join(BASE, "audio_plan.json")))
    txt = sh([FF, "-hide_banner", "-i", MP4]).stderr
    print("== MP4 ==")
    for l in txt.splitlines():
        if "Duration" in l or "Stream #0" in l:
            print(" ", l.strip())
    print("  size MB:", round(os.path.getsize(MP4) / 1e6, 1))

    nv, errs = frames_of(MP4, "0:v")
    print(f"  video frames {nv} ({nv/30:.3f}s)")
    print("  decode errors:", len(errs))
    for e in errs[:3]:
        print("   ", e)

    # 오디오: 전체 길이, 시작점(오프닝 무음 3.0초 뒤 첫 한국어), 끝 발화
    x, sr = pcm(MP4)
    ons = speech_onsets(x, sr)
    print("  audio dur %.3f s | first speech %.3f s | last speech %.3f s"
          % (len(x) / sr, ons[0] if ons else -1, ons[-1] if ons else -1))

    # 장면 타임라인 대조: 장면 시작 +0.45초 프레임에서 배지 번호가 맞는지
    t = plan["t_open"]
    rows = []
    for r in plan["info"]:
        rows.append((r["no"], round(t, 3)))
        t += r["scene"]
    end_start = round(t, 3)

    picks = [("00_opening", 0.6)]
    for no, st in [(1, round(plan["t_open"], 3))] + rows[1:]:
        picks.append((f"{no:02d}_scene", st + 0.45))
    picks.append(("21_ending", end_start + 0.6))

    os.makedirs(FRAMES, exist_ok=True)
    made = []
    for name, tt in picks:
        p = os.path.join(FRAMES, f"chk_{name}.png")
        sh([FF, "-y", "-ss", f"{tt:.3f}", "-i", MP4, "-frames:v", "1",
            "-vf", "scale=640:-1", p])
        made.append((name, tt, p))
    print("  extracted", len(made), "frames ->", FRAMES)

    # 20문장 카드 전체를 320px 썸네일로 이어붙인 연락 시트
    from PIL import Image
    thumbs = [Image.open(p.replace(".png", ".png")) for _, _, p in made]
    cols, tw, th = 5, 384, 216
    rowsn = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rowsn * th), (10, 12, 16))
    for i, im in enumerate(thumbs):
        im = im.resize((tw, th), Image.LANCZOS)
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    sp = os.path.join(FRAMES, "ep02_full_contact_sheet.png")
    sheet.save(sp)
    print("  contact sheet:", sp)
    print(json.dumps(dict(video_frames=nv, audio_sec=round(len(x) / sr, 3),
                          end_start=end_start), ensure_ascii=False))


if __name__ == "__main__":
    main()
