#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v2 마무리: verify/report.json 전 항목 통과일 때만 — 읽기용 대본 실측 시각 갱신 → CLAUDE.md 작업 기록 → 커밋·푸시
(영상·음성·썸네일 PNG 는 올리지 않음)"""
import json, os, subprocess, sys, datetime

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, "..", ".."))


def git(*a):
    r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("git", " ".join(a), "→", r.returncode, (r.stdout + r.stderr).strip()[-400:])
    return r.returncode


rep = json.load(open(os.path.join(BASE, "verify", "report.json"), encoding="utf-8"))
plan = json.load(open(os.path.join(BASE, "audio_plan.json"), encoding="utf-8"))
fails = [k for k, v in rep.items() if isinstance(v, dict) and "pass" in v and not v["pass"]]
if fails:
    print("검증 실패 항목:", fails, "→ 푸시하지 않음")
    sys.exit(1)
subprocess.run([sys.executable, os.path.join(BASE, "make_script_preview.py")], check=True)

d = rep["1_length"]["duration"]
br = [f["mean"] for f in rep["8_brightness"]["frames"]]
segs = {s["key"]: s["first_line_start"] for s in plan["segments"]}
mm = lambda t: f"{int(t // 60)}:{int(t % 60):02d}"
times = " · ".join(f"{k} {mm(segs[k])}" for k in ("ch01", "ch02", "ch03", "ch04", "ending"))
bgm = rep["bgm_check"].get("measured_volume_in_mp4")
line = (f"- {datetime.date.today():%Y-%m-%d} · Claude(클전무) · 수면 낭독 `youtube-sancheck/sleep-ep01/` 스토리텔링 v2 "
        f"노트북(Windows) 렌더·검증 완료: `sleep_ep01_v2_storytelling_30min.mp4` {mm(d)}({d:.2f}초)·{rep['file_mb']}MB·"
        f"디코드 오류 0줄·장 시작 오차 {rep['5_chapter_starts']['max_abs_diff']}초 이내·밝기 {min(br)}~{max(br)}·"
        f"BGM {bgm}·{rep['3_audio']['LUFS']} LUFS, 문장 사이 {plan['sentence_gap_plan_basis']}초·부 사이 {plan['chapter_gap']:.2f}초, "
        f"부 시작 시각 {times}(설명란은 이 값으로), `audio_plan.json`·`script_preview.txt` 실측으로 갱신, "
        f"실행 파일 `run_v2_windows.bat`·`run_v2.ps1`·`finalize_v2.py` 추가. 영상·음성·썸네일 PNG는 커밋 제외, 업로드 안 함 — 다른 폴더 변경 없음\n")
p = os.path.join(ROOT, "CLAUDE.md")
s = open(p, encoding="utf-8").read()
s = s.replace("## 작업 기록 (최신이 위)\n", "## 작업 기록 (최신이 위)\n" + line, 1)
open(p, "w", encoding="utf-8", newline="\n").write(s)

rel = "youtube-sancheck/sleep-ep01/"
git("add", "CLAUDE.md", *[rel + f for f in ("audio_plan.json", "script_preview.txt", "run_v2_windows.bat", "run_v2.ps1", "finalize_v2.py")])
msg = os.path.join(BASE, "verify", "commit_msg.txt")
open(msg, "w", encoding="utf-8").write(
    f"수면 낭독 sleep-ep01 v2: 노트북 렌더·검증 결과 반영 ({mm(d)})\n\n"
    "- audio_plan.json 실측 시각, script_preview.txt 실측 시각으로 갱신\n"
    "- Windows 한 번에 실행 파일(run_v2_windows.bat·run_v2.ps1·finalize_v2.py) 추가\n\n"
    "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
    "Claude-Session: https://claude.ai/code/session_01Dq3AcnBYuYVw3YzboMpSyc\n")
if git("commit", "-F", msg) != 0:
    sys.exit(1)
sys.exit(git("push", "origin", "HEAD"))
