$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Run .\scripts\setup.ps1 first.' }
$env:PYTHONPATH = Join-Path $projectRoot 'src'
& $python -m uvicorn bondforge.main:create_app --factory --host 127.0.0.1 --port 8000 --reload
if ($LASTEXITCODE -ne 0) { throw 'Uvicorn exited with an error.' }
