@echo off
chcp 65001 >nul
cd /d "%~dp0"
set PY=python
set PYTHONIOENCODING=utf-8
where python >nul 2>nul || set PY=py
echo [1/4] 음성 합성 (인터넷 필요)
%PY% -u synth_audio_shorts.py || goto :err
echo [2/4] 글자 미리보기 (frames\preview_*.png)
%PY% -u make_shorts.py --preview || goto :err
echo [3/4] 세로 쇼츠 렌더 (약 2분)
%PY% -u make_shorts.py --render || goto :err
echo [4/4] 검증
%PY% -u verify_shorts.py || goto :err
echo ===== 끝: work\ep06_shorts_shopping.mp4 =====
goto :eof
:err
echo ===== 오류로 멈춤 =====
