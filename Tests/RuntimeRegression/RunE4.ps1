[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)][string]$FixtureC,
    [Parameter(Mandatory=$true)][string]$FixtureB,
    [string]$Output = (Join-Path $env:USERPROFILE 'Downloads\AO-E4-performance.zip'),
    [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\RimWorld',
    [string]$GameExe,
    [string]$BuildManifest,
    [ValidateRange(60,7200)][int]$TimeoutSeconds = 1800
)
$ErrorActionPreference = 'Stop'
$Output = [IO.Path]::GetFullPath($Output)
if (Test-Path -LiteralPath $Output) { throw 'Output already exists; use a new path.' }
$recordPath = [IO.Path]::ChangeExtension($Output, '.batch.json')
if (Test-Path -LiteralPath $recordPath) { throw 'Batch record already exists.' }
if (Get-Process -Name 'RimWorld*' -ErrorAction SilentlyContinue) { throw 'Close RimWorld before this isolated batch.' }
foreach ($pair in @(@{Root=$FixtureC;Name='C'},@{Root=$FixtureB;Name='B'})) {
    $fields = (Get-Content -LiteralPath (Join-Path $pair.Root 'fixture-base.txt') -Raw).Trim().Split(',')
    if ($fields.Count -ne 13 -or $fields[1] -ne $pair.Name -or $fields[0] -ne $(if ($pair.Name -eq 'B') { 'ao.fixture-base.v4' } else { 'ao.fixture-base.v1' })) { throw "Wrong prepared fixture: $($pair.Name)" }
    if ($pair.Name -eq 'C' -and ($fields[2..5] -join ',') -ne '12,12,9,1') { throw 'E4 requires original default C geometry.' }
}
$common = @{GameDir=$GameDir;TimeoutSeconds=$TimeoutSeconds;CloseOnCompletion=$true;CloseOnValidationFailure=$true;DuctPressurePa=200;LobePressureDifferencePa=200}
if ($GameExe) { $common.GameExe = $GameExe }
if ($BuildManifest) { $common.BuildManifest = $BuildManifest }
$plan = @()
# Rotate the matched numerical arms across two independent process launches.
foreach ($block in 1..2) {
    $arms = if ($block -eq 1) { @('Legacy','Coarse','Atmospheric','Multi') } else { @('Multi','Atmospheric','Coarse','Legacy') }
    foreach ($arm in $arms) { $plan += @{Kind='RuntimeC';Arm=$arm;Block=$block} }
    $arms = if ($block -eq 1) { @('Legacy','Coarse') } else { @('Coarse','Legacy') }
    foreach ($arm in $arms) { $plan += @{Kind='Summary';Arm=$arm;Block=$block} }
}
foreach ($arm in @('Legacy','Coarse')) { $plan += @{Kind='Detailed';Arm=$arm;Block=1} }
foreach ($arm in @('Atmospheric','Multi')) { $plan += @{Kind='TraceB';Arm=$arm;Block=1} }
foreach ($arm in @('Baseline','PostSmooth','Terminal')) { $plan += @{Kind='Frozen';Arm=$arm;Block=1} }
$parent = Join-Path $env:LOCALAPPDATA 'AO-DuctDiagnostics\isolated-regression'
$ids = @()
$batch = [ordered]@{schema='ao.e4-batch.v1';startedUtc=[DateTime]::UtcNow.ToString('o');plan=$plan;attempts=@();status='running';logicalProcessors=[Environment]::ProcessorCount;cpu=$null;powerPlan=$null}
try { $batch.cpu = @((Get-CimInstance Win32_Processor -ErrorAction Stop) | ForEach-Object {$_.Name.Trim()}) } catch { Write-Warning 'CPU metadata unavailable' }
try { $batch.powerPlan = (& powercfg /GETACTIVESCHEME 2>$null | Out-String).Trim() } catch { Write-Warning 'Power plan metadata unavailable' }
function Save-Batch { $batch | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $recordPath -Encoding UTF8 }
Save-Batch
try {
    foreach ($case in $plan) {
        if (Get-Process -Name 'RimWorld*' -ErrorAction SilentlyContinue) { throw 'Unexpected running game; batch stopped.' }
        $before = @(Get-ChildItem -LiteralPath $parent -Directory | ForEach-Object Name)
        $attempt = [ordered]@{case=$case;status='running';runIds=@();startedUtc=[DateTime]::UtcNow.ToString('o')}
        $batch.attempts += $attempt; Save-Batch
        $p = $common.Clone(); $p.FixtureBase=$FixtureC; $p.Solver='CoupledCoarse'
        if ($case.Arm -eq 'Legacy') { $p.Solver='Legacy' }
        if ($case.Kind -in @('Summary','Detailed')) {
            $p.Profile=$case.Kind; $p.Warmup=100; $p.Measure=400
        } else {
            $p.E4Timing=$true; $p.Measure=100
            if ($case.Arm -in @('Atmospheric','Multi')) { $p.AtmosphericCorrection=$true }
            if ($case.Arm -eq 'Multi') { $p.MultiAggregate=$true }
            if ($case.Kind -eq 'TraceB') { $p.FixtureBase=$FixtureB; $p.MatrixTrace=$true; $p.Measure=40; $p.VentTransition=$true; $p.FanSchedule='0:100'; $p.VentSchedule='0:0,10:1,30:0' }
            if ($case.Kind -eq 'Frozen') {
                $p.Measure=1; $p.FrozenPressure=$true; $p.FrozenCoupled=$true; $p.AtmosphericCorrection=$true
                if ($case.Arm -in @('PostSmooth','Terminal')) { $p.FrozenPostSmooth=$true }
                if ($case.Arm -eq 'Terminal') { $p.FrozenTerminalProjection=$true }
            }
        }
        Write-Host ("E4 {0}/{1}: {2} {3}, block {4}" -f $batch.attempts.Count,$plan.Count,$case.Kind,$case.Arm,$case.Block)
        try {
            # The existing launcher throws on validation failure and owns closure.
            & (Join-Path $PSScriptRoot 'RunRegression.ps1') @p
            $attempt.status='launcher_pass'
        } catch { $attempt.status='launcher_failed'; $attempt['error']=$_.ToString(); throw }
        finally {
            $new = @(Get-ChildItem -LiteralPath $parent -Directory | Where-Object {$_.Name -notin $before -and $_.Name -match '^\d{8}_\d{6}_\d{3}_[0-9a-f]{32}$'} | ForEach-Object Name)
            $ids += $new; $attempt.runIds=$new; Save-Batch
        }
        if ($new.Count -ne 1) { throw 'Expected exactly one isolated run directory.' }
    }
    $batch.status='completed'
} catch { $batch.status='stopped'; $batch['error']=$_.ToString(); throw }
finally {
    try {
        if ($ids.Count -gt 0) { & (Join-Path $PSScriptRoot 'ExportRegression.ps1') -RunIds $ids -AllRuns -IncludeIncomplete -Output $Output }
    } finally { $batch['endedUtc']=[DateTime]::UtcNow.ToString('o'); Save-Batch }
}
Write-Host "Evidence: $Output ; batch: $recordPath"
