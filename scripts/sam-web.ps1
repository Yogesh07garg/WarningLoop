param([switch]$Rehearse, [switch]$Alternate)
$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot/.."
$env:WL_ALTERNATE=if ($Alternate) {'1'} else {'0'}
$web=if ($Alternate) {8093} else {8092}
$lambda=if ($Alternate) {3053} else {3052}
$ui=if ($Alternate) {'.local/sam-ui-alt'} else {'.local/sam-ui'}
$network="wl-$web-$PID"
foreach ($port in $web,$lambda) {
  if ([Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners().Port -contains $port) {
    throw "Port $port already in use. Close the previous session or select the other port pair with -Alternate."
  }
}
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
  New-Item -ItemType Directory -Force $ui | Out-Null
  Copy-Item frontend/dist/* $ui -Recurse -Force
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
docker network create --internal $network
if ($LASTEXITCODE) { throw 'Network unavailable' }
try {
  $id=docker run --pull never --rm -d --network $network --network-alias wl-db amazon/dynamodb-local:latest
  if ($LASTEXITCODE) { throw 'No DynamoDB Local' }
  try {
    Start-Sleep 4

    $sam=Start-Process .local/sam42/Scripts/sam.exe -ArgumentList "local start-lambda -t tests/web.yaml --docker-network $network --skip-pull-image --region ap-south-1 --warm-containers EAGER --port $lambda" -WindowStyle Hidden -RedirectStandardError .local/sam-$web.err.log -RedirectStandardOutput .local/sam-$web.log -PassThru
    try {
      $ready=$null
      for ($i=0;$i -lt 60;$i++) {
        if ($sam.HasExited) { throw "See .local/sam-$web.err.log" }
        try {
          $ready=Invoke-RestMethod -Uri http://127.0.0.1:${lambda}/2015-03-31/functions/Trial/invocations -Method Post -ContentType application/json -Body '{"initialize":true}' -NoProxy -TimeoutSec 30
          if ($ready.ready) {break}
          if ($i -ge 2) {throw "Initialization failed. See .local/sam-$web.err.log"}
          Start-Sleep 2
        } catch [System.Net.Http.HttpRequestException] { Start-Sleep 1 }
      }
      if (!$ready.ready) {throw 'SAM unavailable'}
      if ($Rehearse) {
        $run="sam-$web-$(Get-Date -Format yyyyMMdd-HHmmss)-$PID"
        Write-Output "Private screenshot prefix: $run"
        .venv/Scripts/python -m tests.screens $run --sam --launch
      } else {
        .venv/Scripts/python -m uvicorn tests.sam_web:app --host 127.0.0.1 --port $web --no-access-log
      }
      if ($LASTEXITCODE) {throw 'SAM browser session failed'}
    } finally {
      if (!$sam.HasExited) {taskkill /PID $sam.Id /T /F}
      # Another local trial can move the rapid image tag while this session runs.
      # Match the original container config on this disposable network only.
      docker ps -q --filter network=$network | ForEach-Object {
        $container = $_
        $image = docker inspect --format '{{.Config.Image}}' $container
        if ($image -eq 'warningloop:rapid-x86_64') { docker stop $container }
      }
    }
  } finally { docker stop $id }
} finally { docker network rm $network }

