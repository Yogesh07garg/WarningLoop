$ErrorActionPreference = 'Stop'
Set-Location "$PSScriptRoot/.."
if (-not (Get-Command adb -ErrorAction SilentlyContinue)) { throw 'Use Chrome USB forwarding per docs/PARTICIPANT.md or install Android platform tools.' }
if ((adb get-state 2>$null) -ne 'device') { throw 'Connect one authorized phone.' }
if ((Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8091/).StatusCode -ne 200) { throw 'Start scripts/start.ps1 -PhoneTrial first.' }
adb reverse --no-rebind tcp:8091 tcp:8091
if ($LASTEXITCODE) { throw 'Port unavailable. Check current forwarding.' }
try {
  $folder=New-Item -ItemType Directory -Force evidence/private
  $file=Join-Path $folder.FullName ("android-"+(Get-Date -Format yyyyMMdd-HHmmss)+".jsonl")
  Write-Host 'Open http://localhost:8091 on the phone. Follow docs/PARTICIPANT.md. Enter P, F or U for each observation.'
  foreach ($step in 'secure-context','install','household-audio-en-hi','offline-reload-reopen','restore-two-requests','duplicate-retry','conflict-review','gps-deny-grant-stop-revoke','revoked-contact-conflict','talkback-focus-zoom','map-1000-filter-parity','reviewer-negation-severity','gps-latency-stop-battery') {
    do { $result=Read-Host $step } until ($result -in 'P','F','U')
    @{observed=(Get-Date).ToUniversalTime().ToString('o');step=$step;manual=$result} | ConvertTo-Json -Compress | Add-Content -LiteralPath $file
  }
} finally {
  adb reverse --remove tcp:8091
}
