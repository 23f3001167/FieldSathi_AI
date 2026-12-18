$ErrorActionPreference='Stop'
Set-Location "$PSScriptRoot\.."
if (!(Test-Path .env)){
 function New-LocalKey { $buf=New-Object byte[] 32; [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($buf); [BitConverter]::ToString($buf).Replace('-','') }
 @("APP_SECRET=$(New-LocalKey)","DEMO_PASSWORD=$(New-LocalKey)","POSTGRES_PASSWORD=$(New-LocalKey)","DEMO=true") | Set-Content -Encoding Ascii .env
}
if (!(Test-Path .venv)){uv venv --python 3.12}
uv pip install -r backend/requirements.txt
if($LASTEXITCODE){throw 'Python install failed'}
.venv\Scripts\alembic upgrade head
if($LASTEXITCODE){throw 'Migration failed'}
.venv\Scripts\python -m backend.app.seed
if($LASTEXITCODE){throw 'Seed failed'}
if(!$args.Contains('backend')){Set-Location frontend;npm.cmd ci}
Set-Location "$PSScriptRoot\.."
