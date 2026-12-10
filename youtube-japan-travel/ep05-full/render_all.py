#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP05 본편 — 음성 합성 뒤 '렌더 → 이어붙이기 → 오디오 입히기 → 썸네일 → 검증'을 한 번에.

README의 ④⑤ 단계(프레임 수 확인, 4구간 렌더, concat, 먹싱)를 손으로 치지 않아도 되게 묶었다.
  python render_all.py            # synth_audio.py를 먼저 실행한 뒤
  python render_all.py --parts 6  # 메모리가 부족하면 구간을 더 잘게

도입부(ep05_intro.wav)는 synth_audio.py가 이미 오디오에 넣어 두므로, 여기서는
장면 길이만 audio_plan.json에서 가져와 그대로 렌더한다.
"""
import json, os, subprocess, sys
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
PY = sys.executable
OUT = "ep05_japan_travel_20.mp4"


def run(cmd):
    print(">", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=BASE, check=True)


def main():
    parts = 4
    if "--parts" in sys.argv:
        parts = int(sys.argv[sys.argv.index("--parts") + 1])
    if not os.path.exists(os.path.join(BASE, "audio", "full_audio.wav")):
        raise SystemExit("[음성 없음] synth_audio.py를 먼저 실행하세요")
    os.makedirs(os.path.join(BASE, "seg"), exist_ok=True)

    plan = json.load(open(os.path.join(BASE, "audio_plan.json"), encoding="utf-8"))
    intro = plan.get("intro", {})
    if intro:
        print(f"도입부 음성: {intro.get('source')} "
              f"({intro.get('audio_s')}초 → 장면 {intro.get('scene')}초)"
              + (" — " + str(intro.get("file")) if intro.get("file") else ""), flush=True)

    info = json.loads(subprocess.run([PY, "make_video_full.py"], cwd=BASE, check=True,
                                     capture_output=True, text=True).stdout.strip().splitlines()[-1])
    n = info["frames"]
    cuts = [round(n * k / parts) for k in range(parts + 1)]
    print(f"총 {info['total']}초 · {n}프레임 · 구간 {cuts}", flush=True)

    names = []
    for k in range(parts):
        name = f"seg{k}.mp4"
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
    print(f"===== 완료: {OUT} · ep05_thumb.png =====")


if __name__ == "__main__":
    main()
