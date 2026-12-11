#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""합본 100문장 업로드 문구(제목·설명·챕터·태그) — audio_plan.json 실측 시각으로 자동 작성

  python make_upload_meta.py   → upload/compilation100_meta.md
"""
import json, os
from sentences import PARTS

BASE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(BASE, "upload")

TITLE = "일본 여행 일본어 100문장 몰아보기 | 공항·온천·식당·교통·골프장 (5060 일본 자유여행 합본)"
TAGS = ["일본여행회화", "일본어100문장", "여행일본어", "일본어회화", "5060일본여행",
        "시니어일본여행", "일본자유여행", "일본온천", "일본식당일본어", "일본택시",
        "일본골프여행", "일본어공부", "틀어놓고듣는일본어", "일본여행준비"]


def ts(sec):
    sec = int(sec)
    h, m, s = sec // 3600, sec % 3600 // 60, sec % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def main():
    plan = json.load(open(os.path.join(BASE, "audio_plan.json"), encoding="utf-8"))
    titles = {ep: (title, sub) for ep, folder, title, sub in PARTS}
    t, cur, chapters, starts = plan["t_open"], None, [("0:00", "시작 · 100문장 소개")], {}
    for r in plan["info"]:
        if r["ep"] != cur:
            cur = r["ep"]
            title, sub = titles[cur]
            chapters.append((ts(t), f"PART {cur} · {title} ({r['no']}~{r['no'] + 19}번)"))
            t += plan["t_part"]
        starts[r["no"]] = t
        t += r["scene"]
    chapters.append((ts(t), "마무리"))

    L = [f"# 합본 100문장 업로드 문구\n", f"- 제목: {TITLE}", f"- 길이: {ts(plan['total'])}\n",
         "## 설명\n",
         "안녕하세요, 5060 일본 자유여행입니다.",
         "지금까지 다섯 편에 나눠 올린 실전 일본어 20문장을 한 번에 모았습니다.",
         "공항 입국부터 온천·료칸, 식당·이자카야, 전철·택시, 골프장 클럽하우스까지",
         "일본 여행에서 실제로 쓰는 순서대로 100문장입니다.\n",
         "문장마다 한국어 1번 → 일본어 천천히 1번 → 실제 속도 1번.",
         "카드 아래 💡 한 줄 팁도 함께 보시고, 운전하시거나 쉬실 때 틀어 놓고 따라 말해 보세요.\n",
         "⏱ 챕터"]
    L += [f"{a} {b}" for a, b in chapters]
    L.append("\n100문장 목록")
    cur = None
    for r in plan["info"]:
        if r["ep"] != cur:
            cur = r["ep"]
            L.append(f"\n[PART {cur} · {titles[cur][0]}]")
        L.append(f"{r['no']:03d}. {r['ko']} / {r['ja']}  ({ts(starts[r['no']])})")
    L.append("\n#일본여행회화 #여행일본어 #5060일본여행 #일본어100문장 #일본자유여행\n")
    L.append("## 태그\n")
    L.append(", ".join(TAGS))

    os.makedirs(OUTDIR, exist_ok=True)
    p = os.path.join(OUTDIR, "compilation100_meta.md")
    open(p, "w", encoding="utf-8").write("\n".join(L))
    print(p)
    for a, b in chapters:
        print(f"  {a:>7}  {b}")


if __name__ == "__main__":
    main()
