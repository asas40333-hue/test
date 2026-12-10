#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP05 업로드 메타(제목·설명·챕터·태그)를 audio_plan.json에서 자동으로 만든다.

  python make_upload_meta.py      → upload/ep05_meta.md

도입부 음성(ep05_intro.wav) 길이가 바뀌면 챕터 시각도 같이 바뀌므로,
렌더를 마친 뒤 이 스크립트를 다시 돌리면 정확한 타임스탬프가 나온다.
"""
import json, os

from sentences import SENTENCES, INTRO_TEXT

BASE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(BASE, "upload")

TITLE = ("일본 골프장에서 바로 쓰는 일본어 20문장 | 체크인·카트·그늘집 정산까지 "
         "(5060 일본 자유여행 EP05)")

TAGS = ["일본골프여행", "일본골프장", "골프일본어", "일본어회화", "일본여행회화",
        "5060일본여행", "시니어일본여행", "중장년일본여행", "골프라운딩", "일본골프",
        "클럽하우스일본어", "여행일본어", "일본어공부", "일본골프여행준비"]

PLAYLIST = "5060 일본 자유여행 — 실전 회화 20문장 (EP01~EP05)"


def mmss(sec):
    sec = int(round(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def main():
    plan = json.load(open(os.path.join(BASE, "audio_plan.json"), encoding="utf-8"))
    intro = plan.get("intro", {})
    t = plan["t_open"]
    chapters = [("도입부 — 3번 홀 이야기", 0)]
    if intro:
        t += intro["scene"]
    for row in plan["info"]:
        chapters.append((f"{row['no']:02d}. {row['ko']}", round(t, 3)))
        t += row["scene"]
    chapters.append(("정리 · 다음 편 안내", round(t, 3)))

    src = intro.get("source", "edge-tts")
    voice_note = ("대표님 복제 목소리" if src == "ep05_intro.wav" else
                  "임시 AI 음성 — ep05_intro.wav를 넣고 다시 렌더하면 대표님 목소리로 바뀝니다")

    lines = []
    lines.append(f"# EP05 업로드 메타\n")
    lines.append(f"- 제목: {TITLE}")
    lines.append(f"- 재생목록: {PLAYLIST}")
    lines.append(f"- 도입부 음성: {voice_note}")
    total_s = sum([plan["t_open"]] + ([intro["scene"]] if intro else [])
                  + [r["scene"] for r in plan["info"]] + [plan["t_end"]])
    lines.append(f"- 길이: {mmss(total_s)}\n")
    lines.append("## 설명\n")
    lines.append("안녕하세요, 5060 일본 자유여행입니다.")
    lines.append("일본 골프 여행 가실 때 제일 많이 쓰는 표현 20가지만 모았습니다.")
    lines.append("저도 얼마 전 라운딩 날 도착 전까지 비가 내려서 걱정했는데, 3번 홀부터 날씨가 확 개고")
    lines.append("저 멀리 구름이 싹 걷히면서 예쁜 하늘이 드러나더라고요. 그런 기분 좋은 날,")
    lines.append("일본 골프장에서도 당황하지 않고 바로 쓰실 수 있게 준비했습니다.\n")
    lines.append("이번 편은 클럽하우스에서 실제로 말하는 순서 그대로입니다.")
    lines.append("예약 확인 → 라커 → 클럽 렌탈 → 캐디·카트 → 플레이 중 → 그늘집 주문 → 정산 → 택시까지.")
    lines.append("문장마다 한국어 1번 → 일본어 천천히 1번 → 실제 속도 1번으로 들려 드립니다.")
    lines.append("중간중간 카드 아래에 현지에서 바로 써먹는 한 줄 팁도 함께 넣었습니다.\n")
    lines.append("이런 분께 도움이 됩니다")
    lines.append("· 일본 골프 여행을 처음 준비하시는 5060 세대")
    lines.append("· 골프장에서 말이 안 통해 프런트 앞에서 머뭇거리셨던 분")
    lines.append("· 부부·지인과 라운딩 가서 클럽하우스에서 당당하게 말하고 싶은 분\n")
    lines.append("⏱ 챕터")
    for name, sec in chapters:
        lines.append(f"{mmss(sec)} {name}")
    lines.append("")
    lines.append("문장 20개")
    for row in plan["info"]:
        lines.append(f"{row['no']:02d}. {row['ko']} / {row['ja']}")
    lines.append("")
    lines.append("#일본골프 #일본어회화 #일본골프여행 #5060일본여행 #여행일본어\n")
    lines.append("## 태그\n")
    lines.append(", ".join(TAGS))

    os.makedirs(OUTDIR, exist_ok=True)
    p = os.path.join(OUTDIR, "ep05_meta.md")
    open(p, "w", encoding="utf-8").write("\n".join(lines))
    print(p)
    for name, sec in chapters:
        print(f"  {mmss(sec):>6}  {name}")


if __name__ == "__main__":
    main()
