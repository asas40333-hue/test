#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""story-ep02 검증 — 업로드 전 자동 점검

  0 대본 규칙(숫자·한자·물음표 없음)   1 길이(14:00~14:50)
  2 영상 규격(1920×1080·30fps·H.264 High·yuv420p)
  3 오디오 규격(AAC 44.1k 스테레오·통합 -20~-18 LUFS·트루피크 -3dBTP 이하)
  4 디코드 오류 없음                   5 장면 8장·순서
  6 자막이 실제로 그려졌는지(흰 글씨 픽셀 비율)  7 끝 페이드(마지막 프레임 검정)
  8 썸네일 1280×720·2MB 이하
  → verify/report.json, verify/frames/*.png (눈으로 확인용)
  python verify_video.py
"""
import json, os, re, subprocess, sys
import numpy as np
from PIL import Image
from make_video import FF, BASE, OUT as DEFAULT_OUT, OUT_NAME

OUT = os.environ.get("VERIFY_MP4") or DEFAULT_OUT

VDIR = os.path.join(BASE, "verify")
FR = os.path.join(VDIR, "frames")


def ff(args, text=True):
    return subprocess.run([FF, "-hide_banner"] + args, capture_output=True, text=text,
                          **({"encoding": "utf-8", "errors": "replace"} if text else {}))


def probe():
    e = ff(["-i", OUT]).stderr
    dur = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e)
    v = re.search(r"Video: (\w+) \((\w+)\).*?(yuv\w+).*?(\d{3,4})x(\d{3,4}).*?([\d.]+) fps", e)
    a = re.search(r"Audio: (\w+).*?(\d+) Hz, (\w+)", e)
    if not (dur and v and a):
        sys.exit("mp4 를 읽지 못했습니다. make_video.py 를 먼저 실행하세요.\n" + e[-800:])
    return {"duration": int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3)),
            "vcodec": v.group(1), "profile": v.group(2), "pix_fmt": v.group(3),
            "w": int(v.group(4)), "h": int(v.group(5)), "fps": float(v.group(6)),
            "acodec": a.group(1), "sr": int(a.group(2)), "layout": a.group(3)}


def loud():
    r = ff(["-i", OUT, "-vn", "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    e = r.stderr
    j = json.loads(e[e.rindex("{"): e.rindex("}") + 1])
    return float(j["input_i"]), float(j["input_tp"])


def grab(t, name):
    p = os.path.join(FR, name + ".png")
    ff(["-v", "error", "-y", "-ss", f"{max(0, t):.3f}", "-i", OUT, "-frames:v", "1", p])
    return p


def main():
    os.makedirs(FR, exist_ok=True)
    narr = json.load(open(os.path.join(BASE, "narration.json"), encoding="utf-8"))
    plan = json.load(open(os.path.join(BASE, "audio_plan.json"), encoding="utf-8"))
    res = {}

    def ok(k, cond, info):
        res[k] = {"pass": bool(cond), **info}

    segs = [narr["opening"]] + narr["chapters"] + [narr["ending"]]
    texts = [t for s in segs for p in s["paras"] for t in p]
    bad = [t for t in texts if re.search(r"[0-9０-９?？A-Za-z\u3400-\u9fff\uf900-\ufaff]", t)]
    ok("0_script", not bad, {"문장": len(texts), "위반": bad})

    p = probe()
    ok("1_length", 840 <= p["duration"] <= 890, {"길이초": round(p["duration"], 2),
                                                 "계획초": plan["total_seconds"],
                                                 "차이": round(p["duration"] - plan["total_seconds"], 2)})
    ok("2_video", (p["w"], p["h"]) == (1920, 1080) and abs(p["fps"] - 30) < 0.02 and p["vcodec"] == "h264"
       and p["profile"] == "High" and p["pix_fmt"] == "yuv420p",
       {k: p[k] for k in ("w", "h", "fps", "vcodec", "profile", "pix_fmt")})
    I, TP = loud()
    ok("3_audio", p["acodec"] == "aac" and p["sr"] == 44100 and p["layout"] == "stereo" and -20.0 <= I <= -18.0 and TP <= -3.0,
       {"codec": p["acodec"], "sr": p["sr"], "layout": p["layout"], "LUFS": round(I, 2), "truepeak": round(TP, 2)})
    errs = [l for l in ff(["-v", "error", "-i", OUT, "-f", "null", "-"]).stderr.splitlines() if l.strip()]
    ok("4_decode", not errs, {"오류줄": len(errs), "예": errs[:3]})

    bgs = [os.path.basename(s["bg"]) for s in plan["sections"]]
    ok("5_scenes", len(bgs) == 8 and len(set(bgs)) == 8, {"순서": bgs})

    # 자막 확인: 각 장면 중간 프레임에서 '아주 밝은 픽셀'(흰 글씨) 비율
    shots, sub_pct = [], []
    lines = plan["lines"]
    for s in plan["sections"]:
        # 그 장면 안에서 실제로 자막이 떠 있는 시각(문장 시작 + 0.6초)을 고른다
        cand = [l for l in lines if s["t0"] <= l["start"] < s["t1"]]
        t = (cand[0]["start"] + 0.6) if cand else s["t0"] + (s["t1"] - s["t0"]) * 0.55
        t = min(t, s["t1"] - 0.2)
        if t >= p["duration"] - 0.6:      # 시험 렌더(--limit)처럼 짧은 파일에서는 건너뜀
            sub_pct.append({"scene": s["key"], "white_pct": None})
            continue
        path = grab(t, f"scene_{s['key']}")
        a = np.asarray(Image.open(path).convert("L"), dtype=np.uint8)
        band = a[int(a.shape[0] * 0.78):, :]          # 하단 22% = 자막 자리
        sub_pct.append({"scene": s["key"], "white_pct": round(float((band >= 235).mean() * 100), 3)})
        shots.append(path)
    ok("6_subtitles", all(x["white_pct"] is None or 0.15 <= x["white_pct"] <= 12 for x in sub_pct), {"프레임": sub_pct})

    last = grab(p["duration"] - 0.5, "zz_last")
    lm = float(np.asarray(Image.open(last).convert("L")).mean())
    ok("7_ending", lm < 6, {"마지막프레임밝기": round(lm, 2)})

    th = os.path.join(BASE, "hojeopmong_thumb.png")
    if os.path.exists(th):
        im = Image.open(th)
        ok("8_thumbnail", im.size == (1280, 720) and os.path.getsize(th) < 2_000_000,
           {"크기": im.size, "MB": round(os.path.getsize(th) / 1e6, 2)})
    else:
        ok("8_thumbnail", False, {"없음": th})

    res["chapters"] = [{"t": s["t0"], "label": s["label"], "korean": s["korean"]} for s in plan["segments"]]
    res["bgm"] = {"파일": plan.get("bgm"), "볼륨": plan.get("bgm_volume"),
                  "안내": "sleep-ep01/bgm 에 mp3 가 있으면 자동으로 깔립니다(없으면 무음)"}
    res["file_mb"] = round(os.path.getsize(OUT) / 1e6, 1)
    json.dump(res, open(os.path.join(VDIR, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, v in res.items():
        if isinstance(v, dict) and "pass" in v:
            print(("통과 " if v["pass"] else "실패 "), k, {kk: vv for kk, vv in v.items() if kk != "pass"})
    print("챕터:", [(int(c['t'] // 60), int(c['t'] % 60), c['label']) for c in res["chapters"]])
    print("파일 MB:", res["file_mb"])
    if not all(v["pass"] for v in res.values() if isinstance(v, dict) and "pass" in v):
        print("→ 실패 항목이 있습니다. verify/report.json 과 verify/frames 를 확인하세요.")


if __name__ == "__main__":
    main()
