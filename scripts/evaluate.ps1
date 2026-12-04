$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot
$timer = [System.Diagnostics.Stopwatch]::StartNew()
$step = 'initialization'
$failure = $null
$backendProcess = $null
$createdPythonEnvironment = $false
$pytestSummary = $null
$referenceSummary = $null
$demandResult = $null
$arcResult = $null
$summaryPath = Join-Path $projectRoot 'reports\evaluation_latest.json'
$python = Join-Path $projectRoot '.venv\Scripts\python.exe'
$apiBase = $null

function Assert-LastExit([string]$description) {
    if ($LASTEXITCODE -ne 0) { throw "$description failed with exit code $LASTEXITCODE." }
}

try {
    $step = 'environment checks'
    $nodeCommand = Get-Command node.exe -ErrorAction SilentlyContinue
    $npmCommand = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if (-not $nodeCommand -or -not $npmCommand) {
        $nodeDirectory = 'C:\Program Files\nodejs'
        if ((Test-Path (Join-Path $nodeDirectory 'node.exe')) -and (Test-Path (Join-Path $nodeDirectory 'npm.cmd'))) {
            $env:Path = "$nodeDirectory;$env:Path"
            $nodeCommand = Get-Command node.exe -ErrorAction SilentlyContinue
            $npmCommand = Get-Command npm.cmd -ErrorAction SilentlyContinue
        }
    }
    if (-not (Get-Command py.exe -ErrorAction SilentlyContinue) -and -not (Test-Path $python)) {
        throw 'Python 3.13 was not found. Install Python 3.13 and ensure the py launcher is available.'
    }
    if (-not $nodeCommand -or -not $npmCommand) {
        throw 'Node.js and npm were not found. Install Node.js 20.19+ or 22.12+ and reopen PowerShell.'
    }
    $nodeVersion = (& node.exe --version | Out-String).Trim()
    $pythonVersion = if (Test-Path $python) { (& $python --version | Out-String).Trim() } else { '' }
    if (-not (Test-Path $python)) {
        if (Test-Path (Join-Path $projectRoot '.venv')) {
            throw 'The existing .venv is incomplete. The evaluator will not modify it; repair or recreate it explicitly, then rerun.'
        }
        $step = 'Python environment setup'
        & (Join-Path $projectRoot 'scripts\setup.ps1')
        if (-not (Test-Path $python)) { throw 'scripts/setup.ps1 completed without creating the expected .venv interpreter.' }
        $createdPythonEnvironment = $true
        $pythonVersion = (& $python --version | Out-String).Trim()
    }
    if ($pythonVersion -notmatch '^Python 3\.13\.') { throw "Expected Python 3.13 in .venv; found '$pythonVersion'." }
    $env:PYTHONPATH = Join-Path $projectRoot 'src'
    & $python -c "import fastapi, httpx, hypothesis, pytest; print('Backend dependencies: available')"
    if ($LASTEXITCODE -ne 0) {
        if (-not $createdPythonEnvironment) {
            throw 'Required pinned packages are missing from the existing .venv. The evaluator will not modify it; install requirements.txt explicitly, then rerun.'
        }
        $step = 'Python dependency setup'
        & (Join-Path $projectRoot 'scripts\setup.ps1')
        & $python -c "import fastapi, httpx, hypothesis, pytest"
        Assert-LastExit 'Pinned backend dependency check'
    }
    & $python -c "import QuantLib; print('QuantLib reference dependency:', QuantLib.__version__)"
    if ($LASTEXITCODE -ne 0) {
        if (-not $createdPythonEnvironment) {
            throw 'QuantLib is required for this evaluation but is absent from the existing .venv. The evaluator will not modify it; install requirements-validation.txt explicitly, then rerun.'
        }
        $step = 'QuantLib reference dependency setup'
        & $python -m pip install -r requirements-validation.txt
        Assert-LastExit 'Pinned optional reference dependency installation'
    }
    & $python -m pip check
    Assert-LastExit 'Python dependency consistency check'

    $step = 'frontend dependency verification'
    if (-not (Test-Path (Join-Path $projectRoot 'frontend\node_modules'))) {
        Push-Location (Join-Path $projectRoot 'frontend')
        try { & $npmCommand.Source ci; Assert-LastExit 'npm ci using frontend/package-lock.json' }
        finally { Pop-Location }
    }
    Push-Location (Join-Path $projectRoot 'frontend')
    try {
        & $python (Join-Path $projectRoot 'scripts\check_frontend_lock.py')
        Assert-LastExit 'Frontend package-lock consistency check'
        & $npmCommand.Source ls --depth=0
        Assert-LastExit 'Installed frontend dependency check'
    } finally { Pop-Location }

    $step = 'backend startup and health check'
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 0)
    $listener.Start()
    $port = ([System.Net.IPEndPoint]$listener.LocalEndpoint).Port
    $listener.Stop()
    $apiBase = "http://127.0.0.1:$port"
    $backendProcess = Start-Process -FilePath $python -ArgumentList @('-m','uvicorn','bondforge.main:create_app','--factory','--host','127.0.0.1','--port',"$port") -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru
    $healthy = $false
    for ($attempt = 0; $attempt -lt 40; $attempt++) {
        if ($backendProcess.HasExited) { throw "Backend process exited early with code $($backendProcess.ExitCode)." }
        try {
            $health = Invoke-RestMethod -Uri "$apiBase/health" -TimeoutSec 2
            if ($health.status -eq 'ok') { $healthy = $true; break }
        } catch { Start-Sleep -Milliseconds 250 }
    }
    if (-not $healthy) { throw "Backend did not become healthy at $apiBase/health within 10 seconds." }

    $step = 'representative bond pricing API workflow'
    $request = @{
        bond = @{ issue_date='2024-01-31'; settlement_date='2024-01-31'; maturity_date='2029-01-31'; coupon_frequency=2; coupon_rate='0.05'; face_value='1000'; day_count='ACT/ACT ICMA'; business_day_convention='unadjusted'; end_of_month=$true }
        currency='USD'; compounding='semiannual'; yield_rate='0.05'
    } | ConvertTo-Json -Depth 5
    $priceResult = Invoke-RestMethod -Method Post -Uri "$apiBase/api/v1/pricing/price" -ContentType 'application/json' -Body $request -TimeoutSec 20
    if ($null -eq $priceResult.dirty_price -or $null -eq $priceResult.clean_price) { throw 'Pricing workflow response omitted dirty_price or clean_price.' }
    if ([decimal]$priceResult.dirty_price -le 0) { throw 'Pricing workflow returned a non-positive dirty price.' }
    if ([math]::Abs(([double]$priceResult.dirty_price) - 1000.0) -gt 1e-9) { throw 'Par pricing sample differs from the expected USD 1,000 within 1e-9.' }
    if ([math]::Abs(([double]$priceResult.clean_price) - (([double]$priceResult.dirty_price) - ([double]$priceResult.accrued_interest))) -gt 1e-12) { throw 'Pricing response violates clean = dirty - accrued interest.' }
    if ($priceResult.present_value_breakdown.Count -ne 10) { throw 'Five-year semiannual sample should return ten future coupon/principal cash flows.' }

    $step = 'demand response scenario API workflow'
    $scenarioBody = @{
        base_price='100'; base_quantity='500'; elasticity='-1.2'; scenario_prices=@('90','100','110')
        base_source='observed'; elasticity_source='synthetic'
    } | ConvertTo-Json -Depth 4
    $demandResult = Invoke-RestMethod -Method Post -Uri "$apiBase/api/v1/demand/scenarios" -ContentType 'application/json' -Body $scenarioBody -TimeoutSec 20
    if ($demandResult.model -ne 'constant_elasticity' -or $demandResult.projections.Count -ne 3) { throw 'Demand scenarios response has an unexpected model or scenario count.' }
    if ($demandResult.base_source -ne 'observed' -or $demandResult.elasticity_source -ne 'synthetic') { throw 'Demand response did not preserve separate base and elasticity provenance.' }
    if ($demandResult.interpretation -notmatch 'modeled, not observations') { throw 'Demand scenario response is missing its modeled-output label.' }
    $quantity90 = [double]$demandResult.projections[0].quantity
    $quantity100 = [double]$demandResult.projections[1].quantity
    $quantity110 = [double]$demandResult.projections[2].quantity
    $expected90 = 500.0 * [math]::Pow(0.9, -1.2)
    $expected110 = 500.0 * [math]::Pow(1.1, -1.2)
    if ([math]::Abs($quantity100 - 500.0) -gt 1e-12 -or [math]::Abs($quantity90 - $expected90) -gt 1e-9 -or [math]::Abs($quantity110 - $expected110) -gt 1e-9 -or -not ($quantity90 -gt $quantity100 -and $quantity100 -gt $quantity110)) {
        throw 'Demand scenarios failed the constant-elasticity numeric behavior checks.'
    }

    $step = 'demand arc-elasticity API workflow'
    $arcBody = @{ first_price='100'; first_quantity='1000'; second_price='110'; second_quantity='900'; source='observed' } | ConvertTo-Json -Depth 3
    $arcResult = Invoke-RestMethod -Method Post -Uri "$apiBase/api/v1/demand/arc-elasticity" -ContentType 'application/json' -Body $arcBody -TimeoutSec 20
    if ($arcResult.method -ne 'midpoint_arc' -or $arcResult.source -ne 'observed') { throw 'Arc elasticity response has an unexpected calculation method or provenance.' }
    if ([math]::Abs(([double]$arcResult.elasticity) - (-1.1052631578947368)) -gt 1e-12) { throw 'Arc elasticity differs from the midpoint formula for the evaluation observations.' }

    $step = 'backend unit, integration, property and reference validation'
    New-Item -ItemType Directory -Force -Path (Join-Path $projectRoot 'reports') | Out-Null
    & $python -m pytest -q --junitxml=reports/pytest_results.xml
    Assert-LastExit 'Full backend pytest suite'
    $validationDate = Get-Date -Format 'yyyy-MM-dd'
    & $python -m bondforge.validation.report_generator --output-dir reports --validation-date $validationDate --pytest-junitxml reports/pytest_results.xml
    Assert-LastExit 'Independent reference validation report generation'
    $junit = [xml](Get-Content -LiteralPath 'reports/pytest_results.xml' -Raw)
    $suite = $junit.SelectSingleNode('/testsuites/testsuite')
    $pytestSummary = @{ tests=[int]$suite.tests; failures=[int]$suite.failures; errors=[int]$suite.errors; skipped=[int]$suite.skipped }
    if ($pytestSummary.failures -gt 0 -or $pytestSummary.errors -gt 0) { throw 'JUnit report contains failed or errored test cases.' }
    $validation = Get-Content -LiteralPath 'reports/validation_results.json' -Raw | ConvertFrom-Json
    $referenceSummary = $validation.summary
    if ($referenceSummary.failed -gt 0) { throw 'QuantLib reference validation report contains failed comparisons.' }
    & $python scripts/benchmark.py --output reports/benchmark_latest.json
    Assert-LastExit 'Existing baseline benchmark harness'
    & $python scripts/benchmark_matrix.py --output reports/benchmark_matrix_latest.json
    Assert-LastExit 'Expanded benchmark matrix'

    $step = 'frontend typecheck and production build'
    Push-Location (Join-Path $projectRoot 'frontend')
    try {
        & $npmCommand.Source run typecheck
        Assert-LastExit 'Frontend TypeScript typecheck'
        & $npmCommand.Source run build
        Assert-LastExit 'Frontend production build'
    } finally { Pop-Location }
} catch {
    $failure = "${step}: $($_.Exception.Message)"
} finally {
    if ($backendProcess -and -not $backendProcess.HasExited) {
        Stop-Process -Id $backendProcess.Id -Force -ErrorAction SilentlyContinue
        try { Wait-Process -Id $backendProcess.Id -Timeout 5 -ErrorAction SilentlyContinue } catch { }
    }
    $timer.Stop()
}

$report = [ordered]@{
    status = if ($failure) { 'failed' } else { 'passed' }
    failure = $failure
    elapsed_seconds = [math]::Round($timer.Elapsed.TotalSeconds, 3)
    target_seconds = 180
    within_three_minute_target = (-not $failure -and $timer.Elapsed.TotalSeconds -lt 180)
    python = $pythonVersion
    node = $nodeVersion
    api_base = $apiBase
    sample_dirty_price = if ($priceResult) { [string]$priceResult.dirty_price } else { $null }
    sample_clean_price = if ($priceResult) { [string]$priceResult.clean_price } else { $null }
    sample_demand_quantities = if ($demandResult) { @($demandResult.projections | ForEach-Object { [string]$_.quantity }) } else { $null }
    sample_arc_elasticity = if ($arcResult) { [string]$arcResult.elasticity } else { $null }
    backend_tests = $pytestSummary
    reference_comparisons = $referenceSummary
    note = 'Backend tests, QuantLib comparisons, demand/pricing sample APIs, both benchmark harnesses, frontend dependency/type/build checks are mandatory; failures stop evaluation.'
}
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $summaryPath) | Out-Null
$reportJson = $report | ConvertTo-Json -Depth 5
[System.IO.File]::WriteAllText($summaryPath, $reportJson, [System.Text.UTF8Encoding]::new($false))
Write-Host "Evaluation status: $($report.status.ToUpperInvariant())"
if ($failure) { Write-Host "Failure: $failure" }
Write-Host "Elapsed: $($report.elapsed_seconds) seconds (target: under 180 seconds)"
Write-Host "Report: $summaryPath"
if ($failure) { exit 1 }
if (-not $report.within_three_minute_target) { Write-Host 'The run passed its checks but exceeded the three-minute target.'; exit 2 }
exit 0
