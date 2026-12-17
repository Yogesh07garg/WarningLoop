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
$dir=New-Item -ItemType Directory -Force .local/trial42
Copy-Item tests/local_lambda.py $dir
Copy-Item backend/*.py $dir
@"
FROM warningloop:verified-base
COPY *.py backend/
COPY local_lambda.py .
CMD ["local_lambda.handler"]
"@ | Set-Content .local/trial42/Dockerfile
docker build --network none -t warningloop:trial42 .local/trial42
if ($LASTEXITCODE) { throw 'Build failed' }
docker network create --internal wl42
if ($LASTEXITCODE) { throw 'Network unavailable' }
try {
  $id=docker run --pull never --rm -d --network wl42 --network-alias wl-db amazon/dynamodb-local:latest
  if ($LASTEXITCODE) { throw 'No DynamoDB Local' }
  try {
    Start-Sleep 4
    $result = .local/sam42/Scripts/sam.exe local invoke Trial -t tests/local.yaml --docker-network wl42 --skip-pull-image --no-event --region ap-south-1
    $result
    if ($LASTEXITCODE -or ($result | ConvertFrom-Json).mode -ne 'LOCAL DRILL') { throw 'Trial failed' }
    '{"verify":true}' | Set-Content .local/verify42.json
    $check = .local/sam42/Scripts/sam.exe local invoke Trial -t tests/local.yaml --docker-network wl42 --skip-pull-image -e .local/verify42.json --region ap-south-1
    $check
    if ($LASTEXITCODE -or ($check | ConvertFrom-Json).mode -ne 'RESTORED') { throw 'Restart failed' }
  } finally { docker stop $id }
} finally { docker network rm wl42 }
