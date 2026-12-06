[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$FixtureBase,
    [ValidateSet('Pilot','Summary','Detailed','All')][string]$Stage = 'Pilot',
    [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\RimWorld',
    [string]$GameExe,
    [string]$BuildManifest,
    [ValidateRange(60,7200)][int]$TimeoutSeconds = 1800,
    [string]$Output
)
$ErrorActionPreference = 'Stop'
$base = (Resolve-Path -LiteralPath $FixtureBase).Path
$descriptor = (Get-Content -LiteralPath (Join-Path $base 'fixture-base.txt') -Raw).Trim().Split(',')
if ($descriptor.Count -ne 13 -or $descriptor[0] -cne 'ao.fixture-base.v1' -or $descriptor[1] -cne 'C') {
    throw 'Use the original prepared C fixture root, not a measurement run.'
}
if (Get-Process -Name 'RimWorld*' -ErrorAction SilentlyContinue) { throw 'Close all RimWorld clients first.' }
if (-not $Output) {
    $Output = Join-Path (Join-Path $env:USERPROFILE 'Downloads') ("ao-performance-$Stage-" + (Get-Date -Format 'yyyyMMdd-HHmmss-fff') + '.zip')
}
$Output = [IO.Path]::GetFullPath($Output)
$parent = Join-Path $env:LOCALAPPDATA 'AO-DuctDiagnostics\isolated-regression'
$parentFull = [IO.Path]::GetFullPath($parent).TrimEnd('\') + '\'
if ($Output.StartsWith($parentFull, [StringComparison]::OrdinalIgnoreCase)) { throw 'Output must be outside the regression root.' }
$recordPath = [IO.Path]::ChangeExtension($Output, '.batch.json')
if ((Test-Path -LiteralPath $Output) -or (Test-Path -LiteralPath $recordPath)) { throw 'Output or batch record already exists.' }
if (-not (Test-Path -LiteralPath (Split-Path $Output -Parent) -PathType Container)) { throw 'Output directory must exist.' }
$plan = @()
$active = @('Legacy','RhsOnly','CoupledCoarse')
$summary = @(
    @{Scenario='Default'; Solver='Legacy'},
    @{Scenario='R09'; Solver='CoupledCoarse'},
    @{Scenario='Default'; Solver='RhsOnly'},
    @{Scenario='R09'; Solver='Legacy'},
    @{Scenario='Default'; Solver='CoupledCoarse'}
)
if ($Stage -eq 'Pilot') {
    # Full-length, separate numerical preflight: no warmup, no timing evidence.
    foreach ($solver in $active) {
        $plan += @{Profile='Off'; Scenario='Default'; Solver=$solver; Block=1; Warmup=0; Measure=500}
    }
}
if ($Stage -in @('Summary','All')) {
    # Rotate workloads/modes across blocks; do not run all repeats of a mode consecutively.
    foreach ($block in 1..3) {
        for ($j=0; $j -lt $summary.Count; $j++) {
            $case = $summary[($j + 2*($block-1)) % $summary.Count]
            $plan += @{Profile='Summary'; Scenario=$case.Scenario; Solver=$case.Solver; Block=$block; Warmup=100; Measure=400}
        }
    }
}
if ($Stage -in @('Detailed','All')) {
    foreach ($block in 1..2) {
        for ($j=0; $j -lt $active.Count; $j++) {
            $k = if ($block -eq 1) { $j } else { $active.Count - 1 - $j }
            $plan += @{Profile='Detailed'; Scenario='Default'; Solver=$active[$k]; Block=$block; Warmup=100; Measure=400}
        }
    }
}
$common = @{FixtureBase=$base; DuctPressurePa=200; LobePressureDifferencePa=200; GameDir=$GameDir; TimeoutSeconds=$TimeoutSeconds; CloseOnCompletion=$true}
if ($GameExe) { $common.GameExe = $GameExe }
if ($BuildManifest) { $common.BuildManifest = $BuildManifest }
$machine = [ordered]@{ osVersion=[Environment]::OSVersion.VersionString; logicalProcessors=[Environment]::ProcessorCount; cpu=$null; ramBytes=$null; powerPlan=$null }
try {
    $machine.cpu = @((Get-CimInstance Win32_Processor -ErrorAction Stop) | ForEach-Object { $_.Name.Trim() })
    $machine.ramBytes = [long](Get-CimInstance Win32_ComputerSystem -ErrorAction Stop).TotalPhysicalMemory
} catch { Write-Warning "Optional hardware information unavailable: $_" }
try {
    $machine.powerPlan = (& powercfg /GETACTIVESCHEME 2>$null | Out-String).Trim()
} catch { Write-Warning 'Optional power-plan information unavailable.' }
$batch = [ordered]@{
    schema='ao.performance-batch.v1'; stage=$Stage; startedUtc=[DateTime]::UtcNow.ToString('o')
    fixtureSaveSha256=$descriptor[12]; machine=$machine; plan=$plan; attempts=@()
    status='running'; exportedZip=$null
}
function Save-Batch {
    $batch | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $recordPath -Encoding UTF8
}
Save-Batch
$ids = @()
$identity = $null
try {
    foreach ($case in $plan) {
        if (Get-Process -Name 'RimWorld*' -ErrorAction SilentlyContinue) { throw 'Unexpected running client; refusing another run.' }
        $before = @()
        if (Test-Path -LiteralPath $parent) { $before = @(Get-ChildItem -LiteralPath $parent -Directory | ForEach-Object Name) }
        $attempt = [ordered]@{case=$case; startedUtc=[DateTime]::UtcNow.ToString('o'); status='running'; runIds=@()}
        $batch.attempts += $attempt
        Save-Batch
        Write-Host ("Performance {0}/{1}: {2} {3} {4} block {5}" -f $batch.attempts.Count,$plan.Count,$case.Profile,$case.Scenario,$case.Solver,$case.Block)
        try {
            & (Join-Path $PSScriptRoot 'RunRegression.ps1') @common -Solver $case.Solver -Scenario $case.Scenario -Profile $case.Profile -Warmup $case.Warmup -Measure $case.Measure
            $attempt.status = 'launcher_pass'
        } catch {
            $attempt.status = 'launcher_failed'
            $attempt['error'] = $_.ToString()
            throw
        } finally {
            $new = @()
            if (Test-Path -LiteralPath $parent) {
                $new = @(Get-ChildItem -LiteralPath $parent -Directory | Where-Object {
                    $_.Name -notin $before -and $_.Name -match '^\d{8}_\d{6}_\d{3}_[0-9a-f]{32}$'
                } | ForEach-Object Name)
            }
            $attempt.runIds = $new
            $ids += $new
            Save-Batch
        }
        if ($new.Count -ne 1) { throw 'Expected exactly one newly created isolated directory. Stop; review the batch record.' }
        $launch = Get-Content -LiteralPath (Join-Path (Join-Path $parent $new[0]) 'launcher.json') -Raw | ConvertFrom-Json
        if ($launch.fixture -ne 'C' -or $launch.solver -ne $case.Solver -or $launch.scenario -ne $case.Scenario -or $launch.profile -ne $case.Profile -or $launch.warmup -ne $case.Warmup -or $launch.measure -ne $case.Measure -or $launch.baseSaveSha256 -ne $descriptor[12]) {
            throw 'Unexpected launcher identity; review the batch record.'
        }
        $key = @($launch.revision,$launch.assemblyMvid,$launch.assemblySha256,$launch.gameVersion,$launch.baseSaveSha256) -join '|'
        if ($null -eq $identity) { $identity = $key }
        elseif ($identity -cne $key) { throw 'Build/save identity changed during batch. Do not pool these runs.' }
    }
    & (Join-Path $PSScriptRoot 'ExportRegression.ps1') -RunIds $ids -AllRuns -Output $Output -IncludeTrackedDiff
    $batch.status = 'exported'
    $batch.exportedZip = $Output
} catch {
    $batch.status = 'stopped'
    $batch['error'] = $_.ToString()
    Write-Warning "Batch stopped. Do not close unrelated processes. After reviewing and closing the isolated client, use the recorded run IDs with ExportRegression.ps1 -AllRuns -IncludeIncomplete -IncludePlayerLog."
    throw
} finally {
    $batch['endedUtc'] = [DateTime]::UtcNow.ToString('o')
    Save-Batch
    Write-Host "Batch record: $recordPath"
}
Write-Host "Evidence ZIP: $Output"
