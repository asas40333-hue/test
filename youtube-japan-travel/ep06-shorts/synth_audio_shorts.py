#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP06 쇼츠 오디오 — edge-tts

  ko-KR-SunHiNeural(0%) 1회 → 0.60s
  → ja-JP-NanamiNeural(-15%) 1회 → 0.70s      (천천히 따라잡기)
  → ja-JP-NanamiNeural(0%)   1회 → 0.65s + 0.6s (정상 속도)
edge-tts mp3 앞뒤 무음을 잘라내고 두 목소리를 RMS -20dBFS로 맞춘다(본편과 같은 방식).
"""
import asyncio, json, os, subprocess, sys
import numpy as np
import edge_tts, imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
AUD = os.path.join(BASE, "audio")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

KO_VOICE = "ko-KR-SunHiNeural"
JA_VOICE = "ja-JP-NanamiNeural"

sys.path.insert(0, BASE)
from sentences_shorts import SELECTED  # noqa: E402

# 25~32초에 맞추기 위해 본편보다 호흡을 짧게 잡았다 (3문장 × 약 8.7초)
GAP_KO_JA = 0.35
GAP_JA_JA = 0.45
GAP_JA_END = 0.45
HOLD_EXTRA = 0.55
T_OPEN = 2.20
T_END = 1.80


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(" ".join(cmd) + "\n" + r.stderr[-3000:])
    return r


def wav_of(mp3, name):
    out = os.path.join(AUD, name + ".wav")
    run([FFMPEG, "-y", "-i", mp3, "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", out])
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
    for disp, no, cat, ko, ja, pron in SELECTED:
        kp = os.path.join(AUD, f"p{disp:02d}_ko.mp3")
        js = os.path.join(AUD, f"p{disp:02d}_ja_slow.mp3")
        jn = os.path.join(AUD, f"p{disp:02d}_ja_norm.mp3")
        if force or not os.path.exists(kp):
            await edge_tts.Communicate(ko, KO_VOICE).save(kp)
            print("ko", disp, ko, flush=True)
        if force or not os.path.exists(js):
            await edge_tts.Communicate(ja, JA_VOICE, rate="-15%").save(js)
            print("ja slow", disp, ja, flush=True)
        if force or not os.path.exists(jn):
            await edge_tts.Communicate(ja, JA_VOICE, rate="+0%").save(jn)
            print("ja norm", disp, ja, flush=True)


def dur(path):
    import wave
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def build():
    info, parts = [], [silence(T_OPEN, "a00_open")]
    for disp, no, cat, ko, ja, pron in SELECTED:
        ko_t = trim_norm(wav_of(os.path.join(AUD, f"p{disp:02d}_ko.mp3"), f"p{disp:02d}_ko"),
                         f"p{disp:02d}_ko")
        js_t = trim_norm(wav_of(os.path.join(AUD, f"p{disp:02d}_ja_slow.mp3"), f"p{disp:02d}_ja_slow"),
                         f"p{disp:02d}_ja_slow")
        jn_t = trim_norm(wav_of(os.path.join(AUD, f"p{disp:02d}_ja_norm.mp3"), f"p{disp:02d}_ja_norm"),
                         f"p{disp:02d}_ja_norm")
        d_ko, d_js, d_jn = dur(ko_t), dur(js_t), dur(jn_t)
        scene = d_ko + GAP_KO_JA + d_js + GAP_JA_JA + d_jn + GAP_JA_END + HOLD_EXTRA
        info.append(dict(disp=disp, src=no, ko=ko, ja=ja, pron=pron, cat=cat,
                         ko_s=round(d_ko, 3), ja_slow_s=round(d_js, 3), ja_norm_s=round(d_jn, 3),
                         scene=round(scene, 3)))
        parts += [ko_t, silence(GAP_KO_JA, f"g{disp}a"),
                  js_t, silence(GAP_JA_JA, f"g{disp}b"),
                  jn_t, silence(GAP_JA_END + HOLD_EXTRA, f"g{disp}c")]
    parts.append(silence(T_END, "a99_end"))

    lst = os.path.join(AUD, "audio_list_shorts.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for a in parts:
            f.write("file '%s'\n" % a.replace("\\", "/"))
    full = os.path.join(AUD, "shorts_audio.wav")
    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:a", "pcm_s16le", full])
    return info, full, dur(full)


if __name__ == "__main__":
    force = "--force" in sys.argv
    asyncio.run(synth_mp3s(force))
    info, full, total = build()
    with open(os.path.join(BASE, "audio_plan.json"), "w", encoding="utf-8") as f:
        json.dump(dict(info=info, total=round(total, 3), t_open=T_OPEN, t_end=T_END,
                       gaps=[GAP_KO_JA, GAP_JA_JA, GAP_JA_END, HOLD_EXTRA]),
                  f, ensure_ascii=False, indent=1)
    print(json.dumps(dict(total=round(total, 3), scenes=len(info)), ensure_ascii=False))
    for r in info:
        print(f"{r['disp']} ko {r['ko_s']:5.2f} ja {r['ja_slow_s']:5.2f}/{r['ja_norm_s']:5.2f} "
              f"scene {r['scene']:5.2f}")
