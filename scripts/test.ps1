$ErrorActionPreference="Stop"
Set-Location "$PSScriptRoot\.."
$env:Path="$pwd\.venv\Scripts;$env:Path"
function Invoke-Check([scriptblock]$Task){ & $Task; if($LASTEXITCODE){throw "Check failed: $Task"} }
Invoke-Check {ruff check backend}
Invoke-Check {python -m pytest -q -s backend/tests}
Invoke-Check {docker compose config --quiet}
Set-Location frontend
Invoke-Check {npm.cmd run lint}
Invoke-Check {npm.cmd run check}
Invoke-Check {npm.cmd run build}
Invoke-Check {npm.cmd test -- --reporter=line}
Set-Location "$PSScriptRoot\.."
