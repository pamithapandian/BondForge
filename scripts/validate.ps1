$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw 'Run .\scripts\setup.ps1 first.' }
$env:PYTHONPATH = Join-Path $projectRoot 'src'
New-Item -ItemType Directory -Force -Path 'reports' | Out-Null

& $python -m pytest -q --junitxml=reports/pytest_results.xml
if ($LASTEXITCODE -ne 0) { throw "Pytest failed with exit code $LASTEXITCODE." }

$validationDate = Get-Date -Format 'yyyy-MM-dd'
& $python -m bondforge.validation.report_generator --output-dir reports --validation-date $validationDate --pytest-junitxml reports/pytest_results.xml
if ($LASTEXITCODE -ne 0) { throw "Validation report generation failed with exit code $LASTEXITCODE." }

& $python scripts/benchmark.py --output reports/benchmark_latest.json
if ($LASTEXITCODE -ne 0) { throw "Benchmark run failed with exit code $LASTEXITCODE." }

Write-Host 'Validation complete. See reports/ for pytest, reference-validation, and benchmark results.'
