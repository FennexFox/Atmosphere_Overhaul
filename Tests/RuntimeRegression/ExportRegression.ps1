[CmdletBinding()]
param(
    [ValidateSet('All','Legacy','RhsOnly','CoupledCoarse')][string]$Solver = 'All',
    [string[]]$Scenarios,
    [string[]]$RunIds,
    [string]$Mvid,
    [datetime]$Since,
    [switch]$LatestPerScenario,
    [switch]$AllRuns,
    [switch]$IncludeIncomplete,
    [switch]$IncludePlayerLog,
    [switch]$IncludeTrackedDiff,
    [string]$Root = (Join-Path $env:LOCALAPPDATA 'AO-DuctDiagnostics\isolated-regression'),
    [string]$Output
)
$ErrorActionPreference = 'Stop'
if ($LatestPerScenario -and $AllRuns) { throw 'Choose LatestPerScenario or AllRuns, not both.' }
# Export only after the client exits, so incomplete/failed results and logs
# cannot be confused with files still being written by a running experiment.
if (Get-Process -Name 'RimWorld*' -ErrorAction SilentlyContinue) { throw 'Close all RimWorld clients before exporting evidence.' }
if (-not $Output) {
    $downloads = Join-Path $env:USERPROFILE 'Downloads'
    $Output = Join-Path $downloads ('ao-regression-' + $Solver + '-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '.zip')
}
$arguments = @((Join-Path $PSScriptRoot 'export_regression.py'), '--root', $Root, '--output', $Output, '--solver', $Solver)
if ($Scenarios) { $arguments += '--scenarios'; $arguments += $Scenarios }
if ($RunIds) { $arguments += '--run-ids'; $arguments += $RunIds }
if ($Mvid) { $arguments += @('--mvid', $Mvid) }
if ($PSBoundParameters.ContainsKey('Since')) { $arguments += @('--since', $Since.ToString('yyyyMMdd_HHmmss', [Globalization.CultureInfo]::InvariantCulture)) }
if ($AllRuns) { $arguments += '--all-runs' }
if ($IncludeIncomplete) { $arguments += '--include-incomplete' }
if ($IncludePlayerLog) { $arguments += '--include-player-log' }
if ($IncludeTrackedDiff) { $arguments += '--include-tracked-diff' }
& python @arguments
if ($LASTEXITCODE -ne 0) { throw 'Regression evidence export failed.' }
