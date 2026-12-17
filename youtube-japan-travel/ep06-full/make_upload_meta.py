#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""EP06 업로드 메타(제목·설명·챕터·태그) — 음성 길이로 챕터 시각을 계산해 만든다.

  python make_upload_meta.py      → upload/ep06_meta.md

synth_audio.py로 음성을 만든 뒤 실행하면 영상과 같은 시각이 나온다.
(음성이 없으면 글자 수로 어림한 시각이라 맨 위에 '어림값'이라고 표시된다)
"""
import os
import make_video_full as mv

BASE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(BASE, "upload")

TITLE = ("일본 편의점·드럭스토어에서 바로 쓰는 일본어 20문장 | 쇼핑·면세·포장까지 "
         "(5060 일본 자유여행 EP06)")

TAGS = ["일본여행회화", "일본어회화", "일본편의점", "일본드럭스토어", "일본쇼핑",
        "일본면세", "5060일본여행", "시니어일본여행", "중장년일본여행", "여행일본어",
        "일본어공부", "일본기념품", "일본자유여행", "일본여행준비"]

PLAYLIST = "5060 일본 자유여행 — 실전 회화 20문장"


def mmss(sec):
    sec = int(round(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def main():
    have_audio = os.path.exists(os.path.join(mv.AUD, "s1_ko_t.wav"))
    mv.PREVIEW_OK = True          # 음성이 없으면 어림값으로라도 계산
    metas = mv.plan()

    chapters, t = [], 0.0
    for m in metas:
        if m["kind"] == "opening":
            chapters.append(("시작", 0.0))
        elif m["kind"] == "sentence":
            chapters.append((f"{m['idx']:02d}. {m['ko']}", t))
        else:
            chapters.append(("마무리", t))
        t += m["dur"]
    total = t

    L = ["# EP06 업로드 메타\n"]
    if not have_audio:
        L.append("> ⚠️ 음성 파일이 없어 **글자 수로 어림한 시각**입니다. synth_audio.py 뒤에 다시 실행하세요.\n")
    L.append(f"- 제목: {TITLE}")
    L.append(f"- 재생목록: {PLAYLIST}")
    L.append(f"- 길이: {mmss(total)}\n")
    L.append("## 설명\n")
    L.append("안녕하세요, 5060 일본 자유여행입니다.")
    L.append("일본 여행 가면 하루에도 몇 번씩 들르는 곳이 편의점과 드럭스토어죠.")
    L.append("이번 편은 편의점 계산대 → 드럭스토어 → 기념품·옷 가게 → 포장·면세·배송까지,")
    L.append("물건 살 때 실제로 쓰는 말 20가지만 모았습니다.\n")
    L.append("문장마다 한국어 1번 → 일본어 천천히 1번 → 실제 속도 1번으로 들려 드립니다.")
    L.append("카드 아래에는 현지에서 바로 써먹는 한 줄 팁도 함께 넣었습니다.\n")
    L.append("이런 분께 도움이 됩니다")
    L.append("· 편의점 계산대에서 점원이 뭘 물어보는지 몰라 당황하셨던 분")
    L.append("· 드럭스토어에서 감기약·파스를 사고 싶은데 말이 막히셨던 분")
    L.append("· 면세·선물 포장·해외 배송을 직접 부탁해 보고 싶은 5060 세대\n")
    L.append("⏱ 챕터")
    for name, sec in chapters:
        L.append(f"{mmss(sec)} {name}")
    L.append("")
    L.append("문장 20개")
    for no, cat, ko, ja, pron in mv.SENTENCES:
        L.append(f"{no:02d}. {ko} / {ja}")
    L.append("")
    L.append("※ 면세 기준 금액·방식은 매장과 시기에 따라 다를 수 있으니 계산대에서 한 번 더 확인하세요.\n")
    L.append("#일본여행 #일본어회화 #일본편의점 #일본드럭스토어 #5060일본여행\n")
    L.append("## 고정 댓글\n")
    L.append("일본 편의점에서 제일 먼저 듣는 말은 '아타타메마스카?(데워 드릴까요?)'입니다. "
             "여러분은 일본 가면 편의점에서 꼭 사 오는 게 있으신가요? 댓글로 알려 주세요 🙂\n")
    L.append("## 태그\n")
    L.append(", ".join(TAGS))

    os.makedirs(OUTDIR, exist_ok=True)
    p = os.path.join(OUTDIR, "ep06_meta.md")
    open(p, "w", encoding="utf-8").write("\n".join(L))
    print(p)
    for name, sec in chapters:
        print(f"  {mmss(sec):>6}  {name}")


if __name__ == "__main__":
    main()
