#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP03 본편(20문장) 오디오 합성 — edge-tts + 무음 트리밍/RMS 정규화

EP02 차별화 ②: 일본어 1회차는 천천히(-15%), 2회차는 실제 속도(+0%)로 따로 합성한다.
  ko-KR-SunHiNeural 1회 → 0.6s → ja-JP-NanamiNeural(-15%) 1회 → 0.8s → 같은 일본어(+0%) 1회 → 1.0s + 카드 여유
  edge-tts mp3의 앞뒤 무음을 잘라내고 두 목소리를 RMS -20dBFS로 맞춘다.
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

from sentences import SENTENCES  # noqa: E402

GAP_KO_JA = 0.6
GAP_JA_JA = 0.8
GAP_JA_END = 1.0
HOLD_EXTRA = 1.9       # 브리프: 카드 여유 1.8~2.0초
T_OPEN = 3.0
T_END = 3.0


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


def trim_norm(src, name, head=0.05, tail=0.15, target_db=-20.0):
    import wave
    out = os.path.join(AUD, name + "_t.wav")
    w = wave.open(src, "rb")
    sr, ch = w.getframerate(), w.getnchannels()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    w.close()
    x = x.reshape(-1, ch).astype(np.float32)
    idx = np.where(np.abs(x).max(axis=1) > 400)[0]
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


def dur(path):
    import wave
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def build():
    info = []
    parts = []
    parts.append(silence(T_OPEN, "a00_open"))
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
    total = dur(full) - T_END + T_END  # including ending silence
    return info, full, dur(full)


if __name__ == "__main__":
    force = "--force" in sys.argv
    asyncio.run(synth_mp3s(force))
    info, full, total = build()
    with open(os.path.join(BASE, "audio_plan.json"), "w") as f:
        json.dump(dict(info=info, total=round(total, 3),
                       t_open=T_OPEN, t_end=T_END,
                       ja_rates=[JA_RATE_1, JA_RATE_2],
                       gaps=[GAP_KO_JA, GAP_JA_JA, GAP_JA_END, HOLD_EXTRA]),
                  f, ensure_ascii=False, indent=1)
    print(json.dumps(dict(total=round(total, 3),
                          scenes=len(info)), ensure_ascii=False))
    for r in info:
        print(f"{r['no']:2d} ko {r['ko_s']:5.2f} ja(-15%) {r['ja_s']:5.2f} "
              f"ja(+0%) {r['ja2_s']:5.2f} ratio {r['ja_s']/r['ja2_s']:.2f} scene {r['scene']:5.2f}")
