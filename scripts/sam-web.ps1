$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
$env:AWS_ACCESS_KEY_ID='local'
$env:AWS_SECRET_ACCESS_KEY='local'
$env:AWS_SESSION_TOKEN=$null
$env:AWS_PROFILE=$null
$env:AWS_CONFIG_FILE='NUL'
$env:AWS_SHARED_CREDENTIALS_FILE='NUL'
$env:AWS_EC2_METADATA_DISABLED='true'
$env:SAM_CLI_TELEMETRY='0'
$env:AWS_DEFAULT_REGION='ap-south-1'
if ($env:VITE_API_ORIGIN -or $env:VITE_CLIENT_ID -or $env:VITE_COGNITO_LOGIN -or (Get-ChildItem frontend -Force -Filter '.env*')) {throw 'Use a clean local frontend without hosted settings'}
$env:VITE_SAM_TRIAL='1'
try {
  npm.cmd --prefix frontend run build
  if ($LASTEXITCODE) {throw 'SAM browser build failed'}
  New-Item -ItemType Directory -Force .local/sam-ui | Out-Null
  Copy-Item frontend/dist/* .local/sam-ui -Recurse -Force
} finally {
  $env:VITE_SAM_TRIAL=$null
  npm.cmd --prefix frontend run build
  if ($LASTEXITCODE) {throw 'Restore normal browser build before proceeding'}
}
$dir=New-Item -ItemType Directory -Force .local/web52
Copy-Item data/delhi.xml $dir
Copy-Item tests/local_lambda.py $dir
Copy-Item backend/*.py $dir
@"
FROM warningloop:verified-base
COPY delhi.xml .
COPY *.py backend/
COPY local_lambda.py .
CMD ["local_lambda.handler"]
"@ | Set-Content .local/web52/Dockerfile
docker build --network none -t warningloop:web52 .local/web52
if ($LASTEXITCODE) { throw 'Build failed' }
docker network create --internal wl52
if ($LASTEXITCODE) { throw 'Network unavailable' }
try {
  $id=docker run --pull never --rm -d --network wl52 --network-alias wl-db amazon/dynamodb-local:latest
  if ($LASTEXITCODE) { throw 'No DynamoDB Local' }
  try {
    Start-Sleep 4

    $sam=Start-Process .local/sam42/Scripts/sam.exe -ArgumentList 'local start-lambda -t tests/web.yaml --docker-network wl52 --skip-pull-image --region ap-south-1 --warm-containers EAGER --port 3052' -WindowStyle Hidden -RedirectStandardError .local/web52.err.log -RedirectStandardOutput .local/web52.log -PassThru
    try {
      for ($i=0;$i -lt 60;$i++) {
        if ($sam.HasExited) { throw 'See .local/web52.err.log' }
        try {
          $ready=Invoke-RestMethod -Uri http://127.0.0.1:3052/2015-03-31/functions/Trial/invocations -Method Post -ContentType application/json -Body '{"initialize":true}' -NoProxy
          if ($ready.ready) {break}
          throw 'Initialization failed'
        } catch [System.Net.Http.HttpRequestException] { Start-Sleep 1 }
      }
      if (!$ready.ready) {throw 'SAM unavailable'}
      .venv/Scripts/python -m uvicorn tests.sam_web:app --host 127.0.0.1 --port 8092 --no-access-log
    } finally {
      if (!$sam.HasExited) {taskkill /PID $sam.Id /T /F}
      docker ps -q --filter network=wl52 --filter ancestor=warningloop:rapid-x86_64 | ForEach-Object {docker stop $_}
    }
  } finally { docker stop $id }
} finally { docker network rm wl52 }

