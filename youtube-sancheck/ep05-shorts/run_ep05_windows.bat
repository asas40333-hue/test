@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=python
set PYTHONIOENCODING=utf-8
where python >nul 2>nul || set PY=py
echo [1/4] 음성 합성 + BGM
%PY% -u synth_audio.py || goto :err
echo [2/4] 미리보기
%PY% -u make_shorts.py --preview || goto :err
echo [3/4] 렌더
%PY% -u make_shorts.py --render --out sancheck_ep05_shorts_golf.mp4 || goto :err
echo [4/4] 검증
%PY% -u verify_shorts.py sancheck_ep05_shorts_golf.mp4 --plan audio_plan.json > verify_log.txt 2>&1
type verify_log.txt
echo ===== 끝 =====
goto :eof
:err
echo ===== 오류로 멈춤 =====
