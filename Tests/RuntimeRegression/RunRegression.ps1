[CmdletBinding()]
param(
    [ValidateSet('A','C')][string]$Fixture = 'A',
    [ValidateSet('Legacy','RhsOnly','CoupledCoarse')][string]$Solver = 'CoupledCoarse',
    [ValidateSet('Off','Summary','Detailed')][string]$Profile = 'Off',
    [ValidateRange(0,5000)][int]$Warmup = 0,
    [ValidateRange(1,5000)][int]$Measure = 100,
    [ValidateRange(1,10)][int]$Repeat = 1,
    [ValidateRange(3,30)][int]$RoomWidth = 12,
    [ValidateRange(3,30)][int]$RoomHeight = 12,
    [ValidateRange(1,30)][int]$CorridorLength = 9,
    [ValidateRange(1,28)][int]$CorridorWidth = 1,
    [ValidateRange(1,4000)][int]$DuctPressurePa = 200,
    [ValidateRange(1,4000)][int]$LobePressureDifferencePa = 200,
    [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\RimWorld',
    [string]$GameExe,
    [string]$BuildManifest,
    [switch]$PrepareFixture,
    [string]$FixtureBase,
    [string]$BaseRun,
    [ValidateRange(60,7200)][int]$TimeoutSeconds = 900,
    [switch]$CloseOnCompletion
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$game = (Resolve-Path -LiteralPath $GameDir).Path
if ($PrepareFixture -and ($FixtureBase -or $Repeat -ne 1)) { throw 'Prepare one fixture at a time; do not specify FixtureBase or Repeat.' }
if ($PrepareFixture) {
    foreach ($option in @('Solver','Profile','Warmup','Measure','DuctPressurePa','LobePressureDifferencePa')) {
        if ($PSBoundParameters.ContainsKey($option)) { throw "$option is a measurement option. Specify it with FixtureBase, not PrepareFixture." }
    }
}
if (-not $PrepareFixture -and (-not $FixtureBase -or $BaseRun)) { throw 'Specify -PrepareFixture (optionally -BaseRun for a raw map), or -FixtureBase for measurement.' }
if (-not $PrepareFixture -and $Profile -eq 'Off' -and ($Warmup -ne 0 -or $Measure -gt 600 -or $Solver -eq 'Legacy')) {
    throw 'Numerical windows require an experimental solver, zero warmup, and <= 600 cycles.'
}
if ($Repeat -gt 1 -and -not $CloseOnCompletion) { throw 'For repeated runs explicitly use -CloseOnCompletion.' }
if (-not $GameExe) {
    $GameExe = @('RimWorld.exe','RimWorldWin64.exe','RimWorldWin.exe') | ForEach-Object { Join-Path $game $_ } | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } | Select-Object -First 1
    if (-not $GameExe) { throw 'Game executable not found. Supply -GameExe with the actual RimWorld 1.7 executable.' }
}
$exe = (Resolve-Path -LiteralPath $GameExe).Path
if (-not $exe.StartsWith($game.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'GameExe must be inside GameDir.' }
if (-not $BuildManifest) { $BuildManifest = Join-Path (Split-Path $repo -Parent) 'AO_DevTools\artifacts\build\1.7\build-success.json' }
$build = Get-Content -LiteralPath $BuildManifest -Raw | ConvertFrom-Json
if ($build.BuildExitCode -ne 0 -or $build.RimWorldVersion -notmatch '^1\.7\.') { throw 'Successful 1.7 build manifest required.' }
$version = (Get-Content -LiteralPath (Join-Path $game 'Version.txt') -Raw).Trim()
if ($version -ne $build.RimWorldVersion) { throw 'Game version differs from build manifest.' }
$assembly = @($build.Assemblies | Where-Object Name -eq 'AtmosphereOverhaul.dll')[0]
if (-not $assembly.MVID) { throw 'Build manifest lacks the AO MVID.' }
$deployed = Join-Path $game 'Mods\Atmosphere_Overhaul_Dev\1.7\Assemblies\AtmosphereOverhaul.dll'
if ((Get-FileHash -LiteralPath $deployed -Algorithm SHA256).Hash -ne $assembly.SHA256) { throw 'Deployed AO does not match manifest; rebuild/deploy.' }
$head = (& git -C $repo rev-parse HEAD).Trim()
if ($LASTEXITCODE -ne 0 -or $head -ne $build.SourceCommit) { throw 'Repository HEAD differs from build manifest.' }
$dirty = (& git -C $repo status --porcelain | Out-String).Trim()
$parent = Join-Path $env:LOCALAPPDATA 'AO-DuctDiagnostics\isolated-regression'
New-Item -ItemType Directory -Path $parent -Force | Out-Null
$seed = $null; $descriptor = $null; $seedIdentity = $null
$operation = if ($PrepareFixture) { 'prepare' } else { 'run' }
if ($BaseRun -or $FixtureBase) {
    $base = (Resolve-Path -LiteralPath $(if ($PrepareFixture) { $BaseRun } else { $FixtureBase })).Path
    if (-not $base.StartsWith($parent.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase) -or -not (Test-Path -LiteralPath (Join-Path $base 'ao-regression.marker'))) { throw 'Base must be a previously created isolated regression directory.' }
    if ($PrepareFixture) {
        if (Test-Path -LiteralPath (Join-Path $base 'fixture-base.txt')) { throw 'BaseRun is for an old raw map only. For a prepared fixture use FixtureBase; for new geometry prepare a fresh Quicktest.' }
        $seed = Join-Path $base 'Saves\ao-regression-base.rws'
        $seedIdentity = (Get-Content -LiteralPath (Join-Path $base 'baseline.txt') -Raw).Trim()
    } else {
        $creator = Get-Content -LiteralPath (Join-Path $base 'launcher.json') -Raw | ConvertFrom-Json
        if ($creator.operation -ne 'prepare' -or $creator.gameVersion -ne $version) { throw 'FixtureBase must be a preparation root for this game version.' }
        $seed = Join-Path $base 'Saves\ao-regression-fixture.rws'
        $descriptor = (Get-Content -LiteralPath (Join-Path $base 'fixture-base.txt') -Raw).Trim()
        $fields = $descriptor.Split(',')
        if ($fields.Count -ne 13 -or $fields[0] -cne 'ao.fixture-base.v1' -or $fields[1] -cnotin @('A','C') -or $fields[12] -notmatch '^[0-9A-Fa-f]{64}$') { throw 'Invalid prepared fixture manifest.' }
        foreach ($field in $fields[2..11]) { if ($field -notmatch '^\d+$') { throw 'Invalid prepared fixture integer field.' } }
        $geometry = @{Fixture=$fields[1];RoomWidth=[int]$fields[2];RoomHeight=[int]$fields[3];CorridorLength=[int]$fields[4];CorridorWidth=[int]$fields[5]}
        foreach ($k in $geometry.Keys) {
            if ($PSBoundParameters.ContainsKey($k) -and (Get-Variable -Name $k -ValueOnly) -ne $geometry[$k]) { throw "Specified $k differs from the prepared fixture. Prepare a new fixture for changed geometry." }
            Set-Variable -Name $k -Value $geometry[$k]
        }
        $seedIdentity = $fields[8..11] -join ','
        if ((Get-FileHash -LiteralPath $seed -Algorithm SHA256).Hash -ne $fields[12]) { throw 'Prepared fixture save differs from recorded SHA256.' }
    }
    if (-not (Test-Path -LiteralPath $seed -PathType Leaf) -or $seedIdentity -notmatch '^\d+,\d+,\d+,\d+$') { throw 'Base save or map identity invalid.' }
}
if ($RoomWidth -lt 3 -or $RoomWidth -gt 30 -or $RoomHeight -lt 3 -or $RoomHeight -gt 30 -or $CorridorLength -lt 1 -or $CorridorLength -gt 30 -or $CorridorWidth -lt 1 -or $CorridorWidth -gt ($RoomHeight - 2)) { throw 'Invalid fixture dimensions.' }
# Preserve all existing environment variables even if launch fails.
$keys = @('OPERATION','ROOT','MVID','FIXTURE','SOLVER','PROFILE','WARMUP','MEASURE','ROOM_WIDTH','ROOM_HEIGHT','CORRIDOR_LENGTH','CORRIDOR_WIDTH','DUCT_PRESSURE_PA','LOBE_PRESSURE_DIFFERENCE_PA','SAVE_BASE','BASE_SHA256')
$old = @{}; foreach ($k in $keys) { $old[$k] = [Environment]::GetEnvironmentVariable('AO_REGRESSION_' + $k,'Process') }
try {
    for ($i = 1; $i -le $Repeat; $i++) {
        if (Get-Process -Name 'RimWorld*' -ErrorAction SilentlyContinue) { throw 'Close all RimWorld clients before launching an isolated regression.' }
        $root = Join-Path $parent ((Get-Date -Format 'yyyyMMdd_HHmmss_fff') + '_' + [Guid]::NewGuid().ToString('N'))
        New-Item -ItemType Directory -Path $root | Out-Null
        New-Item -ItemType Directory -Path (Join-Path $root 'Config'),(Join-Path $root 'Saves') | Out-Null
        Set-Content -LiteralPath (Join-Path $root 'ao-regression.marker') -Value 'ao-regression-v1' -Encoding ascii
        $known = @()
        foreach ($d in Get-ChildItem -LiteralPath (Join-Path $game 'Data') -Directory) {
            $about = Join-Path $d.FullName 'About\About.xml'
            if (Test-Path -LiteralPath $about) {
                [xml]$meta = Get-Content -LiteralPath $about -Raw
                $id = [string]$meta.ModMetaData.packageId
                if ($id -like 'ludeon.rimworld.*') { $known += '<li>' + [Security.SecurityElement]::Escape($id.ToLowerInvariant()) + '</li>' }
            }
        }
        $xml = '<?xml version="1.0" encoding="utf-8"?><ModsConfigData><version>' + [Security.SecurityElement]::Escape($version) + '</version><activeMods><li>brrainz.harmony</li><li>ludeon.rimworld</li><li>acutus.atmosphereoverhaul.release</li></activeMods><knownExpansions>' + ($known -join '') + '</knownExpansions></ModsConfigData>'
        Set-Content -LiteralPath (Join-Path $root 'Config\ModsConfig.xml') -Value $xml -Encoding UTF8
        $seedHash = $null
        if ($seed) {
            $seedHash = (Get-FileHash -LiteralPath $seed -Algorithm SHA256).Hash
            if ($descriptor -and $seedHash -ne $fields[12]) { throw 'Prepared source save changed since validation.' }
            Copy-Item -LiteralPath $seed -Destination (Join-Path $root 'Saves\ao-regression-base.rws')
            Set-Content -LiteralPath (Join-Path $root 'baseline.txt') -Value $seedIdentity -Encoding UTF8
            if ($descriptor) { Set-Content -LiteralPath (Join-Path $root 'fixture-base.txt') -Value $descriptor -Encoding UTF8 }
        }
        $launch = [ordered]@{ schema='ao.regression-launch.v1'; operation=$operation; fixtureBaseSource=$(if ($FixtureBase) { $base } else { $null }); revision=$head; dirtyStatus=$dirty; gameVersion=$version; assemblyMvid=$assembly.MVID; assemblySha256=$assembly.SHA256; baseSaveSha256=$seedHash; fixture=$Fixture; solver=$Solver; profile=$Profile; warmup=$Warmup; measure=$Measure; roomWidth=$RoomWidth; roomHeight=$RoomHeight; corridorLength=$CorridorLength; corridorWidth=$CorridorWidth; ductPressurePa=$DuctPressurePa; lobePressureDifferencePa=$LobePressureDifferencePa; repeatIndex=$i; loadMethod=$(if ($seed) { 'ExplicitGameDataSaveLoader' } else { 'Quicktest' }) }
        $launch | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $root 'launcher.json') -Encoding UTF8
        # Record tracked changes for dirty test builds; the MVID/hash remain authoritative for the binary.
        if ($dirty) { & git -C $repo diff --binary HEAD | Set-Content -LiteralPath (Join-Path $root 'tracked-diff.txt') -Encoding UTF8 }
        $vals = @{OPERATION=$operation;ROOT=$root;MVID=$assembly.MVID;FIXTURE=$Fixture;SOLVER=$Solver;PROFILE=$Profile;WARMUP=$Warmup;MEASURE=$Measure;ROOM_WIDTH=$RoomWidth;ROOM_HEIGHT=$RoomHeight;CORRIDOR_LENGTH=$CorridorLength;CORRIDOR_WIDTH=$CorridorWidth;DUCT_PRESSURE_PA=$DuctPressurePa;LOBE_PRESSURE_DIFFERENCE_PA=$LobePressureDifferencePa;SAVE_BASE=$(if ($seed) { '0' } else { '1' });BASE_SHA256=$seedHash}
        # Explicitly load the copied baseline for repeats; no implicit autostart file.
        foreach ($k in $keys) { [Environment]::SetEnvironmentVariable('AO_REGRESSION_' + $k,[string]$vals[$k],'Process') }
        $args = @('-savedatafolder="' + $root + '"')
        if (-not $seed) { $args += '-quicktest' }
        Write-Host "Isolated run $i/$Repeat : $root"
        $proc = Start-Process -FilePath $exe -ArgumentList $args -WorkingDirectory $game -PassThru
        $result = if ($PrepareFixture) { Join-Path $root 'fixture-base.txt' } else { Join-Path $root 'result\run.json' }; $err = Join-Path $root 'bootstrap-error.txt'
        $watch = [Diagnostics.Stopwatch]::StartNew()
        $progressPath = Join-Path $root 'result\progress.tsv'
        $lastProgress = ''; $lastChangeSeconds = 0.0; $nextNoticeSeconds = 15.0
        while (-not (Test-Path -LiteralPath $result) -and -not (Test-Path -LiteralPath $err) -and -not $proc.HasExited -and $watch.Elapsed.TotalSeconds -lt $TimeoutSeconds) {
            $elapsed = $watch.Elapsed.TotalSeconds
            $line = $null
            if (Test-Path -LiteralPath $progressPath) {
                # Concurrent append/read can transiently fail or expose a partial
                # line. Only consume a complete milestone; retry on next poll.
                try { $line = Get-Content -LiteralPath $progressPath -Tail 1 -ErrorAction Stop } catch { }
            }
            if ($line -match '^(armed|warmup|measurement|exporting|aborting)\t(\d+/\d+)\t(\d+/\d+)\t(-?\d+)\t([^\t]+)\t(\S+)$' -and $line -ne $lastProgress) {
                $lastProgress = $line; $lastChangeSeconds = $elapsed; $nextNoticeSeconds = $elapsed + 15
                Write-Host ("{0}: warmup {1}, measured {2}, tick {3}, speed {4}" -f $Matches[1],$Matches[2],$Matches[3],$Matches[4],$Matches[5])
            } elseif ($elapsed -ge $nextNoticeSeconds) {
                if ($lastProgress) {
                    Write-Warning ("No new milestone for {0:N0}s; last: {1}. Client remains open." -f ($elapsed - $lastChangeSeconds),$lastProgress)
                } else {
                    $stage = if (Test-Path -LiteralPath (Join-Path $root 'fixture-replay-confirmed.txt')) { 'fixture restored; waiting for first milestone' } elseif (Test-Path -LiteralPath (Join-Path $root 'autoload-identity-confirmed.txt')) { 'map identity confirmed; preparing fixture' } elseif (Test-Path -LiteralPath (Join-Path $root 'autoload-dispatched.txt')) { 'save loading / climate initialization' } else { 'client startup / Quicktest' }
                    Write-Host ("{0:N0}s: {1}" -f $elapsed,$stage)
                }
                $nextNoticeSeconds = $elapsed + 15
            }
            Start-Sleep -Milliseconds 500; $proc.Refresh()
        }
        if (Test-Path -LiteralPath $err) { throw "Bootstrap failed. Read $err (client left open)." }
        if (-not (Test-Path -LiteralPath $result)) {
            $stage = if (Test-Path -LiteralPath (Join-Path $root 'autoload-dispatched.txt')) { 'explicit load dispatched' } elseif (Test-Path -LiteralPath (Join-Path $root 'autoload-requested.txt')) { 'explicit load requested' } elseif ($seed) { 'explicit load not reached' } else { 'Quicktest' }
            $why = if ($proc.HasExited) { "client exited (code $($proc.ExitCode))" } else { 'timeout; client left open' }
            throw "Run incomplete ($why; $stage). Last milestone: $lastProgress. Inspect $root (no automatic kill)."
        }
        $ready = Join-Path $root 'isolated-ready.txt'
        if (-not (Test-Path -LiteralPath $ready) -or (Get-Content -LiteralPath $ready -Raw).Trim() -ne $assembly.MVID) { throw 'Isolation handshake missing; client left open.' }
        if ($seed) {
            $dispatched = Join-Path $root 'autoload-dispatched.txt'
            $confirmed = Join-Path $root 'autoload-identity-confirmed.txt'
            if (-not (Test-Path -LiteralPath $dispatched) -or (Get-Content -LiteralPath $dispatched -Raw).Trim() -ne $assembly.MVID -or -not (Test-Path -LiteralPath $confirmed) -or (Get-Content -LiteralPath $confirmed -Raw).Trim() -ne (Get-Content -LiteralPath (Join-Path $root 'baseline.txt') -Raw).Trim()) {
                throw 'Explicit replay dispatch/loaded identity handshake missing; client left open.'
            }
        }
        if ($PrepareFixture) {
            $prepared = (Get-Content -LiteralPath $result -Raw).Trim().Split(',')
            $preparedSave = Join-Path $root 'Saves\ao-regression-fixture.rws'
            if ($prepared.Count -ne 13 -or $prepared[0] -cne 'ao.fixture-base.v1' -or ($prepared[1..5] -join ',') -cne "$Fixture,$RoomWidth,$RoomHeight,$CorridorLength,$CorridorWidth" -or
                -not (Test-Path -LiteralPath $preparedSave -PathType Leaf) -or (Get-FileHash -LiteralPath $preparedSave -Algorithm SHA256).Hash -ne $prepared[12]) {
                throw 'Prepared save/manifest verification failed; client left open.'
            }
            Write-Host "Prepared Fixture $Fixture : $root"
            Write-Host "Use -FixtureBase '$root' for all measurement runs."
        } else {
            $run = Get-Content -LiteralPath $result -Raw | ConvertFrom-Json
            if ($run.assemblyMvid -ne $assembly.MVID) { throw 'Unexpected loaded MVID; client left open.' }
            $confirmation = Join-Path $root 'fixture-replay-confirmed.txt'
            if (-not (Test-Path -LiteralPath $confirmation) -or (Get-Content -LiteralPath $confirmation -Raw).Trim() -cne $descriptor) { throw 'Prepared fixture replay verification missing; client left open.' }
            & python (Join-Path $PSScriptRoot 'inspect_run.py') (Join-Path $root 'result') --expect-launcher (Join-Path $root 'launcher.json') --expect-mvid $assembly.MVID --expect-fixture $Fixture --expect-duct-pressure-pa $DuctPressurePa --expect-lobe-pressure-difference-pa $LobePressureDifferencePa
            if ($LASTEXITCODE -ne 0) { throw "Evidence validation failed. See $root (client left open)." }
            Write-Host ("Completed: warmup {0}/{1}, measured {2}/{3}, end tick {4}" -f $run.warmupCompleted,$run.warmupTarget,$run.measurementCompleted,$run.measurementTarget,$run.endTick)
        }
        if ($CloseOnCompletion -and -not $proc.HasExited) {
            # Only the process we launched and whose isolation/MVID were confirmed.
            if (-not $proc.CloseMainWindow() -or -not $proc.WaitForExit(10000)) { Stop-Process -Id $proc.Id -ErrorAction Stop; $proc.WaitForExit() }
        }
        if (-not $PrepareFixture) { Write-Host "Evidence: $root\result (physical verdict still requires review)" }
    }
}
finally { foreach ($k in $keys) { [Environment]::SetEnvironmentVariable('AO_REGRESSION_' + $k,$old[$k],'Process') } }
