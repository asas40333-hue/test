@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=python
set PYTHONIOENCODING=utf-8
where python >nul 2>nul || set PY=py
echo [1/3] 음성 합성 (인터넷 필요)
%PY% -u synth_audio.py || goto :err
echo [2/3] 글자 미리보기 (frames\preview_*.png)
%PY% -u make_video_full.py --preview || goto :err
echo [3/3] 렌더 · 이어붙이기 · 오디오 · 썸네일 · 검증 (약 12분)
%PY% -u render_all.py > render_log.txt 2>&1
set RC=%ERRORLEVEL%
type render_log.txt
if not "%RC%"=="0" goto :err
echo ===== 끝: ep04_japan_travel_20.mp4 · ep04_thumb.png =====
goto :eof
:err
echo ===== 오류로 멈춤 =====
