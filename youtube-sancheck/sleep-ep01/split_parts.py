#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""30분 v2 영상 → 유튜브 15분 미만 상편·하편 (각 890초 이하)
- 자르는 곳: 2부 「한지를 거친 불빛은 은은해서, 밤새도록 곁에 둘 수 있습니다.」 뒤 (등잔불 비유가 끝나는 자리)
- 길이 맞춤: 부와 부 사이 침묵(14.7초)만 약 8초로 줄임. 자막이 사라진 뒤 ~ 배경 디졸브 전, 디졸브·제목이 다 바뀐 뒤 ~ 다음 낭독 전
  (그림·제목이 멈춰 있는 구간만 잘라 화면 튐 없음). 낭독 문장과 문장 사이 2초 여백은 그대로.
- 소리: voice.wav 를 같은 구간으로 이어 붙이고 BGM(No.6 In My Dreams 12%)은 편마다 처음부터 새로 깔아 음악이 끊기지 않게,
  편마다 -19 LUFS 고정 게인 + 리미터 -4.5dB (synth_audio.py 와 같은 방식)
- 페이드: 상편 시작 1.5초·끝 2.5초, 하편 시작 1.5초·끝 3초 (영상 검정·소리 함께), BGM 은 시작 6초 페이드 인·끝 8초 페이드 아웃
  python split_parts.py [--part 1|2] [--audio-only]
"""
import json, os, subprocess, sys

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "sleep_ep01_v2_storytelling_30min.mp4")
WORK = os.path.join(BASE, "split_work")
FPS, SR, I_TARGET, LIMIT_DB, BGM_VOL = 30, 44100, -19.0, -4.5, 0.12
MAXLEN = 890.0
SPLIT_AFTER = "한지를 거친 불빛은 은은해서, 밤새도록 곁에 둘 수 있습니다."
OUT = {1: "sleep_ep01_v2_storytelling_part1_상편.mp4", 2: "sleep_ep01_v2_storytelling_part2_하편.mp4"}
FADE = {1: (1.5, 2.5), 2: (1.5, 3.0)}


def fr(t):  # 프레임 격자에 맞춤
    return round(t * FPS) / FPS


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit("실패: " + " ".join(cmd[:6]) + "\n" + r.stderr[-1500:])
    return r


def plan():
    p = json.load(open(os.path.join(BASE, "audio_plan.json"), encoding="utf-8"))
    L, segs = p["lines"], {s["key"]: s for s in p["segments"]}
    order = [s["key"] for s in p["segments"]]
    k = next(i for i, l in enumerate(L) if l["text"] == SPLIT_AFTER)

    def gap_cuts(a, b):  # a 구간 끝 ~ b 구간 시작 사이 침묵에서 뺄 두 조각
        e, s = segs[a]["last_line_end"], segs[b]["first_line_start"]
        m = (e + s) / 2
        return [(e + 0.6, m - 3.5), (m + 3.5, s - 0.5)]

    def keep(t0, t1, gaps):
        cuts = sorted(c for g in gaps for c in gap_cuts(*g))
        out, cur = [], t0
        for a, b in cuts:
            if t0 < a and b < t1:
                out.append((fr(cur), fr(a)))
                cur = b
        out.append((fr(cur), fr(t1)))
        return out

    p1 = keep(0.5, L[k]["end"] + 3.0, [("ch01", "ch02")])
    p2 = keep(L[k + 1]["start"] - 1.5, segs["ending"]["last_line_end"] + 4.0,
              [(order[i], order[i + 1]) for i in range(order.index("ch02"), len(order) - 1)])
    return {1: p1, 2: p2}, L, k


def build(part, iv, audio_only=False, video_only=False):
    os.makedirs(WORK, exist_ok=True)
    total = sum(b - a for a, b in iv)
    fi, fo = FADE[part]
    print(f"[{part}편] 구간 {len(iv)}개 · 길이 {total:.3f}초 ({int(total // 60)}:{total % 60:05.2f})")
    assert total <= MAXLEN, "890초 초과"
    aud = os.path.join(WORK, f"p{part}_mix.wav")
    if video_only and os.path.exists(aud):
        return build_video(part, iv, total, fi, fo, aud)
    # 1) 소리: 낭독 구간 이어 붙이기 → BGM 새로 깔기 → 측정 → 고정 게인 + 리미터 + 앞뒤 페이드
    vo = os.path.join(WORK, f"p{part}_voice.wav")
    fc = "".join(f"[0:a]atrim={a:.4f}:{b:.4f},asetpts=PTS-STARTPTS[v{i}];" for i, (a, b) in enumerate(iv))
    fc += "".join(f"[v{i}]" for i in range(len(iv))) + f"concat=n={len(iv)}:v=0:a=1[c]"
    run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(BASE, "audio", "voice.wav"), "-filter_complex", fc,
         "-map", "[c]", "-ar", str(SR), "-c:a", "pcm_s16le", vo])
    bgm = os.path.join(BASE, "bgm", sorted(f for f in os.listdir(os.path.join(BASE, "bgm")) if f.endswith(".mp3"))[0])
    pre = os.path.join(WORK, f"p{part}_pre.wav")
    mix = (f"[0:a]pan=stereo|c0=c0|c1=c0[v];[1:a]aformat=sample_rates={SR}:channel_layouts=stereo,atrim=0:{total:.4f},"
           f"volume={BGM_VOL},afade=t=in:st=0:d=6,afade=t=out:st={total - 8:.3f}:d=8[bg];"
           f"[v][bg]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[a]")
    run(["ffmpeg", "-v", "error", "-y", "-i", vo, "-stream_loop", "-1", "-i", bgm, "-filter_complex", mix,
         "-map", "[a]", "-ar", str(SR), "-c:a", "pcm_s16le", pre])
    r = run(["ffmpeg", "-hide_banner", "-i", pre, "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    js = json.loads(r.stderr[r.stderr.rindex("{"):])
    gain = I_TARGET - float(js["input_i"])
    af = (f"volume={gain:.3f}dB,alimiter=limit={10 ** (LIMIT_DB / 20):.4f}:attack=5:release=80:level=disabled,"
          f"afade=t=in:st=0:d={fi},afade=t=out:st={total - fo:.3f}:d={fo}")
    aud = os.path.join(WORK, f"p{part}_mix.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", pre, "-af", af, "-c:a", "pcm_s16le", aud])
    print(f"  소리: 측정 {js['input_i']} LUFS → 게인 {gain:+.2f}dB")
    if audio_only:
        return
    build_video(part, iv, total, fi, fo, aud)


def build_video(part, iv, total, fi, fo, aud):
    # 2) 영상: 구간마다 따로 인코딩(첫 구간에 페이드 인, 마지막 구간에 페이드 아웃) → 이어 붙이기(복사)
    pieces = []
    for i, (a, b) in enumerate(iv):
        d = b - a
        vf = ["fps=30"]
        if i == 0:
            vf.append(f"fade=t=in:st=0:d={fi}")
        if i == len(iv) - 1:
            vf.append(f"fade=t=out:st={d - fo:.3f}:d={fo}")
        pc = os.path.join(WORK, f"p{part}_v{i:02d}.mp4")
        tmp = pc[:-4] + "_tmp.mp4"
        sig = f"{a:.4f}-{b:.4f}"
        if os.path.exists(pc) and open(pc + ".ok").read() == sig if os.path.exists(pc + ".ok") else False:
            pieces.append(pc)
            print(f"  영상 조각 {i + 1}/{len(iv)} 이미 있음")
            continue
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.4f}", "-i", SRC, "-t", f"{d:.4f}", "-an", "-vf", ",".join(vf),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-tune", "film", "-pix_fmt", "yuv420p",
             "-profile:v", "high", "-g", "60", "-video_track_timescale", "15360", tmp])
        os.replace(tmp, pc)
        open(pc + ".ok", "w").write(sig)
        pieces.append(pc)
        print(f"  영상 조각 {i + 1}/{len(iv)} ({d:.1f}초)")
    lst = os.path.join(WORK, f"p{part}_list.txt")
    open(lst, "w").write("".join(f"file '{os.path.basename(x)}'\n" for x in pieces))
    out = os.path.join(BASE, OUT[part])
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", aud, "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2", "-t", f"{total:.4f}",
         "-movflags", "+faststart", out])
    print(f"  완료: {OUT[part]} ({os.path.getsize(out) / 1e6:.1f}MB)")


if __name__ == "__main__":
    P, L, k = plan()
    json.dump({str(n): iv for n, iv in P.items()}, open(os.path.join(WORK, "intervals.json"), "w"), indent=1)
    print("자르는 곳:", L[k]["text"], "→ 하편 첫 문장:", L[k + 1]["text"])
    parts = [int(sys.argv[sys.argv.index("--part") + 1])] if "--part" in sys.argv else [1, 2]
    for n in parts:
        build(n, P[n], "--audio-only" in sys.argv, "--video-only" in sys.argv)
