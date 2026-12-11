@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=python
set PYTHONIOENCODING=utf-8
where python >nul 2>nul || set PY=py
echo [1/3] 음성 준비 — 각 편 audio 폴더의 mp3는 재사용, 없는 것만 합성 (인터넷 필요)
%PY% -u synth_audio.py || goto :err
echo [2/3] 글자 미리보기 (frames\preview_sheet_1~5.png)
%PY% -u make_video_full.py --preview || goto :err
echo [3/3] 렌더 · 이어붙이기 · 오디오 · 썸네일 · 검증 · 업로드 문구 (약 18분 영상 — 1시간 안팎 걸릴 수 있음)
%PY% -u render_all.py > render_log.txt 2>&1
set RC=%ERRORLEVEL%
type render_log.txt
if not "%RC%"=="0" goto :err
echo ===== 끝: japan_travel_100_compilation.mp4 · compilation100_thumb.png · upload\compilation100_meta.md =====
goto :eof
:err
echo ===== 오류로 멈춤 — 다시 실행하면 끝난 구간은 건너뛰고 이어서 합니다 =====
