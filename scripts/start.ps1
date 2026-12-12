$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path (Join-Path $root '.env'))) { Copy-Item (Join-Path $root '.env.example') (Join-Path $root '.env') }
$env:PYTHONPATH = $root
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\task1-knowledge-brain'; python -m uvicorn app.main:app --host 0.0.0.0 --port 8001"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\task3-meeting-to-scope'; python -m uvicorn app.main:app --host 0.0.0.0 --port 8003"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\task2-inbox-agent'; npm install; npm run dev"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\frontend'; npm install; npm run dev -- --host 0.0.0.0"
Write-Host 'ConsultIQ services are starting: frontend 5173, knowledge 8001, inbox 8002, meeting 8003.'
