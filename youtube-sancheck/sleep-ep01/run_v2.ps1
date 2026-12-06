# 수면 낭독 v2 — 노트북에서 한 번에: 최신본 받기 → 음성 → 영상 → 썸네일 → 검증 → 통과 시 푸시
$ErrorActionPreference = "Continue"
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$env:PYTHONUTF8 = "1"; $env:PYTHONIOENCODING = "utf-8"
Set-Location $PSScriptRoot
$py = "python"; if (-not (Get-Command python -ErrorAction SilentlyContinue)) { $py = "py" }
New-Item -ItemType Directory -Force verify | Out-Null
$log = Join-Path $PSScriptRoot "verify\run_v2.log"
"=== 시작 $(Get-Date)" | Out-File $log -Encoding utf8
function Step($name, [scriptblock]$cmd) {
  Write-Host "`n===== $name =====" -ForegroundColor Yellow
  "`n===== $name =====" | Out-File $log -Append -Encoding utf8
  & $cmd 2>&1 | ForEach-Object { "$_" } | Tee-Object -Variable out | Write-Host
  $out | Out-File $log -Append -Encoding utf8
  if ($LASTEXITCODE -ne 0) { "!!! 실패: $name (코드 $LASTEXITCODE)" | Out-File $log -Append -Encoding utf8
    Write-Host "실패: $name — 창을 닫지 말고 Claude에게 알려 주세요" -ForegroundColor Red; Read-Host "엔터를 누르면 닫힙니다"; exit 1 }
}
Step "1 git pull" { git pull --ff-only }
Step "2 edge-tts 확인" { & $py -c "import edge_tts" ; if ($LASTEXITCODE -ne 0) { & $py -m pip install edge-tts imageio-ffmpeg pillow numpy } }
Step "3 음성 합성·BGM 믹스" { & $py -u synth_audio.py }
Step "4 읽기용 대본 시각" { & $py -u make_script_preview.py }
Step "5 미리보기 프레임" { & $py -u make_video.py --preview }
Step "6 30분 영상 렌더" { & $py -u make_video.py }
Step "7 썸네일" { & $py -u make_thumb.py }
Step "8 검증" { & $py -u verify_video.py }
Step "9 기록·커밋·푸시" { & $py -u finalize_v2.py }
"=== 끝 $(Get-Date)" | Out-File $log -Append -Encoding utf8
Write-Host "`n모두 끝났습니다. 이 창은 닫으셔도 됩니다." -ForegroundColor Green
Read-Host "엔터를 누르면 닫힙니다"
