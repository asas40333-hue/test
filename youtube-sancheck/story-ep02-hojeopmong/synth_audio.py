#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""장자의 나비 (story-ep02-hojeopmong) — 낭독 합성 + 침묵 배분 + BGM 믹스

narration.json 규칙 그대로:
- 목소리 edge-tts ko-KR-SunHiNeural, rate -8%, pitch -2Hz (수면 낭독보다 조금 또렷한 스토리텔링 톤)
- 침묵: 오프닝 앞 2.0초, 문장 사이 자동 배분(0.75~1.35초, 목표 14분 25초에 맞춤),
  단락 1.8초, 오프닝 끝 4초, 부(部) 경계 3.5초, 마지막 문장 뒤 12초
- 대본 규칙: 낭독문에 숫자·한자·물음표·영문이 있으면 합성 전에 멈춘다.
- BGM: ../sleep-ep01/bgm/*.mp3 를 자동으로 찾아 10% 볼륨으로 깔고, 없으면 무음(목소리만).
- 최종 음량: 고정 게인으로 통합 -19 LUFS, 피크 리미터 -4.5dB

결과: audio/voice.wav(목소리만) · audio/mix.wav(최종) · audio_plan.json(문장별 시각 + 장면 구간)
  python synth_audio.py [--bgm-vol 0.10] [--force]
"""
import argparse, asyncio, glob, hashlib, json, os, re, subprocess, sys, wave
import numpy as np
import imageio_ffmpeg

BASE = os.path.dirname(os.path.abspath(__file__))
AUD = os.path.join(BASE, "audio")
TTS = os.path.join(AUD, "tts")
PLAN_JSON = os.path.join(BASE, "audio_plan.json")
SR = 44100

# 낭독문에 쓰면 안 되는 글자: 아라비아 숫자·전각 숫자·한자·물음표·영문
BANNED = re.compile(r"[0-9０-９?？A-Za-z\u3400-\u9fff\uf900-\ufaff]")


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


def seg_list(d):
    """오프닝 → 부(部)들 → 마무리 순서의 구간 목록"""
    segs = [dict(d["opening"], key="opening", no=0)]
    for c in d["chapters"]:
        segs.append(dict(c, key=f"ch{c['no']:02d}"))
    segs.append(dict(d["ending"], key="ending", no=99))
    return segs


def flatten(seg):
    """paras(문단 배열) → [(문장, 단락 끝 여부)]"""
    out = []
    for pi, para in enumerate(seg["paras"]):
        for li, t in enumerate(para):
            out.append((t, li == len(para) - 1 and pi < len(seg["paras"]) - 1))
    return out


def check_script(segs):
    bad = [t for seg in segs for t, _ in flatten(seg) if BANNED.search(t)]
    if bad:
        sys.exit("대본 규칙 위반(숫자·한자·물음표·영문):\n  " + "\n  ".join(bad))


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
            except Exception:
                if attempt == 4:
                    raise
                await asyncio.sleep(2 + attempt * 2)


def tts_all(items, voice, force=False):
    os.makedirs(TTS, exist_ok=True)
    todo = []
    for it in items:
        h = hashlib.sha1(f"{voice}|{it['text']}".encode("utf-8")).hexdigest()[:16]
        it["mp3"] = os.path.join(TTS, h + ".mp3")
        if force or not os.path.exists(it["mp3"]):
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


def find_bgm():
    """이 폴더의 bgm/ → ../sleep-ep01/bgm/ 순서로 mp3 를 찾는다(대표님 노트북 기준)."""
    for d in (os.path.join(BASE, "bgm"), os.path.join(BASE, "..", "sleep-ep01", "bgm")):
        files = sorted(glob.glob(os.path.join(d, "*.mp3")))
        if files:
            pick = next((f for f in files if "In My Dreams" in os.path.basename(f)), files[0])
            return pick
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bgm-vol", type=float, default=0.10, help="BGM 볼륨(목소리 대비 배율, 기본 0.10)")
    ap.add_argument("--force", action="store_true", help="캐시된 mp3 무시하고 다시 합성")
    args = ap.parse_args()

    d = load()
    sil = d["silence"]
    target = float(d["target_seconds"])
    segs = seg_list(d)
    check_script(segs)

    # ---- 문장 목록 (구간, 구간 내 번호, 단락 끝 여부) ----
    items = []
    for si, seg in enumerate(segs):
        seg["flat"] = flatten(seg)
        seg["lines"] = [t for t, _ in seg["flat"]]
        for li, (t, pe) in enumerate(seg["flat"], 1):
            items.append({"seg": seg["key"], "seg_index": si, "line": li, "text": t, "para_end": pe})

    tts_all(items, d["voice"], force=args.force)
    clips = []
    for it in items:
        a, raw = decode_trim(it["mp3"])
        it["dur"] = round(len(a) / SR, 3)
        it["raw"] = round(raw, 3)
        clips.append(a)
    speech = sum(it["dur"] for it in items)
    speech_raw = sum(it["raw"] for it in items)
    pad = (speech_raw - speech) / len(items)   # edge-tts mp3 앞뒤에 붙는 무음의 평균
    print(f"mp3 그대로 합계 {speech_raw:.1f}초 · 잘라 낸 앞뒤 무음 평균 {pad:.3f}초/문장")

    # ---- 침묵 배분 (PLAN 3.3) ----
    n_gap_chapter = len(segs) - 2                # 부↔부 경계 수 (오프닝→1부는 opening_end)
    n_para = sum(1 for it in items if it["para_end"])
    n_sent = sum(len(s["lines"]) - 1 for s in segs) - n_para
    chap_gap = sil["chapter_gap"]
    para_gap = sil["paragraph"]
    fixed = sil["first_lead"] + sil["opening_end"] + chap_gap * n_gap_chapter + sil["ending_tail"] + para_gap * n_para
    g = (target - speech - fixed) / n_sent   # 실제로 넣을 침묵(앞뒤 무음은 이미 잘라 냄)
    print(f"낭독 합계(무음 제거) {speech:.1f}초 · 고정 여백 {fixed:.1f}초 · 문장 사이 {n_sent}칸 → 계산값 {g:.3f}초")
    if g > 1.35:
        print(f"  → 1.35초로 줄이고 남는 {(g - 1.35) * n_sent:.0f}초는 부 경계로 (대본이 짧음: {target:.0f}초보다 짧아짐)")
        g = 1.35
    elif g < 0.75:
        g = 0.75
        over = speech + fixed + g * n_sent - target
        print(f"  → 0.75초로 고정. 목표보다 {over:.0f}초 길어짐 — 대본을 조금 덜어 내면 목표에 맞습니다")
    g_real = g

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
    print(f"총 길이 {total:.2f}초 ({int(total // 60)}:{total % 60:05.2f}) · 문장 사이 {g_real:.2f}초 · 단락 {para_gap:.2f}초")

    voice = np.zeros(int(round(total * SR)) + SR, dtype=np.float32)
    for s, a in pieces:
        voice[s:s + len(a)] += a
    voice = voice[: int(round(total * SR))]
    os.makedirs(AUD, exist_ok=True)
    vpath = os.path.join(AUD, "voice.wav")
    write_wav(vpath, voice)

    # ---- BGM 믹스 + 라우드니스 ----
    bgm = find_bgm()
    pre = os.path.join(AUD, "premix.wav")
    if bgm:
        print(f"BGM: {os.path.basename(bgm)} · 볼륨 {args.bgm_vol:.2f}")
        fo = max(0.0, total - 20)
        fc = (f"[0:a]pan=stereo|c0=c0|c1=c0[v];"
              f"[1:a]aformat=sample_rates={SR}:channel_layouts=stereo,atrim=0:{total},volume={args.bgm_vol},"
              f"afade=t=in:st=0:d=8,afade=t=out:st={fo}:d=20[bg];"
              f"[v][bg]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[a]")
        run([FF, "-y", "-v", "error", "-i", vpath, "-stream_loop", "-1", "-i", bgm,
             "-filter_complex", fc, "-map", "[a]", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", pre])
    else:
        print("BGM: mp3 없음 → 무음(목소리만)")
        run([FF, "-y", "-v", "error", "-i", vpath, "-af", "pan=stereo|c0=c0|c1=c0", "-ar", str(SR), "-c:a", "pcm_s16le", pre])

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

    # ---- 구간·장면 경계 ----
    bounds = [0.0]
    for a, b in zip(segs, segs[1:]):
        bounds.append((seg_info[a["key"]]["last_line_end"] + seg_info[b["key"]]["first_line_start"]) / 2)
    bounds.append(total)
    segments, sections, titles = [], [], []
    for i, seg in enumerate(segs):
        si = dict(seg_info[seg["key"]])
        si.update({"label": seg.get("label"), "korean": seg.get("korean"), "hanja": seg.get("hanja"),
                   "original": seg.get("original"), "subtitles": seg.get("subtitles"), "t0": round(bounds[i], 3),
                   "t1": round(bounds[i + 1], 3)})
        segments.append(si)
        # 장면: bgs 의 at(그 구간 몇 번째 문장부터) → 그 문장 시작과 앞 문장 끝의 가운데에서 바뀐다
        starts = []
        for bg in seg.get("bgs", [{"bg": "bg/01.png", "at": 1}]):
            at = int(bg.get("at", 1))
            rows = [it for it in items if it["seg"] == seg["key"]]
            if at <= 1:
                t0 = si["t0"]
            else:
                t0 = (rows[at - 2]["end"] + rows[at - 1]["start"]) / 2
            starts.append([round(t0, 3), bg["bg"]])
        starts.sort()
        for k, (t0, bg) in enumerate(starts):
            t1 = starts[k + 1][0] if k + 1 < len(starts) else si["t1"]
            sections.append({"key": f"{seg['key']}_{k + 1}", "seg": seg["key"], "bg": bg, "t0": t0, "t1": t1})
        titles.append({"seg": seg["key"], "t0": si["t0"], "t1": si["t1"], "label": seg.get("label"),
                       "korean": seg.get("korean"), "hanja": seg.get("hanja"), "original": seg.get("original")})

    plan = {
        "title": d["title"], "total_seconds": total, "target_seconds": target,
        "speech_seconds": round(speech, 2), "speech_seconds_mp3": round(speech_raw, 2), "tts_pad_avg": round(pad, 3),
        "sentence_gap": round(g_real, 3), "paragraph_gap": round(para_gap, 3), "chapter_gap": round(chap_gap, 3),
        "bgm": os.path.basename(bgm) if bgm else None, "bgm_volume": args.bgm_vol if bgm else 0.0,
        "segments": segments, "sections": sections, "titles": titles,
        "lines": [{k: it[k] for k in ("seg", "line", "text", "start", "end", "dur", "raw", "gap_after", "para_end")} for it in items],
    }
    with open(PLAN_JSON, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)
    print("완료:", mix, "/", PLAN_JSON)
    for s in segments:
        print(f"  {int(s['t0'] // 60):02d}:{int(s['t0'] % 60):02d}  {s['label']} · {s['korean']}")


if __name__ == "__main__":
    main()
