#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""narration.json → 대표님이 먼저 읽어 보는 대본 script_preview.txt

- 문단(paras)마다 빈 줄, 부(部)마다 제목과 시작 시각
- 시각은 audio_plan.json 이 지금 대본과 같을 때만 넣는다(synth_audio.py 를 돌린 뒤 다시 실행하면 실측 시각)
  python make_script_preview.py
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))


def mmss(t):
    return f"{int(t // 60):02d}:{int(t % 60):02d}"


def main():
    d = json.load(open(os.path.join(BASE, "narration.json"), encoding="utf-8"))
    segs = [("opening", f"{d['opening']['label']} · {d['opening']['korean']}", d["opening"])]
    for c in d["chapters"]:
        segs.append((f"ch{c['no']:02d}", f"{c['label']} · {c['korean']}", c))
    segs.append(("ending", f"{d['ending']['label']} · {d['ending']['korean']}", d["ending"]))
    texts = [t for _, _, s in segs for p in s["paras"] for t in p]

    starts, total, gaps = {}, None, None
    pp = os.path.join(BASE, "audio_plan.json")
    if os.path.exists(pp):
        plan = json.load(open(pp, encoding="utf-8"))
        if [l["text"] for l in plan["lines"]] == texts:
            starts = {s["key"]: s["first_line_start"] for s in plan["segments"]}
            total = plan["total_seconds"]
            gaps = (plan["sentence_gap"], plan["paragraph_gap"], plan["chapter_gap"])

    out = [d["title"], "=" * 40, f"채널: {d['channel']}"]
    v = d["voice"]
    out.append(f"목소리: {v['name']} · 속도 {v['rate']} · 높낮이 {v['pitch']} · 배경음악 10%(없으면 무음)")
    line = f"분량: 문장 {len(texts)}개 · 단락 {sum(len(s['paras']) for _, _, s in segs)}개"
    if gaps:
        line += f" · 문장 사이 {gaps[0]:.2f}초 · 단락 {gaps[1]:.2f}초 · 부 사이 {gaps[2]:.1f}초"
    line += f" · 전체 {mmss(total)}" if total else " · 목표 14분 25초(합성 뒤 실측으로 확정)"
    out.append(line)
    out.append("대본 규칙: 숫자·한자·물음표 없음, 담백한 구어체. 한자는 화면 소제목에만.")
    out.append("")
    for key, title, s in segs:
        when = f"  [{mmss(starts[key])}]" if key in starts else ""
        out.append("─" * 40)
        out.append(f"■ {title}{when}")
        if s.get("hanja"):
            out.append(f"  ({s['hanja']})")
        out.append("")
        for para in s["paras"]:
            for t in para:
                out.append(t)
            out.append("")
        out.append("")
    out.append("─" * 40)
    out.append("고칠 문장이 있으면 그 문장을 그대로 복사해서 바꿀 말과 함께 알려 주세요.")
    with open(os.path.join(BASE, "script_preview.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write("\n".join(out) + "\n")
    print("완료: script_preview.txt", f"({len(texts)}문장)")


if __name__ == "__main__":
    main()
