#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""바둑·골프·고전 산책 — 쇼츠 내레이션 합성 (edge-tts ko-KR-SunHiNeural, rate +0%)

EP05(골프 · 도덕경 36장 유약승강강) — 1·2편의 28초 '황금 호흡' 설정 그대로
- EP03부터 대표님 요청으로 BGM을 파일에 넣는다: bgm/ 또는 ../sleep-ep01/bgm/ 의 No.6 In My Dreams, 12% 볼륨
  (없으면 목소리만). 검증용 목소리만 파일 audio/voice_only.wav 도 함께 만든다.
- 목소리: ko-KR-SunHiNeural, 속도 **+0%** (말은 자연스러운 보통 속도)
- 문장 사이 침묵: **1.60초** (앞 장면 tail 0.65 + 다음 장면 lead 0.95)
- 오프닝 여백 0.90초, 마무리 여운은 목표 총 길이(27.8초)에 맞춰 자동 계산
- 결과: audio/shorts_audio.wav + audio_plan.json  (make_shorts.py 가 읽는다)

다음 편은 아래 SCENES(대본·앞뒤 여백) 만 바꿔 실행하면 된다.
  python synth_audio.py
"""
import glob, json, os, subprocess, sys, wave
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
    ("open", "골프에서 배우는 노자, 유약승강강.", 0.90, TAIL),
    ("s2a",  "골프는 힘 빼는 데만 삼 년이라지요.", LEAD, TAIL),
    ("s2b",  "멀리 보내려 힘을 주면, 공은 오히려 휘어 나갑니다.", LEAD, TAIL),
    ("s3a",  "그립은 가볍게, 스윙은 부드럽게.", LEAD, TAIL),
    ("s3b",  "노자도 말했지요. 부드럽고 약한 것이, 굳세고 강한 것을 이긴다고.", LEAD, TAIL),
    ("end",  "오늘 하루, 어깨의 힘 조금 빼 보세요.", LEAD, None),
]
END_TAIL_FALLBACK = 1.60

# BGM — 대표님 지정: No.6 In My Dreams, 목소리 대비 12%
BGM_VOL = 0.12
BGM_DIRS = [os.path.join(BASE, "bgm"), os.path.join(BASE, "..", "sleep-ep01", "bgm")]
BGM_FADE_IN, BGM_FADE_OUT = 1.0, 2.5


def find_bgm():
    for d in BGM_DIRS:
        files = sorted(glob.glob(os.path.join(d, "*.mp3")) + glob.glob(os.path.join(d, "*.wav"))
                       + glob.glob(os.path.join(d, "*.m4a")))
        hit = [f for f in files if "in my dreams" in os.path.basename(f).lower()]
        if hit:
            return os.path.abspath(hit[0])
    return None


def load_bgm(path, n):
    """BGM을 모노 44.1k 로 읽어 n 샘플 길이로 반복·자르고 앞뒤 페이드"""
    raw = os.path.join(AUD, "bgm_raw.wav")
    run([FF, "-y", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", raw])
    b = read_wav(raw)
    if len(b) == 0:
        return None
    reps = int(np.ceil(n / len(b)))
    b = np.tile(b, reps)[:n].copy()
    fi, fo = int(BGM_FADE_IN * SR), int(BGM_FADE_OUT * SR)
    b[:fi] *= np.linspace(0, 1, fi)
    b[-fo:] *= np.linspace(1, 0, fo)
    return b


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

    def write_stereo(path, mono):
        st = np.stack([mono, mono], axis=1)
        with wave.open(path, "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes())

    write_stereo(os.path.join(AUD, "voice_only.wav"), buf)   # 검증용(낭독 구간 감지)
    bgm_path = find_bgm()
    if bgm_path:
        b = load_bgm(bgm_path, len(buf))
        mix = buf + BGM_VOL * b
        mp = float(np.max(np.abs(mix)))
        lim = 10 ** (-1.0 / 20)
        if mp > lim:                      # 겹쳐서 넘치면 전체를 살짝 낮춘다(비율 유지)
            mix = mix * (lim / mp)
        buf = mix
        print(f"[BGM] {os.path.basename(bgm_path)} · 볼륨 {BGM_VOL:.2f}")
    else:
        print("[BGM] No.6 In My Dreams 파일을 못 찾음 → 목소리만 (bgm/ 폴더에 넣으면 다음 실행 때 들어감)")
    out = os.path.join(AUD, "shorts_audio.wav")
    write_stereo(out, buf)

    json.dump(dict(total=round(total, 3), voice=VOICE, rate=RATE, gap_speech_start=GAP_TOKEN,
                   bgm=os.path.basename(bgm_path) if bgm_path else None,
                   bgm_volume=BGM_VOL if bgm_path else 0.0,
                   scenes=plan), open(PLAN, "w"),
              ensure_ascii=False, indent=1)
    print(json.dumps(dict(total=round(total, 3), frames=int(round(total * FPS)),
                          scenes=[(p["key"], p["start"], p["dur"], p["speech"], p["tail"])
                                  for p in plan]), ensure_ascii=False))
    print("peak", round(peak, 3), "-> out", out)


if __name__ == "__main__":
    main()
