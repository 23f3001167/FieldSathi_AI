Set-Location "$PSScriptRoot\.."
node -v
npm.cmd -v
git --version
.venv\Scripts\python -V
.venv\Scripts\alembic current
docker compose version
docker compose config --quiet
Test-Path var/models/tiny/model.bin
Get-CimInstance Win32_VideoController | Select-Object Name
