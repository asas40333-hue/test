#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""바둑·골프·도덕경 산책 — 쇼츠 내레이션 합성 틀 (edge-tts ko-KR-SunHiNeural, rate +0%)

EP02(도덕경 33장 자승자강) — 1편(도덕경 8장 상선약수)의 28초 '황금 호흡' 설정 그대로
- 목소리: ko-KR-SunHiNeural, 속도 **+0%** (말은 자연스러운 보통 속도)
- 문장 사이 침묵: **1.60초** (앞 장면 tail 0.65 + 다음 장면 lead 0.95)
- 오프닝 여백 0.90초, 마무리 여운은 목표 총 길이(27.8초)에 맞춰 자동 계산
- 결과: audio/shorts_audio.wav + audio_plan.json  (make_shorts.py 가 읽는다)

다음 편은 아래 SCENES(대본·앞뒤 여백) 만 바꿔 실행하면 된다.
  python synth_audio.py
"""
import json, os, subprocess, sys, wave
import numpy as np
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
AUD = os.path.join(BASE, "audio")
PLAN = os.path.join(BASE, "audio_plan.json")
VOICE = "ko-KR-SunHiNeural"
RATE = "+0%"
SR = 44100
FPS = 30
TARGET_TOTAL = 27.80           # 목표 총 길이(27.0~28.5초 범위의 중앙값)


def _ffmpeg_bin():
    """ffmpeg 실행 파일 — 환경변수 FFMPEG_BIN → imageio 번들 → PATH 순서 (Windows 대응)"""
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


FF = _ffmpeg_bin()

# 문장 사이 침묵 1.60초 = 앞 장면 tail 0.65 + 다음 장면 lead 0.95
GAP_TOKEN = 1.60
TAIL = 0.65
LEAD = GAP_TOKEN - TAIL        # 0.95

# 장면: (key, 대본, 앞 여백(lead), 뒤 여백(tail)) — tail None 이면 목표 길이에 맞춰 계산
SCENES = [
    ("open", "노자, 도덕경 삼십삼장, 자승자강.", 0.90, TAIL),
    ("s2a",  "남을 이기는 사람은 힘이 있고,", LEAD, TAIL),
    ("s2b",  "자신을 이기는 사람이 진정 강하다.", LEAD, TAIL),
    ("s3a",  "골프는 동반자보다 내 마음과 싸우고,", LEAD, TAIL),
    ("s3b",  "바둑도 상대 수보다 내 조급함을 먼저 봅니다.", LEAD, TAIL),
    ("end",  "오늘 하루, 나 자신에게 먼저 이겨 보세요.", LEAD, None),
]
END_TAIL_FALLBACK = 1.60


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-2000:])
    return r


def read_wav(p):
    with wave.open(p, "rb") as w:
        ch, sw, sr, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        data = w.readframes(n)
    a = np.frombuffer(data, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    assert sw == 2 and sr == SR
    return a


def synth(key, text):
    """문장 하나 합성 → 앞뒤 무음 트림 → (파형, 실제 낭독 길이)

    edge-tts 는 파이썬 모듈을 직접 부른다(CLI 의존·python3 명령 문제 없음, Windows 호환).
    모듈 호출이 실패하면 CLI 로 한 번 더 시도한다.
    """
    mp3 = os.path.join(AUD, f"{key}.mp3")
    try:
        import asyncio
        import edge_tts

        async def _speak():
            await edge_tts.Communicate(text, VOICE, rate=RATE).save(mp3)

        asyncio.run(_speak())
    except Exception as e:
        print(f"  (모듈 호출 실패 → CLI 재시도: {e})")
        run([sys.executable, "-m", "edge_tts", "--voice", VOICE, f"--rate={RATE}",
             "--text", text, "--write-media", mp3])
    if not os.path.exists(mp3) or os.path.getsize(mp3) == 0:
        raise RuntimeError(f"edge-tts 음성 생성 실패: {key}")
    wav = os.path.join(AUD, f"{key}_raw.wav")
    run([FF, "-y", "-i", mp3, "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", wav])
    a = read_wav(wav)
    thr = 10 ** (-45 / 20)
    idx = np.where(np.abs(a) > thr)[0]
    if len(idx) == 0:
        return a, 0.0
    s = max(0, idx[0] - int(0.04 * SR))
    e = min(len(a), idx[-1] + int(0.10 * SR))
    a = a[s:e]
    n = int(0.06 * SR)
    if len(a) > 2 * n:
        a[:n] *= np.linspace(0, 1, n)
        a[-n:] *= np.linspace(1, 0, n)
    wav2 = os.path.join(AUD, f"{key}_trim.wav")
    with wave.open(wav2, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())
    return a, len(a) / SR


def main():
    os.makedirs(AUD, exist_ok=True)
    print(f"[ffmpeg] {FF}")
    print(f"[목소리] {VOICE}  rate {RATE}")
    speech = {}
    for key, text, lead, tail in SCENES:
        a, d = synth(key, text)
        speech[key] = (a, d)
        print(f"  {key}: 낭독 {d:.3f}s")

    # 마무리 여운: 목표 총 길이에 맞춰 계산
    fixed = sum(lead + speech[k][1] + (tail or 0.0) for k, _, lead, tail in SCENES)
    end_tail = TARGET_TOTAL - fixed
    print(f"  end tail(자동) = {end_tail:.2f}s  (최소 1.5 / 최대 2.6 권장)")
    if end_tail < 1.50:
        print("  ⚠ 문장이 많아 목표 길이에 못 맞춥니다 — 마무리 여운 1.5초로 두고 총 길이가 늘어납니다.")
    end_tail = max(1.50, min(2.60, end_tail))

    rows = []
    for key, text, lead, tail in SCENES:
        tl = end_tail if tail is None else tail
        dur = round((lead + speech[key][1] + tl) * FPS) / FPS
        rows.append(dict(key=key, text=text, lead=lead, tail=round(tl, 3), dur=dur))

    buf_total = sum(r["dur"] for r in rows)
    buf = np.zeros(int(round(buf_total * SR)) + SR, dtype=np.float32)
    plan, t = [], 0.0
    for r in rows:
        a = speech[r["key"]][0]
        st = int(round((t + r["lead"]) * SR))
        buf[st:st + len(a)] += a
        plan.append(dict(key=r["key"], text=r["text"], start=round(t, 3), dur=round(r["dur"], 3),
                         speech=round(len(a) / SR, 3), offset=r["lead"], tail=r["tail"]))
        t += r["dur"]
    total = t
    buf = buf[:int(round(total * SR))]

    ni, no = int(0.12 * SR), int(0.9 * SR)
    buf[:ni] *= np.linspace(0, 1, ni)
    buf[-no:] *= np.linspace(1, 0, no)
    peak = float(np.max(np.abs(buf))) or 1.0
    buf = buf / peak * 10 ** (-1.5 / 20)
    out = os.path.join(AUD, "shorts_audio.wav")
    stereo = np.stack([buf, buf], axis=1)
    with wave.open(out, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(stereo, -1, 1) * 32767).astype(np.int16).tobytes())

    json.dump(dict(total=round(total, 3), voice=VOICE, rate=RATE, gap_speech_start=GAP_TOKEN,
                   scenes=plan), open(PLAN, "w"),
              ensure_ascii=False, indent=1)
    print(json.dumps(dict(total=round(total, 3), frames=int(round(total * FPS)),
                          scenes=[(p["key"], p["start"], p["dur"], p["speech"], p["tail"])
                                  for p in plan]), ensure_ascii=False))
    print("peak", round(peak, 3), "-> out", out)


if __name__ == "__main__":
    main()
