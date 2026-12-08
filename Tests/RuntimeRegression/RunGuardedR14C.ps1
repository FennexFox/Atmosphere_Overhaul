[CmdletBinding()]
param(
    [string]$FixtureBase,
    [string]$Output = (Join-Path $env:USERPROFILE 'Downloads\AO-phase35c-guarded-r14c.zip')
)
$ErrorActionPreference = 'Stop'
$parent = Join-Path $env:LOCALAPPDATA 'AO-DuctDiagnostics\isolated-regression'
$expected = '989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD'
if (-not $FixtureBase) {
    $matches = @(Get-ChildItem -LiteralPath $parent -Directory | Where-Object {
        $manifest = Join-Path $_.FullName 'fixture-base.txt'
        $launcher = Join-Path $_.FullName 'launcher.json'
        $save = Join-Path $_.FullName 'Saves\ao-regression-fixture.rws'
        if ((Test-Path -LiteralPath $manifest) -and (Test-Path -LiteralPath $launcher) -and (Test-Path -LiteralPath $save)) {
            $f = (Get-Content -LiteralPath $manifest -Raw).Trim().Split(',')
            $l = Get-Content -LiteralPath $launcher -Raw | ConvertFrom-Json
            $f.Count -eq 13 -and $f[0] -eq 'ao.fixture-base.v4' -and $f[1] -eq 'B' -and $f[12] -eq $expected -and $l.operation -eq 'prepare' -and (Get-FileHash -LiteralPath $save -Algorithm SHA256).Hash -eq $expected
        } else { $false }
    } | Sort-Object Name)
    if ($matches.Count -eq 0) { throw 'Historical B v4 prepared save not found. Matched R14-C is BLOCKED; do not substitute another save.' }
    $FixtureBase = $matches[0].FullName
}
Write-Host "Historical prepared fixture: $FixtureBase"
$old = @(Get-ChildItem -LiteralPath $parent -Directory | Select-Object -ExpandProperty Name)
$params = @{FixtureBase=$FixtureBase; Solver='RhsOnly'; GuardedPortBlock=$true; JacobiSweeps=23;
    DuctPressurePa=1; LobePressureDifferencePa=1; Measure=1; CloseOnCompletion=$true;
    CloseOnValidationFailure=$true; FanSchedule='0:0'; VentSchedule='0:0'; DoorSchedule='0:0';
    GrillePort='insideA'; GrilleSchedule='0:1'; DuctSchedule='0:1'}
$runError = $null
try {
    foreach ($divisor in @(1,128)) {
        Write-Host "Guarded R14-C divisor $divisor"
        & (Join-Path $PSScriptRoot 'RunRegression.ps1') @params -StiffnessDivisor $divisor
        # RunRegression throws on any failed ordinary or guarded validator.
    }
} catch { $runError = $_; Write-Warning "Stopped before any further trial: $($_.Exception.Message)" }
$ids = @(Get-ChildItem -LiteralPath $parent -Directory | Where-Object {
    $_.Name -notin $old -and (Test-Path -LiteralPath (Join-Path $_.FullName 'launcher.json'))
} | Where-Object {
    $l = Get-Content -LiteralPath (Join-Path $_.FullName 'launcher.json') -Raw | ConvertFrom-Json
    $l.operation -eq 'run' -and $l.guardedPortBlock -eq $true -and $l.fixture -eq 'B' -and $l.baseSaveSha256 -eq $expected -and $l.stiffnessDivisor -in @(1,128)
} | Select-Object -ExpandProperty Name)
$exportError = $null
if ($ids.Count -gt 0) {
    Write-Host ('Retained run IDs: ' + ($ids -join ', '))
    try {
        & (Join-Path $PSScriptRoot 'ExportRegression.ps1') -RunIds $ids -AllRuns -IncludeIncomplete -IncludePlayerLog -Output $Output
    } catch { $exportError = $_; Write-Warning "Evidence retained in run directories; export failed: $($_.Exception.Message)" }
}
if ($null -ne $runError) { throw $runError }
if ($null -ne $exportError) { throw $exportError }
if ($ids.Count -ne 2) { throw "Expected two guarded R14-C run roots; found $($ids.Count)." }
