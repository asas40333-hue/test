#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sleep-ep01 검증 — PLAN.md 7장 체크리스트 10항목 + BGM 크기 + 썸네일
  python verify_video.py   → verify/report.json, verify/frames/*.png
"""
import json, os, re, subprocess, sys
import numpy as np
from PIL import Image
from make_video import FF, BASE, OUT, OUT_NAME, build

VDIR = os.path.join(BASE, "verify")
FR = os.path.join(VDIR, "frames")
SR = 44100


def ff(args, text=True):
    return subprocess.run([FF, "-hide_banner"] + args, capture_output=True, text=text,
                          **({"encoding": "utf-8", "errors": "replace"} if text else {}))


def probe():
    r = ff(["-i", OUT])
    e = r.stderr
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e)
    v = re.search(r"Video: (\w+) \((\w+)\).*?(yuv\w+).*?(\d{3,4})x(\d{3,4}).*?([\d.]+) fps", e)
    a = re.search(r"Audio: (\w+).*?(\d+) Hz, (\w+)", e)
    return {"duration": int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3)),
            "vcodec": v.group(1), "profile": v.group(2), "pix_fmt": v.group(3),
            "w": int(v.group(4)), "h": int(v.group(5)), "fps": float(v.group(6)),
            "acodec": a.group(1), "sr": int(a.group(2)), "layout": a.group(3)}


def loud(path_args):
    r = ff(path_args + ["-af", "loudnorm=print_format=json", "-f", "null", "-"])
    e = r.stderr
    j = json.loads(e[e.rindex("{"): e.rindex("}") + 1])
    return float(j["input_i"]), float(j["input_tp"])


def pcm(args):
    r = ff(["-v", "error"] + args + ["-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], text=False)
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768


def env_db(a):
    win = SR // 100   # 10ms
    n = len(a) // win
    rms = np.sqrt((a[: n * win].reshape(n, win) ** 2).mean(axis=1) + 1e-12)
    return 20 * np.log10(rms)


def separate(plan):
    """최종 mp4 오디오 = a·목소리 + b·BGM(12%·페이드 적용본) 로 최소제곱 맞춤 →
    BGM 성분을 빼 '목소리만' 남긴 파형과, 실제 BGM 배율(0.12·b/a)을 돌려준다."""
    final = pcm(["-i", OUT, "-vn"])
    voice = pcm(["-i", os.path.join(BASE, "audio", "voice.wav")])
    total = plan["total_seconds"]
    bgm = None
    if plan.get("bgm"):
        vol = plan["bgm_volume"]
        bgm = pcm(["-stream_loop", "-1", "-i", os.path.join(BASE, "bgm", plan["bgm"]), "-af",
                   f"atrim=0:{total},volume={vol},afade=t=in:st=0:d=8,afade=t=out:st={total - 20}:d=20"])
    n = min(len(final), len(voice), len(bgm) if bgm is not None else 10**12)
    final, voice = final[:n], voice[:n]
    # AAC 지연 보정: 앞 60초에서 목소리와의 상호상관으로 정렬
    seg = slice(int(SR * 2), int(SR * 30))
    best, lag = -1, 0
    for L in range(-3000, 3001, 1):
        c = float(np.dot(final[seg.start + L: seg.stop + L], voice[seg]))
        if c > best:
            best, lag = c, L
    final = np.roll(final, -lag)
    if bgm is None:
        a = float(np.dot(final, voice) / np.dot(voice, voice))
        return final, final, None, lag, a
    bgm = bgm[:n]
    A = np.stack([voice, bgm], axis=1)
    (a, b), *_ = np.linalg.lstsq(A, final, rcond=None)
    resid_voice = final - b * bgm
    return final, resid_voice, float(plan["bgm_volume"] * b / a), lag, float(a)


def grab(t, name):
    p = os.path.join(FR, name + ".png")
    ff(["-v", "error", "-y", "-ss", f"{t:.3f}", "-i", OUT, "-frames:v", "1", p])
    return p


def main():
    os.makedirs(FR, exist_ok=True)
    plan = json.load(open(os.path.join(BASE, "audio_plan.json"), encoding="utf-8"))
    narr = json.load(open(os.path.join(BASE, "narration.json"), encoding="utf-8"))
    res = {}
    ok = lambda k, cond, info: res.__setitem__(k, {"pass": bool(cond), **info})

    # 0. 대본 규칙(v2): 숫자·한자·물음표 없음
    segs_n = [narr["opening"]] + narr["chapters"] + [narr["ending"]]
    bad = [t for sg in segs_n for t in sg["lines"] if re.search(r"[0-9０-９?？\u3400-\u9fff\uf900-\ufaff]", t)]
    ok("0_script", not bad, {"lines": sum(len(sg["lines"]) for sg in segs_n), "violations": bad,
                             "sentence_gap": plan.get("sentence_gap_plan_basis"), "chapter_gap": plan.get("chapter_gap")})
    p = probe()
    ok("1_length", 1770 <= p["duration"] <= 1830, {"duration": p["duration"]})
    ok("2_video", (p["w"], p["h"]) == (1920, 1080) and abs(p["fps"] - 30) < 0.01 and p["vcodec"] == "h264"
       and p["profile"] == "High" and p["pix_fmt"] == "yuv420p", {k: p[k] for k in ("w", "h", "fps", "vcodec", "profile", "pix_fmt")})
    I, TP = loud(["-i", OUT, "-vn"])
    ok("3_audio", p["acodec"] == "aac" and p["sr"] == 44100 and p["layout"] == "stereo" and -20.0 <= I <= -18.0 and TP <= -3.0,
       {"codec": p["acodec"], "sr": p["sr"], "layout": p["layout"], "LUFS": I, "truepeak": TP})
    r = ff(["-v", "error", "-i", OUT, "-f", "null", "-"])
    errs = [l for l in r.stderr.splitlines() if l.strip()]
    ok("4_decode", not errs, {"error_lines": len(errs), "sample": errs[:3]})

    final_a, voice_a, bgm_eff, lag, gain = separate(plan)
    env = env_db(voice_a)          # BGM 을 뺀 '목소리' 파형의 10ms 레벨
    env_all = env_db(final_a)      # 최종 오디오 그대로
    # 목소리 바닥(BGM 제거 잔여) = 장 경계 무음 구간의 중앙값
    segs = plan["segments"]
    floors = []
    for a, b in zip(segs, segs[1:]):
        lo, hi = int((a["last_line_end"] + 1.0) * 100), int((b["first_line_start"] - 1.0) * 100)
        if hi > lo:
            floors.append(float(np.median(env[lo:hi])))
    floor = float(np.median(floors))
    # 5. 장별 첫 문장 시작: 계획 시각 -1초부터 (BGM 뺀 신호가) -45dBFS 를 처음 넘는 지점
    starts = []
    for s in segs:
        t0 = s["first_line_start"]
        lo = int((t0 - 1.0) * 100)
        seg_env = env[lo: lo + 300]
        idx = np.where(seg_env > -45)[0]   # BGM 을 뺀 신호에서 목소리 시작(-45dBFS)
        found = (lo + idx[0]) / 100 if len(idx) else None
        starts.append({"seg": s["key"], "plan": t0, "found": found, "diff": None if found is None else round(found - t0, 3)})
    # 10ms 해상도 + 합성음 첫 음절 상승 시간 고려: 0.05초 기준(앞뒤 1프레임 여유는 별도 표시)
    max_diff = max(abs(x["diff"]) for x in starts if x["diff"] is not None)
    ok("5_chapter_starts", all(x["diff"] is not None for x in starts) and max_diff <= 0.05,
       {"max_abs_diff": max_diff, "starts": starts})
    # 6. 문장 사이 무음(목소리 없는 구간) 5곳 표본: BGM 뺀 신호가 -50dB 미만으로 1.8초 이상 연속
    lines = plan["lines"]
    samples = [lines[round(len(lines) * k)] for k in (0.04, 0.24, 0.48, 0.72, 0.92)]
    gaps = []
    for l in samples:
        lo, hi = int((l["end"] + 0.05) * 100), int((l["end"] + l["gap_after"] - 0.05) * 100)
        quiet = env[lo:hi] < -50   # 목소리 없음(합성음 트림 기준 -50dB)
        run = best = 0
        for q in quiet:
            run = run + 1 if q else 0
            best = max(best, run)
        gaps.append({"after": l["text"][:16], "planned_gap": l["gap_after"], "quiet_run_sec": round(best / 100 + 0.1, 2)})
    ok("6_silence", all(g["quiet_run_sec"] >= 1.8 for g in gaps), {"residual_floor_db": round(floor, 1), "samples": gaps})

    # 7·8. 장 시작 프레임(첫 문장 +1.5초) 12장 + 밝기
    tl = build(plan, narr)
    shots = []
    for s in tl:
        shots.append((s["key"], grab(s["first"] + 1.5, f"start_{s['key']}")))
    bright = []
    for k, path in shots:
        a = np.asarray(Image.open(path).convert("L"), dtype=np.float32)
        bright.append({"seg": k, "mean": round(float(a.mean()), 1), "white_pct": round(float((a >= 240).mean() * 100), 4)})
    ok("7_frames", len(shots) == len(tl), {"frames": [p for _, p in shots], "note": "자막 잘림·겹침·상단 제목은 PNG 육안 확인"})
    ok("8_brightness", all(b["mean"] <= 58 and b["white_pct"] <= 0.1 for b in bright), {"frames": bright})
    # 9. 배경
    bgs = [s["bg"] for s in tl]
    ok("9_backgrounds", len(set(bgs)) == 4 and all(a != b for a, b in zip(bgs, bgs[1:])) or
       (len(set(bgs)) == 4 and all(a != b for a, b in zip(bgs[1:], bgs[2:]))),
       {"order": [os.path.basename(b) for b in bgs], "note": "오프닝→1장은 PLAN 배정표상 같은 그림(안개 강)"})
    # 10. 끝맺음: 마지막 3초 검정 + 소리 페이드아웃
    last = [grab(p["duration"] - x, f"end_{x:.1f}s") for x in (2.9, 1.5, 0.1)]
    lm = [float(np.asarray(Image.open(x).convert("L")).mean()) for x in last]
    e_tail = 10 * np.log10(np.mean(final_a[-SR:] ** 2) + 1e-12)              # 마지막 1초
    e_ref = 10 * np.log10(np.mean(final_a[-60 * SR:-30 * SR] ** 2) + 1e-12)  # 끝 60~30초 전(BGM만)
    ok("10_ending", max(lm) < 2 and e_tail < e_ref - 20, {"last3s_frame_mean": [round(x, 2) for x in lm],
       "last1s_db": round(float(e_tail), 1), "bgm_-60to-30s_db": round(float(e_ref), 1)})
    # BGM 크기: 목소리 대비
    res["bgm_check"] = {"pass": bgm_eff is None or abs(bgm_eff - plan["bgm_volume"]) < 0.01,
                        "bgm": plan.get("bgm"), "planned_volume": plan.get("bgm_volume"),
                        "measured_volume_in_mp4": None if bgm_eff is None else round(bgm_eff, 4),
                        "aac_lag_samples": lag, "loudnorm_gain": round(gain, 3),
                        "bgm_level_in_gaps_db_rms": round(float(np.median([np.median(env_all[int((a["last_line_end"] + 1) * 100):int((b["first_line_start"] - 1) * 100)]) for a, b in zip(segs, segs[1:])])), 1)}
    # 썸네일
    th = os.path.join(BASE, f"{OUT_NAME}_thumb.png")
    if os.path.exists(th):
        im = Image.open(th)
        res["thumbnail"] = {"pass": im.size == (1280, 720) and os.path.getsize(th) < 2_000_000,
                            "size": im.size, "bytes": os.path.getsize(th)}
    res["file_mb"] = round(os.path.getsize(OUT) / 1e6, 1)
    json.dump(res, open(os.path.join(VDIR, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, v in res.items():
        if isinstance(v, dict) and "pass" in v:
            print(("통과" if v["pass"] else "실패"), k, {kk: vv for kk, vv in v.items() if kk not in ("pass", "starts", "frames")})
    print("chapter starts:", [(x["seg"], x["diff"]) for x in res["5_chapter_starts"]["starts"]])
    print("brightness:", res["8_brightness"]["frames"])
    print("file MB:", res["file_mb"])


if __name__ == "__main__":
    main()
