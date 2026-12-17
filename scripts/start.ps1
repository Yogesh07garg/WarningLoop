param([switch]$PhoneTrial)
Set-Location "$PSScriptRoot/.."
$env:LOCAL_DRILL="1"
$entry = 'scripts.rehearsal:app'
if ($PhoneTrial) { $entry = 'scripts.phone_trial:app' }
.venv\Scripts\python -m uvicorn $entry --host 127.0.0.1 --port 8091 --no-access-log
