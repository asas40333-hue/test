#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""합본 100문장 오디오 — EP02~ 방식 그대로 (한국어 1회 → 일본어 -15% → 일본어 +0%)

  · 각 편 폴더(ep01-full/audio/ 등)에 이미 만들어 둔 mp3가 있으면 그대로 복사해 쓴다
    → 인터넷·시간 절약. 없는 것만 edge-tts로 새로 합성한다.
    (EP01은 일본어 1회차 속도가 달랐으므로 ja(-15%)·ja2(+0%)가 둘 다 있을 때만 재사용)
  · 순서: 오프닝 무음 → [편 시작 카드 무음 → 20문장] × 5 → 엔딩 무음

  python synth_audio.py            # 이미 있는 mp3는 건너뜀
  python synth_audio.py --force    # 전부 새로 합성
결과: audio/full_audio.wav + audio_plan.json
"""
import asyncio, json, os, shutil, subprocess, sys
import numpy as np
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
AUD = os.path.join(BASE, "audio")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

KO_VOICE = "ko-KR-SunHiNeural"
JA_VOICE = "ja-JP-NanamiNeural"
JA_RATE_1 = "-15%"
JA_RATE_2 = "+0%"

from sentences import SENTENCES, SRC_AUDIO, PARTS, ROOT  # noqa: E402

GAP_KO_JA = 0.6
GAP_JA_JA = 0.8
GAP_JA_END = 1.0
HOLD_EXTRA = 1.9
T_OPEN = 4.0
T_PART = 3.0
T_END = 4.0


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


_SIL = {}


def silence(seconds, name):
    key = round(seconds, 3)
    if key in _SIL:                       # 같은 길이 무음은 한 파일로 재사용
        return _SIL[key]
    out = os.path.join(AUD, name + ".wav")
    run([FFMPEG, "-y", "-f", "lavfi", "-i",
         "anullsrc=channel_layout=stereo:sample_rate=44100",
         "-t", f"{seconds:.3f}", "-c:a", "pcm_s16le", out])
    _SIL[key] = out
    return out


def reuse(gno, kind):
    """편 폴더 audio/에 같은 문장 mp3가 있으면 합본 audio/로 복사. 복사했으면 True."""
    folder, no = SRC_AUDIO[gno]
    src = os.path.join(ROOT, folder, "audio", f"s{no}_{kind}.mp3")
    if os.path.exists(src) and os.path.getsize(src) > 1000:
        if folder == "ep01-full" and kind == "ja":
            # EP01은 1회차 일본어 속도가 다를 수 있다 → ja2가 함께 있을 때만(EP02~ 방식) 재사용
            if not os.path.exists(os.path.join(ROOT, folder, "audio", f"s{no}_ja2.mp3")):
                return False
        shutil.copyfile(src, os.path.join(AUD, f"s{gno}_{kind}.mp3"))
        return True
    return False


async def synth_mp3s(force=False):
    os.makedirs(AUD, exist_ok=True)
    jobs = []
    for gno, ep, no, cat, ko, ja, pron in SENTENCES:
        for kind, text, voice, rate in (("ko", ko, KO_VOICE, None),
                                        ("ja", ja, JA_VOICE, JA_RATE_1),
                                        ("ja2", ja, JA_VOICE, JA_RATE_2)):
            dst = os.path.join(AUD, f"s{gno}_{kind}.mp3")
            if not force and os.path.exists(dst):
                continue
            if not force and reuse(gno, kind):
                print(f"재사용 {gno:3d} {kind:3s} ← {SRC_AUDIO[gno][0]}", flush=True)
                continue
            jobs.append((gno, kind, text, voice, rate, dst))
    if not jobs:
        return
    import edge_tts
    for gno, kind, text, voice, rate, dst in jobs:
        for attempt in range(3):
            try:
                if rate:
                    await edge_tts.Communicate(text, voice, rate=rate).save(dst)
                else:
                    await edge_tts.Communicate(text, voice).save(dst)
                break
            except Exception as e:                       # 일시적인 연결 끊김 대비
                if attempt == 2:
                    raise
                print(f"  재시도 {gno} {kind}: {e}", flush=True)
                await asyncio.sleep(3)
        print(f"합성 {gno:3d} {kind:3s} {text}", flush=True)


def dur(path):
    import wave
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def build():
    info, parts = [], [silence(T_OPEN, "sil_open")]
    cur_ep = None
    for gno, ep, no, cat, ko, ja, pron in SENTENCES:
        if ep != cur_ep:
            cur_ep = ep
            parts.append(silence(T_PART, "sil_part"))
        ko_t = trim_norm(wav_of(os.path.join(AUD, f"s{gno}_ko.mp3"), f"s{gno}_ko"), f"s{gno}_ko")
        ja_t = trim_norm(wav_of(os.path.join(AUD, f"s{gno}_ja.mp3"), f"s{gno}_ja"), f"s{gno}_ja")
        ja2_t = trim_norm(wav_of(os.path.join(AUD, f"s{gno}_ja2.mp3"), f"s{gno}_ja2"), f"s{gno}_ja2")
        d_ko, d_ja, d_ja2 = dur(ko_t), dur(ja_t), dur(ja2_t)
        scene = d_ko + GAP_KO_JA + d_ja + GAP_JA_JA + d_ja2 + GAP_JA_END + HOLD_EXTRA
        info.append(dict(no=gno, ep=ep, ep_no=no, ko=ko, ja=ja, pron=pron,
                         ko_s=round(d_ko, 3), ja_s=round(d_ja, 3), ja2_s=round(d_ja2, 3),
                         scene=round(scene, 3)))
        parts += [ko_t, silence(GAP_KO_JA, "sil_a"), ja_t, silence(GAP_JA_JA, "sil_b"),
                  ja2_t, silence(GAP_JA_END + HOLD_EXTRA, "sil_c")]
    parts.append(silence(T_END, "sil_end"))

    lst = os.path.join(AUD, "audio_list_full.txt")
    with open(lst, "w", encoding="utf-8") as f:
        for a in parts:
            f.write("file '%s'\n" % a.replace("\\", "/"))
    full = os.path.join(AUD, "full_audio.wav")
    run([FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c:a", "pcm_s16le", full])
    return info, full, dur(full)


if __name__ == "__main__":
    force = "--force" in sys.argv
    asyncio.run(synth_mp3s(force))
    info, full, total = build()
    with open(os.path.join(BASE, "audio_plan.json"), "w", encoding="utf-8") as f:
        json.dump(dict(info=info, total=round(total, 3), t_open=T_OPEN, t_part=T_PART,
                       t_end=T_END, parts=[p[:1] + p[2:] for p in PARTS],
                       ja_rates=[JA_RATE_1, JA_RATE_2],
                       gaps=[GAP_KO_JA, GAP_JA_JA, GAP_JA_END, HOLD_EXTRA]),
                  f, ensure_ascii=False, indent=1)
    m, s = divmod(total, 60)
    print(json.dumps(dict(total=round(total, 3), length=f"{int(m)}분 {s:.1f}초",
                          scenes=len(info)), ensure_ascii=False))
