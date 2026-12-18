Set-Location "$PSScriptRoot\.."
if($args.Contains('web')){Set-Location frontend;npm.cmd run dev -- --hostname 127.0.0.1}
else{.venv\Scripts\python -m uvicorn backend.app.main:app --port 8110 --host 127.0.0.1 --no-access-log}
