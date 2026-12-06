#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""잠들기 전 듣는 《노자 도덕경》 30분 산책 — 낭독 합성 + 침묵 배분 + BGM 믹스 (sleep-ep01)

PLAN.md 2장·5장 규칙 그대로:
- 목소리 edge-tts ko-KR-SunHiNeural, rate -10%, pitch -3Hz (narration.json 의 voice)
- 침묵: 오프닝 앞 2.0초, 문장 사이 1.8~2.2초(자동 배분, mp3 길이 기준 — 아래 pad 설명), 단락 2.6초, 오프닝 끝 6초,
  장 경계 9~12초, 마지막 문장 뒤 20초 → 목표 1815초(30:15)
- 단락 경계: narration.json 각 구간의 para_ends(단락 마지막 문장 번호)를 쓰고, 없으면 PLAN.md 의 "(3초 여백)" 위치를 읽는다(v1).
- 대본 규칙(v2): 문장에 숫자·한자·물음표가 있으면 합성 전에 멈춘다.
- BGM: bgm/*.mp3 (예: No.6 In My Dreams)를 반복 재생, 기본 12% 볼륨(--bgm-vol), 앞 8초 페이드 인·뒤 20초 페이드 아웃.
  bgm/ 에 mp3 가 없으면 무음 BGM(목소리만)으로 만든다.
- 최종 음량: 고정 게인으로 통합 -19 LUFS, 피크 리미터 -4.5dB (트루피크 -3dBTP 이하)

결과: audio/voice.wav(목소리만) · audio/mix.wav(최종) · audio_plan.json(문장별 시각)
  python synth_audio.py [--bgm-vol 0.12]
"""
import argparse, asyncio, glob, hashlib, json, os, re, subprocess, sys, wave
import numpy as np
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
AUD = os.path.join(BASE, "audio")
TTS = os.path.join(AUD, "tts")
PLAN_JSON = os.path.join(BASE, "audio_plan.json")
SR = 44100


def ffmpeg_bin():
    env = os.environ.get("FFMPEG_BIN")
    if env and os.path.exists(env):
        return env
    try:
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


FF = ffmpeg_bin()


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(" ".join(cmd)[:300] + "\n" + r.stderr[-2000:])
    return r


def load():
    with open(os.path.join(BASE, "narration.json"), encoding="utf-8") as f:
        return json.load(f)


BANNED = re.compile(r"[0-9０-９?？\u3400-\u9fff\uf900-\ufaff]")


def check_script(d):
    """대본 규칙: 숫자·한자·물음표 금지 (물음표는 끝음을 올려 잠을 깨우고, 숫자·한자는 TTS가 딱딱하게 읽음)"""
    segs = [d["opening"]] + d["chapters"] + [d["ending"]]
    bad = [t for s in segs for t in s["lines"] if BANNED.search(t)]
    if bad:
        sys.exit("대본 규칙 위반(숫자·한자·물음표):\n  " + "\n  ".join(bad))


def paragraph_breaks():
    """PLAN.md 에서 장마다 '(3초 여백)' 앞 마지막 문장 번호를 읽는다 → {장번호: 번호}"""
    with open(os.path.join(BASE, "PLAN.md"), encoding="utf-8") as f:
        text = f.read()
    out = {}
    for m in re.finditer(r"### 3\.\d+ 제(\d+)장(.*?)(?=\n### |\n## )", text, re.S):
        no, body = int(m.group(1)), m.group(2)
        last = None
        for line in body.splitlines():
            n = re.match(r"(\d+)\. ", line)
            if n:
                last = int(n.group(1))
            elif "여백)" in line and last:
                out[no] = last
    return out


# ---------- TTS ----------
async def _tts_one(sem, text, voice, path):
    import edge_tts
    async with sem:
        for attempt in range(5):
            try:
                c = edge_tts.Communicate(text, voice["name"], rate=voice["rate"], pitch=voice["pitch"])
                await c.save(path + ".tmp")
                os.replace(path + ".tmp", path)
                return
            except Exception as e:  # 네트워크 일시 오류 재시도
                if attempt == 4:
                    raise
                await asyncio.sleep(2 + attempt * 2)


def tts_all(items, voice):
    os.makedirs(TTS, exist_ok=True)
    todo = []
    for it in items:
        h = hashlib.sha1(f"{voice}|{it['text']}".encode("utf-8")).hexdigest()[:16]
        it["mp3"] = os.path.join(TTS, h + ".mp3")
        if not os.path.exists(it["mp3"]):
            todo.append(it)
    print(f"TTS: 전체 {len(items)}문장, 새로 합성 {len(todo)}문장")

    async def main():
        sem = asyncio.Semaphore(6)
        await asyncio.gather(*[_tts_one(sem, it["text"], voice, it["mp3"]) for it in todo])
    if todo:
        asyncio.run(main())


def decode_trim(mp3):
    """mp3 → 44.1kHz mono float, 앞뒤 무음(-50dB) 트림"""
    r = subprocess.run([FF, "-v", "error", "-i", mp3, "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True)
    a = np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    thr = 10 ** (-50 / 20)
    win = int(SR * 0.01)
    n = len(a) // win
    rms = np.sqrt((a[: n * win].reshape(n, win) ** 2).mean(axis=1))
    idx = np.where(rms > thr)[0]
    s, e = idx[0] * win, (idx[-1] + 1) * win
    s = max(0, s - int(SR * 0.03))
    e = min(len(a), e + int(SR * 0.06))
    return a[s:e], len(a) / SR


def write_wav(path, a, ch=1):
    a = np.clip(a, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(ch); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((a * 32767).astype(np.int16).tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bgm-vol", type=float, default=0.12, help="BGM 볼륨(목소리 대비 배율, 기본 0.12)")
    args = ap.parse_args()

    d = load()
    sil = d["silence"]
    target = float(d["target_seconds"])
    check_script(d)
    if any("para_ends" in c for c in d["chapters"]):
        pbreaks = None
        print("단락 경계: narration.json para_ends")
    else:
        pbreaks = paragraph_breaks()
        print("단락 경계(PLAN.md):", pbreaks)

    # 문장 목록(구간, 번호, 단락 끝 여부)
    segs = [("opening", None, d["opening"]["lines"], d["opening"])]
    for c in d["chapters"]:
        segs.append((f"ch{c['no']:02d}", c["no"], c["lines"], c))
    segs.append(("ending", None, d["ending"]["lines"], d["ending"]))
    items = []
    for si, (key, no, lines, src) in enumerate(segs):
        pe = set(src.get("para_ends", [])) if pbreaks is None else ({pbreaks[no]} if no in pbreaks else set())
        for li, t in enumerate(lines):
            items.append({"seg": key, "seg_index": si, "line": li + 1, "text": t,
                          "para_end": (li + 1) in pe and li + 1 < len(lines)})

    tts_all(items, d["voice"])
    clips = []
    for it in items:
        a, raw = decode_trim(it["mp3"])
        it["dur"] = round(len(a) / SR, 3)
        it["raw"] = round(raw, 3)
        clips.append(a)
    speech = sum(it["dur"] for it in items)
    speech_raw = sum(it["raw"] for it in items)
    # PLAN 의 실측(1장 131.8초)은 edge-tts mp3 앞뒤에 붙은 무음까지 포함한 길이다.
    # 여기서는 무음을 잘라 정확히 이어 붙이므로, 문장·단락 사이 침묵에 그 평균 패딩(pad)을 더해
    # PLAN 기준(mp3 길이 기준 1.8~2.2초 / 단락 2.6초)과 같은 호흡이 되게 한다.
    pad = (speech_raw - speech) / len(items)
    print(f"mp3 그대로 합계 {speech_raw:.1f}초 · 잘라 낸 앞뒤 무음 평균 {pad:.3f}초/문장")

    # ---- 침묵 배분 (PLAN 2.3) ----
    n_seg = len(segs)
    n_chapter_gaps = n_seg - 2               # 장↔장 9곳 + 10장→엔딩 1곳 (오프닝→1장은 opening_end)
    n_para = sum(1 for it in items if it["para_end"])
    n_sent = sum(len(l) - 1 for _, _, l, _ in segs) - n_para
    chap_gap = sil["chapter_gap"]
    para_gap = sil["paragraph"] + pad
    fixed = sil["first_lead"] + sil["opening_end"] + chap_gap * n_chapter_gaps + sil["ending_tail"] + para_gap * n_para
    g_real = (target - speech - fixed) / n_sent
    g = g_real - pad                          # PLAN 기준(mp3 길이 기준) 문장 사이 값
    print(f"낭독 합계(무음 제거) {speech:.1f}초 · 고정 여백 {fixed:.1f}초 · 문장 사이 {n_sent}칸 · "
          f"계산값 PLAN 기준 {g:.3f}초 (실제 침묵 {g_real:.3f}초)")
    if sil.get("lock_sentence"):
        # v2: 문장 사이는 PLAN 기준 정확히 sentence(2.0초)로 고정하고, 남는/모자란 시간은 장 경계(4곳)가 흡수
        g_lock = sil["sentence"]
        rest = target - speech - (fixed - chap_gap * n_chapter_gaps) - (g_lock + pad) * n_sent
        cg = rest / n_chapter_gaps
        if 6.0 <= cg <= 15.0:
            g, chap_gap = g_lock, cg
            print(f"  → 문장 사이 {g:.2f}초 고정, 장 경계 {chap_gap:.2f}초 ×{n_chapter_gaps}곳으로 길이 맞춤")
        else:
            print(f"  → 장 경계 계산값 {cg:.2f}초가 6~15초 밖 — 문장 사이 자동 배분으로 전환")
    if g > 2.2:
        g = 2.2
        extra = target - speech - fixed - (g + pad) * n_sent
        chap_gap = min(12.0, chap_gap + extra / n_chapter_gaps)
        print(f"  → 문장 사이 2.2초 고정, 장 경계 {chap_gap:.2f}초로 늘림")
    elif g < 1.8:
        print(f"  → 계산값이 1.8초 미만이라 1.8초로 고정(길이가 목표보다 {(1.8 - g) * n_sent:.1f}초 늘어남)")
        if g < 1.6:
            sys.exit("문장 사이가 1.6초 미만 — 대본이 길다. PLAN 2.3-6 에 따라 문장을 덜어 내세요.")
        g = 1.8
    g_real = g + pad

    # ---- 타임라인 ----
    t = sil["first_lead"]
    pieces = []
    seg_info = {}
    for i, it in enumerate(items):
        it["start"] = round(t, 3)
        it["end"] = round(t + it["dur"], 3)
        pieces.append((int(round(t * SR)), clips[i]))
        s = seg_info.setdefault(it["seg"], {"key": it["seg"], "first_line_start": it["start"]})
        s["last_line_end"] = it["end"]
        t += it["dur"]
        nxt = items[i + 1] if i + 1 < len(items) else None
        if nxt is None:
            gap = sil["ending_tail"]
        elif nxt["seg"] != it["seg"]:
            gap = sil["opening_end"] if it["seg"] == "opening" else chap_gap
        elif it["para_end"]:
            gap = para_gap
        else:
            gap = g_real
        it["gap_after"] = round(gap, 3)
        t += gap
    total = round(t, 3)
    print(f"총 길이 {total:.2f}초 ({int(total // 60)}:{total % 60:05.2f})")

    voice = np.zeros(int(round(total * SR)) + SR, dtype=np.float32)
    for s, a in pieces:
        voice[s:s + len(a)] += a
    voice = voice[: int(round(total * SR))]
    os.makedirs(AUD, exist_ok=True)
    vpath = os.path.join(AUD, "voice.wav")
    write_wav(vpath, voice)

    # ---- BGM 믹스 + 라우드니스 ----
    bgms = sorted(glob.glob(os.path.join(BASE, "bgm", "*.mp3")))
    pre = os.path.join(AUD, "premix.wav")
    if bgms:
        bgm = next((b for b in bgms if "In My Dreams" in b), bgms[0])
        print(f"BGM: {os.path.basename(bgm)} · 볼륨 {args.bgm_vol:.2f}")
        fo = total - 20
        fc = (f"[0:a]pan=stereo|c0=c0|c1=c0[v];"   # 모노→스테레오: aformat 은 -3dB(×0.707) 낮춰서 BGM 비율이 틀어짐
              f"[1:a]aformat=sample_rates={SR}:channel_layouts=stereo,atrim=0:{total},volume={args.bgm_vol},"
              f"afade=t=in:st=0:d=8,afade=t=out:st={fo}:d=20[bg];"
              f"[v][bg]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[a]")
        run([FF, "-y", "-v", "error", "-i", vpath, "-stream_loop", "-1", "-i", bgm,
             "-filter_complex", fc, "-map", "[a]", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", pre])
    else:
        bgm = None
        print("BGM: bgm/ 에 mp3 없음 → 무음(목소리만)")
        run([FF, "-y", "-v", "error", "-i", vpath, "-af", "pan=stereo|c0=c0|c1=c0", "-ar", str(SR), "-c:a", "pcm_s16le", pre])

    # 최종 음량: 측정한 통합 라우드니스만큼 '고정 게인'으로 전체를 옮기고, 피크만 리미터로 누른다.
    # (loudnorm 은 낭독+긴 침묵처럼 음량 범위가 넓으면 dynamic 모드로 바뀌어 침묵 구간의 BGM 을 끌어올린다 → 쓰지 않음)
    I_TARGET, LIMIT_DB = -19.0, -4.5
    r = subprocess.run([FF, "-hide_banner", "-i", pre, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    js = json.loads(r.stderr[r.stderr.rindex("{"): r.stderr.rindex("}") + 1])
    gain_db = I_TARGET - float(js["input_i"])
    print(f"믹스 통합 {js['input_i']} LUFS / 트루피크 {js['input_tp']} dBTP → 고정 게인 {gain_db:+.2f}dB, 리미터 {LIMIT_DB}dB")
    mix = os.path.join(AUD, "mix.wav")
    af = f"volume={gain_db:.3f}dB,alimiter=limit={10 ** (LIMIT_DB / 20):.4f}:attack=5:release=80:level=disabled"
    run([FF, "-y", "-v", "error", "-i", pre, "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", mix])
    os.remove(pre)

    plan = {
        "title": d["title"], "total_seconds": total, "target_seconds": target,
        "speech_seconds": round(speech, 2), "speech_seconds_mp3": round(speech_raw, 2), "tts_pad_avg": round(pad, 3),
        "sentence_gap_plan_basis": round(g, 3), "sentence_gap_silence": round(g_real, 3),
        "paragraph_gap_silence": round(para_gap, 3), "chapter_gap": round(chap_gap, 3), "bgm": os.path.basename(bgm) if bgm else None,
        "bgm_volume": args.bgm_vol if bgm else 0.0,
        "segments": list(seg_info.values()),
        "lines": [{k: it[k] for k in ("seg", "line", "text", "start", "end", "dur", "raw", "gap_after", "para_end")} for it in items],
    }
    with open(PLAN_JSON, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    print("완료:", mix, "/", PLAN_JSON)


if __name__ == "__main__":
    main()
