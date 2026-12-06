#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""narration.json → 대표님이 먼저 읽어 보는 대본 파일 script_preview.txt
- 단락(para_ends)마다 빈 줄, 부마다 제목과 시작 시각
- 시각은 audio_plan.json 이 지금 대본과 같을 때만 넣는다(synth_audio.py 실행 후 다시 돌리면 실측 시각)
  python make_script_preview.py [--estimate]   # --estimate: 시각 옆에 '예상' 표시
"""
import json, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))


def mmss(t):
    return f"{int(t // 60):02d}:{int(t % 60):02d}"


def main():
    est = "--estimate" in sys.argv
    d = json.load(open(os.path.join(BASE, "narration.json"), encoding="utf-8"))
    segs = [("opening", "도입부 · 갑옷을 벗는 밤", d["opening"])]
    for c in d["chapters"]:
        segs.append((f"ch{c['no']:02d}", f"{c['label']} · {c['korean']}", c))
    segs.append(("ending", "마무리 인사", d["ending"]))
    texts = [t for _, _, s in segs for t in s["lines"]]

    starts, total = {}, None
    pp = os.path.join(BASE, "audio_plan.json")
    if os.path.exists(pp):
        plan = json.load(open(pp, encoding="utf-8"))
        if [l["text"] for l in plan["lines"]] == texts:
            starts = {s["key"]: s["first_line_start"] for s in plan["segments"]}
            total = plan["total_seconds"]
    tag = " (예상)" if est else ""

    out = []
    out.append(d["title"])
    out.append("=" * 40)
    out.append(f"채널: {d['channel']}")
    v = d["voice"]
    out.append(f"목소리: {v['name']} · 속도 {v['rate']} · 높낮이 {v['pitch']} · 배경음악 No.6 In My Dreams 12%")
    out.append(f"분량: 문장 {len(texts)}개 · 문장 사이 2초 여백 · 단락 사이 조금 더 길게 · 부와 부 사이 약 9초"
               + (f" · 전체 {mmss(total)}{tag}" if total else " · 목표 30분 15초"))
    out.append("대본 규칙: 숫자·한자·물음표 없음, 밤에 나지막이 들려주는 옛이야기 말투")
    out.append("")
    for key, title, s in segs:
        when = f"  [{mmss(starts[key])}{tag}]" if key in starts else ""
        out.append("─" * 40)
        out.append(f"■ {title}{when}")
        if s.get("subtitle"):
            out.append(f"  {s['subtitle']}")
        out.append("")
        pe = set(s.get("para_ends", []))
        for i, t in enumerate(s["lines"], 1):
            out.append(t)
            if i in pe:
                out.append("")
        out.append("")
    out.append("─" * 40)
    out.append("고칠 문장이 있으면 그 문장을 그대로 복사해서 바꿀 말과 함께 알려 주세요.")
    with open(os.path.join(BASE, "script_preview.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write("\n".join(out) + "\n")
    print("완료: script_preview.txt", f"({len(texts)}문장)")


if __name__ == "__main__":
    main()
