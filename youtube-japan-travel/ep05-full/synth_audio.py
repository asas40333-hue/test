#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP05 본편(20문장) 오디오 합성 — 도입부 내레이션 + edge-tts 문장 20개

  도입부(약 15~20초)
    · 같은 폴더(ep05-full)나 다운로드 폴더에 `ep05_intro.wav`가 있으면
      → **대표님 복제 목소리 그 파일을 그대로** 도입부 음성으로 쓴다.
    · 없으면 → edge-tts(ko-KR-SunHiNeural)로 sentences.INTRO_TEXT를 읽어 임시로 채운다.

  문장 20개 (EP02~ 그대로)
    ko-KR-SunHiNeural 1회 → 0.6s → ja-JP-NanamiNeural(-15%) 1회 → 0.8s
    → 같은 일본어(+0%) 1회 → 1.0s + 카드 여유 1.9초
    edge-tts mp3 앞뒤 무음을 잘라내고 목소리를 RMS -20dBFS로 맞춘다.
    (도입부 .wav도 같은 기준으로 무음 다듬기·음량 맞춤을 거친다)

결과: audio/full_audio.wav + audio_plan.json (장면 길이 계산용)
"""
import asyncio, json, os, subprocess, sys
import numpy as np
import edge_tts, imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
AUD = os.path.join(BASE, "audio")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

KO_VOICE = "ko-KR-SunHiNeural"
JA_VOICE = "ja-JP-NanamiNeural"
JA_RATE_1 = "-15%"   # 1회차: 천천히
JA_RATE_2 = "+0%"    # 2회차: 실제 속도

from sentences import SENTENCES, INTRO_TEXT  # noqa: E402

GAP_KO_JA = 0.6
GAP_JA_JA = 0.8
GAP_JA_END = 1.0
HOLD_EXTRA = 1.9       # 브리프: 카드 여유 1.8~2.0초
T_OPEN = 3.0           # 오프닝 제목 카드
T_END = 3.0            # 엔딩 카드

INTRO_PAD = 0.9        # 도입부 음성이 끝난 뒤 자막을 잠깐 더 보여 주는 여유
INTRO_MIN = 12.0       # .wav가 너무 짧아도 이만큼은 화면을 잡아 준다
INTRO_NAME = "ep05_intro.wav"

# 대표님 복제 목소리 파일을 찾을 곳 — 1순위가 이 폴더, 그다음이 다운로드 폴더
INTRO_CANDIDATES = [
    os.path.join(BASE, INTRO_NAME),
    os.path.join(os.path.expanduser("~"), "Downloads", INTRO_NAME),
    os.path.join(os.path.expanduser("~"), "다운로드", INTRO_NAME),
    "/workspace/downloads/" + INTRO_NAME,
]


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(" ".join(cmd) + "\n" + r.stderr[-3000:])
    return r


def wav_of(mp3, name):
    out = os.path.join(AUD, name + ".wav")
    run([FFMPEG, "-y", "-i", mp3, "-ar", "44100", "-ac", "2",
         "-c:a", "pcm_s16le", out])
    return out


def trim_norm(src, name, head=0.05, tail=0.15, target_db=-20.0, thresh=400):
    """앞뒤 무음을 잘라내고 RMS -20dBFS로 음량을 맞춘다."""
    import wave
    out = os.path.join(AUD, name + "_t.wav")
    w = wave.open(src, "rb")
    sr, ch = w.getframerate(), w.getnchannels()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    w.close()
    x = x.reshape(-1, ch).astype(np.float32)
    idx = np.where(np.abs(x).max(axis=1) > thresh)[0]
    if len(idx) == 0:
        raise RuntimeError("no speech in " + src)
    a = max(0, idx[0] - int(head * sr))
    b = min(len(x), idx[-1] + int(tail * sr))
    y = x[a:b].copy()
    rms = float(np.sqrt((y ** 2).mean()))
    if rms > 0:
        y *= (32767 * 10 ** (target_db / 20)) / rms
    peak = float(np.abs(y).max())
    lim = 32767 * 0.95
    if peak > lim:
        y *= lim / peak
    o = wave.open(out, "wb")
    o.setnchannels(ch); o.setsampwidth(2); o.setframerate(sr)
    o.writeframes(np.clip(y, -32768, 32767).astype(np.int16).tobytes())
    o.close()
    return out


def silence(seconds, name):
    out = os.path.join(AUD, name + ".wav")
    run([FFMPEG, "-y", "-f", "lavfi", "-i",
         "anullsrc=channel_layout=stereo:sample_rate=44100",
         "-t", f"{seconds:.3f}", "-c:a", "pcm_s16le", out])
    return out


def dur(path):
    import wave
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


# ------------------------------------------------------------------ 도입부
def find_intro_wav():
    # EP05_AI_INTRO=1 이면 ep05_intro.wav가 있어도 무시하고 edge-tts로 도입부를 만든다
    if os.environ.get("EP05_AI_INTRO") == "1":
        return None
    for p in INTRO_CANDIDATES:
        if os.path.exists(p) and os.path.getsize(p) > 10000:
            return p
    return None


async def intro_audio(force=False):
    """도입부 음성 — 대표님 ep05_intro.wav가 있으면 그것, 없으면 edge-tts."""
    src = find_intro_wav()
    if src:
        raw = os.path.join(AUD, "intro_src.wav")
        run([FFMPEG, "-y", "-i", src, "-ar", "44100", "-ac", "2",
             "-c:a", "pcm_s16le", raw])
        t = trim_norm(raw, "intro", head=0.10, tail=0.35, target_db=-20.0, thresh=300)
        print(f"[도입부] 대표님 목소리 사용 — {src}  ({dur(t):.2f}s)", flush=True)
        return t, "ep05_intro.wav", src

    mp3 = os.path.join(AUD, "intro_tts.mp3")
    if force or not os.path.exists(mp3):
        await edge_tts.Communicate(INTRO_TEXT, KO_VOICE).save(mp3)
        print("[도입부] edge-tts로 임시 합성 (ep05_intro.wav 없음)", flush=True)
    else:
        print("[도입부] edge-tts 임시 합성본 재사용 (ep05_intro.wav 없음)", flush=True)
    t = trim_norm(wav_of(mp3, "intro_tts"), "intro", head=0.10, tail=0.35)
    return t, "edge-tts", None


# ------------------------------------------------------------------ 문장 20개
async def synth_mp3s(force=False):
    os.makedirs(AUD, exist_ok=True)
    for no, cat, ko, ja, pron in SENTENCES:
        kp = os.path.join(AUD, f"s{no}_ko.mp3")
        jp = os.path.join(AUD, f"s{no}_ja.mp3")
        jp2 = os.path.join(AUD, f"s{no}_ja2.mp3")
        if force or not os.path.exists(kp):
            await edge_tts.Communicate(ko, KO_VOICE).save(kp)
            print("ko", no, ko, flush=True)
        if force or not os.path.exists(jp):
            await edge_tts.Communicate(ja, JA_VOICE, rate=JA_RATE_1).save(jp)
            print("ja", JA_RATE_1, no, ja, flush=True)
        if force or not os.path.exists(jp2):
            await edge_tts.Communicate(ja, JA_VOICE, rate=JA_RATE_2).save(jp2)
            print("ja", JA_RATE_2, no, ja, flush=True)


def build(intro_t):
    info = []
    parts = []
    parts.append(silence(T_OPEN, "a00_open"))
    parts.append(intro_t)
    parts.append(silence(INTRO_PAD, "a00_intro_pad"))
    for no, cat, ko, ja, pron in SENTENCES:
        ko_t = trim_norm(wav_of(os.path.join(AUD, f"s{no}_ko.mp3"), f"s{no}_ko"),
                         f"s{no}_ko")
        ja_t = trim_norm(wav_of(os.path.join(AUD, f"s{no}_ja.mp3"), f"s{no}_ja"),
                         f"s{no}_ja")
        ja2_t = trim_norm(wav_of(os.path.join(AUD, f"s{no}_ja2.mp3"), f"s{no}_ja2"),
                          f"s{no}_ja2")
        d_ko, d_ja, d_ja2 = dur(ko_t), dur(ja_t), dur(ja2_t)
        scene = d_ko + GAP_KO_JA + d_ja + GAP_JA_JA + d_ja2 + GAP_JA_END + HOLD_EXTRA
        info.append(dict(no=no, ko=ko, ja=pron, ko_s=round(d_ko, 3),
                         ja_s=round(d_ja, 3), ja2_s=round(d_ja2, 3),
                         scene=round(scene, 3)))
        parts += [ko_t, silence(GAP_KO_JA, f"g{no}a"),
                  ja_t, silence(GAP_JA_JA, f"g{no}b"),
                  ja2_t, silence(GAP_JA_END + HOLD_EXTRA, f"g{no}c")]
    parts.append(silence(T_END, "a99_end"))

    lst = os.path.join(AUD, "audio_list_full.txt")
    # Windows에서는 경로에 '\'가 들어가는데, ffmpeg concat 목록에서는 '\'가 이스케이프 문자라
    # 경로를 못 찾는다. 항상 '/'로 적으면 Windows·Mac·Linux 모두 그대로 읽는다.
    with open(lst, "w", encoding="utf-8") as f:
        for a in parts:
            f.write("file '%s'\n" % a.replace("\\", "/"))
    full = os.path.join(AUD, "full_audio.wav")
    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", lst,
         "-c:a", "pcm_s16le", full])
    return info, full, dur(full)


async def main():
    force = "--force" in sys.argv
    os.makedirs(AUD, exist_ok=True)
    intro_t, intro_source, intro_path = await intro_audio(force)
    await synth_mp3s(force)
    info, full, total = build(intro_t)

    intro_dur = max(dur(intro_t), INTRO_MIN)
    intro_scene = intro_dur + INTRO_PAD
    with open(os.path.join(BASE, "audio_plan.json"), "w", encoding="utf-8") as f:
        json.dump(dict(info=info, total=round(total, 3),
                       t_open=T_OPEN, t_end=T_END,
                       intro=dict(text=INTRO_TEXT, source=intro_source,
                                  file=intro_path, audio_s=round(dur(intro_t), 3),
                                  scene=round(intro_scene, 3), pad=INTRO_PAD),
                       ja_rates=[JA_RATE_1, JA_RATE_2],
                       gaps=[GAP_KO_JA, GAP_JA_JA, GAP_JA_END, HOLD_EXTRA]),
                  f, ensure_ascii=False, indent=1)
    print(json.dumps(dict(total=round(total, 3), scenes=len(info),
                          intro_s=round(dur(intro_t), 3),
                          intro_source=intro_source), ensure_ascii=False))
    for r in info:
        print(f"{r['no']:2d} ko {r['ko_s']:5.2f} ja(-15%) {r['ja_s']:5.2f} "
              f"ja(+0%) {r['ja2_s']:5.2f} ratio {r['ja_s']/r['ja2_s']:.2f} scene {r['scene']:5.2f}")


if __name__ == "__main__":
    asyncio.run(main())
