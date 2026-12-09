#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP04 — 대표님 목소리 파일(pojeong.wav)을 그대로 쓰는 음성 준비 (TTS 없음)

하는 일
  1) 목소리 파일을 44.1kHz로 읽는다 (목소리 자체는 손대지 않음 — 속도·음정·잡음 처리 없음)
  2) 문장(쉼) 단위로 말소리 구간 13개를 찾는다 → 화면 자막 13장과 1:1로 맞춘다
  3) 앞 여백을 0.9초로 맞추고, 마지막 말 뒤에 마무리 여운 2.3초를 붙인다
  4) 전체 음량만 고정 게인으로 올려 최고점을 -1.5dBFS에 맞춘다
  5) audio/shorts_audio.wav (스테레오) · audio/voice_only.wav · audio_plan.json 저장

usage:
  python prepare_voice.py                      # 기본: %USERPROFILE%\\Downloads\\pojeong.wav
  python prepare_voice.py D:\\녹음\\pojeong.wav
"""
import json, os, subprocess, sys, wave
import numpy as np
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
SR = 44100
LEAD = 0.90          # 첫 말 앞 여백 (채널 기준)
END_HOLD = 2.30      # 마지막 말 뒤 여운
PEAK_DB = -1.5
CARD_EARLY = 0.20    # 자막 카드는 말보다 0.2초 먼저 바뀐다

# 자막 장면 key ↔ 대본 (말소리 구간 순서와 같아야 한다)
SCENES = [
    ("open", "안녕하세요. 바둑, 골프, 고전 산책입니다."),
    ("s02",  "장자 양생주편에는 열아홉 해 동안 칼날 한 번 안 갈았다는 백정,"),
    ("s03",  "포정의 이야기가 나옵니다."),
    ("s04",  "남들이 열두 번 칼을 바꿀 때,"),
    ("s05",  "포정은 소의 뼈와 살 사이 빈틈만 따라 칼을 놀렸다고 합니다."),
    ("s06",  "우리 삶도, 현장도 마찬가지입니다."),
    ("s07",  "저도 인테리어 일을 서른 해 넘게 하다 보면,"),
    ("s08",  "유독 까다로운 고객이나 막히는 순간을 만납니다."),
    ("s09",  "그럴 때마다 부딪치려 들지 않고,"),
    ("s10",  "그분의 마음을 먼저 살피며 결을 따라가면"),
    ("s11",  "오히려 일이 술술 풀리곤 합니다."),
    ("s12",  "오늘 하루도 억지로 힘주기보다,"),
    ("end",  "잠깐 숨 고르며 빈틈과 결을 먼저 보시는 건 어떨까요."),
]


def ffmpeg_bin():
    env = os.environ.get("FFMPEG_BIN")
    if env and os.path.exists(env):
        return env
    return imageio_ffmpeg.get_ffmpeg_exe()


def read_mono(path):
    r = subprocess.run([ffmpeg_bin(), "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR),
                        "-f", "f32le", "-"], capture_output=True)
    if r.returncode != 0:
        raise SystemExit(r.stderr.decode("utf-8", "replace"))
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def segments(x, rel_db=-30.0, merge=0.25, min_len=0.30, hop=0.01):
    """10ms RMS(최대값 기준 dB)로 말소리 구간 — 0.25초 이하 틈은 붙인다"""
    win = int(hop * SR)
    n = len(x) // win
    e = np.sqrt(np.mean(x[:n * win].reshape(n, win) ** 2, axis=1) + 1e-12)
    on = 20 * np.log10(e / e.max()) > rel_db
    segs, st = [], None
    for i, v in enumerate(on):
        if v and st is None:
            st = i * hop
        elif not v and st is not None:
            segs.append([st, i * hop]); st = None
    if st is not None:
        segs.append([st, n * hop])
    out = []
    for s in segs:
        if out and s[0] - out[-1][1] <= merge:
            out[-1][1] = s[1]
        else:
            out.append(s)
    return [s for s in out if s[1] - s[0] >= min_len]


def write_wav(path, x, ch):
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    if ch == 2:
        pcm = np.repeat(pcm[:, None], 2, axis=1)
    with wave.open(path, "wb") as w:
        w.setnchannels(ch); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.expanduser("~"), "Downloads", "pojeong.wav")
    if not os.path.exists(src):
        raise SystemExit(f"[목소리 파일 없음] {src}")
    print(f"[목소리] {src}")
    x = read_mono(src)
    segs = segments(x)
    print(f"[구간] {len(segs)}개 감지 (대본 {len(SCENES)}장면)")
    for s in segs:
        print(f"   {s[0]:6.2f} ~ {s[1]:6.2f}  ({s[1]-s[0]:.2f}s)")
    if len(segs) != len(SCENES):
        raise SystemExit("[중단] 말소리 구간 수가 자막 장면 수와 다릅니다. "
                         "segments()의 rel_db·merge 값을 조정하거나 SCENES를 나누세요.")

    # 앞 여백 맞추기 · 뒤 여운 붙이기 (목소리 샘플은 그대로)
    shift = LEAD - segs[0][0]
    if shift >= 0:
        x = np.concatenate([np.zeros(int(round(shift * SR)), np.float32), x])
    else:
        x = x[int(round(-shift * SR)):]
    segs = [[a + shift, b + shift] for a, b in segs]
    total_n = int(round((segs[-1][1] + END_HOLD) * SR))
    x = np.concatenate([x, np.zeros(max(0, total_n - len(x)), np.float32)])[:total_n]
    # 음량: 고정 게인 하나로 최고점 -1.5dBFS (압축·평준화 없음)
    peak = float(np.abs(x).max())
    gain = (10 ** (PEAK_DB / 20)) / peak
    x = x * gain
    # 끝 0.4초는 아주 짧은 페이드로 딱 끊기는 소리 방지(무음 구간)
    total = len(x) / SR
    total = round(round(total * 30) / 30, 3)          # 프레임 경계에 맞춤
    x = x[:int(round(total * SR))]

    os.makedirs(os.path.join(BASE, "audio"), exist_ok=True)
    write_wav(os.path.join(BASE, "audio", "shorts_audio.wav"), x, 2)
    write_wav(os.path.join(BASE, "audio", "voice_only.wav"), x, 1)

    starts = [0.0] + [round(s[0] - CARD_EARLY, 3) for s in segs[1:]]
    rows = []
    for i, ((key, text), (a, b)) in enumerate(zip(SCENES, segs)):
        st = starts[i]
        en = starts[i + 1] if i + 1 < len(starts) else total
        nxt = segs[i + 1][0] if i + 1 < len(segs) else total
        rows.append(dict(key=key, text=text, start=round(st, 3), dur=round(en - st, 3),
                         speech=round(b - a, 3), offset=round(a - st, 3),
                         tail=round((nxt - b) - (CARD_EARLY if i + 1 < len(segs) else 0), 3)))
    plan = dict(total=total, voice="대표님 목소리 파일 pojeong.wav (TTS 없음)",
                source=os.path.basename(src), gain_db=round(20 * np.log10(gain), 2),
                min_gap_warn=0.30, bgm=None, scenes=rows)
    with open(os.path.join(BASE, "audio_plan.json"), "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    print(json.dumps(dict(total=total, gain_db=plan["gain_db"],
                          scenes=[(r["key"], r["start"], r["dur"]) for r in rows]),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
