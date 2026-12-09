#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""쇼츠 완성본 검증 — 규격 / 디코드 무결성 / 프레임 수 / 낭독 시작점 / 확인용 프레임 추출

usage:
  python verify_shorts.py                          # 이 폴더의 sancheck_ep04_shorts_pojeong.mp4
  python verify_shorts.py 내영상.mp4 --plan audio_plan.json
"""
import argparse, json, os, re, subprocess
import numpy as np
from PIL import Image
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
MP4_DEFAULT = os.path.join(BASE, "sancheck_ep04_shorts_pojeong.mp4")
FPS = 30


def ffmpeg_bin():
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


FF = ffmpeg_bin()


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def stream_info(path, stream="0:v"):
    r = sh([FF, "-hide_banner", "-i", path, "-map", stream, "-f", "null", "-"])
    frames = re.findall(r"frame=\s*(\d+)", r.stderr)
    errs = [l for l in r.stderr.splitlines()
            if re.search(r"(?i)(error|invalid data|corrupt|failed)", l)]
    return (int(frames[-1]) if frames else None), errs, r.stderr


def pcm(path, sr=16000):
    r = subprocess.run([FF, "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr),
                        "-f", "s16le", "-"], capture_output=True)
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0, sr


def speech_segments(x, sr, rel_db=-30.0, merge=0.25, min_len=0.30):
    # EP04: 대표님 목소리의 자연스러운 쉼(0.36~0.61초)으로 13구간이 갈라진다 — 0.25초 이하 틈만 붙인다
    """말소리 구간 찾기 — 20ms 프레임 RMS(dB, 최대값 기준)로 자르고, 짧은 틈은 붙인다."""
    win = int(0.02 * sr)
    n = len(x) // win
    if n == 0:
        return []
    e = np.sqrt(np.mean(x[:n * win].reshape(n, win) ** 2, axis=1) + 1e-12)
    on = (20 * np.log10(e / e.max())) > rel_db
    segs, start = [], None
    for i, v in enumerate(on):
        t = i * 0.02
        if v and start is None:
            start = t
        elif not v and start is not None:
            segs.append([start, t])
            start = None
    if start is not None:
        segs.append([start, n * 0.02])
    merged = []
    for s in segs:
        if merged and s[0] - merged[-1][1] <= merge:
            merged[-1][1] = s[1]
        else:
            merged.append(list(s))
    return [s for s in merged if s[1] - s[0] >= min_len]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mp4", nargs="?", default=MP4_DEFAULT)
    ap.add_argument("--plan", default=os.path.join(BASE, "audio_plan.json"))
    ap.add_argument("--voice", default=os.path.join(BASE, "audio", "voice_only.wav"),
                    help="낭독 구간 감지용 목소리만 파일(BGM이 들어간 편은 이 파일로 감지)")
    ap.add_argument("--frames-dir", default=os.path.join(BASE, "verify"))
    a = ap.parse_args()
    mp4 = a.mp4
    ok = True

    if not os.path.exists(mp4):
        raise SystemExit(f"[없음] {mp4} — 먼저 make_shorts.py --render 로 만드세요.")

    txt = sh([FF, "-hide_banner", "-i", mp4]).stderr
    print("== 파일 ==")
    print(" ", mp4)
    print("  크기 MB:", round(os.path.getsize(mp4) / 1e6, 2))
    for l in txt.splitlines():
        if "Duration" in l or "Stream #0" in l:
            print(" ", l.strip())

    n, errs, _ = stream_info(mp4)
    dur = None
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", txt)
    if m:
        dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    na, aerrs, _ = stream_info(mp4, "0:a")

    print("\n== 검사 ==")
    print(f"  비디오 프레임: {n}   디코드 오류 줄: {len(errs)}")
    if errs:
        ok = False
        for l in errs[:5]:
            print("   !", l.strip()[:160])
    if dur:
        expect = int(round(dur * FPS))
        diff = abs((n or 0) - expect)
        print(f"  길이 {dur:.3f}s × {FPS}fps = {expect}프레임 (실제 {n}) 차이 {diff}")
        if diff > 2:
            ok = False
    else:
        print("  길이를 읽지 못했습니다.")
        ok = False

    # 낭독 구간(계획 대비)
    if os.path.exists(a.plan):
        plan = json.load(open(a.plan, encoding="utf-8"))
        use_voice = plan.get("bgm") and os.path.exists(a.voice)
        x, sr = pcm(a.voice if use_voice else mp4)
        segs = speech_segments(x, sr)
        if plan.get("bgm"):
            print(f"\n== BGM == {plan['bgm']} · 볼륨 {plan.get('bgm_volume')}"
                  + ("  (낭독 구간은 목소리만 파일로 감지)" if use_voice else "  ⚠ voice_only.wav 없음 — mp4 로 감지"))
            xm, _ = pcm(mp4)
            if use_voice and len(segs) > 1:
                g0, g1 = segs[0][1] + 0.3, segs[1][0] - 0.3
                gap_rms = float(np.sqrt(np.mean(xm[int(g0 * sr):int(g1 * sr)] ** 2) + 1e-12))
                sp = xm[int(segs[0][0] * sr):int(segs[0][1] * sr)]
                sp_rms = float(np.sqrt(np.mean(sp ** 2) + 1e-12))
                print(f"  문장 사이 BGM {20*np.log10(gap_rms):.1f} dBFS / 낭독 {20*np.log10(sp_rms):.1f} dBFS"
                      f"  (차이 {20*np.log10(sp_rms/gap_rms):.1f} dB)")
                if gap_rms < 10 ** (-60 / 20):
                    print("  ⚠ 문장 사이에 BGM이 거의 안 들립니다."); ok = False
        print(f"\n== 낭독 구간 (계획 {len(plan['scenes'])}장면 / 감지 {len(segs)}구간) ==")
        for i, sc in enumerate(plan["scenes"]):
            want = sc["start"] + sc["offset"]
            if i < len(segs):
                s, e = segs[i]
                print(f"  {sc['key']:5s} 계획 {want:5.2f}s+{sc['speech']:.2f}s"
                      f"  |  감지 {s:5.2f}s~{e:5.2f}s ({e - s:.2f}s)  시작 차이 {s - want:+.2f}s")
            else:
                print(f"  {sc['key']:5s} 계획 {want:5.2f}s  |  감지 없음")
        if len(segs) != len(plan["scenes"]):
            print("  ⚠ 구간 수가 계획과 다릅니다 — 무음 처리나 장면 간격을 확인하세요.")
        gaps = [round(segs[i + 1][0] - segs[i][1], 2) for i in range(len(segs) - 1)]
        if gaps:
            want_gaps = [round(plan["scenes"][i]["tail"] + plan["scenes"][i + 1]["offset"], 2)
                         for i in range(len(plan["scenes"]) - 1)]
            print("  문장 사이 침묵(계획):", want_gaps)
            print("  문장 사이 침묵(감지):", gaps)
            print("  ※ 감지값은 말끝 감쇠를 잘라내서 계획보다 0.1~0.2초 길게 나옵니다.")
            if min(gaps) < plan.get("min_gap_warn", 1.3):
                print("  ⚠ 1.3초 미만 간격이 있습니다 — 이 채널은 1.5~1.7초 호흡이 기준입니다.")
    else:
        print("\n== 낭독 구간 ==")
        print(f"  {a.plan} 가 없어 건너뜁니다.")

    # 확인용 프레임 + 연락 시트
    os.makedirs(a.frames_dir, exist_ok=True)
    times = [round(dur * k / 10, 2) for k in range(10)] if dur else [0]
    thumbs = []
    for t in times:
        p = os.path.join(a.frames_dir, f"f_{t:05.2f}.png")
        sh([FF, "-y", "-ss", f"{t}", "-i", mp4, "-frames:v", "1", "-vf", "scale=270:-1", p])
        if os.path.exists(p):
            thumbs.append((t, p))
    if thumbs:
        w, h = Image.open(thumbs[0][1]).size
        cols, rows = 5, (len(thumbs) + 4) // 5
        sheet = Image.new("RGB", (cols * w, rows * h), (20, 20, 20))
        for i, (_, p) in enumerate(thumbs):
            sheet.paste(Image.open(p), ((i % cols) * w, (i // cols) * h))
        out = os.path.join(a.frames_dir, "contact_sheet.png")
        sheet.save(out)
        print(f"\n  확인용 프레임 {len(thumbs)}장 → {a.frames_dir}")
        print(f"  연락 시트 → {out}  (글자 잘림·겹침을 눈으로 확인하세요)")

    print("\n결과:", "통과" if ok else "확인 필요")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
