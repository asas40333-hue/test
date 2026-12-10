@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=python
set PYTHONIOENCODING=utf-8
where python >nul 2>nul || set PY=py

echo ===== EP05 일본 골프장·클럽하우스 실전 20문장 =====
if exist "ep05_intro.wav" (
  echo [도입부] ep05_intro.wav 발견 — 대표님 목소리로 들어갑니다
) else if exist "%USERPROFILE%\Downloads\ep05_intro.wav" (
  echo [도입부] 다운로드 폴더의 ep05_intro.wav 발견 — 대표님 목소리로 들어갑니다
) else (
  echo [도입부] ep05_intro.wav 없음 — edge-tts 임시 음성으로 만듭니다
  echo           코랩에서 받은 ep05_intro.wav를 이 폴더 또는 다운로드 폴더에 넣고 다시 실행하면
  echo           대표님 목소리로 바뀝니다.
)

echo [1/3] 음성 합성 (도입부 + 20문장, 인터넷 필요)
%PY% -u synth_audio.py || goto :err
echo [2/3] 글자 미리보기 (frames\preview_*.png)
%PY% -u make_video_full.py --preview || goto :err
echo [3/3] 렌더 · 이어붙이기 · 오디오 · 썸네일 · 검증 (약 12분)
%PY% -u render_all.py > render_log.txt 2>&1
set RC=%ERRORLEVEL%
type render_log.txt
if not "%RC%"=="0" goto :err
echo [보너스] 유튜브 업로드 메타 만들기
%PY% -u make_upload_meta.py
echo ===== 끝: ep05_japan_travel_20.mp4 · ep05_thumb.png · upload\ep05_meta.md =====
goto :eof
:err
echo ===== 오류로 멈춤 =====
