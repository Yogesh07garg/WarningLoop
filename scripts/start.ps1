Set-Location "$PSScriptRoot/.."
$env:LOCAL_DRILL="1"
.venv\Scripts\python -m uvicorn scripts.rehearsal:app --host 127.0.0.1 --port 8091 --no-access-log
