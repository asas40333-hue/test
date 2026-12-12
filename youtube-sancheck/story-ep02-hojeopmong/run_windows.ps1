# 장자의 나비 (story-ep02-hojeopmong) — 노트북에서 한 번에
#   최신본 받기 → 패키지 확인 → 음성 합성 → 대본/업로드 정보 → 미리보기 → 본편 렌더 → 썸네일 → 검증
# 실행: run_windows.bat 을 두 번 누르면 됩니다. 로그는 verify\run.log
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$env:PYTHONUTF8 = "1"; $env:PYTHONIOENCODING = "utf-8"
Set-Location $PSScriptRoot
$py = "python"
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { $py = "py" }
New-Item -ItemType Directory -Force verify | Out-Null
$log = Join-Path $PSScriptRoot "verify\run.log"
"=== 시작 $(Get-Date)" | Out-File $log -Encoding utf8

function Step($name, [scriptblock]$cmd) {
  Write-Host "`n===== $name =====" -ForegroundColor Yellow
  "`n===== $name =====" | Out-File $log -Append -Encoding utf8
  & $cmd 2>&1 | ForEach-Object { "$_" } | Tee-Object -Variable out | Write-Host
  $out | Out-File $log -Append -Encoding utf8
  if ($LASTEXITCODE -ne 0) {
    "!!! 실패: $name (코드 $LASTEXITCODE)" | Out-File $log -Append -Encoding utf8
    Write-Host "`n실패: $name — 창을 닫지 말고 이 화면을 캡처해 알려 주세요" -ForegroundColor Red
    Read-Host "엔터를 누르면 닫힙니다"; exit 1
  }
}

Step "1 최신본 받기(git pull)" { git pull --ff-only }
Step "2 필요한 패키지 확인" {
  & $py -c "import edge_tts, PIL, numpy, imageio_ffmpeg"
  if ($LASTEXITCODE -ne 0) { & $py -m pip install --upgrade edge-tts pillow numpy imageio-ffmpeg }
}
Step "3 음성 합성·BGM 믹스 (14분 25초)" { & $py -u synth_audio.py }
Step "4 읽기용 대본 시각" { & $py -u make_script_preview.py }
Step "5 업로드 정보(제목·설명·챕터)" { & $py -u make_upload_meta.py }
Step "6 미리보기 그림 11장" { & $py -u make_video.py --preview }
Step "7 본편 렌더 (1920x1080, 30fps — 20~40분 걸립니다)" { & $py -u make_video.py }
Step "8 썸네일" { & $py -u make_thumb.py }
Step "9 검증" { & $py -u verify_video.py }

"=== 끝 $(Get-Date)" | Out-File $log -Append -Encoding utf8
Write-Host "`n모두 끝났습니다. 올릴 파일은 $(Get-ChildItem $PSScriptRoot -Filter *.mp4 | Select-Object -First 1 | ForEach-Object { $_.Name }) 와 hojeopmong_thumb.png 입니다." -ForegroundColor Green
Write-Host "제목·설명·챕터는 upload_meta.txt 에 그대로 복사할 수 있게 정리해 두었습니다."
Read-Host "엔터를 누르면 닫힙니다"
