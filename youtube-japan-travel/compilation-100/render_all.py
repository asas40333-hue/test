#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""합본 100문장 — 음성 합성 뒤 '렌더 → 이어붙이기 → 오디오 → 썸네일 → 검증 → 업로드 문구'를 한 번에.

  python render_all.py              # synth_audio.py를 먼저 실행한 뒤
  python render_all.py --chunk 1000 # 메모리가 부족하면 구간을 더 잘게 (기본 1500프레임 = 50초)
이미 만들어진 구간(seg/segNN.mp4)은 건너뛰므로, 중간에 멈춰도 다시 실행하면 이어서 렌더한다.
"""
import json, os, subprocess, sys
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
PY = sys.executable
OUT = "japan_travel_100_compilation.mp4"


def run(cmd):
    print(">", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=BASE, check=True)


def frame_count(path):
    r = subprocess.run([FFMPEG, "-hide_banner", "-i", path, "-map", "0:v", "-c", "copy",
                        "-f", "null", "-"], capture_output=True, text=True)
    import re
    m = re.findall(r"frame=\s*(\d+)", r.stderr)
    return int(m[-1]) if m else -1


def main():
    chunk = 1500
    if "--chunk" in sys.argv:
        chunk = int(sys.argv[sys.argv.index("--chunk") + 1])
    if not os.path.exists(os.path.join(BASE, "audio", "full_audio.wav")):
        raise SystemExit("[음성 없음] synth_audio.py를 먼저 실행하세요")
    os.makedirs(os.path.join(BASE, "seg"), exist_ok=True)

    info = json.loads(subprocess.run([PY, "make_video_full.py"], cwd=BASE, check=True,
                                     capture_output=True, text=True).stdout.strip().splitlines()[-1])
    n = info["frames"]
    cuts = list(range(0, n, chunk)) + [n]
    print(f"총 {info['total']}초 · {n}프레임 · 구간 {len(cuts) - 1}개", flush=True)

    names = []
    for k in range(len(cuts) - 1):
        name = f"seg{k:02d}.mp4"
        path = os.path.join(BASE, "seg", name)
        want = cuts[k + 1] - cuts[k]
        if os.path.exists(path) and frame_count(path) == want:
            print(f"  {name} 이미 있음 — 건너뜀", flush=True)
        else:
            print(f"[{k + 1}/{len(cuts) - 1}] 프레임 {cuts[k]} ~ {cuts[k + 1]}", flush=True)
            run([PY, "-u", "make_video_full.py", "--from", str(cuts[k]), "--to", str(cuts[k + 1]),
                 "--out", os.path.join("seg", name)])
        names.append(name)
    with open(os.path.join(BASE, "seg", "list.txt"), "w", encoding="utf-8") as f:
        f.writelines(f"file '{x}'\n" for x in names)

    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", "seg/list.txt",
         "-c:v", "copy", "-fps_mode", "passthrough", "-an", "seg/vcat.mp4"])
    run([FFMPEG, "-y", "-i", "seg/vcat.mp4", "-i", "audio/full_audio.wav",
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-ar", "44100", "-ac", "2", "-movflags", "+faststart", OUT])
    run([PY, "make_thumb.py"])
    run([PY, "verify_full.py"])
    run([PY, "make_upload_meta.py"])
    print(f"===== 완료: {OUT} · compilation100_thumb.png · upload/compilation100_meta.md =====")


if __name__ == "__main__":
    main()
