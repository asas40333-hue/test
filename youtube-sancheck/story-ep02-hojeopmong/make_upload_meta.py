#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""업로드용 제목·설명·챕터·태그를 upload_meta.txt 로 만든다.

audio_plan.json 이 있으면 실제 낭독 시각으로 챕터를 채운다(synth_audio.py 를 먼저 돌린다).
  python make_upload_meta.py
"""
import json, os

BASE = os.path.dirname(os.path.abspath(__file__))


def mmss(t):
    t = int(round(t))
    return f"{t // 60:02d}:{t % 60:02d}"


def main():
    d = json.load(open(os.path.join(BASE, "narration.json"), encoding="utf-8"))
    up = d.get("upload", {})
    title = up.get("title", d["title"])
    segs, total = [], None
    pp = os.path.join(BASE, "audio_plan.json")
    if os.path.exists(pp):
        plan = json.load(open(pp, encoding="utf-8"))
        total = plan["total_seconds"]
        segs = plan["segments"]

    lines = []
    lines.append("■ 유튜브 업로드 정보 — " + title)
    lines.append("=" * 52)
    lines.append("")
    lines.append("[제목]  (100자 이내)")
    lines.append(title)
    lines.append("")
    lines.append("[썸네일]")
    lines.append("hojeopmong_thumb.png  (1280×720)")
    lines.append("")
    lines.append("[설명]  (아래 ---- 사이를 그대로 복사)")
    lines.append("----------------8<----------------")
    lines.append("장자의 나비, 다들 꿈과 현실이 헷갈렸다는 이야기인 줄 아십니다.")
    lines.append("그런데 장자는 한 번도 헷갈리지 않았습니다.")
    lines.append("《장자》 내편 「제물론」 마지막 대목, 호접몽의 진짜 뜻을 열다섯 분 이야기로 풀어 봤습니다.")
    lines.append("")
    if segs:
        for s in segs:
            label = s.get("label") or ""
            lines.append(f"{mmss(s['t0'])}  {label} · {s['korean']}" if label else f"{mmss(s['t0'])}  {s['korean']}")
    else:
        for t, name in [("00:00", "도입 · 잠에서 깬 장주"), ("01:50", "제1부 · 제물론 끝자락, 나비가 된 밤"),
                        ("04:15", "제2부 · 물화, 경계가 허물어질 때"), ("09:05", "제3부 · 오늘 우리의 자리"),
                        ("12:20", "마무리 · 오늘 밤 내 안의 나비")]:
            lines.append(f"{t}  {name}")
        lines.append("(합성 전 예상 시각 — synth_audio.py 를 돌린 뒤 다시 실행하면 실측으로 바뀝니다)")
    lines.append("")
    lines.append("· 장자는 왜 마지막에 '구별이 있다'고 못박았을까")
    lines.append("· 물화, 나와 남의 경계가 허물어질 때")
    lines.append("· 골프채를 놓을 때 공이 더 멀리 가는 이유")
    lines.append("")
    for t in up.get("description_tail", []):
        lines.append(t)
    lines.append("")
    lines.append(" ".join("#" + x for x in up.get("tags", [])[:8]))
    lines.append("----------------8<----------------")
    lines.append("")
    lines.append("[태그]  (쉼표로 구분해 붙여 넣기)")
    lines.append(", ".join(up.get("tags", [])))
    lines.append("")
    lines.append("[고정 댓글]")
    lines.append(up.get("pinned_comment", ""))
    lines.append("")
    if total:
        lines.append(f"[길이] {mmss(total)} ({total:.1f}초) — 15분 미만이라 챕터·업로드 모두 안정적입니다.")
    lines.append("")
    lines.append("[업로드 설정 체크]")
    lines.append("- 공개: 예약 또는 공개 / 아동용 아님")
    lines.append("- 카테고리: 교육(또는 엔터테인먼트)")
    lines.append("- 언어: 한국어 · 자동 자막 사용 안 함(자막은 영상에 이미 있음)")
    lines.append("- 재생목록: 고전 산책 (장자·노자 시리즈)")
    lines.append("")
    lines.append("[쇼츠로 뽑기 좋은 구간]")
    if segs and len(segs) >= 3:
        a, b = segs[1], segs[2]
        lines.append(f"- {mmss(a['t0'] + 3)} ~ {mmss(min(a['t0'] + 48, a['t1']))}  「나비가 된 밤, 원문 낭독」")
        lines.append(f"- {mmss(b['t0'] + 60)} ~ {mmss(b['t0'] + 105)}  「원숭이와 조삼모사, 이름표 이야기」")
    lines.append("  (세로 1080×1920 재단 + 큰 자막으로 다시 뽑으면 됩니다)")
    with open(os.path.join(BASE, "upload_meta.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write("\n".join(lines) + "\n")
    print("완료: upload_meta.txt")


if __name__ == "__main__":
    main()
