#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP04 쇼츠 규격·재생 검증 (ffprobe 없이 ffmpeg 로그 파싱)

 - 스트림 정보(해상도·fps·코덱·비트레이트·길이)
 - 전체 디코드 오류 0건 / 실제 디코드 프레임 수
 - 오디오 첫·마지막 발화 시각
 - 확인 프레임 5장 + 연락 시트
"""
import json, os, re, subprocess, sys
import numpy as np
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
MP4 = os.path.join(BASE, "work", "ep04_shorts_transport.mp4")
FRAMES = os.path.join(BASE, "frames")
FF = imageio_ffmpeg.get_ffmpeg_exe()

PLAN = json.load(open(os.path.join(BASE, "audio_plan.json"), encoding="utf-8"))
DURS = [PLAN["t_open"]] + [r["scene"] for r in PLAN["info"]] + [PLAN["t_end"]]
STARTS = [sum(DURS[:i]) for i in range(len(DURS))]
TOTAL = sum(DURS)


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def frames_of(path, stream="0:v"):
    r = sh([FF, "-hide_banner", "-i", path, "-map", stream, "-f", "null", "-"])
    m = re.findall(r"frame=\s*(\d+)", r.stderr)
    errs = [l for l in r.stderr.splitlines()
            if re.search(r"(?i)(error|invalid data|corrupt|partial file)", l)]
    return int(m[-1]) if m else None, errs


def pcm(path):
    r = subprocess.run([FF, "-v", "error", "-i", path, "-ac", "1", "-ar", "16000",
                        "-f", "s16le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0, 16000


def main():
    rep = {}
    txt = sh([FF, "-hide_banner", "-i", MP4]).stderr
    rep["size_mb"] = round(os.path.getsize(MP4) / 1e6, 2)
    rep["streams"] = [l.strip() for l in txt.splitlines()
                      if l.strip().startswith(("Duration", "Stream #"))]
    rep["duration_s"] = round(float(re.search(r"Duration: (\d+):(\d+):([\d.]+)",
                                              txt).group(3)) +
                              int(re.search(r"Duration: (\d+):(\d+):([\d.]+)", txt).group(2)) * 60 +
                              int(re.search(r"Duration: (\d+):(\d+):([\d.]+)", txt).group(1)) * 3600, 3)
    rep["plan_total_s"] = round(TOTAL, 3)

    nv, errs = frames_of(MP4, "0:v")
    rep["decoded_frames"] = nv
    rep["frames_expected"] = int(round(TOTAL * 30))
    rep["decode_errors"] = len(errs)
    rep["decode_error_sample"] = errs[:5]

    x, sr = pcm(MP4)
    idx = np.where(np.abs(x) > 0.02)[0]
    rep["speech_first_s"] = round(idx[0] / sr, 3) if len(idx) else None
    rep["speech_last_s"] = round(idx[-1] / sr, 3) if len(idx) else None
    rep["audio_len_s"] = round(len(x) / sr, 3)

    from PIL import Image, ImageDraw, ImageFont
    picks = [(f"chk_{i:02d}", STARTS[i] + DURS[i] * 0.55) for i in range(5)]
    files = []
    for name, t in picks:
        p = os.path.join(FRAMES, name + ".png")
        sh([FF, "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", MP4, "-frames:v", "1", p])
        files.append((name, t, p))
    tw, th = 360, 640
    sheet = Image.new("RGB", (tw * len(files), th + 34), (18, 20, 26))
    d = ImageDraw.Draw(sheet)
    f = None
    for fp in ("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
               "C:/Windows/Fonts/malgun.ttf",
               "/System/Library/Fonts/AppleSDGothicNeo.ttc"):
        if os.path.exists(fp):
            f = ImageFont.truetype(fp, 20)
            break
    f = f or ImageFont.load_default()
    for k, (name, t, p) in enumerate(files):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
        sheet.paste(im, (k * tw, 34))
        d.text((k * tw + 10, 8), f"{name}  {t:.1f}s", font=f, fill=(230, 235, 242))
    sheet_path = os.path.join(FRAMES, "shorts_contact_sheet.png")
    sheet.save(sheet_path)
    rep["contact_sheet"] = sheet_path
    rep["frames_files"] = [p for _, _, p in files]

    st = " ".join(rep["streams"])
    ok = ("1080x1920" in st and "30 fps" in st and "h264" in st and "aac" in st
          and rep["decode_errors"] == 0
          and rep["decoded_frames"] == rep["frames_expected"]
          and 25 <= rep["duration_s"] <= 40 and rep["size_mb"] <= 25)
    rep["OK"] = ok
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
