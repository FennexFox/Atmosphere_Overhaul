[CmdletBinding()]
param(
    [ValidateSet('A','B2','B','C','BIndependent')][string]$Fixture = 'A',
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
    [string]$FanSchedule = '0:0',
    [string]$VentSchedule = '0:0',
    [string]$DoorSchedule = '0:0',
    [ValidateSet('insideA','outside')][string]$GrillePort = 'insideA',
    [string]$GrilleSchedule = '0:1',
    [string]$DuctSchedule = '0:1',
    [ValidateSet('Default','R09','R10','R10OpenPassive','R11Sky','R11Open','R12Inlet','R12Outlet','R12Zero','R12Jet')][string]$Scenario = 'Default',
    [switch]$MatrixTrace,
    [switch]$FrozenPressure,
    [switch]$FrozenCoupled,
    [switch]$FrozenPostSmooth,
    [switch]$FrozenTerminalProjection,
    [switch]$AtmosphericCorrection,
    [switch]$VentTransition,
    [switch]$MultiAggregate,
    [switch]$TemporalProbe,
    [ValidateSet('None','Arm','FineFault','Export','WallLeak')][string]$NativeProbe = 'None',
    [ValidateRange(1,64)][int]$JacobiSweeps,
    [ValidateRange(1,1024)][int]$StiffnessDivisor,
    [string]$GameDir = 'C:\Program Files (x86)\Steam\steamapps\common\RimWorld',
    [string]$GameExe,
    [string]$BuildManifest,
    [switch]$PrepareFixture,
    [string]$FixtureBase,
    [string]$BaseRun,
    [ValidateRange(60,7200)][int]$TimeoutSeconds = 900,
    [switch]$CloseOnCompletion,
    [switch]$CloseOnValidationFailure,
    [switch]$E4Timing,
    [ValidateSet('Off','Summary','Detailed')][string]$B07Timing = 'Off',
    [switch]$B07bPacing,
    [switch]$B07bAccounting,
    [switch]$B10SelectedAccounting,
    [switch]$B10StagedNoCoarse,
    [switch]$B10ImmediateGmres,
    [switch]$B10InteriorMic,
    [switch]$B10BoundedProjection,
    [switch]$B10BoundedVent,
    [switch]$B10BoundedPowered,
    [switch]$B10BoundedFanLong,
    [switch]$B10BoundedOpen,
    [switch]$B10BoundedR10,
    [switch]$B10BoundedR01,
    [switch]$B10MapOwner,
    [switch]$B10BoundedR02,
    [switch]$B10BoundedCoast,
    [switch]$B10Delivery,
    [switch]$B10SplitDelivery,
    [switch]$B10DeliveryRelease,
    [switch]$B10ReplaceGrille,
    [switch]$B10SaveDelivery,
    [switch]$B10RestoreDelivery,
    [switch]$B10ResumeDelivery,
    [switch]$B10PartialDelivery,
    [switch]$B10ResumeSeries,
    [switch]$B10PoweredService,
    [switch]$B10StoppedService,
    [switch]$B10SaveCoast,
    [switch]$B10RestoreCoast,
    [switch]$B10PendingCheckpoint,
    [string]$CheckpointRun,
    [switch]$B10FrameClock,
    [switch]$B10ElapsedVent,
    [switch]$B10MicTimingOnly,
    [switch]$B10MicIntervalGate,
    [switch]$B10PauseCollector,
    [switch]$B10MatchedR10,
    [switch]$B10R02V1,
    [ValidateSet('None','AfterUpdate','AfterRecord')][string]$B10ImmediateFault = 'None',
    [ValidateSet('Normal','Fast','Superfast')][string]$SpeedProbe,
    [switch]$CompletedMist,
    [switch]$B10PortFloor,
    [ValidateSet('None','AfterQueue','AfterDrain','OrdinaryAfterQueue','OrdinaryAfterDrain','OrdinaryNominal','OrdinaryUnsupported','OrdinaryDirect','OrdinaryDirectSky','OrdinaryDirectFan','OrdinaryDirectJet')][string]$B10CycleFault = 'None',
    [switch]$CBaseSweep,
    [switch]$B05Affine,
    [switch]$B08R01Admission,
    [switch]$B08R01Detached,
    [switch]$B09R01HighSeedDetached,
    [switch]$B08R01Transport,
    [switch]$B09R01Initialization,
    [switch]$B09R01RecordEnvelope,
    [switch]$B09TracerControl,
    [switch]$B09R01HighSeedTracer,
    [switch]$B09TracerRepeat,
    [switch]$B06Projection,
    [string]$B06CheckpointArchive,
    [switch]$B06R10ControlRows,
    [switch]$B06AggregateOverflow,
    [ValidateSet('None','Closed','Open','Cycle','FanRamp','OpenAggregate','CycleAggregate','FanLong')][string]$B06VentAffine = 'None',
    [ValidateSet('None','AfterUpdate','AfterRecord')][string]$B05JetFault = 'None',
    [switch]$B03bObserve,
    [switch]$B03bLive,
    [switch]$B03bCandidate,
    [switch]$B03bCandidateCoarse,
    [switch]$B03bWeightedJacobi,
    [switch]$B03bTransport,
    [ValidateSet('None','Update','Scratch','Record')][string]$B03bCandidateFault = 'None',
    [switch]$GuardedPortBlock,
    [ValidateSet('None','Scratch','Record')][string]$GuardedPortFault = 'None'
)
$ErrorActionPreference = 'Stop'
$independentFixture = $Fixture -eq 'BIndependent'
$pinnedCv1Descriptor = 'ao.fixture-base.v1,C,12,12,9,1,71,5,1,0,250,250,66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D'
$pinnedBv4Descriptor = 'ao.fixture-base.v4,B,12,12,9,1,89,4,1,0,250,250,989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD'
$pinnedCoastDescriptor = 'ao.fixture-base.v5,BIndependent,12,12,9,1,66,4,1,0,250,250,40DD11459A9A81966D7E90536EFF1A004F70EA6559FC825F82BF5FEBF92A8FA9'
$independentRawSha256 = '64593F67E697313CA1C281925166FC300AF80C8E573441A536AE61647F4B2A18'
$interiorVent = $B10InteriorMic -or $B10BoundedVent
$boundedPassive = $B10BoundedOpen -or $B10BoundedR10 -or $B10BoundedR01
$boundedInterior = $B10BoundedVent -or $B10BoundedPowered -or $B10BoundedFanLong -or $boundedPassive -or $B10BoundedR02 -or $B10BoundedCoast
$interiorReplay = $interiorVent -or $boundedInterior
$interiorSchedule = if ($boundedInterior) { 'BoundedInterior' } else { 'InteriorMic' }
$frameClockRequested = $B10FrameClock -or $B10BoundedCoast -or $B10PoweredService
$saveCheckpoint = $B10SaveDelivery -or $B10SaveCoast
$restoreCheckpoint = $B10RestoreDelivery -or $B10RestoreCoast
$resumeCheckpoint = $B10ResumeDelivery -or $B10RestoreCoast
$coastDeliveryRestore = $B10RestoreCoast -and $B10Delivery
$coastMapInterval = $B10BoundedCoast -and $B10MapOwner -and $B10MicIntervalGate -and -not $restoreCheckpoint -and
    (-not $saveCheckpoint -or ($B10SaveCoast -and $B10Delivery -and -not $B10SaveDelivery))
$coastDeliveryCheckpoint = $coastDeliveryRestore -or ($coastMapInterval -and $B10SaveCoast)
$coastAuditArgs = @()
if ($coastDeliveryCheckpoint) { $coastAuditArgs += '--delivery-checkpoint' }
if ($coastDeliveryCheckpoint -and $B10PartialDelivery) { $coastAuditArgs += '--partial-delivery' }
$stoppedFanMapInterval = $B10BoundedVent -and $B10MicTimingOnly -and $B10FrameClock -and $B10ElapsedVent -and
    $B10MapOwner -and $B10MicIntervalGate -and -not ($saveCheckpoint -or $restoreCheckpoint)
$deliverySave = if ($saveCheckpoint) { 'Capture' } elseif ($restoreCheckpoint) { 'Restore' } else { '' }
$b10PendingCapture = $B10PendingCheckpoint -and $B10SaveCoast
$b10PendingRestore = $B10PendingCheckpoint -and $B10RestoreCoast
if ($B10PendingCheckpoint) {
    $allowedInherited = @(Get-ChildItem Env:AO_REGRESSION_* | Where-Object { $_.Value -ne '' })
    if ($allowedInherited -or $env:AO_R02_V1) { throw 'Pending checkpoint replay rejects inherited regression settings.' }
    if ($b10PendingCapture) {
        $pendingCaptureKeys = @('B10PendingCheckpoint','B10SaveCoast','B10BoundedCoast','B10MapOwner','B10PoweredService',
            'FixtureBase','Fixture','Solver','Scenario','Profile','Warmup','Measure','Repeat','RoomWidth','RoomHeight',
            'CorridorLength','CorridorWidth','DuctPressurePa','LobePressureDifferencePa','FanSchedule','VentSchedule',
            'DoorSchedule','GrillePort','GrilleSchedule','DuctSchedule','B10CycleFault','GameDir','GameExe','BuildManifest',
            'TimeoutSeconds','CloseOnCompletion')
        if (@($PSBoundParameters.Keys | Where-Object { $_ -notin $pendingCaptureKeys }).Count -or
            -not $B10PoweredService -or -not $B10MapOwner -or -not $B10BoundedCoast -or -not $FixtureBase -or
            $Fixture -cne 'BIndependent' -or $Solver -cne 'RhsOnly' -or $Scenario -cne 'Default' -or
            $Profile -cne 'Off' -or $Warmup -ne 0 -or $Measure -ne 150 -or $Repeat -ne 1 -or
            $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or
            $DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200 -or $B10CycleFault -cne 'OrdinaryDirectFan' -or
            $FanSchedule -cne '0:0,8:100,40:0' -or $VentSchedule -cne '0:0' -or $DoorSchedule -cne '0:0' -or
            $GrillePort -cne 'insideA' -or $GrilleSchedule -cne '0:1,16:0,32:1' -or $DuctSchedule -cne '0:1') {
            throw 'Pending capture requires the authenticated v5 EndpointFan BIndependent powered coast contract.'
        }
    } elseif ($b10PendingRestore) {
        $pendingRestoreKeys = @('B10PendingCheckpoint','B10RestoreCoast','CheckpointRun','GameDir','GameExe','BuildManifest',
            'TimeoutSeconds','CloseOnCompletion')
        if (-not $CheckpointRun -or @($PSBoundParameters.Keys | Where-Object { $_ -notin $pendingRestoreKeys }).Count) {
            throw 'Pending restore requires an isolated pending Capture root and only client options.'
        }
    } else { throw 'B10PendingCheckpoint requires B10SaveCoast or B10RestoreCoast.' }
}
if ($env:AO_REGRESSION_B10_SAVE) { throw 'Inherited delivery save marker.' }
if ($env:AO_REGRESSION_B10_RESUME) { throw 'Inherited delivery resume marker.' }
if (Test-Path Env:AO_REGRESSION_B10_PARTIAL) { throw 'Inherited partial delivery marker.' }
if (Test-Path Env:AO_REGRESSION_B10_POWERED_SERVICE) { throw 'Inherited powered service marker.' }
if (Test-Path Env:AO_REGRESSION_B10_PENDING) { throw 'Inherited pending checkpoint marker.' }
if ($PSBoundParameters.ContainsKey('B10StoppedService') -and
    (-not ($B10StoppedService -and $B10BoundedVent -and $B10ElapsedVent -and $B10MapOwner -and $B10FrameClock) -or
     $B10MicTimingOnly -or $B10MicIntervalGate -or $B10PoweredService -or $B10Delivery -or $SpeedProbe -or
     $Fixture -cne 'B' -or $saveCheckpoint -or $restoreCheckpoint -or
     (Get-ChildItem Env:AO_REGRESSION_* | Where-Object { $_.Value -ne '' }) -or $env:AO_R02_V1)) {
    throw 'Stopped service requires the isolated unheld Normal B v4 elapsed vent map.'
}
$extendedStopped = $B10StoppedService -and $Measure -eq 150
if ($PSBoundParameters.ContainsKey('B10PoweredService') -and
    (-not $B10PoweredService -or $B10MicIntervalGate -or $B10Delivery -or
     ($saveCheckpoint -and -not $b10PendingCapture) -or $restoreCheckpoint -or -not (($B10BoundedCoast -and $B10MapOwner) -xor $B10BoundedFanLong) -or
     (Get-ChildItem Env:AO_REGRESSION_* | Where-Object { $_.Value -ne '' }) -or $env:AO_R02_V1)) {
    throw 'Powered service requires the unheld isolated EndpointFan or StagedFan replay.'
}
if (Test-Path Env:AO_REGRESSION_B10_RESUME_SERIES) { throw 'Inherited resume series marker.' }
$poweredSave = $B10SaveDelivery -and $B10MapOwner -and $B10Delivery -and $B10PartialDelivery -and $B10BoundedPowered
$poweredSeries = $B10ResumeSeries -and $B10RestoreDelivery -and $B10ResumeDelivery -and $B10PartialDelivery
if (($poweredSave -or $poweredSeries) -and ((Get-ChildItem Env:AO_REGRESSION_* | Where-Object { $_.Value -ne '' }) -or $env:AO_R02_V1)) {
    throw 'Mapped R07 save and continuation reject inherited regression settings.'
}
if ($PSBoundParameters.ContainsKey('B10ResumeSeries') -and
    -not ($poweredSeries -or ($B10ResumeSeries -and $B10RestoreCoast -and $B10Delivery -and $B10PartialDelivery))) {
    throw 'B10ResumeSeries requires an isolated partial Coast or mapped R07 delivery restore.'
}
if ($PSBoundParameters.ContainsKey('B10ResumeDelivery') -and -not $B10RestoreDelivery) {
    throw 'B10ResumeDelivery requires B10RestoreDelivery.'
}
if ($B10PartialDelivery) {
    $partialDeliveryCapture = $B10SaveDelivery -and -not $B10RestoreDelivery -and -not $B10SaveCoast -and -not $B10RestoreCoast -and (-not $B10MapOwner -or $poweredSave)
    $partialDeliveryResume = $B10RestoreDelivery -and $B10ResumeDelivery -and -not $B10SaveDelivery -and -not $B10SaveCoast -and -not $B10RestoreCoast -and -not $B10MapOwner
    $partialCoastCapture = $B10SaveCoast -and $B10BoundedCoast -and $B10MapOwner -and $B10MicIntervalGate -and $B10Delivery -and
        -not ($B10SaveDelivery -or $B10RestoreDelivery -or $B10RestoreCoast -or $B10ResumeDelivery)
    $partialCoastResume = $B10RestoreCoast -and $B10Delivery -and -not ($B10SaveCoast -or $B10SaveDelivery -or $B10RestoreDelivery -or $B10ResumeDelivery -or $B10MapOwner)
    if (-not ($partialDeliveryCapture -or $partialDeliveryResume -or $partialCoastCapture -or $partialCoastResume)) {
        throw 'B10PartialDelivery requires an isolated R07 capture/resume or the held BIndependent CoastCheckpoint capture/resume.'
    }
}
if ($B10SaveCoast -and -not $B10BoundedCoast) { throw 'B10SaveCoast requires B10BoundedCoast.' }
if ($coastMapInterval -or $stoppedFanMapInterval -or $coastDeliveryRestore) {
    if ((Get-ChildItem Env:AO_REGRESSION_* | Where-Object { $_.Value -ne '' }) -or $env:AO_R02_V1) {
        throw 'Map-owned interval replays reject inherited regression settings.'
    }
}
if ($B10RestoreCoast) {
    $coastRestoreKeys = @('B10RestoreCoast','CheckpointRun','Fixture','GameDir','GameExe','BuildManifest','TimeoutSeconds','CloseOnCompletion')
    if ($B10PendingCheckpoint) { $coastRestoreKeys += 'B10PendingCheckpoint' }
    if ($coastDeliveryRestore) { $coastRestoreKeys += 'B10Delivery' }
    if ($B10PartialDelivery) { $coastRestoreKeys += 'B10PartialDelivery' }
    if ($B10ResumeSeries) { $coastRestoreKeys += 'B10ResumeSeries' }
    if (-not $CheckpointRun -or @($PSBoundParameters.Keys | Where-Object { $_ -notin $coastRestoreKeys }).Count -or
        ($coastDeliveryRestore -and $Fixture -cne 'BIndependent') -or
        ($PSBoundParameters.ContainsKey('Fixture') -and $Fixture -cne 'BIndependent')) {
        throw 'Coast restore requires an isolated Coast Capture root and only BIndependent client options.'
    }
    $Fixture = 'BIndependent'
    $independentFixture = $true
    $Solver = 'RhsOnly'
} elseif ($B10RestoreDelivery) {
    $restoreKeys = @('B10RestoreDelivery','B10ResumeDelivery','CheckpointRun','GameDir','GameExe','BuildManifest','TimeoutSeconds','CloseOnCompletion')
    if ($B10PartialDelivery) { $restoreKeys += 'B10PartialDelivery' }
    if ($poweredSeries) { $restoreKeys += 'B10ResumeSeries' }
    if (-not $CheckpointRun -or @($PSBoundParameters.Keys | Where-Object { $_ -notin $restoreKeys }).Count) {
        throw 'Delivery restore requires an isolated Capture root and only client options.'
    }
    $Fixture = 'B'
    $Solver = 'RhsOnly'
} elseif ($PSBoundParameters.ContainsKey('CheckpointRun')) { throw 'CheckpointRun requires B10RestoreDelivery or B10RestoreCoast.' }
$launchMeasure = if ($restoreCheckpoint) { 0 } else { $Measure }
if ($B10BoundedCoast) {
    $coastKeys = @('B10BoundedCoast','B10SaveCoast','B10MapOwner','FixtureBase','Fixture','Solver','Scenario','Profile','Warmup','Measure','Repeat',
        'RoomWidth','RoomHeight','CorridorLength','CorridorWidth','DuctPressurePa','LobePressureDifferencePa',
        'FanSchedule','VentSchedule','DoorSchedule','GrillePort','GrilleSchedule','DuctSchedule','B10CycleFault',
        'GameDir','GameExe','BuildManifest','TimeoutSeconds','CloseOnCompletion')
    if ($B10PoweredService) { $coastKeys += 'B10PoweredService' }
    if ($B10PendingCheckpoint) { $coastKeys += 'B10PendingCheckpoint' }
    if ($coastMapInterval) { $coastKeys += @('B10MicIntervalGate','B10Delivery') }
    if ($partialCoastCapture) { $coastKeys += 'B10PartialDelivery' }
    if (@($PSBoundParameters.Keys | Where-Object { $_ -notin $coastKeys }).Count -or
        -not $FixtureBase -or $Fixture -cne 'BIndependent' -or $Solver -cne 'RhsOnly' -or
        $Scenario -cne 'Default' -or $Profile -cne 'Off' -or $Warmup -ne 0 -or $Measure -ne 150 -or $Repeat -ne 1 -or
        $DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200 -or $B10CycleFault -cne 'OrdinaryDirectFan' -or
        $FanSchedule -cne '0:0,8:100,40:0' -or $VentSchedule -cne '0:0' -or $DoorSchedule -cne '0:0' -or
        $GrillePort -cne 'insideA' -or $GrilleSchedule -cne '0:1,16:0,32:1' -or $DuctSchedule -cne '0:1') {
        throw 'B10BoundedCoast requires the isolated 150-cycle BIndependent OrdinaryDirectFan coast replay.'
    }
    foreach ($key in @('B04_AFFINE','B04_ARM','B04_FAULT','B04_SOURCE_ENVELOPE','B04_FIXED_OMEGA','B04_ENVELOPE_DIAG','B04_CONTROL_ROWS','B05_CONTROL_ROWS')) {
        if ([Environment]::GetEnvironmentVariable('AO_REGRESSION_' + $key,'Process')) { throw "Conflicting inherited coast request: $key" }
    }
}
if ($B10BoundedFanLong) {
    $fanLongKeys = @('B10BoundedFanLong','B10MicIntervalGate','FixtureBase','Fixture','Solver','Scenario','Profile','Warmup','Measure','Repeat',
        'RoomWidth','RoomHeight','CorridorLength','CorridorWidth','DuctPressurePa','LobePressureDifferencePa',
        'FanSchedule','VentSchedule','DoorSchedule','GrillePort','GrilleSchedule','DuctSchedule','B10CycleFault',
        'GameDir','GameExe','BuildManifest','TimeoutSeconds','CloseOnCompletion')
    if ($B10PoweredService) { $fanLongKeys += 'B10PoweredService' }
    if (@($PSBoundParameters.Keys | Where-Object { $_ -notin $fanLongKeys }).Count -or
        -not $FixtureBase -or $Fixture -cne 'B' -or $Solver -cne 'RhsOnly' -or $Scenario -cne 'Default' -or
        $Profile -cne 'Off' -or $Warmup -ne 0 -or $Measure -ne 350 -or $Repeat -ne 1 -or
        $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or
        $DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200 -or $B10CycleFault -cne 'OrdinaryDirectFan' -or
        $FanSchedule -cne '0:0,50:10,100:50,150:100,250:0' -or $VentSchedule -cne '0:0' -or $DoorSchedule -cne '0:0' -or
        $GrillePort -cne 'insideA' -or $GrilleSchedule -cne '0:1' -or $DuctSchedule -cne '0:1') {
        throw 'B10BoundedFanLong requires the isolated 350-cycle ordinary B v4 FanLong replay with all grilles open.'
    }
    $inherited = Get-ChildItem Env:AO_REGRESSION_* | Where-Object { $_.Value -ne '' }
    if ($inherited -or $env:AO_R02_V1) {
        throw 'B10BoundedFanLong rejects inherited regression settings.'
    }
}
if ($independentFixture -and -not $B10RestoreCoast) {
    if ($Fixture -cne 'BIndependent' -or $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or
        $CorridorLength -ne 9 -or $CorridorWidth -ne 1) {
        throw 'BIndependent requires its exact 12/12/9/1 fixture geometry.'
    }
    if ($PrepareFixture) {
        $independentPrepareKeys = @('Fixture','PrepareFixture','BaseRun','RoomWidth','RoomHeight','CorridorLength',
            'CorridorWidth','GameDir','GameExe','BuildManifest','TimeoutSeconds','CloseOnCompletion')
        if (-not $BaseRun -or @($PSBoundParameters.Keys | Where-Object { $_ -notin $independentPrepareKeys }).Count) {
            throw 'BIndependent preparation requires the pinned raw BaseRun and only isolated fixture and build parameters.'
        }
    } elseif (-not $B10BoundedCoast -and (([bool]$B10BoundedVent -eq [bool]$B10BoundedPowered) -or
        $B10MicTimingOnly -or $B10MicIntervalGate)) {
        throw 'BIndependent measurement requires one ordinary bounded VentCycle or powered replay, without clock trials.'
    }
}
if (($B10MicTimingOnly -or ($B10MicIntervalGate -and -not ($B10BoundedFanLong -or $coastMapInterval))) -and -not $interiorVent) { throw 'Interior timing requires an explicit vent replay.' }
if ($env:AO_REGRESSION_B10_PAUSE -or ($B10PauseCollector -and
    (-not $B10BoundedVent -or -not $B10MicIntervalGate -or $B10MicTimingOnly -or
     $B10FrameClock -or $SpeedProbe -or $Fixture -cne 'B'))) { throw 'Pause collector requires full bounded B v4 Normal interval replay.' }
if ($env:AO_REGRESSION_B10_FRAME_CLOCK) { throw 'Inherited frame capture marker.' }
if ($B10ElapsedVent -and (-not $B10FrameClock -or ($B10MicIntervalGate -and -not $stoppedFanMapInterval))) {
    throw 'Elapsed vent requests require ordinary frame capture.'
}
$fastFrameProbe = $B10FrameClock -and $SpeedProbe -cin @('Fast','Superfast')
if ($B10FrameClock) {
    $clockKeys = @('B10FrameClock','B10ElapsedVent','FixtureBase','Fixture','Solver','Measure','FanSchedule','VentSchedule',
        'GameDir','BuildManifest','TimeoutSeconds','CloseOnCompletion')
    if ($fastFrameProbe) {
        if ($B10ElapsedVent) { throw 'Faster frame probes require the ordinary VentCycle command schedule.' }
        $clockKeys += 'SpeedProbe'
    }
    if ($Fixture -cne 'B' -or -not $FixtureBase -or ($Measure -ne 40 -and -not $extendedStopped) -or $FanSchedule -cne '0:0' -or
        $VentSchedule -cne '0:0,10:1,30:0' -or
        (-not ($B10BoundedVent -and ($B10MicTimingOnly -or $B10StoppedService)) -and ($Solver -cne 'Legacy' -or
          @($PSBoundParameters.Keys | Where-Object { $_ -notin $clockKeys }).Count))) {
        throw 'Frame clock requires the isolated B v4 Legacy or bounded timing-only VentCycle.'
    }
}
if ($interiorVent) {
    $ventSelector = if ($B10BoundedVent) { 'B10BoundedVent' } else { 'B10InteriorMic' }
    $interiorMicKeys = @($ventSelector,'B10FrameClock','B10ElapsedVent','B10MicTimingOnly','B10MicIntervalGate','FixtureBase','Fixture','Solver','Scenario','Profile','Warmup','Measure',
        'Repeat','RoomWidth','RoomHeight','CorridorLength','CorridorWidth','DuctPressurePa','LobePressureDifferencePa',
        'FanSchedule','VentSchedule','DoorSchedule','GrillePort','GrilleSchedule','DuctSchedule','B10CycleFault',
        'GameDir','GameExe','BuildManifest','TimeoutSeconds','CloseOnCompletion')
    if ($B10PauseCollector) { $interiorMicKeys += 'B10PauseCollector' }
    if ($stoppedFanMapInterval -or $B10StoppedService) { $interiorMicKeys += 'B10MapOwner' }
    if ($B10StoppedService) { $interiorMicKeys += 'B10StoppedService' }
    if ($fastFrameProbe -and $B10BoundedVent -and $B10MicTimingOnly) { $interiorMicKeys += 'SpeedProbe' }
    if (@($PSBoundParameters.Keys | Where-Object { $_ -notin $interiorMicKeys }).Count -or
        -not $FixtureBase -or ($Fixture -cne 'B' -and -not ($independentFixture -and $B10BoundedVent)) -or
        $Solver -cne 'RhsOnly' -or $Scenario -cne 'Default' -or
        $Profile -cne 'Off' -or $Warmup -ne 0 -or ($Measure -ne 40 -and -not $extendedStopped) -or $Repeat -ne 1 -or
        $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or
        $DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200 -or $B10CycleFault -cne 'OrdinaryDirectFan' -or
        $FanSchedule -cne '0:0' -or $VentSchedule -cne '0:0,10:1,30:0' -or $DoorSchedule -cne '0:0' -or
        $GrillePort -cne 'insideA' -or $GrilleSchedule -cne '0:1' -or $DuctSchedule -cne '0:1') {
        throw 'B10InteriorMic requires the isolated B v4 stopped-fan VentCycle OrdinaryDirectFan replay, without other schedules or probes.'
    }
    foreach ($key in @('B04_AFFINE','B04_ARM','B04_FAULT','B04_SOURCE_ENVELOPE','B04_FIXED_OMEGA','B04_ENVELOPE_DIAG','B04_CONTROL_ROWS','B05_CONTROL_ROWS')) {
        if ([Environment]::GetEnvironmentVariable('AO_REGRESSION_' + $key,'Process')) { throw "Conflicting inherited InteriorMic request: $key" }
    }
}
if ($B10BoundedR10 -and -not $B10MatchedR10) { throw 'B10BoundedR10 requires B10MatchedR10.' }
if ($B10MatchedR10) {
    $matchedSelector = if ($B10BoundedR10) { 'B10BoundedR10' } else { 'B10ImmediateGmres' }
    $matchedSeeds = if ($B10BoundedR10) { 200 } else { @(200,4000) }
    $matchedKeys = @('B10MatchedR10','FixtureBase','Fixture','Solver','Scenario','Profile','Warmup','Measure',
        'Repeat','DuctPressurePa','LobePressureDifferencePa','B10CycleFault',$matchedSelector,
        'B10SelectedAccounting','GameDir','GameExe','BuildManifest','TimeoutSeconds','CloseOnCompletion')
    if ($B10BoundedR10) { $matchedKeys += 'B10MapOwner' }
    if (@($PSBoundParameters.Keys | Where-Object { $_ -notin $matchedKeys }).Count -or
        -not $FixtureBase -or $Fixture -cne 'C' -or $Scenario -cne 'R10' -or $Solver -cne 'RhsOnly' -or
        $Profile -cne 'Off' -or $Warmup -ne 0 -or $Measure -ne 40 -or $Repeat -ne 1 -or
        $DuctPressurePa -notin $matchedSeeds -or $LobePressureDifferencePa -ne 200 -or
        $B10CycleFault -cne 'OrdinaryDirect' -or -not ($B10ImmediateGmres -or $B10BoundedR10) -or -not $B10SelectedAccounting) {
        if ($B10BoundedR10) { throw 'B10BoundedR10 requires the isolated C v1 matched R10 replay at 200/200 Pa with selected ordinary accounting.' }
        throw 'B10MatchedR10 requires the isolated C v1 R10 Immediate comparison with selected ordinary accounting.'
    }
}
if ($B10BoundedOpen) {
    $openKeys = @('B10BoundedOpen','FixtureBase','Fixture','Solver','Scenario','Profile','Warmup','Measure','Repeat',
        'RoomWidth','RoomHeight','CorridorLength','CorridorWidth','DuctPressurePa','LobePressureDifferencePa',
        'B10CycleFault','B10SelectedAccounting','GameDir','GameExe','BuildManifest','TimeoutSeconds','CloseOnCompletion')
    if (@($PSBoundParameters.Keys | Where-Object { $_ -notin $openKeys }).Count -or
        -not $FixtureBase -or $Fixture -cne 'C' -or $Scenario -cne 'R10OpenPassive' -or $Solver -cne 'RhsOnly' -or
        $Profile -cne 'Off' -or $Warmup -ne 0 -or $Measure -ne 40 -or $Repeat -ne 1 -or
        $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or
        $DuctPressurePa -notin @(20,200) -or $LobePressureDifferencePa -ne $DuctPressurePa -or
        $B10CycleFault -cne 'OrdinaryDirect' -or -not $B10SelectedAccounting) {
        throw 'B10BoundedOpen requires the isolated C v1 R10OpenPassive OrdinaryDirect selected accounting replay at 20/20 or 200/200 Pa.'
    }
}
if ($B10BoundedR01) {
    $r01Keys = @('B10BoundedR01','FixtureBase','Fixture','Solver','Scenario','Profile','Warmup','Measure','Repeat',
        'RoomWidth','RoomHeight','CorridorLength','CorridorWidth','DuctPressurePa','LobePressureDifferencePa',
        'B10CycleFault','B10SelectedAccounting','GameDir','GameExe','BuildManifest','TimeoutSeconds','CloseOnCompletion')
    if (@($PSBoundParameters.Keys | Where-Object { $_ -notin $r01Keys }).Count -or
        -not $FixtureBase -or $Fixture -cne 'C' -or $Scenario -cne 'R10' -or $Solver -cne 'RhsOnly' -or
        $Profile -cne 'Off' -or $Warmup -ne 0 -or $Measure -ne 40 -or $Repeat -ne 1 -or
        $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or
        $DuctPressurePa -notin @(600,1600,4000) -or $LobePressureDifferencePa -ne 200 -or
        $B10CycleFault -cne 'OrdinaryDirect' -or -not $B10SelectedAccounting) {
        throw 'B10BoundedR01 requires the isolated C v1 unmatched R10 OrdinaryDirect selected accounting replay at 600, 1600 or 4000 Pa.'
    }
}
if ($boundedPassive -or $B10BoundedR02) {
    $arm = if ($B10BoundedR02) { 'bounded passive R02' } elseif ($B10BoundedR01) { 'bounded R01' }
        elseif ($B10BoundedR10) { 'bounded matched R10' } else { 'bounded open' }
    foreach ($key in @('B04_AFFINE','B04_ARM','B04_FAULT','B04_SOURCE_ENVELOPE','B04_FIXED_OMEGA','B04_ENVELOPE_DIAG','B04_CONTROL_ROWS','B05_CONTROL_ROWS')) {
        if ([Environment]::GetEnvironmentVariable('AO_REGRESSION_' + $key,'Process')) { throw "Conflicting inherited $arm request: $key" }
    }
}
$immediateProjection = $B06Projection -and $B10ImmediateGmres
if ($B10BoundedProjection -and (-not $B06Projection -or $B10ImmediateGmres)) {
    throw 'BoundedInterior requires the isolated B06 projection without Immediate.'
}
if ($immediateProjection -or $B10BoundedProjection) {
    $selector = if ($immediateProjection) { 'B10ImmediateGmres' } else { 'B10BoundedProjection' }
    $allowedProjection = @('B06Projection','B06CheckpointArchive',$selector,'FixtureBase',
        'Fixture','Solver','Scenario','Profile','Warmup','Measure','Repeat','DuctPressurePa',
        'LobePressureDifferencePa','GameDir','GameExe','BuildManifest','TimeoutSeconds','CloseOnCompletion')
    if (@($PSBoundParameters.Keys | Where-Object { $_ -notin $allowedProjection }).Count -or
        -not $B06CheckpointArchive -or -not (Test-Path -LiteralPath $B06CheckpointArchive -PathType Leaf) -or
        (Get-FileHash -LiteralPath $B06CheckpointArchive -Algorithm SHA256).Hash -ne
        '163B7C55B1A9BB7318AAFBE69E4ACE3EE2268CB6BB9026E106F5178FBFC9159F') {
        throw 'Scheduled B06 requires only the isolated projection and pinned 0009 archive.'
    }
    $B06CheckpointArchive = (Resolve-Path -LiteralPath $B06CheckpointArchive).Path
} elseif ($PSBoundParameters.ContainsKey('B06CheckpointArchive')) {
    throw 'B06CheckpointArchive requires B06Projection with Immediate or BoundedInterior.'
}
if ($B10BoundedR02 -and (-not $B10R02V1 -or $Fixture -cnotin @('B2','B'))) { throw 'B10BoundedR02 requires pinned B2/B v1.' }
if ($B10R02V1) {
    $allowedR02V1Parameters = @('B10R02V1','FixtureBase','Fixture','Solver','Scenario','Profile','Warmup','Measure','Repeat','DuctPressurePa','LobePressureDifferencePa','B10CycleFault','B10ImmediateGmres','CloseOnCompletion','GameDir','BuildManifest')
    if ($B10BoundedR02) { $allowedR02V1Parameters += @('B10BoundedR02','TimeoutSeconds') }
    if (@($PSBoundParameters.Keys | Where-Object { $_ -notin $allowedR02V1Parameters }).Count -gt 0 -or
        -not $FixtureBase -or $Fixture -notin @('B2','B') -or $Solver -ne 'RhsOnly' -or
        $Scenario -ne 'Default' -or $Profile -ne 'Off' -or $Warmup -ne 0 -or $Measure -ne 100 -or $Repeat -ne 1 -or
        $DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200 -or
        $B10CycleFault -ne 'OrdinaryDirect' -or ([bool]$B10ImmediateGmres -eq [bool]$B10BoundedR02) -or
        $B10SelectedAccounting -or $B10StagedNoCoarse -or $B10ImmediateFault -ne 'None') {
        throw 'B10R02V1 requires a pinned B2/B v1 replay: RhsOnly, OrdinaryDirect, ImmediateGmres or bounded B2/B, 100 cycles, default scenario and 200/200 Pa.'
    }
}
if ($B10PortFloor -and (-not $CompletedMist -or $SpeedProbe -cne 'Normal')) {
    throw 'B10PortFloor requires the Normal completed-mist probe.'
}
if ($CompletedMist -and (-not $SpeedProbe -or -not $B10ImmediateGmres)) {
    throw 'CompletedMist requires an Immediate SpeedProbe.'
}
if ($SpeedProbe -and -not $fastFrameProbe) {
    $speedKeys = @('B10PortFloor','CompletedMist','SpeedProbe','FixtureBase','Fixture','Solver','Measure','FanSchedule','VentSchedule','B10CycleFault','B10ImmediateGmres','GameDir','BuildManifest','CloseOnCompletion')
    if (@($PSBoundParameters.Keys | Where-Object { $_ -notin $speedKeys }).Count -or
        -not $FixtureBase -or $Fixture -ne 'B' -or $Measure -ne 40 -or $FanSchedule -ne '0:0' -or $VentSchedule -ne '0:0,10:1,30:0' -or
        -not (($Solver -eq 'Legacy' -and -not $B10ImmediateGmres -and $B10CycleFault -eq 'None') -or
              ($Solver -eq 'RhsOnly' -and $B10ImmediateGmres -and $B10CycleFault -eq 'OrdinaryDirectFan'))) {
        throw 'SpeedProbe requires the pinned B v4 VentCycle replay.'
    }
}
$b10ImmediateBv4FanMode = ($B10ImmediateGmres -or $B10BoundedPowered) -and $B10CycleFault -eq 'OrdinaryDirectFan'
$b10ImmediateBv4FanVentRequest = $b10ImmediateBv4FanMode -and $FanSchedule -eq '0:0' -and $VentSchedule -eq '0:0,10:1,30:0' -and $DuctSchedule -eq '0:1'
$b10ImmediateBv4FanDuctRequest = $b10ImmediateBv4FanMode -and $B10CycleFault -eq 'OrdinaryDirectFan' -and $FanSchedule -eq '0:0' -and $VentSchedule -eq '0:0' -and $DuctSchedule -eq '0:1,10:0,30:1'
$b10ImmediateBv4PoweredR05Request = $b10ImmediateBv4FanMode -and $FanSchedule -eq '0:100' -and $VentSchedule -eq '0:0' -and $DoorSchedule -eq '0:0,10:1,30:0' -and $GrillePort -eq 'insideA' -and $GrilleSchedule -eq '0:1' -and $DuctSchedule -eq '0:1'
$b10ImmediateBv4PoweredR06Request = $b10ImmediateBv4FanMode -and $FanSchedule -eq '0:100' -and $VentSchedule -eq '0:0' -and $DoorSchedule -eq '0:0' -and $GrillePort -eq 'insideA' -and $GrilleSchedule -eq '0:1,10:0,30:1' -and $DuctSchedule -eq '0:1'
$b10ImmediateBv4PoweredR07Request = $b10ImmediateBv4FanMode -and $FanSchedule -eq '0:100' -and $VentSchedule -eq '0:0' -and $DoorSchedule -eq '0:0' -and $GrillePort -eq 'outside' -and $GrilleSchedule -eq '0:1,10:0,30:1' -and $DuctSchedule -eq '0:1'
$b10ImmediateBv4FanRampRequest = $b10ImmediateBv4FanMode -and $FanSchedule -eq '0:0,8:10,16:50,24:100,32:0' -and $VentSchedule -eq '0:0' -and $DoorSchedule -eq '0:0' -and $GrillePort -eq 'insideA' -and $GrilleSchedule -eq '0:1' -and $DuctSchedule -eq '0:1'
if ($B10ReplaceGrille) {
    if (-not ($B10BoundedPowered -and $B10MapOwner -and $B10Delivery -and $B10DeliveryRelease -and
        $b10ImmediateBv4PoweredR07Request) -or $Fixture -cne 'B') {
        throw 'B10ReplaceGrille requires the isolated B v4 FullFan R07Release replay.'
    }
    if ((Get-ChildItem Env:AO_REGRESSION_* | Where-Object { $_.Value -ne '' }) -or $env:AO_R02_V1) {
        throw 'B10ReplaceGrille rejects inherited regression settings.'
    }
}
$boundedMapEdit = $B10BoundedPowered -and $Fixture -ceq 'B' -and ($b10ImmediateBv4PoweredR05Request -or $b10ImmediateBv4PoweredR06Request)
if ($env:AO_REGRESSION_B10_MAP_OWNER -or ($B10MapOwner -and -not ($boundedMapEdit -or $B10BoundedR10 -or $stoppedFanMapInterval -or $B10StoppedService -or
    ($B10BoundedCoast -and (-not $B10SaveCoast -or $b10PendingCapture)) -or
    ($B10Delivery -and -not $B10SaveDelivery) -or $poweredSave))) {
    throw 'B10MapOwner requires an allowed bounded nominal, Coast, R05, R06, R07Bridge, R07Release, elapsed VentCycle or partial R07 checkpoint replay.'
}
if ($env:AO_REGRESSION_B10_DELIVERY -or ($B10DeliveryRelease -and -not $B10Delivery) -or ($B10Delivery -and -not ($coastMapInterval -or $coastDeliveryRestore) -and
    (-not $B10BoundedPowered -or -not $b10ImmediateBv4PoweredR07Request -or $Fixture -cne 'B'))) {
    throw 'B10Delivery requires bounded R07 on B v4 or held mapped Coast on BIndependent, without inherited tracer state.'
}
if ($B10SplitDelivery -and (-not $B10BoundedPowered -or -not $b10ImmediateBv4FanDuctRequest -or
    $Fixture -cne 'B' -or $Solver -cne 'RhsOnly' -or $Scenario -cne 'Default' -or
    $B10CycleFault -cne 'OrdinaryDirectFan' -or $DoorSchedule -cne '0:0' -or
    $GrillePort -cne 'insideA' -or $GrilleSchedule -cne '0:1' -or
    $env:AO_REGRESSION_B09_TRACER -or $env:AO_REGRESSION_B09_TRACER_REPEAT)) {
    throw 'B10SplitDelivery requires the exact stopped-fan B v4 R08 split and rejoin replay without inherited tracer state.'
}
if ($B10SaveDelivery -and (-not $B10Delivery -or $B10DeliveryRelease)) {
    throw 'Delivery capture requires the exact bounded R07Bridge replay.'
}
$b10ImmediateBv4PoweredCycleRequest = $b10ImmediateBv4PoweredR05Request -or $b10ImmediateBv4PoweredR06Request -or $b10ImmediateBv4PoweredR07Request -or $b10ImmediateBv4FanRampRequest
$b10ImmediateBv4FanCycleRequest = $b10ImmediateBv4FanVentRequest -or $b10ImmediateBv4FanDuctRequest -or $b10ImmediateBv4PoweredCycleRequest
if ($B10BoundedPowered -and (-not ($b10ImmediateBv4PoweredR05Request -or $b10ImmediateBv4PoweredR06Request -or $b10ImmediateBv4PoweredR07Request -or
    ($b10ImmediateBv4FanDuctRequest -and $Fixture -ceq 'B')) -or
    $B10ImmediateGmres -or $B10PortFloor -or $SpeedProbe -or $CompletedMist)) {
    throw 'Bounded powered selection requires one fixed 100% R05-R07 or stopped-fan B v4 R08 replay without floor or speed trials.'
}
if ($b10ImmediateBv4FanMode) {
    $allowedBv4ImmediateFanParameters = @('B10PortFloor','CompletedMist','SpeedProbe','FixtureBase','Fixture','Solver','Scenario','Profile','Warmup','Measure','Repeat','RoomWidth','RoomHeight','CorridorLength','CorridorWidth','DuctPressurePa','LobePressureDifferencePa','FanSchedule','VentSchedule','DoorSchedule','GrillePort','GrilleSchedule','DuctSchedule','B10CycleFault','B10ImmediateGmres','GameDir','GameExe','BuildManifest','TimeoutSeconds','CloseOnCompletion')
    if ($B10BoundedPowered) { $allowedBv4ImmediateFanParameters += 'B10BoundedPowered' }
    if ($boundedMapEdit) { $allowedBv4ImmediateFanParameters += 'B10MapOwner' }
    if ($B10Delivery) { $allowedBv4ImmediateFanParameters += @('B10Delivery','B10DeliveryRelease','B10SaveDelivery','B10MapOwner') }
    if ($B10ReplaceGrille) { $allowedBv4ImmediateFanParameters += 'B10ReplaceGrille' }
    if ($B10PartialDelivery) { $allowedBv4ImmediateFanParameters += 'B10PartialDelivery' }
    if ($B10SplitDelivery) { $allowedBv4ImmediateFanParameters += 'B10SplitDelivery' }
    if (@($PSBoundParameters.Keys | Where-Object { $_ -notin $allowedBv4ImmediateFanParameters }).Count -gt 0 -or
        -not $FixtureBase -or ($Fixture -ne 'B' -and -not ($independentFixture -and $B10BoundedPowered)) -or
        $Solver -ne 'RhsOnly' -or $Scenario -ne 'Default' -or
        $Profile -ne 'Off' -or $Warmup -ne 0 -or $Measure -ne 40 -or $Repeat -ne 1 -or
        $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or
        $DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200 -or
        ($FanSchedule -ne '0:0' -and -not $b10ImmediateBv4PoweredCycleRequest) -or -not $b10ImmediateBv4FanCycleRequest -or
        (-not $b10ImmediateBv4PoweredCycleRequest -and ($DoorSchedule -ne '0:0' -or $GrillePort -ne 'insideA' -or $GrilleSchedule -ne '0:1')) -or
        $B10ImmediateFault -ne 'None' -or $B10SelectedAccounting -or $B07bAccounting -or $B07bPacing) {
        throw 'Immediate B-v4 OrdinaryDirectFan requires a pinned 40-cycle request: an approved stopped-fan path, powered R05-R07, or FanRamp, with no faults or selected accounting.'
    }
}
if ($B07bPacing -and $TemporalProbe) { throw 'B07bPacing conflicts with TemporalProbe.' }
if ($E4Timing -and ($PrepareFixture -or $Profile -ne 'Off' -or $Warmup -ne 0 -or $Measure -gt 500 -or $TemporalProbe -or $NativeProbe -ne 'None')) { throw 'E4Timing requires a bounded numerical measurement without temporal/native probes.' }
if ($CloseOnValidationFailure -and (-not $CloseOnCompletion -or $PrepareFixture -or $NativeProbe -ne 'None')) { throw 'CloseOnValidationFailure requires CloseOnCompletion and an ordinary measurement.' }
if ($MatrixTrace -and ($PrepareFixture -or $Profile -ne 'Off' -or $Solver -eq 'RhsOnly')) { throw 'MatrixTrace requires a measurement run, Profile Off, and Legacy or CoupledCoarse.' }
if ($GuardedPortFault -ne 'None' -and -not $GuardedPortBlock) { throw 'GuardedPortFault requires GuardedPortBlock.' }
if ($PSBoundParameters.ContainsKey('JacobiSweeps') -and -not $GuardedPortBlock -and -not $B03bCandidate) {
    if ($PrepareFixture -or $Scenario -ne 'Default' -or $Profile -ne 'Off' -or -not $MatrixTrace -or $Solver -eq 'RhsOnly' -or $JacobiSweeps % 8 -eq 0) {
        throw 'JacobiSweeps requires a Default replay, Profile Off, MatrixTrace, Legacy or CoupledCoarse, and a nonmultiple of eight.'
    }
    if ($Measure -gt 40 -or $Measure * [Math]::Ceiling($JacobiSweeps / 8.0) -gt 120) { throw 'Jacobi measurement exceeds matrix trace capacity.' }
}
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$game = (Resolve-Path -LiteralPath $GameDir).Path
if ($PrepareFixture -and ($FixtureBase -or $Repeat -ne 1)) { throw 'Prepare one fixture at a time; do not specify FixtureBase or Repeat.' }
if ($PrepareFixture) {
    foreach ($option in @('Solver','Profile','Warmup','Measure','DuctPressurePa','LobePressureDifferencePa','FanSchedule','VentSchedule','DoorSchedule','GrillePort','GrilleSchedule','DuctSchedule','Scenario')) {
        if ($PSBoundParameters.ContainsKey($option)) { throw "$option is a measurement option. Specify it with FixtureBase, not PrepareFixture." }
    }
}
if (-not $PrepareFixture -and -not $restoreCheckpoint -and (-not $FixtureBase -or $BaseRun)) { throw 'Specify -PrepareFixture (optionally -BaseRun for a raw map), or -FixtureBase for measurement.' }
if (-not $PrepareFixture -and $Profile -eq 'Off' -and ($Warmup -ne 0 -or $Measure -gt 600)) {
    throw 'Numerical windows require zero warmup and <= 600 cycles.'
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
if (-not $deliverySave) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }

function Get-DeliveryPath([string]$Path, [switch]$Directory) {
    $item = Get-Item -LiteralPath $Path -Force
    if ($item.PSIsContainer -ne [bool]$Directory) { throw "Unexpected checkpoint path type: $Path" }
    for ($entry = $item; $null -ne $entry; ) {
        if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Linked checkpoint path: $($entry.FullName)" }
        $entry = if ($entry -is [IO.FileInfo]) { $entry.Directory } else { $entry.Parent }
    }
    return $item.FullName
}

function Read-DeliverySaveReceipt([string]$Path, [switch]$Coast, [switch]$CoastDelivery) {
    $receipt = @{}
    foreach ($line in Get-Content -LiteralPath (Get-DeliveryPath $Path)) {
        if ($line -cnotmatch '^(sha256|tick|mvid|mapId|packed|payload)=(.+)$' -or $receipt.ContainsKey($Matches[1])) {
            throw "Invalid or duplicate delivery save receipt line: $Path"
        }
        $receipt[$Matches[1]] = $Matches[2]
    }
    [int]$tick = 0
    [uint32]$packed = 0
    [guid]$mvid = [guid]::Empty
    if ($receipt.Count -ne 6 -or $receipt.sha256 -notmatch '^[a-f0-9]{64}$' -or
        $receipt.tick -notmatch '^[1-9][0-9]*$' -or -not [int]::TryParse($receipt.tick, [ref]$tick) -or $tick -le 6 -or
        -not [guid]::TryParseExact($receipt.mvid, 'D', [ref]$mvid) -or $mvid -eq [guid]::Empty -or
        $receipt.mapId -cne '0' -or $receipt.packed -notmatch '^(0|[1-9][0-9]*)$' -or
        -not [uint32]::TryParse($receipt.packed, [ref]$packed) -or
        ($Coast -and -not $CoastDelivery -and ($packed -ne 0 -or $receipt.payload -cne '1:0:250:250:0')) -or
        (-not $Coast -and (($packed -band 255) -ne 255 -or
            $receipt.payload -cnotmatch '^1:0:250:250:[1-9][0-9]*\|' -or
            $receipt.payload -cnotmatch '(?:^|\|)2355:AO_BlindSmoke:[^|]+(?:\||$)'))) {
        throw "Incomplete delivery save receipt: $Path"
    }
    if ($CoastDelivery) {
        $entries = $receipt.payload.Split('|')
        $count = $entries.Length - 1
        if (-not $Coast -or $packed -gt 255 -or $count -lt 1 -or $count -gt 4 -or $entries[0] -cne "1:0:250:250:$count") {
            throw "Incomplete Coast delivery ledger or invalid packed smoke: $Path"
        }
        $previousCell = -1
        for ($i = 1; $i -le $count; $i++) {
            [double]$amount = 0
            if ($entries[$i] -cnotmatch '^(2323|2341|4829|7323):AO_BlindSmoke:([0-9]+(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?)$' -or
                [int]$Matches[1] -le $previousCell -or
                -not [double]::TryParse($Matches[2], [Globalization.NumberStyles]::Float, [Globalization.CultureInfo]::InvariantCulture, [ref]$amount) -or
                [double]::IsInfinity($amount) -or $amount -le 0) {
                throw "Invalid Coast delivery ledger row: $Path"
            }
            $previousCell = [int]$Matches[1]
        }
    }
    return $receipt
}

function Get-CheckpointCaptureRoot([string]$Path) {
    $capture = Get-DeliveryPath $Path -Directory
    $isolatedParent = Get-DeliveryPath $parent -Directory
    $directory = [IO.DirectoryInfo]::new($capture)
    if ($directory.Parent.FullName -ne $isolatedParent -or $directory.Name -notmatch '^\d{8}_\d{6}_\d{3}_[a-f0-9]{32}$' -or
        (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'ao-regression.marker')) -Raw).Trim() -cne 'ao-regression-v1') {
        throw 'CheckpointRun must be a canonical isolated Capture directory.'
    }
    if ((Test-Path -LiteralPath (Join-Path $capture 'bootstrap-error.txt')) -or
        (Test-Path -LiteralPath (Join-Path $capture 'result\failure.txt'))) { throw 'Capture reports a failure.' }
    return $capture
}

function Assert-PartialDeliveryReceipt([string]$Root) {
    $receiptPath = Get-DeliveryPath (Join-Path $Root 'b10-partial.txt')
    if ([string]::IsNullOrWhiteSpace((Get-Content -LiteralPath $receiptPath -Raw))) {
        throw "Missing partial delivery evidence: $receiptPath"
    }
}

function Assert-PartialDeliverySave([string]$Path) {
    $reader = [Xml.XmlReader]::Create($Path)
    try {
        $found = $false
        while (-not $reader.EOF) {
            if ($reader.NodeType -eq [Xml.XmlNodeType]::Element -and $reader.Name -ceq 'aoDuctInterval') {
                if ($found -or [string]::IsNullOrWhiteSpace($reader.ReadElementContentAsString())) {
                    throw 'Partial delivery save requires exactly one nonempty aoDuctInterval element.'
                }
                $found = $true
            } else { [void]$reader.Read() }
        }
        if (-not $found) { throw 'Partial delivery save lacks aoDuctInterval.' }
    } finally { $reader.Dispose() }
}

function Read-DeliveryCapture([string]$Path) {
    $capture = Get-CheckpointCaptureRoot $Path
    $captureLaunch = Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'launcher.json')) -Raw | ConvertFrom-Json
    $captureRun = Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'result\run.json')) -Raw | ConvertFrom-Json
    $receipt = Read-DeliverySaveReceipt (Join-Path $capture 'b10-checkpoint.txt')
    $expectedLaunch = @{schema='ao.regression-launch.v1'; operation='run'; fixture='B'; geometryVersion=4; scenario='Default';
        solver='RhsOnly'; profile='Off'; measure=40; warmup=0; repeatIndex=1; ductPressurePa=200; lobePressureDifferencePa=200;
        fanSchedule='0:100'; ventSchedule='0:0'; doorSchedule='0:0'; grillePort='outside'; grilleSchedule='0:1,10:0,30:1'; ductSchedule='0:1';
        b10Save='Capture'; b10Delivery='R07Bridge'; b10CycleFault='OrdinaryDirectFan'; b10Schedule='BoundedInterior';
        loadMethod='ExplicitGameDataSaveLoader'; gameVersion=$version; revision=$head; assemblyMvid=$assembly.MVID;
        assemblySha256=$assembly.SHA256; baseSaveSha256=$pinnedBv4Descriptor.Split(',')[-1]}
    foreach ($key in $expectedLaunch.Keys) {
        if ($captureLaunch.$key -ne $expectedLaunch[$key]) { throw "Capture launcher identity mismatch: $key" }
    }
    if ($poweredSave -or $poweredSeries) {
        if ($captureLaunch.b10MapOwner -cne 'FullFan' -or $captureRun.b10MapOwner -cne 'FullFan' -or
            $captureLaunch.b10MicIntervalGate -or $captureRun.b10MicIntervalGate) {
            throw 'Powered checkpoint requires an unheld FullFan map.'
        }
    } elseif ($captureLaunch.b10MapOwner -or $captureRun.b10MapOwner) {
        throw 'Mapped R07 checkpoint requires the matching series restore.'
    }
    $partialMarker = $captureLaunch.PSObject.Properties['b10PartialDelivery']
    if (($null -ne $partialMarker) -ne [bool]$B10PartialDelivery -or
        ($null -ne $partialMarker -and ($partialMarker.Value -isnot [bool] -or -not $partialMarker.Value))) {
        throw 'Capture partial delivery selection mismatch.'
    }
    if ($captureRun.schema -cne 'ao.regression-window.v1' -or $captureRun.status -cne 'completed' -or $captureRun.reason -cne 'target_reached' -or
        $captureRun.b10Save -cne 'Capture' -or $captureRun.b10Delivery -cne 'R07Bridge' -or $captureRun.b10Schedule -cne 'BoundedInterior' -or
        $captureRun.b10DirectAffine -ne $true -or $captureRun.measurementCompleted -ne 40 -or $captureRun.measurementTarget -ne 40 -or
        $captureRun.endTick -ne [int]$receipt.tick -or $captureRun.mapId -ne [int]$receipt.mapId -or
        $captureRun.assemblyMvid -ne $assembly.MVID -or $receipt.mvid -ne $assembly.MVID -or
        (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'isolated-ready.txt')) -Raw).Trim() -ne $assembly.MVID -or
        (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'fixture-replay-confirmed.txt')) -Raw).Trim() -cne $pinnedBv4Descriptor -or
        (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'fixture-base.txt')) -Raw).Trim() -cne $pinnedBv4Descriptor) {
        throw 'Capture run or fixture identity mismatch.'
    }
    $drain = Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'result\b10-ordinary-nominal.txt'))
    foreach ($row in @('schema=ao.b10.ordinary-nominal.v1','collections=40','pendingGas=False','localConsumed=True','gasConsumed=True','failure=False')) {
        if ($drain -cnotcontains $row) { throw "Capture drain receipt missing $row" }
    }
    $producer = @(Import-Csv -LiteralPath (Get-DeliveryPath (Join-Path $capture 'result\b10-delivery-cycles.csv')))
    if ($producer.Count -ne 40 -or $producer[-1].syncTick -cne $receipt.tick) { throw 'Incomplete delivery producer receipt.' }
    for ($cycle = 1; $cycle -le 40; $cycle++) {
        $row = $producer[$cycle-1]
        if ($row.cycle -ne "$cycle" -or $row.mapId -cne $receipt.mapId -or $row.species -cne 'AO_BlindSmoke') {
            throw "Capture producer identity mismatch at cycle $cycle"
        }
    }
    $save = Get-DeliveryPath (Join-Path $capture 'Saves\ao-b10-checkpoint.rws')
    if ((Get-FileHash -LiteralPath $save -Algorithm SHA256).Hash -ne $receipt.sha256) { throw 'Capture checkpoint SHA-256 mismatch.' }
    if ($B10PartialDelivery) {
        Assert-PartialDeliverySave $save
        Assert-PartialDeliveryReceipt $capture
    }
    return @{Root=$capture; Save=$save; Receipt=$receipt}
}

function Read-CoastCapture([string]$Path, [switch]$DeliveryCheckpoint) {
    $capture = Get-CheckpointCaptureRoot $Path
    $captureLaunch = Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'launcher.json')) -Raw | ConvertFrom-Json
    $captureRun = Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'result\run.json')) -Raw | ConvertFrom-Json
    $receipt = Read-DeliverySaveReceipt (Join-Path $capture 'b10-checkpoint.txt') -Coast -CoastDelivery:$DeliveryCheckpoint
    $preparedSha = $pinnedCoastDescriptor.Split(',')[-1]
    $expectedLaunch = @{schema='ao.regression-launch.v1'; operation='run'; fixture='BIndependent'; geometryVersion=5;
        scenario='Default'; solver='RhsOnly'; profile='Off'; measure=150; warmup=0; repeatIndex=1;
        ductPressurePa=200; lobePressureDifferencePa=200; fanSchedule='0:0,8:100,40:0'; ventSchedule='0:0'; doorSchedule='0:0';
        grillePort='insideA'; grilleSchedule='0:1,16:0,32:1'; ductSchedule='0:1'; b10Save='Capture';
        b10Coast=$true; b10FrameClock=$true; b10CycleFault='OrdinaryDirectFan'; b10Schedule='BoundedInterior';
        loadMethod='ExplicitGameDataSaveLoader'; gameVersion=$version; revision=$head; assemblyMvid=$assembly.MVID;
        assemblySha256=$assembly.SHA256; baseSaveSha256=$preparedSha}
    foreach ($key in $expectedLaunch.Keys) {
        if ($captureLaunch.$key -ne $expectedLaunch[$key]) { throw "Coast capture launcher identity mismatch: $key" }
    }
    if ($DeliveryCheckpoint) {
        if ($captureLaunch.b10Delivery -cne 'CoastCheckpoint' -or $captureRun.b10Delivery -cne 'CoastCheckpoint' -or
            $captureLaunch.b10MapOwner -cne 'EndpointFan' -or $captureRun.b10MapOwner -cne 'EndpointFan' -or
            $captureLaunch.b10MicIntervalGate -isnot [bool] -or -not $captureLaunch.b10MicIntervalGate -or
            $captureRun.b10MicIntervalGate -isnot [bool] -or -not $captureRun.b10MicIntervalGate) {
            throw 'Missing held Coast delivery checkpoint identity.'
        }
    } elseif ($null -ne $captureLaunch.PSObject.Properties['b10Delivery'] -or $null -ne $captureRun.PSObject.Properties['b10Delivery']) {
        throw 'Unexpected Coast delivery checkpoint identity.'
    }
    $partialMarker = $captureLaunch.PSObject.Properties['b10PartialDelivery']
    if (($null -ne $partialMarker) -ne [bool]$B10PartialDelivery -or
        ($null -ne $partialMarker -and ($partialMarker.Value -isnot [bool] -or -not $partialMarker.Value))) {
        throw 'Coast capture partial delivery selection mismatch.'
    }
    if ((Test-Path -LiteralPath (Join-Path $capture 'result\b10-delivery-release.csv')) -or
        $captureRun.schema -cne 'ao.regression-window.v1' -or $captureRun.status -cne 'completed' -or
        $captureRun.reason -cne 'target_reached' -or $captureRun.b10Save -cne 'Capture' -or
        $captureRun.b10Coast -isnot [bool] -or -not $captureRun.b10Coast -or
        $captureRun.b10Schedule -cne 'BoundedInterior' -or $captureRun.b10DirectAffine -ne $true -or
        $captureRun.measurementCompleted -ne 150 -or $captureRun.measurementTarget -ne 150 -or
        $captureRun.endTick -ne [int]$receipt.tick -or $captureRun.mapId -ne [int]$receipt.mapId -or
        $captureRun.assemblyMvid -ne $assembly.MVID -or $receipt.mvid -ne $assembly.MVID -or
        (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'isolated-ready.txt')) -Raw).Trim() -ne $assembly.MVID -or
        (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'fixture-replay-confirmed.txt')) -Raw).Trim() -cne $pinnedCoastDescriptor -or
        (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'fixture-base.txt')) -Raw).Trim() -cne $pinnedCoastDescriptor) {
        throw 'Coast capture run or fixture identity mismatch.'
    }
    $original = Get-DeliveryPath (Join-Path $capture 'Saves\ao-regression-base.rws')
    if ((Get-FileHash -LiteralPath $original -Algorithm SHA256).Hash -ne $preparedSha) { throw 'Coast capture prepared save SHA-256 mismatch.' }
    $drain = Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'result\b10-ordinary-nominal.txt'))
    foreach ($row in @('schema=ao.b10.ordinary-nominal.v1','collections=150','pendingGas=False','localConsumed=True','gasConsumed=True','failure=False')) {
        if ($drain -cnotcontains $row) { throw "Coast capture drain receipt missing $row" }
    }
    $producer = @(Import-Csv -LiteralPath (Get-DeliveryPath (Join-Path $capture 'result\b10-powered-cycles.csv')))
    if ($producer.Count -ne 150 -or $producer[-1].syncTick -cne $receipt.tick) { throw 'Incomplete Coast producer receipt.' }
    for ($cycle = 1; $cycle -le 150; $cycle++) {
        $row = $producer[$cycle-1]
        if ($row.cycle -cne "$cycle" -or $row.pendingDuctGasAfterSync -cne '0') {
            throw "Coast producer identity mismatch at cycle $cycle"
        }
    }
    $null = Get-DeliveryPath (Join-Path $capture 'b10-history.txt')
    $save = Get-DeliveryPath (Join-Path $capture 'Saves\ao-b10-checkpoint.rws')
    if ((Get-FileHash -LiteralPath $save -Algorithm SHA256).Hash -ne $receipt.sha256) { throw 'Coast capture checkpoint SHA-256 mismatch.' }
    if ($B10PartialDelivery) {
        Assert-PartialDeliverySave $save
        Assert-PartialDeliveryReceipt $capture
    }
    return @{Root=$capture; Save=$save; Receipt=$receipt}
}

function Read-PendingReceipt([string]$Path) {
    $receipt = @{}
    foreach ($line in Get-Content -LiteralPath (Get-DeliveryPath $Path)) {
        if ($line -cnotmatch '^(sha256|tick|mvid|mapId|packed|payload)=(.+)$' -or $receipt.ContainsKey($Matches[1])) {
            throw "Invalid or duplicate pending checkpoint receipt line: $Path"
        }
        $receipt[$Matches[1]] = $Matches[2]
    }
    [int]$tick = 0
    [uint32]$packed = 0
    [guid]$mvid = [guid]::Empty
    if ($receipt.Count -ne 6 -or $receipt.sha256 -cnotmatch '^[A-F0-9]{64}$' -or
        $receipt.tick -cnotmatch '^[1-9][0-9]*$' -or
        -not [int]::TryParse($receipt.tick,[Globalization.NumberStyles]::None,[Globalization.CultureInfo]::InvariantCulture,[ref]$tick) -or
        $tick -gt 180 -or $receipt.mapId -cne '0' -or
        -not [uint32]::TryParse($receipt.packed,[Globalization.NumberStyles]::None,[Globalization.CultureInfo]::InvariantCulture,[ref]$packed) -or
        -not [guid]::TryParseExact($receipt.mvid,'D',[ref]$mvid) -or $mvid -eq [guid]::Empty) {
        throw "Pending checkpoint clock or packed value invalid: $Path"
    }
    if ($receipt.payload -cne '1:0:250:250:0') {
        $entries = $receipt.payload.Split('|')
        $count = $entries.Length - 1
        if ($count -lt 1 -or $count -gt 4 -or $entries[0] -cne "1:0:250:250:$count") {
            throw "Pending checkpoint payload is neither empty nor a Coast delivery ledger: $Path"
        }
        $previousCell = -1
        for ($i = 1; $i -le $count; $i++) {
            [double]$amount = 0
            if ($entries[$i] -cnotmatch '^(2323|2341|4829|7323):AO_BlindSmoke:([0-9]+(?:\.[0-9]+)?(?:[Ee][+-]?[0-9]+)?)$' -or
                [int]$Matches[1] -le $previousCell -or
                -not [double]::TryParse($Matches[2],[Globalization.NumberStyles]::Float,[Globalization.CultureInfo]::InvariantCulture,[ref]$amount) -or
                [double]::IsInfinity($amount) -or [double]::IsNaN($amount) -or $amount -le 0) {
                throw "Invalid pending checkpoint delivery row: $Path"
            }
            $previousCell = [int]$Matches[1]
        }
    }
    return $receipt
}

function Read-PendingMetadata([string]$Root, $Receipt) {
    $path = Get-DeliveryPath (Join-Path $Root 'b10-pending.txt')
    $metadata = @{}
    foreach ($line in Get-Content -LiteralPath $path) {
        if ($line -cnotmatch '^(schema|tick|committed|observed|launch|completedAt|waiting|generation|closeId|intervalSha256)=(.+)$' -or
            $metadata.ContainsKey($Matches[1])) { throw "Invalid or duplicate pending metadata line: $path" }
        $metadata[$Matches[1]] = $Matches[2]
    }
    $names = @('schema','tick','committed','observed','launch','completedAt','waiting','generation','closeId','intervalSha256')
    if ($metadata.Count -ne $names.Count -or @($names | Where-Object { -not $metadata.ContainsKey($_) }).Count -or
        $metadata.schema -cne 'ao.b10.pending.v1' -or $metadata.intervalSha256 -cnotmatch '^[0-9A-F]{64}$') {
        throw "Incomplete pending metadata: $path"
    }
    $numbers = @{}
    foreach ($name in @('tick','committed','observed','launch','completedAt','waiting','generation','closeId')) {
        [long]$value = 0
        if ($metadata[$name] -cnotmatch '^(0|[1-9][0-9]*)$' -or
            -not [long]::TryParse($metadata[$name],[Globalization.NumberStyles]::None,[Globalization.CultureInfo]::InvariantCulture,[ref]$value)) {
            throw "Invalid pending metadata integer ${name}: $path"
        }
        $numbers[$name] = $value
    }
    $steps = $numbers.committed / 6
    if ($numbers.tick -ne [long]$Receipt.tick -or $numbers.tick -gt 180 -or $steps -lt 1 -or $steps -gt 12 -or
        ($numbers.committed % 6) -ne 0 -or $numbers.waiting -lt 2 -or $numbers.waiting -gt 24 -or
        $numbers.observed -ne ($numbers.committed + $numbers.waiting * 6) -or
        $numbers.launch -lt $numbers.committed -or $numbers.completedAt -ne $numbers.tick -or $numbers.completedAt -lt $numbers.launch -or
        ($numbers.tick - $numbers.observed) -lt 0 -or ($numbers.tick - $numbers.observed) -gt 5 -or
        $numbers.closeId -lt 1) {
        throw "Pending metadata clock, queue, or generation mismatch: $path"
    }
    $save = Get-DeliveryPath (Join-Path $Root 'Saves\ao-b10-checkpoint.rws')
    $xmlReader = [Xml.XmlReader]::Create($save)
    try {
        $intervalText = $null
        while (-not $xmlReader.EOF) {
            if ($xmlReader.NodeType -eq [Xml.XmlNodeType]::Element -and $xmlReader.Name -ceq 'aoDuctInterval') {
                if ($null -ne $intervalText) { throw 'Pending checkpoint contains duplicate aoDuctInterval elements.' }
                $intervalText = $xmlReader.ReadElementContentAsString()
            } else { [void]$xmlReader.Read() }
        }
    } finally { $xmlReader.Dispose() }
    if ($null -eq $intervalText -or
        [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($intervalText))) -cne $metadata.intervalSha256) {
        throw 'Pending interval text SHA-256 mismatch.'
    }
    $csvPath = Get-DeliveryPath (Join-Path $Root 'b10-pending-before.csv')
    Assert-PendingStepsCsv $csvPath $steps
    return @{Metadata=$metadata; Numbers=$numbers; Steps=[int]$steps}
}

function Assert-PendingStepsCsv([string]$Path, [long]$ExpectedRows) {
    $expectedHeader = 'end,launch,sync,observed,waiting,cells,rates,points,fan,frequency,captureCost,captureBytes,oxygen,mist,mix,heat,water,fanAtCut'
    if ((Get-Content -LiteralPath $Path -TotalCount 1) -cne $expectedHeader) { throw 'Pending steps CSV header mismatch.' }
    $rows = @(Import-Csv -LiteralPath $Path)
    if ($rows.Count -ne $ExpectedRows) { throw 'Pending steps CSV count does not match the required interval range.' }
}

function Read-PendingCapture([string]$Path) {
    $capture = Get-CheckpointCaptureRoot $Path
    $launchPath = Get-DeliveryPath (Join-Path $capture 'launcher.json')
    $launch = Get-Content -LiteralPath $launchPath -Raw | ConvertFrom-Json
    $receipt = Read-PendingReceipt (Join-Path $capture 'b10-checkpoint.txt')
    $pending = Read-PendingMetadata $capture $receipt
    $preparedSha = $pinnedCoastDescriptor.Split(',')[-1]
    $expected = @{schema='ao.regression-launch.v1'; operation='run'; fixture='BIndependent'; geometryVersion=5;
        scenario='Default'; solver='RhsOnly'; profile='Off'; measure=150; warmup=0; repeatIndex=1;
        ductPressurePa=200; lobePressureDifferencePa=200; fanSchedule='0:0,8:100,40:0'; ventSchedule='0:0'; doorSchedule='0:0';
        grillePort='insideA'; grilleSchedule='0:1,16:0,32:1'; ductSchedule='0:1'; b10Save='Capture'; b10MapOwner='EndpointFan';
        b10PoweredService=$true; b10PendingCheckpoint=$true; b10Coast=$true; b10FrameClock=$true; b10CycleFault='OrdinaryDirectFan'; b10Schedule='BoundedInterior';
        loadMethod='ExplicitGameDataSaveLoader'; gameVersion=$version; revision=$head; assemblyMvid=$assembly.MVID;
        assemblySha256=$assembly.SHA256; baseSaveSha256=$preparedSha}
    foreach ($key in $expected.Keys) { if ($launch.$key -ne $expected[$key]) { throw "Pending capture launcher identity mismatch: $key" } }
    if ((Test-Path -LiteralPath (Join-Path $capture 'result\run.json')) -or
        (Test-Path -LiteralPath (Join-Path $capture 'result\failure.txt')) -or
        $receipt.sha256 -ne (Get-FileHash -LiteralPath (Join-Path $capture 'Saves\ao-b10-checkpoint.rws') -Algorithm SHA256).Hash -or
        $receipt.mvid -ne $assembly.MVID -or $receipt.mapId -cne '0' -or $receipt.tick -ne [string]$pending.Numbers.tick -or
        (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'isolated-ready.txt')) -Raw).Trim() -ne $assembly.MVID -or
        (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'autoload-dispatched.txt')) -Raw).Trim() -ne $assembly.MVID -or
        (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'autoload-identity-confirmed.txt')) -Raw).Trim() -cne '1,0,250,250' -or
        (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'baseline.txt')) -Raw).Trim() -cne '1,0,250,250' -or
        (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'fixture-replay-confirmed.txt')) -Raw).Trim() -cne $pinnedCoastDescriptor -or
        (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture 'fixture-base.txt')) -Raw).Trim() -cne $pinnedCoastDescriptor -or
        (Get-FileHash -LiteralPath (Get-DeliveryPath (Join-Path $capture 'Saves\ao-regression-base.rws')) -Algorithm SHA256).Hash -ne $preparedSha) {
        throw 'Pending capture save, loaded build, or v5 fixture identity mismatch.'
    }
    return @{Root=$capture; Save=(Get-DeliveryPath (Join-Path $capture 'Saves\ao-b10-checkpoint.rws')); Receipt=$receipt; Pending=$pending; Descriptor=$pinnedCoastDescriptor}
}

function Assert-DeliveryReceiptMatch($Expected, $Actual) {
    foreach ($key in @('tick','mapId','packed','payload')) {
        if ($Actual[$key] -cne $Expected[$key]) { throw "Delivery checkpoint readback mismatch: $key" }
    }
    foreach ($key in @('sha256','mvid')) {
        if ($Actual[$key] -ne $Expected[$key]) { throw "Delivery checkpoint identity mismatch: $key" }
    }
}

if ($deliverySave) { $parent = Get-DeliveryPath $parent -Directory }
$seed = $null; $descriptor = $null; $seedIdentity = $null
$operation = if ($restoreCheckpoint) { 'reload' } elseif ($PrepareFixture) { 'prepare' } else { 'run' }
if ($restoreCheckpoint) {
    $capture = if ($b10PendingRestore) { Read-PendingCapture $CheckpointRun }
        elseif ($B10RestoreCoast) { Read-CoastCapture $CheckpointRun -DeliveryCheckpoint:$coastDeliveryCheckpoint }
        else { Read-DeliveryCapture $CheckpointRun }
    if ($b10PendingRestore) {
        # The seed for reload is the checked checkpoint. Its hash differs from the original v5 base.
        if ($capture.Descriptor -cne $pinnedCoastDescriptor) { throw 'Pending restore requires the authenticated BIndependent v5 fixture.' }
    } elseif ($B10RestoreCoast) {
        & python -B (Join-Path $PSScriptRoot 'audit_b10_coast_checkpoint.py') $capture.Root @coastAuditArgs
        if ($LASTEXITCODE -ne 0) { throw 'Coast capture audit failed; resume not started.' }
    } elseif ($B10ResumeDelivery) {
        $null = Get-DeliveryPath (Join-Path $capture.Root 'b10-history.txt')
        & python -B (Join-Path $PSScriptRoot 'audit_b10_history.py') $capture.Root
        if ($LASTEXITCODE -ne 0) { throw 'Capture history audit failed; resume not started.' }
    }
    $seed = $capture.Save
    $seedIdentity = "$($capture.Receipt.tick),$($capture.Receipt.mapId),250,250"
} elseif ($BaseRun -or $FixtureBase) {
    $base = (Resolve-Path -LiteralPath $(if ($PrepareFixture) { $BaseRun } else { $FixtureBase })).Path
    if ($saveCheckpoint) { $base = Get-DeliveryPath $base -Directory }
    if (-not $base.StartsWith($parent.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase) -or -not (Test-Path -LiteralPath (Join-Path $base 'ao-regression.marker'))) { throw 'Base must be a previously created isolated regression directory.' }
    if ($PrepareFixture) {
        $baseDescriptor = Join-Path $base 'fixture-base.txt'
        if (-not $independentFixture -and (Test-Path -LiteralPath $baseDescriptor)) { throw 'BaseRun is for an old raw map only. For a prepared fixture use FixtureBase; for new geometry prepare a fresh Quicktest.' }
        $seed = Join-Path $base 'Saves\ao-regression-base.rws'
        $seedIdentity = (Get-Content -LiteralPath (Join-Path $base 'baseline.txt') -Raw).Trim()
        if ($independentFixture) {
            # This experiment reuses the raw map, never the prepared B-v4 save.
            if ($seedIdentity -cne '1,0,250,250' -or -not (Test-Path -LiteralPath $baseDescriptor -PathType Leaf) -or
                (Get-Content -LiteralPath $baseDescriptor -Raw).Trim() -cne $pinnedBv4Descriptor -or
                -not (Test-Path -LiteralPath $seed -PathType Leaf) -or
                (Get-FileHash -LiteralPath $seed -Algorithm SHA256).Hash -cne $independentRawSha256) {
                throw 'BIndependent preparation requires the pinned raw map bytes and B v4 baseline identity.'
            }
        }
    } else {
        $creatorPath = Join-Path $base 'launcher.json'
        $descriptorPath = Join-Path $base 'fixture-base.txt'
        $seed = Join-Path $base 'Saves\ao-regression-fixture.rws'
        if ($saveCheckpoint) {
            $creatorPath = Get-DeliveryPath $creatorPath
            $descriptorPath = Get-DeliveryPath $descriptorPath
            $seed = Get-DeliveryPath $seed
        }
        $creator = Get-Content -LiteralPath $creatorPath -Raw | ConvertFrom-Json
        if ($creator.operation -ne 'prepare' -or $creator.gameVersion -ne $version) { throw 'FixtureBase must be a preparation root for this game version.' }
        $descriptor = (Get-Content -LiteralPath $descriptorPath -Raw).Trim()
        $fields = $descriptor.Split(',')
        if ($fields.Count -ne 13 -or $fields[0] -cnotin @('ao.fixture-base.v1','ao.fixture-base.v2','ao.fixture-base.v3','ao.fixture-base.v4','ao.fixture-base.v5') -or $fields[1] -cnotin @('A','B2','B','C','BIndependent') -or $fields[12] -notmatch '^[0-9A-Fa-f]{64}$') { throw 'Invalid prepared fixture manifest.' }
        if ($independentFixture -ne ($fields[1] -ceq 'BIndependent')) { throw 'BIndependent must be selected explicitly with its own prepared fixture.' }
        $expectedSchema = if ($independentFixture) { 'ao.fixture-base.v5' } elseif ($B10R02V1) { 'ao.fixture-base.v1' } elseif ($fields[1] -eq 'B') { 'ao.fixture-base.v4' } elseif ($fields[1] -eq 'B2') { 'ao.fixture-base.v2' } else { 'ao.fixture-base.v1' }
        if ($fields[0] -cne $expectedSchema) { throw 'Fixture geometry version differs. Prepare again for the current geometry.' }
        if ($independentFixture -and (($fields[2..5] -join ',') -cne '12,12,9,1' -or
            ($fields[10..11] -join ',') -cne '250,250' -or $fields[12] -eq $independentRawSha256 -or
            $fields[12] -eq $pinnedBv4Descriptor.Split(',')[-1] -or $creator.fixture -cne 'BIndependent' -or
            $creator.geometryVersion -ne 5 -or $creator.roomWidth -ne 12 -or $creator.roomHeight -ne 12 -or
            $creator.corridorLength -ne 9 -or $creator.corridorWidth -ne 1 -or
            $creator.baseSaveSha256 -ne $independentRawSha256 -or $creator.loadMethod -cne 'ExplicitGameDataSaveLoader')) {
            throw 'BIndependent replay requires its authenticated v5 preparation from the pinned raw map.'
        }
        if ($B10R02V1) {
            $historicalHash = if ($Fixture -eq 'B2') { 'EB3B805BE4F9889ACB9996D81194DCD68B35518E9B6D9DA9B2FBC0C2A67D158C' } else { '82DC17A332FDEFC785F0BE09B3E6D1426C1325719671126A0389CF4F4BFBE385' }
            if ($fields[1] -cne $Fixture -or $fields[12] -cne $historicalHash) { throw 'B10R02V1 requires the pinned historical B2/B v1 save hash from the audited local receipts.' }
        }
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
if (($B10MatchedR10 -or $B10BoundedOpen -or $B10BoundedR01) -and $descriptor -cne $pinnedCv1Descriptor) {
    $selector = if ($B10BoundedR01) { 'B10BoundedR01' } elseif ($B10BoundedOpen) { 'B10BoundedOpen' } else { 'B10MatchedR10' }
    throw "$selector requires the pinned C v1 comparison fixture."
}
if ($B10BoundedCoast -and $descriptor -cne $pinnedCoastDescriptor) {
    throw 'B10BoundedCoast requires the pinned BIndependent v5 fixture.'
}
if ($B10BoundedFanLong -and $descriptor -cne $pinnedBv4Descriptor) {
    throw 'B10BoundedFanLong requires the pinned B v4 fixture.'
}
if (($interiorVent -or $B10BoundedPowered -or $B10FrameClock) -and -not $independentFixture -and $descriptor -cne $pinnedBv4Descriptor) {
    throw 'B10InteriorMic requires the pinned B v4 VentCycle fixture.'
}
if ($RoomWidth -lt 3 -or $RoomWidth -gt 30 -or $RoomHeight -lt 3 -or $RoomHeight -gt 30 -or $CorridorLength -lt 1 -or $CorridorLength -gt 30 -or $CorridorWidth -lt 1 -or $CorridorWidth -gt ($RoomHeight - 2)) { throw 'Invalid fixture dimensions.' }
if ($B06Projection -and ($PrepareFixture -or $Fixture -ne 'C' -or $Solver -ne 'RhsOnly' -or $Scenario -ne 'Default' -or $Profile -ne 'Off' -or $Warmup -ne 0 -or $Measure -ne 1 -or $Repeat -ne 1 -or $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or $DuctPressurePa -ne 1 -or $LobePressureDifferencePa -ne 1600 -or $FanSchedule -ne '0:0' -or $VentSchedule -ne '0:0' -or $DoorSchedule -ne '0:0' -or $GrilleSchedule -ne '0:1' -or $DuctSchedule -ne '0:1' -or $GrillePort -ne 'insideA' -or $fields[12] -ne '66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D' -or $B03bLive -or $B03bCandidate -or $B03bCandidateCoarse -or $B03bObserve -or $B03bTransport -or $B03bWeightedJacobi -or $B03bCandidateFault -ne 'None' -or $B05Affine -or $B05JetFault -ne 'None' -or $GuardedPortBlock -or $GuardedPortFault -ne 'None' -or $MatrixTrace -or $FrozenPressure -or $FrozenCoupled -or $FrozenPostSmooth -or $FrozenTerminalProjection -or $AtmosphericCorrection -or $VentTransition -or $MultiAggregate -or $TemporalProbe -or $E4Timing -or $CBaseSweep -or $NativeProbe -ne 'None' -or $PSBoundParameters.ContainsKey('JacobiSweeps') -or $PSBoundParameters.ContainsKey('StiffnessDivisor'))) { throw 'B06Projection requires one isolated passive C RhsOnly low-pressure projection, no other probes.' }
if ($B03bCandidateCoarse -and -not $B03bCandidate) { throw 'B03bCandidateCoarse requires B03bCandidate.' }
if ($B03bWeightedJacobi -and (-not $B03bCandidate -or -not $PSBoundParameters.ContainsKey('JacobiSweeps') -or $JacobiSweeps -ne 23)) { throw 'WeightedJacobi23 requires explicit candidate JacobiSweeps 23.' }
if ($B03bTransport -and (-not $B03bLive -or ($PSBoundParameters.ContainsKey('JacobiSweeps') -and -not $B03bWeightedJacobi) -or $B03bCandidateFault -ne 'None' -or ($B03bCandidate -and -not $B03bCandidateCoarse))) { throw 'B03bTransport requires matched SOR24 or WeightedJacobi23, candidate coarse ON, no faults.' }
if ($B03bCandidateFault -ne 'None' -and (-not $B03bCandidate -or -not $B03bCandidateCoarse -or ($PSBoundParameters.ContainsKey('JacobiSweeps') -and -not $B03bWeightedJacobi) -or $B03bTransport)) { throw 'B03bCandidateFault requires coarse-enabled SOR24 or WeightedJacobi23; no transport.' }
if ($B03bLive -and -not $B03bCandidate -and -not $B03bObserve) { throw 'B03bLive requires observation.' }
if ($B03bCandidate -and (-not $B03bLive -or $B03bObserve -or $PrepareFixture -or $Fixture -ne 'C' -or $Solver -ne 'RhsOnly' -or $Scenario -ne 'Default' -or $MatrixTrace -or $Profile -ne 'Off' -or $Warmup -ne 0 -or $Measure -ne 1 -or $Repeat -ne 1 -or $GuardedPortBlock -or $FrozenPressure -or $FrozenCoupled -or $FrozenPostSmooth -or $FrozenTerminalProjection -or $AtmosphericCorrection -or $VentTransition -or $MultiAggregate -or $TemporalProbe -or $NativeProbe -ne 'None' -or $E4Timing -or $CBaseSweep -or $PSBoundParameters.ContainsKey('StiffnessDivisor') -or ($PSBoundParameters.ContainsKey('JacobiSweeps') -and $JacobiSweeps -ne 23) -or $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or $DuctPressurePa -ne 1 -or ($LobePressureDifferencePa -ne 1600 -and ($LobePressureDifferencePa -ne 200 -or -not $B03bCandidateCoarse -or $B03bTransport -or $B03bCandidateFault -ne 'None' -or ($PSBoundParameters.ContainsKey('JacobiSweeps') -and -not $B03bWeightedJacobi))) -or $fields[12] -ne '66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D')) {
    throw 'B03bCandidate requires isolated normalized C RhsOnly projection; no other probes.'
}
if ($B03bObserve -and ($PrepareFixture -or $Fixture -ne 'C' -or $Scenario -ne 'Default' -or $Solver -notin @('Legacy','CoupledCoarse') -or -not $MatrixTrace -or $Profile -ne 'Off' -or $Warmup -ne 0 -or $Measure -ne 1 -or $Repeat -ne 1 -or $GuardedPortBlock -or $FrozenPressure -or $FrozenCoupled -or $FrozenPostSmooth -or $FrozenTerminalProjection -or $AtmosphericCorrection -or $VentTransition -or $MultiAggregate -or $TemporalProbe -or $NativeProbe -ne 'None' -or $E4Timing -or $CBaseSweep -or $PSBoundParameters.ContainsKey('StiffnessDivisor') -or ($PSBoundParameters.ContainsKey('JacobiSweeps') -and $JacobiSweeps -ne 23) -or $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or ($B03bLive -and ($DuctPressurePa -ne 1 -or $LobePressureDifferencePa -ne 1600)) -or (-not $B03bLive -and ($DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200)) -or $fields[12] -ne '66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D')) {
    throw 'B03bObserve requires the matched nominal C one-cycle baseline, no conflicting probes.'
}
if ($GuardedPortBlock -and ($PrepareFixture -or $Scenario -ne 'Default' -or $Solver -ne 'RhsOnly' -or $MatrixTrace -or $Profile -ne 'Off' -or $Warmup -ne 0 -or $Measure -ne 1 -or $Repeat -ne 1 -or $FrozenPressure -or $FrozenCoupled -or $FrozenPostSmooth -or $FrozenTerminalProjection -or $AtmosphericCorrection -or $VentTransition -or $MultiAggregate -or $TemporalProbe -or $NativeProbe -ne 'None' -or $E4Timing -or $CBaseSweep -or ($PSBoundParameters.ContainsKey('JacobiSweeps') -and $JacobiSweeps -ne 23) -or $FanSchedule -ne '0:0' -or $VentSchedule -ne '0:0' -or $DoorSchedule -ne '0:0' -or $GrilleSchedule -ne '0:1' -or $DuctSchedule -ne '0:1')) {
    throw 'GuardedPortBlock requires a single prepared passive RhsOnly replay, no other probes.'
}
if ($GuardedPortBlock) {
    if ($Fixture -eq 'C') {
        if ($PSBoundParameters.ContainsKey('StiffnessDivisor') -or $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or $DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200) { throw 'Unsupported nominal guarded C request.' }
    } elseif ($Fixture -eq 'B') {
        if ($JacobiSweeps -ne 23 -or -not $PSBoundParameters.ContainsKey('StiffnessDivisor') -or $StiffnessDivisor -notin @(1,128) -or $DuctPressurePa -ne 1 -or $LobePressureDifferencePa -ne 1 -or $GrillePort -ne 'insideA' -or $GuardedPortFault -ne 'None' -or $fields[12] -ne '989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD') { throw 'Guarded R14-C requires the historical B v4 save, Jacobi23, 1Pa seeds, divisor 1 or 128, no injected fault.' }
    } else { throw 'GuardedPortBlock supports only nominal C or historical B v4.' }
}
if ($CBaseSweep -and ($PrepareFixture -or $Fixture -ne 'C' -or $Scenario -ne 'Default' -or $Solver -ne 'CoupledCoarse' -or -not $MatrixTrace -or $Profile -ne 'Off' -or $Warmup -ne 0 -or $Measure -ne 1 -or $Repeat -ne 1 -or $FrozenPressure -or $FrozenCoupled -or $AtmosphericCorrection -or $VentTransition -or $MultiAggregate -or $TemporalProbe -or $NativeProbe -ne 'None' -or $E4Timing -or $PSBoundParameters.ContainsKey('StiffnessDivisor') -or ($PSBoundParameters.ContainsKey('JacobiSweeps') -and $JacobiSweeps -ne 23) -or $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or $DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200 -or $FanSchedule -ne '0:0' -or $VentSchedule -ne '0:0' -or $DoorSchedule -ne '0:0' -or $GrilleSchedule -ne '0:1' -or $DuctSchedule -ne '0:1')) {
    throw 'CBaseSweep requires nominal C Default geometry, CoupledCoarse MatrixTrace, one 200Pa cycle, SOR24 or Jacobi23, no other probes.'
}
if ($FrozenPressure -and ($PrepareFixture -or -not $FixtureBase -or $Fixture -ne 'C' -or $Scenario -ne 'Default' -or $Profile -ne 'Off' -or $Warmup -ne 0 -or $Measure -ne 1 -or $Repeat -ne 1 -or $MatrixTrace -or $TemporalProbe -or $NativeProbe -ne 'None' -or $PSBoundParameters.ContainsKey('JacobiSweeps') -or $PSBoundParameters.ContainsKey('StiffnessDivisor'))) {
    throw 'FrozenPressure requires one prepared C Default numerical cycle, no other probes or overrides.'
}
if ($FrozenCoupled -and (-not $FrozenPressure -or $Solver -ne 'CoupledCoarse' -or $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1)) {
    throw 'FrozenCoupled requires FrozenPressure, CoupledCoarse and default C geometry.'
}
if ($FrozenTerminalProjection -and -not $FrozenPostSmooth) { throw 'FrozenTerminalProjection requires FrozenPostSmooth.' }
if ($FrozenPostSmooth -and (-not $FrozenCoupled -or -not $AtmosphericCorrection)) { throw 'FrozenPostSmooth requires FrozenCoupled and AtmosphericCorrection.' }
if ($AtmosphericCorrection -and -not $FrozenCoupled -and ($PrepareFixture -or -not $FixtureBase -or $Solver -ne 'CoupledCoarse' -or $Profile -ne 'Off' -or $Warmup -ne 0 -or $Measure -gt 500 -or $FrozenPressure -or $TemporalProbe -or $NativeProbe -ne 'None' -or $PSBoundParameters.ContainsKey('StiffnessDivisor'))) {
    throw 'Runtime AtmosphericCorrection requires a prepared numerical CoupledCoarse replay, 1-500 cycles, no warmup or conflicting probes.'
}
if ($VentTransition -and ($PrepareFixture -or -not $FixtureBase -or $Fixture -ne 'B' -or $Scenario -ne 'Default' -or $Profile -ne 'Off' -or $Warmup -ne 0 -or $Measure -ne 40 -or $Solver -eq 'RhsOnly' -or $FrozenPressure -or $FrozenCoupled -or $TemporalProbe -or $NativeProbe -ne 'None' -or $PSBoundParameters.ContainsKey('JacobiSweeps') -or $PSBoundParameters.ContainsKey('StiffnessDivisor') -or $VentSchedule -ne '0:0,10:1,30:0' -or $FanSchedule -ne '0:100' -or $DoorSchedule -ne '0:0' -or $GrilleSchedule -ne '0:1' -or $DuctSchedule -ne '0:1')) {
    throw 'VentTransition requires the prepared B vent open/close 40-cycle replay.'
}
if ($MultiAggregate) {
    if ($PrepareFixture -or -not $FixtureBase -or $Fixture -notin @('A','B','C') -or -not $AtmosphericCorrection -or $Solver -ne 'CoupledCoarse' -or $Profile -ne 'Off' -or $Warmup -ne 0 -or $Measure -gt 500 -or $FrozenPressure -or $FrozenCoupled -or $TemporalProbe -or $NativeProbe -ne 'None' -or $PSBoundParameters.ContainsKey('StiffnessDivisor') -or ($PSBoundParameters.ContainsKey('JacobiSweeps') -and $JacobiSweeps -ne 23)) {
        throw 'MultiAggregate requires prepared A/B/C numerical CoupledCoarse, AtmosphericCorrection, no conflicting probes, and SOR or Jacobi23.'
    }
    if ($PSBoundParameters.ContainsKey('JacobiSweeps') -and ($Scenario -ne 'Default' -or -not $MatrixTrace)) {
        throw 'MultiAggregate Jacobi23 requires Default scenario and full MatrixTrace.'
    }
    if ($VentTransition -and $GrillePort -ne 'insideA') { throw 'Detailed B vent audit requires default grille target.' }
    if ($Scenario -eq 'R09') {
        if ($MatrixTrace -or $Measure -gt 40) { throw 'MultiAggregate R09 requires dispatch-only evidence, at most 40 cycles.' }
    } elseif ($MatrixTrace) {
        if ($Measure -gt 40) { throw 'MultiAggregate full audit is limited to 40 cycles.' }
    } elseif ($Fixture -ne 'C' -or $Scenario -ne 'Default' -or $Measure -le 40) {
        throw 'Without MatrixTrace only C Default 41-500 cycles is supported (strict existing residual gate).'
    }
}
$failureProbe = $NativeProbe -in @('Arm','FineFault','Export')
if ($NativeProbe -ne 'None') {
    if ($PrepareFixture -or -not $FixtureBase -or $Repeat -ne 1 -or $Profile -ne 'Off' -or $Solver -ne 'CoupledCoarse' -or $Warmup -ne 0 -or -not $MatrixTrace -or $JacobiSweeps -gt 0 -or $StiffnessDivisor -gt 0 -or $DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200) {
        throw 'NativeProbe requires one isolated prepared numerical CoupledCoarse replay with MatrixTrace, default seeds, no overrides.'
    }
    if ($failureProbe -and ($Fixture -ne 'C' -or $Scenario -ne 'R10' -or $Measure -ne 10 -or ([bool]$TemporalProbe -ne ($NativeProbe -ne 'Arm')))) { throw 'Failure probes require C R10, Measure 10; TemporalProbe only for FineFault and Export.' }
    if ($NativeProbe -eq 'WallLeak' -and ($Fixture -ne 'B' -or $Scenario -ne 'Default' -or $TemporalProbe -or $Measure -ne 5 -or $FanSchedule -ne '0:0' -or $DoorSchedule -ne '0:0,1:1,2:0' -or $VentSchedule -ne '0:0,3:1,4:0' -or $GrilleSchedule -ne '0:1' -or $DuctSchedule -ne '0:1')) { throw 'WallLeak requires B v4, Measure 5, stopped fan, door 0:0,1:1,2:0, vent 0:0,3:1,4:0, stationary duct/grilles.' }
}
# B06: the existing two explicit switches identify one isolated affine R13 arm.
$b06TemporalAffine = $TemporalProbe -and $B05Affine -and $Solver -eq 'RhsOnly' -and $Fixture -eq 'C' -and $Scenario -eq 'R10' -and $Measure -eq 40 -and $Repeat -eq 1 -and $NativeProbe -eq 'None' -and $B05JetFault -eq 'None' -and -not $B06Projection -and -not $B06R10ControlRows -and $B06VentAffine -eq 'None' -and $FanSchedule -eq '0:0' -and $VentSchedule -eq '0:0' -and $DoorSchedule -eq '0:0' -and $GrillePort -eq 'insideA' -and $GrilleSchedule -eq '0:1' -and $DuctSchedule -eq '0:1'
if ($TemporalProbe -and ($PrepareFixture -or -not $FixtureBase -or $Fixture -ne 'C' -or $Scenario -notin @('R09','R10') -or $Profile -ne 'Off' -or ($Solver -eq 'RhsOnly' -and -not $b06TemporalAffine) -or ($B05Affine -and -not $b06TemporalAffine) -or $Warmup -ne 0 -or $Measure -lt 2 -or $Measure -gt 40 -or $JacobiSweeps -gt 0 -or $StiffnessDivisor -gt 0)) {
    throw 'TemporalProbe requires ordinary prepared C R09/R10 or exact isolated B06 R10 affine 40-cycle request.'
}
if ($PSBoundParameters.ContainsKey('StiffnessDivisor')) {
    if ($PrepareFixture -or $Fixture -notin @('B','B2') -or $Scenario -ne 'Default' -or $JacobiSweeps -ne 23 -or $Measure -ne 1 -or $DuctPressurePa -ne 1 -or $LobePressureDifferencePa -ne 1 -or $FanSchedule -ne '0:0' -or $VentSchedule -ne '0:0' -or $DoorSchedule -ne '0:0' -or $GrilleSchedule -ne '0:1' -or $DuctSchedule -ne '0:1') {
        throw 'StiffnessDivisor requires a prepared B/B2, JacobiSweeps 23, Measure 1, both pressure seeds 1 Pa, stopped fan, and stationary default topology.'
    }
}
if ($B06VentAffine -ne 'None') {
    $expectedVent = $(if ($B06VentAffine -in @('Open','OpenAggregate')) { '0:1' } elseif ($B06VentAffine -in @('Cycle','CycleAggregate')) { '0:0,10:1,30:0' } else { '0:0' })
    $expectedFan = $(if ($B06VentAffine -eq 'FanLong') { '0:0,50:10,100:50,150:100,250:0' } elseif ($B06VentAffine -eq 'FanRamp') { '0:0,8:10,16:50,24:100,32:0' } else { '0:0' })
    $expectedMeasure = $(if ($B06VentAffine -eq 'FanLong') { 350 } else { 40 })
    if ($PrepareFixture -or $Fixture -ne 'B' -or $Scenario -ne 'Default' -or $Solver -ne 'RhsOnly' -or $Profile -ne 'Off' -or $MatrixTrace -or $Warmup -ne 0 -or $Measure -ne $expectedMeasure -or $Repeat -ne 1 -or $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or $DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200 -or $fields[12] -ne '989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD' -or $VentSchedule -ne $expectedVent -or $FanSchedule -ne $expectedFan -or $DoorSchedule -ne '0:0' -or $GrillePort -ne 'insideA' -or $GrilleSchedule -ne '0:1' -or $DuctSchedule -ne '0:1' -or $B05Affine -or $B06Projection -or $B06R10ControlRows -or $B05JetFault -ne 'None' -or $B03bObserve -or $B03bLive -or $B03bCandidate -or $B03bTransport -or $B03bWeightedJacobi -or $GuardedPortBlock -or $FrozenPressure -or $FrozenCoupled -or $FrozenPostSmooth -or $FrozenTerminalProjection -or $AtmosphericCorrection -or $VentTransition -or $MultiAggregate -or $TemporalProbe -or $E4Timing -or $CBaseSweep -or $NativeProbe -ne 'None' -or $PSBoundParameters.ContainsKey('JacobiSweeps') -or $PSBoundParameters.ContainsKey('StiffnessDivisor')) { throw 'B06VentAffine requires exact B v4 SOR24 request.' }
    foreach ($key in @('B04_AFFINE','B04_ARM','B04_FAULT','B04_SOURCE_ENVELOPE','B04_FIXED_OMEGA','B04_ENVELOPE_DIAG','B04_CONTROL_ROWS','B05_CONTROL_ROWS','B05_AFFINE','B06_PROJECTION')) {
        if ([Environment]::GetEnvironmentVariable('AO_REGRESSION_' + $key,'Process')) { throw "Conflicting inherited B06 vent request: $key" }
    }
}
if ($B06AggregateOverflow -and (-not $B05Affine -or $Scenario -ne 'R10' -or $TemporalProbe -or $B06Projection -or $B06R10ControlRows -or $B06VentAffine -ne 'None' -or $B05JetFault -ne 'None' -or $FanSchedule -ne '0:0' -or $VentSchedule -ne '0:0' -or $DoorSchedule -ne '0:0' -or $GrillePort -ne 'insideA' -or $GrilleSchedule -ne '0:1' -or $DuctSchedule -ne '0:1')) { throw 'B06AggregateOverflow requires exact non-temporal R10 B05Affine request.' }
if ($env:AO_REGRESSION_B06_AGGREGATE_OVERFLOW -and $env:AO_REGRESSION_B06_AGGREGATE_OVERFLOW -ne '0') { throw 'Conflicting inherited aggregate overflow request.' }
if ($B05JetFault -ne 'None' -and (-not $B05Affine -or $Scenario -ne 'R12Jet')) { throw 'B05JetFault requires exact B05Affine R12Jet.' }
if ($B09R01HighSeedDetached -and (-not $B08R01Detached -or -not $B08R01Admission -or $B08R01Transport -or $B09R01Initialization -or $B09R01RecordEnvelope)) { throw 'High seed witness requires detached admission only.' }
if ($B08R01Detached -and -not $B08R01Admission) { throw "B08R01Detached requires B08R01Admission." }
if ($B09TracerRepeat -and (-not $B09R01HighSeedTracer -or -not $B09TracerControl -or $Measure -ne 40)) { throw 'Repeat tracer requires exact high seed 40-cycle protocol.' }
if ($B09R01HighSeedTracer -and (-not $B09TracerControl -or -not $B09R01RecordEnvelope -or -not $B09R01Initialization -or -not $B08R01Transport -or $B08R01Admission -or $B08R01Detached -or $B09R01HighSeedDetached -or -not $B07bPacing -or -not $B07bAccounting -or $Measure -ne $(if ($B09TracerRepeat) { 40 } else { 1 }))) { throw 'High seed tracer requires exact approved Record protocol.' }
if ($B09TracerControl -and (-not $B09R01RecordEnvelope -or $Measure -ne $(if ($B09TracerRepeat) { 40 } else { 1 }))) { throw 'Tracer control requires exact measured record-envelope window.' }
if ($B09R01RecordEnvelope -and (-not $B09R01Initialization -or -not $B07bAccounting)) { throw 'B09R01RecordEnvelope requires initial coarse and SelectedV1 accounting.' }
if ($B09R01Initialization -and -not $B08R01Transport) { throw 'B09R01Initialization requires the isolated R01 transport scope.' }
if ($B08R01Transport -and ($B08R01Admission -or $B08R01Detached)) { throw 'B08R01Transport excludes witness protocols.' }
if (($B08R01Admission -or $B08R01Transport) -and (-not $B05Affine -or $Scenario -ne 'R10' -or $DuctPressurePa -ne $(if ($B09R01HighSeedDetached -or $B09R01HighSeedTracer) { 4000 } elseif ($B09R01RecordEnvelope) { 1600 } else { 600 }) -or ([bool]$B07bPacing -ne [bool]$B08R01Transport) -or ([bool]$B07bAccounting -ne [bool]$B09R01RecordEnvelope) -or $B07Timing -ne 'Off' -or $B06AggregateOverflow -or $TemporalProbe -or $B06Projection -or $B06R10ControlRows -or $B06VentAffine -ne 'None' -or $B05JetFault -ne 'None' -or $B03bTransport -or $B03bWeightedJacobi -or $B03bCandidateCoarse -or $B03bCandidateFault -ne 'None' -or $GuardedPortFault -ne 'None' -or $FanSchedule -ne '0:0' -or $VentSchedule -ne '0:0' -or $DoorSchedule -ne '0:0' -or $GrillePort -ne 'insideA' -or $GrilleSchedule -ne '0:1' -or $DuctSchedule -ne '0:1')) { throw 'B08R01Admission requires exact isolated R01 R10 trial with no conflicting probes.' }
if ($B05Affine -and ($PrepareFixture -or $Fixture -ne 'C' -or $Scenario -notin @('R10','R11Sky','R11Open','R12Zero','R12Inlet','R12Outlet','R12Jet') -or $Solver -ne 'RhsOnly' -or $Profile -ne 'Off' -or $MatrixTrace -or $Warmup -ne 0 -or $Measure -ne $(if ($B09TracerControl -and -not $B09TracerRepeat) { 1 } else { 40 }) -or $Repeat -ne 1 -or $GuardedPortBlock -or $B03bObserve -or $B03bLive -or $B03bCandidate -or $FrozenPressure -or $FrozenCoupled -or $FrozenPostSmooth -or $FrozenTerminalProjection -or $AtmosphericCorrection -or $VentTransition -or $MultiAggregate -or ($TemporalProbe -and -not $b06TemporalAffine) -or $E4Timing -or $CBaseSweep -or $NativeProbe -ne 'None' -or $PSBoundParameters.ContainsKey('JacobiSweeps') -or $PSBoundParameters.ContainsKey('StiffnessDivisor') -or $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or ($DuctPressurePa -ne $(if ($B09R01HighSeedDetached -or $B09R01HighSeedTracer) { 4000 } elseif ($B09R01RecordEnvelope) { 1600 } elseif ($B08R01Admission -or $B08R01Transport) { 600 } else { 200 })) -or $LobePressureDifferencePa -ne 200 -or $fields[12] -ne '66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D')) { throw 'B05Affine requires the exact C v1 R10, R11 or R12 SOR24 isolated window.' }
if ($Scenario -eq 'R12Jet' -and ($PrepareFixture -or $Fixture -ne 'C' -or (-not $B05Affine -and $Solver -ne 'Legacy' -and -not ($B10CycleFault -eq 'OrdinaryDirectJet' -and $Solver -eq 'RhsOnly')) -or ($B05Affine -and $Solver -ne 'RhsOnly') -or $Profile -ne 'Off' -or $MatrixTrace -or $Warmup -ne 0 -or $Measure -ne 40 -or $Repeat -ne 1 -or $GuardedPortBlock -or $B03bObserve -or $B03bLive -or $B03bCandidate -or $FrozenPressure -or $FrozenCoupled -or $FrozenPostSmooth -or $FrozenTerminalProjection -or $AtmosphericCorrection -or $VentTransition -or $MultiAggregate -or $TemporalProbe -or $E4Timing -or $CBaseSweep -or $NativeProbe -ne 'None' -or $PSBoundParameters.ContainsKey('JacobiSweeps') -or $PSBoundParameters.ContainsKey('StiffnessDivisor') -or $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or $DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200 -or $fields[12] -ne '66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D')) { throw 'R12Jet requires exact C v1 Legacy or v4-jet SOR24 isolated window.' }
if ($B06R10ControlRows -and ($PrepareFixture -or $Fixture -ne 'C' -or $Scenario -ne 'R10' -or $Solver -ne 'CoupledCoarse' -or $Profile -ne 'Off' -or -not $MatrixTrace -or $Warmup -ne 0 -or $Measure -ne 40 -or $Repeat -ne 1 -or $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or $DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200 -or $fields[12] -ne '66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D' -or $B06Projection -or $B05Affine -or $B05JetFault -ne 'None' -or $B03bObserve -or $B03bLive -or $B03bCandidate -or $B03bTransport -or $B03bWeightedJacobi -or $GuardedPortBlock -or $FrozenPressure -or $FrozenCoupled -or $FrozenPostSmooth -or $FrozenTerminalProjection -or $AtmosphericCorrection -or $VentTransition -or $MultiAggregate -or $TemporalProbe -or $E4Timing -or $CBaseSweep -or $NativeProbe -ne 'None' -or $PSBoundParameters.ContainsKey('JacobiSweeps') -or $PSBoundParameters.ContainsKey('StiffnessDivisor'))) { throw 'B06R10ControlRows requires the exact C v1 R10 CoupledCoarse SOR24 control.' }
if ($B06R10ControlRows -and ($env:AO_REGRESSION_B05_CONTROL_ROWS -or $env:AO_REGRESSION_B04_CONTROL_ROWS -or $env:AO_REGRESSION_B04_AFFINE)) { throw 'Conflicting inherited control request.' }
if ($B07bAccounting -and -not $B07bPacing) { throw 'B07bAccounting requires B07bPacing.' }
$b10R01Direct = $B10CycleFault -eq 'OrdinaryDirect' -and $Scenario -eq 'R10' -and $DuctPressurePa -in @(600,1600,4000)
$b10R02V1Direct = $B10R02V1 -and $B10CycleFault -eq 'OrdinaryDirect' -and $Scenario -eq 'Default' -and $Fixture -in @('B2','B')
$immediateR01 = ($b10R01Direct -or $B10MatchedR10) -and $B10ImmediateGmres -and $B10SelectedAccounting -and $B10ImmediateFault -eq 'None' -and $LobePressureDifferencePa -eq 200
$immediateOpenNominal = $B10SelectedAccounting -and $B10ImmediateGmres -and $B10ImmediateFault -eq 'None' -and
    $B10CycleFault -eq 'OrdinaryDirect' -and $Scenario -eq 'R10OpenPassive' -and $DuctPressurePa -eq 200 -and $LobePressureDifferencePa -eq 200
$immediateAccounting = $immediateR01 -or $immediateOpenNominal -or ($B10SelectedAccounting -and $B10ImmediateGmres -and $B10ImmediateFault -eq 'None' -and $Scenario -eq 'R10OpenPassive' -and $DuctPressurePa -eq 20 -and $LobePressureDifferencePa -eq 20)
if ($B10SelectedAccounting -and -not ($immediateAccounting -or $B10BoundedOpen -or $B10BoundedR01) -and ($B07bPacing -or $B07bAccounting -or $B10CycleFault -ne 'OrdinaryDirect' -or $Scenario -ne 'R10' -or $Fixture -ne 'C' -or $DuctPressurePa -ne 200 -or $Solver -ne 'RhsOnly' -or $B05Affine -or $MatrixTrace)) { throw 'B10SelectedAccounting requires exact ordinary direct R10.' }
if ($env:AO_REGRESSION_B07B_ACCOUNTING -and $env:AO_REGRESSION_B07B_ACCOUNTING -ne 'Off') { throw 'Conflicting inherited B07b accounting request.' }
$b10Direct = $B10CycleFault -in @('OrdinaryDirect','OrdinaryDirectSky','OrdinaryDirectFan','OrdinaryDirectJet')
$b10NoCoarseLow = $Scenario -eq 'R10OpenPassive' -and $B10CycleFault -eq 'OrdinaryDirect' -and $DuctPressurePa -eq 20 -and $LobePressureDifferencePa -eq 20
if ($B10ImmediateFault -ne 'None' -and -not $B10ImmediateGmres) { throw 'Immediate fault requires explicit immediate selection.' }
if ($B10StagedNoCoarse -and $B10ImmediateGmres) { throw 'Select one B10 schedule.' }
if (-not $immediateProjection -and ($B10StagedNoCoarse -or $B10ImmediateGmres) -and ((-not $b10NoCoarseLow -and -not $immediateOpenNominal -and -not $immediateR01 -and -not $b10R02V1Direct -and -not $b10ImmediateBv4FanCycleRequest) -or ($B10SelectedAccounting -and -not $immediateAccounting) -or $B07bAccounting -or $B07bPacing -or (-not $b10R02V1Direct -and -not $b10ImmediateBv4FanCycleRequest -and $Fixture -ne 'C') -or $Solver -ne 'RhsOnly' -or $B05Affine -or $MatrixTrace -or $Measure -ne $(if ($b10R02V1Direct) { 100 } else { 40 }) -or $Warmup -ne 0 -or $Repeat -ne 1)) { throw 'B10 schedule requires an exact ordinary replay with matching accounting.' }
if ($Scenario -eq 'R10OpenPassive' -and ($B10CycleFault -ne 'OrdinaryDirect' -or ($B10SelectedAccounting -and -not ($immediateAccounting -or $B10BoundedOpen)) -or $B07bAccounting -or $B07bPacing -or $Fixture -ne 'C' -or (-not $b10NoCoarseLow -and ($DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200)) -or $Solver -ne 'RhsOnly')) { throw 'Open passive fixture requires exact isolated ordinary C v1 replay.' }
$b10FanDirect = $B10CycleFault -eq 'OrdinaryDirectFan'
$b10FanDirectLong = $b10FanDirect -and $FanSchedule -eq '0:0,50:10,100:50,150:100,250:0'
$b10ExpectedMeasure = $(if ($b10FanDirectLong) { 350 } elseif ($B10BoundedCoast -or $extendedStopped) { 150 } elseif ($b10R02V1Direct) { 100 } else { 40 })
if ($b10FanDirect -and (-not (($FanSchedule -eq '0:0,8:10,16:50,24:100,32:0' -and $VentSchedule -eq '0:0') -or ($FanSchedule -eq '0:0' -and $VentSchedule -eq '0:0,10:1,30:0') -or ($b10FanDirectLong -and $VentSchedule -eq '0:0') -or $b10ImmediateBv4FanDuctRequest -or $b10ImmediateBv4PoweredCycleRequest -or $B10BoundedCoast) -or $B06VentAffine -ne 'None')) { throw 'Direct fan requires a supported historical schedule, exact Immediate B-v4 R05-R08 request, and no B06 protocol.' }
if ($b10Direct) {
    $directHash = if ($b10FanDirect) { $pinnedBv4Descriptor.Split(',')[-1] }
        elseif ($b10R02V1Direct) {
            if ($Fixture -eq 'B2') { 'EB3B805BE4F9889ACB9996D81194DCD68B35518E9B6D9DA9B2FBC0C2A67D158C' }
            else { '82DC17A332FDEFC785F0BE09B3E6D1426C1325719671126A0389CF4F4BFBE385' }
        } else { '66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D' }
    # BIndependent is authenticated against its v5 preparation and actual save above.
    if ($B05Affine -or $Solver -ne 'RhsOnly' -or $MatrixTrace -or $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or
        $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or ($LobePressureDifferencePa -ne 200 -and -not $b10NoCoarseLow) -or
        (-not $independentFixture -and $fields[12] -ne $directHash)) {
        throw 'Direct affine requires exact prepared fixture without B05 or matrix trace.'
    }
}
$expectedDirectFixture = if ($b10FanDirect) { if ($independentFixture) { 'BIndependent' } else { 'B' } }
    elseif ($b10R02V1Direct) { $Fixture } else { 'C' }
if ($B10CycleFault -ne 'None' -and ((([bool]$B07bPacing) -ne ($B10CycleFault -in @('AfterQueue','AfterDrain'))) -or $PrepareFixture -or $Profile -ne 'Off' -or $B07Timing -ne 'Off' -or -not (($B05Affine -and $Solver -eq 'RhsOnly') -or ($B10CycleFault -in @('OrdinaryDirect','OrdinaryDirectSky','OrdinaryDirectFan','OrdinaryDirectJet') -and $Solver -eq 'RhsOnly' -and -not $B05Affine -and -not $MatrixTrace) -or ($B10CycleFault -eq 'OrdinaryNominal' -and $Solver -eq 'Legacy' -and -not $B05Affine -and $MatrixTrace)) -or $Fixture -ne $expectedDirectFixture -or $Scenario -ne $(if ($b10R02V1Direct -or $b10FanDirect) { 'Default' } elseif ($B10CycleFault -eq 'OrdinaryUnsupported') { 'R11Sky' } elseif ($B10CycleFault -eq 'OrdinaryDirectJet') { 'R12Jet' } elseif ($B10CycleFault -eq 'OrdinaryDirectSky') { if ($Scenario -in @('R11Sky','R11Open')) { $Scenario } else { 'invalid' } } elseif ($B10CycleFault -eq 'OrdinaryDirect' -and $Scenario -in @('R09','R10OpenPassive')) { $Scenario } else { 'R10' }) -or ($DuctPressurePa -ne 200 -and -not $b10R01Direct -and -not $b10NoCoarseLow) -or $B07bAccounting -or $B08R01Admission -or $B08R01Detached -or $B08R01Transport -or $B09R01Initialization -or $B09R01RecordEnvelope -or $B09TracerControl -or $Measure -ne $b10ExpectedMeasure -or $Warmup -ne 0 -or $Repeat -ne 1)) { throw 'B10 cycle fault requires exact nominal replay with matching pacing mode.' }
if ($B07bPacing -and $B06VentAffine -eq 'FanLong') {
    # Exact B-v4 FanLong candidate request is already checked above.
    if ($B07bAccounting -or $B07Timing -ne 'Off') { throw 'Paced FanLong excludes SelectedV1 and B07Timing.' }
} elseif ($B07bPacing -and $Fixture -eq 'B') {
    if ($PrepareFixture -or $Fixture -ne 'B' -or $Scenario -ne 'Default' -or $Solver -notin @('Legacy','CoupledCoarse') -or $Profile -ne 'Off' -or $MatrixTrace -or $Warmup -ne 0 -or $Measure -ne 350 -or $Repeat -ne 1 -or $RoomWidth -ne 12 -or $RoomHeight -ne 12 -or $CorridorLength -ne 9 -or $CorridorWidth -ne 1 -or $DuctPressurePa -ne 200 -or $LobePressureDifferencePa -ne 200 -or $fields[12] -ne '989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD' -or $VentSchedule -ne '0:0' -or $FanSchedule -ne '0:0,50:10,100:50,150:100,250:0' -or $DoorSchedule -ne '0:0' -or $GrillePort -ne 'insideA' -or $GrilleSchedule -ne '0:1' -or $DuctSchedule -ne '0:1' -or $B05Affine -or $B06Projection -or $B06R10ControlRows -or $B05JetFault -ne 'None' -or $B03bObserve -or $B03bLive -or $B03bCandidate -or $B03bTransport -or $B03bWeightedJacobi -or $GuardedPortBlock -or $FrozenPressure -or $FrozenCoupled -or $FrozenPostSmooth -or $FrozenTerminalProjection -or $AtmosphericCorrection -or $VentTransition -or $MultiAggregate -or $TemporalProbe -or $E4Timing -or $CBaseSweep -or $NativeProbe -ne 'None' -or $PSBoundParameters.ContainsKey('JacobiSweeps') -or $PSBoundParameters.ContainsKey('StiffnessDivisor')) { throw 'Paced FanLong controls require exact ordinary B v4 SOR24 request.' }
    if ($B06VentAffine -ne 'None' -or $B07bAccounting -or $B07Timing -ne 'Off' -or $B06AggregateOverflow -or $B03bCandidateCoarse -or $B03bCandidateFault -ne 'None' -or $GuardedPortFault -ne 'None') { throw 'Conflicting paced FanLong control options.' }
    foreach ($key in @('B04_AFFINE','B04_ARM','B04_FAULT','B04_SOURCE_ENVELOPE','B04_FIXED_OMEGA','B04_ENVELOPE_DIAG','B04_CONTROL_ROWS','B05_CONTROL_ROWS','B05_AFFINE','B06_PROJECTION')) {
        if ([Environment]::GetEnvironmentVariable('AO_REGRESSION_' + $key,'Process')) { throw "Conflicting inherited FanLong control request: $key" }
    }
} elseif ($B07bPacing -and ($PrepareFixture -or $Fixture -ne 'C' -or $Scenario -notin @('R10','R12Jet') -or $Profile -ne 'Off' -or $B07Timing -ne 'Off' -or $Warmup -ne 0 -or $Measure -ne $(if ($B09TracerControl -and -not $B09TracerRepeat) { 1 } else { 40 }) -or $Repeat -ne 1 -or ($Solver -eq 'RhsOnly' -and -not $B05Affine) -or ($Scenario -eq 'R10' -and $Solver -ne 'RhsOnly' -and -not $MatrixTrace) -or ($Scenario -eq 'R12Jet' -and ($B07bAccounting -or $MatrixTrace -or $Solver -notin @('Legacy','RhsOnly') -or $B05JetFault -ne 'None')) -or (($Solver -eq 'CoupledCoarse') -ne [bool]$B06R10ControlRows))) { throw 'B07bPacing requires exact R10 or R12Jet pacing arms.' }
if ($B07Timing -ne 'Off' -and ($PrepareFixture -or $Fixture -ne 'C' -or $Scenario -ne 'R10' -or $Profile -ne 'Off' -or $Warmup -ne 0 -or $Measure -ne 40 -or $Repeat -ne 1 -or $TemporalProbe -or $E4Timing -or $B06AggregateOverflow -or ($B07Timing -eq 'Detailed' -and -not $B05Affine) -or (-not $B05Affine -and $Solver -eq 'CoupledCoarse' -and -not $B06R10ControlRows))) { throw 'B07Timing requires a bounded R10 control or affine candidate.' }
if ($Scenario -ne 'Default') {
    if ($PrepareFixture -or $Fixture -ne 'C' -or ($Solver -eq 'RhsOnly' -and -not $B05Affine -and -not $b10Direct)) { throw 'Advanced scenarios require a prepared C replay and Legacy or CoupledCoarse.' }
    if ($Scenario -eq 'R09') {
        if ($MatrixTrace) { throw 'R09 uses dispatch evidence, not MatrixTrace.' }
    } elseif ($Scenario -ne 'R12Jet' -and -not $B05Affine -and -not $b10Direct -and ($Profile -ne 'Off' -or -not $MatrixTrace -or $Measure -gt 40)) { throw 'R10-R12 require Profile Off, MatrixTrace, and <=40 cycles.' }
}
$fanFixture = -not $B10R02V1 -and $Fixture -in @('B2','B','BIndependent')
$partitioned = -not $B10R02V1 -and $Fixture -in @('B','BIndependent')
$geometryVersion = if ($B10R02V1) { 1 } elseif ($independentFixture) { 5 } elseif ($partitioned) { 4 } elseif ($fanFixture) { 2 } else { 1 }
$fixtureSchema = 'ao.fixture-base.v' + $geometryVersion
if (-not $PrepareFixture -and -not $restoreCheckpoint) {
    if ($fanFixture) {
        if ($Profile -ne 'Off') { throw 'Fan-equipped B2/B currently require Profile Off.' }
        $previous = -1
        foreach ($entry in $FanSchedule.Split(',')) {
            if ($entry -notmatch '^([0-9]{1,3}):([0-9]{1,3})$') { throw 'Invalid FanSchedule entry.' }
            $at = [int]$Matches[1]; $percent = [int]$Matches[2]
            if (($previous -eq -1 -and $at -ne 0) -or $at -le $previous -or $at -ge $Measure -or $percent -gt 100) { throw 'Invalid fan schedule boundaries or percent.' }
            $previous = $at
        }
    } elseif ($PSBoundParameters.ContainsKey('FanSchedule')) { throw 'FanSchedule requires B2 or B.' }
    if ($partitioned) {
        $previous = -1
        foreach ($entry in $VentSchedule.Split(',')) {
            if ($entry -notmatch '^([0-9]{1,3}):([01])$') { throw 'Invalid VentSchedule entry: use completedCycle:0 or :1.' }
            $at = [int]$Matches[1]
            if (($previous -eq -1 -and $at -ne 0) -or $at -le $previous -or $at -ge $Measure) { throw 'Invalid VentSchedule boundaries.' }
            if ($MatrixTrace -and $at -ge 40) { throw 'MatrixTrace captures only the first 40 solves; place vent events before cycle 40 or omit MatrixTrace.' }
            $previous = $at
        }
        foreach ($spec in @(@{Name='DoorSchedule'; Value=$DoorSchedule; Initial=0}, @{Name='GrilleSchedule'; Value=$GrilleSchedule; Initial=1}, @{Name='DuctSchedule'; Value=$DuctSchedule; Initial=1})) {
            $previous = -1
            foreach ($entry in $spec.Value.Split(',')) {
                if ($entry -notmatch '^([0-9]{1,3}):([01])$') { throw "Invalid $($spec.Name) entry." }
                $at = [int]$Matches[1]; $state = [int]$Matches[2]
                if (($previous -eq -1 -and ($at -ne 0 -or $state -ne $spec.Initial)) -or $at -le $previous -or $at -ge $Measure) { throw "Invalid $($spec.Name) boundaries/initial state." }
                if ($MatrixTrace -and $at -ge 40) { throw 'MatrixTrace captures only the first 40 solves.' }
                $previous = $at
            }
        }
        if (($DuctSchedule.Split(',') | Where-Object { $_ -match ':0$' }) -and ($FanSchedule.Split(',') | Where-Object { [int]($_.Split(':')[1]) -ne 0 })) { throw 'Duct rebuild control requires fan stopped throughout.' }
    } else {
        foreach ($option in @('VentSchedule','DoorSchedule','GrillePort','GrilleSchedule','DuctSchedule')) {
            if ($PSBoundParameters.ContainsKey($option)) { throw "$option requires B v4." }
        }
    }
}
# Preserve all existing environment variables even if launch fails.
$keys = @('OPERATION','ROOT','MVID','FIXTURE','SCENARIO','SOLVER','PROFILE','WARMUP','MEASURE','ROOM_WIDTH','ROOM_HEIGHT','CORRIDOR_LENGTH','CORRIDOR_WIDTH','DUCT_PRESSURE_PA','LOBE_PRESSURE_DIFFERENCE_PA','SAVE_BASE','BASE_SHA256','FAN_SCHEDULE','VENT_SCHEDULE','DOOR_SCHEDULE','GRILLE_PORT','GRILLE_SCHEDULE','DUCT_SCHEDULE','MATRIX_TRACE')
$keys += @('JACOBI_SWEEPS','STIFFNESS_DIVISOR','TEMPORAL_PROBE','NATIVE_PROBE','FROZEN_PRESSURE','FROZEN_COUPLED','FROZEN_POST_SMOOTH','FROZEN_TERMINAL_PROJECTION','ATMOSPHERIC_CORRECTION','VENT_TRANSITION','MULTI_AGGREGATE','E4_TIMING','C_BASE_SWEEP','GUARDED_PORT','GUARDED_PORT_FAULT','B03B_OBSERVE','B03B_MANUFACTURED','B03B_LIVE','DYNAMIC_PORT','DYNAMIC_PORT_PROTOCOL','DYNAMIC_PORT_COARSE','DYNAMIC_PORT_FAULT','DYNAMIC_PORT_LIMIT_PA','DYNAMIC_PORT_LIMIT_Q','B03B_TRANSPORT','B03B_WEIGHTED_JACOBI')
$keys += @('B10_MATCHED_R10','B10_MAP_OWNER','B10_DELIVERY','B10_SAVE','B10_PAUSE','B10_FRAME_CLOCK','B10_MIC_TIMING','B10_MIC_INTERVAL','B10_PORT_FLOOR','B10_COMPLETED_MIST','B10_SPEED','B05_AFFINE','B05_JET_FAULT','B06_PROJECTION','B06_AGGREGATE_OVERFLOW','B07_TIMING','B07B_PACING','B07B_ACCOUNTING','B09_TRACER','B09_TRACER_REPEAT','B10_CYCLE_FAULT','B10_SCHEDULE','B10_IMMEDIATE_FAULT')
if ($B10PendingCheckpoint) { $keys += 'B10_PENDING' }
if ($resumeCheckpoint) { $keys += 'B10_RESUME' }
if ($B10ResumeSeries) { $keys += 'B10_RESUME_SERIES' }
if ($B10PoweredService -or $B10StoppedService) { $keys += 'B10_POWERED_SERVICE' }
if ($B10PartialDelivery) { $keys += 'B10_PARTIAL' }
if ($B06R10ControlRows) { $keys += 'B05_CONTROL_ROWS' }
if ($B06VentAffine -ne 'None') { $keys += @('B04_AFFINE','B04_ARM') }
$old = @{}; foreach ($k in $keys) { $old[$k] = [Environment]::GetEnvironmentVariable('AO_REGRESSION_' + $k,'Process') }
$oldR02V1 = [Environment]::GetEnvironmentVariable('AO_R02_V1','Process')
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
        # Isolated clients may progress without focus. Verify Unity's actual
        # state during bootstrap; foreground timing remains a separate policy.
        $prefs = '<?xml version="1.0" encoding="utf-8"?><PrefsData><runInBackground>True</runInBackground><fullscreen>False</fullscreen></PrefsData>'
        Set-Content -LiteralPath (Join-Path $root 'Config\Prefs.xml') -Value $prefs -Encoding UTF8
        $seedHash = $null
        if ($seed) {
            if ($deliverySave) { $seed = Get-DeliveryPath $seed }
            $seedHash = (Get-FileHash -LiteralPath $seed -Algorithm SHA256).Hash
            if ($descriptor -and $seedHash -ne $fields[12]) { throw 'Prepared source save changed since validation.' }
            if ($restoreCheckpoint -and $seedHash -ne $capture.Receipt.sha256) { throw 'Capture checkpoint changed since validation.' }
            if ($independentFixture -and $PrepareFixture -and $seedHash -cne $independentRawSha256) {
                throw 'BIndependent raw source save changed since validation.'
            }
            $copiedSave = Join-Path $root 'Saves\ao-regression-base.rws'
            Copy-Item -LiteralPath $seed -Destination $copiedSave
            if ($restoreCheckpoint) {
                if ((Get-FileHash -LiteralPath $copiedSave -Algorithm SHA256).Hash -ne $seedHash) { throw 'Isolated checkpoint copy SHA-256 mismatch.' }
                $copiedReceipt = Join-Path $root 'b10-checkpoint.txt'
                Copy-Item -LiteralPath (Get-DeliveryPath (Join-Path $capture.Root 'b10-checkpoint.txt')) -Destination $copiedReceipt
                $copiedReceiptData = if ($b10PendingRestore) { Read-PendingReceipt $copiedReceipt }
                    else { Read-DeliverySaveReceipt $copiedReceipt -Coast:$B10RestoreCoast -CoastDelivery:$coastDeliveryCheckpoint }
                Assert-DeliveryReceiptMatch $capture.Receipt $copiedReceiptData
            }
            if ($independentFixture -and -not $B10RestoreCoast -and (Get-FileHash -LiteralPath $copiedSave -Algorithm SHA256).Hash -cne $seedHash) {
                throw 'BIndependent isolated save copy differs from the authenticated source.'
            }
            Set-Content -LiteralPath (Join-Path $root 'baseline.txt') -Value $seedIdentity -Encoding UTF8
            if ($descriptor) { Set-Content -LiteralPath (Join-Path $root 'fixture-base.txt') -Value $descriptor -Encoding UTF8 }
        }
        $launch = [ordered]@{ schema='ao.regression-launch.v1'; operation=$operation; fixtureBaseSource=$(if ($FixtureBase) { $base } else { $null }); revision=$head; dirtyStatus=$dirty; gameVersion=$version; assemblyMvid=$assembly.MVID; assemblySha256=$assembly.SHA256; baseSaveSha256=$seedHash; fixture=$Fixture; scenario=$Scenario; solver=$Solver; profile=$Profile; warmup=$Warmup; measure=$launchMeasure; roomWidth=$RoomWidth; roomHeight=$RoomHeight; corridorLength=$CorridorLength; corridorWidth=$CorridorWidth; geometryVersion=$geometryVersion; ventSchedule=$(if ($partitioned -and -not $PrepareFixture) { $VentSchedule } else { $null }); doorSchedule=$(if ($partitioned -and -not $PrepareFixture) { $DoorSchedule } else { $null }); grillePort=$(if ($partitioned -and -not $PrepareFixture) { $GrillePort } else { $null }); grilleSchedule=$(if ($partitioned -and -not $PrepareFixture) { $GrilleSchedule } else { $null }); ductSchedule=$(if ($partitioned -and -not $PrepareFixture) { $DuctSchedule } else { $null }); fanSchedule=$(if ($fanFixture -and -not $PrepareFixture -and -not $B10R02V1) { $FanSchedule } else { $null }); runInBackground=$true; matrixTrace=[bool]$MatrixTrace; repeatIndex=$i; loadMethod=$(if ($seed) { 'ExplicitGameDataSaveLoader' } else { 'Quicktest' }) }
        if ($B10PortFloor) { $launch['b10PortFloor'] = $true }
        if ($B10MapOwner) {
            $launch['b10MapOwner'] = if ($B10BoundedR10) { 'PassivePair' } elseif ($B10BoundedCoast) { 'EndpointFan' }
                elseif ($stoppedFanMapInterval -or $B10StoppedService) { 'StoppedFan' } else { 'FullFan' }
        }
        if ($B10BoundedFanLong) { $launch['b10MapOwner'] = 'StagedFan' }
        if ($B10MatchedR10) { $launch['b10MatchedR10'] = $true }
        if ($CompletedMist) { $launch['completedMist'] = $true }
        if ($SpeedProbe) { $launch['speedProbe'] = $SpeedProbe }
        if ($JacobiSweeps -gt 0) { $launch['jacobiSweeps'] = $JacobiSweeps }
        if ($StiffnessDivisor -gt 0) { $launch['stiffnessDivisor'] = $StiffnessDivisor }
        if ($TemporalProbe) { $launch['temporalProbe'] = $true }
        if ($NativeProbe -ne 'None') { $launch['nativeProbe'] = $NativeProbe }
        if ($FrozenPressure) { $launch['frozenPressure'] = $true }
        if ($FrozenCoupled) { $launch['frozenCoupled'] = $true }
        if ($FrozenPostSmooth) { $launch['frozenPostSmooth'] = $true }
        if ($FrozenTerminalProjection) { $launch['frozenTerminalProjection'] = $true }
        if ($AtmosphericCorrection) { $launch['atmosphericCorrection'] = $true }
        if ($VentTransition) { $launch['ventTransition'] = $true }
        if ($MultiAggregate) { $launch['multiAggregate'] = $true }
        if ($E4Timing) { $launch['e4Timing'] = $true }
        if ($B07Timing -ne 'Off') { $launch['b07Timing'] = $B07Timing }
        if ($B07bPacing) { $launch['b07bPacing'] = 'PreTickV1' }
        if ($B07bAccounting) { $launch['b07bAccounting'] = 'SelectedV1' }
        if ($B10SelectedAccounting) { $launch['b07bAccounting'] = 'SelectedOrdinaryV1' }
        if ($B10CycleFault -ne 'None') { $launch['b10CycleFault'] = $B10CycleFault }
        if ($B10ImmediateFault -ne 'None') { $launch['b10ImmediateFault'] = $B10ImmediateFault }
        if ($B10ImmediateGmres) { $launch['b10Schedule'] = 'ImmediateGmres' }
        if ($B10StagedNoCoarse) { $launch['b10Schedule'] = 'DetachedNoCoarse192Then100' }
        if ($B10BoundedProjection) { $launch['b10Schedule'] = 'BoundedInterior' }
        if ($interiorReplay) { $launch['b10Schedule'] = $interiorSchedule }
        if ($B10Delivery) {
            $launch['b10Delivery'] = if ($B10ReplaceGrille) { 'R07Replace' } elseif ($coastDeliveryCheckpoint) { 'CoastCheckpoint' }
                elseif ($coastMapInterval) { 'CoastBridge' } elseif ($B10DeliveryRelease) { 'R07Release' } else { 'R07Bridge' }
        }
        if ($B10SplitDelivery) { $launch['b10Delivery'] = 'R08Bridge' }
        if ($deliverySave) { $launch['b10Save'] = $deliverySave }
        if ($B10PartialDelivery) { $launch['b10PartialDelivery'] = $true }
        if ($restoreCheckpoint) { $launch['checkpointSource'] = $capture.Root }
        if ($resumeCheckpoint) { $launch['b10Resume'] = 1 }
        if ($B10ResumeSeries) { $launch['b10ResumeSeries'] = 40 }
        if ($B10PoweredService) { $launch['b10PoweredService'] = $true }
        if ($B10PendingCheckpoint) { $launch['b10PendingCheckpoint'] = $true }
        if ($b10PendingRestore) {
            $launch['pendingThrough'] = 900
            $launch['pendingFanSchedule'] = '0:0,8:100,40:0'
            $launch['pendingInsideASchedule'] = '0:1,16:0,32:1'
        }
        if ($B10StoppedService) { $launch['b10StoppedService'] = $true }
        if ($frameClockRequested) { $launch['b10FrameClock'] = $true }
        if ($B10BoundedCoast -or $B10RestoreCoast) { $launch['b10Coast'] = $true }
        if ($B10ElapsedVent) { $launch['b10ElapsedVent'] = $true }
        if ($B10MicTimingOnly) { $launch['b10MicTimingOnly'] = $true }
        if ($B10MicIntervalGate) { $launch['b10MicIntervalGate'] = $true }
        if ($B10PauseCollector) { $launch['b10PauseCollector'] = $true }
        if ($CBaseSweep) { $launch['cBaseSweep'] = $true }
        if ($B05Affine) { $launch['b05Affine'] = $true; if ($Scenario -eq 'R12Jet') { $launch['b05Jet'] = $true }; if ($Scenario -eq 'R11Open') { $launch['b05OpenBlock'] = $true }; if ($Scenario -eq 'R12Zero') { $launch['b05Zero'] = $true }; if ($Scenario -in @('R12Inlet','R12Outlet')) { $launch['b05Positive'] = $true } }
        if ($B05Affine -and $Scenario -eq 'R10') { $launch['b06R10Affine'] = $true; $launch['b06R10Aggregate'] = $true }
        if ($B05JetFault -ne 'None') { $launch['b05JetFault'] = $B05JetFault }
        if ($B08R01Admission) { $launch['b08R01Admission'] = $true }
        if ($B08R01Detached) { $launch['b08R01Detached'] = $true }
        if ($B09R01HighSeedDetached) { $launch['b09R01HighSeedDetached'] = $true }
        if ($B08R01Transport) { $launch['b08R01Transport'] = $true }
        if ($B09R01Initialization) { $launch['b09R01Initialization'] = $true }
        if ($B09R01RecordEnvelope) { $launch['b09R01RecordEnvelope'] = $true }
        if ($B09TracerControl) { $launch['b09TracerControl'] = $true }
        if ($B09TracerRepeat) { $launch['b09TracerRepeat'] = $true }
        if ($B09R01HighSeedTracer) { $launch['b09R01HighSeedTracer'] = $true }
        if ($B06AggregateOverflow) { $launch['b06AggregateOverflow'] = $true }
        if ($B06Projection) { $launch['b06Projection'] = $true }
        if (-not $PrepareFixture) {
            $launch['ductPressurePa'] = $DuctPressurePa
            $launch['lobePressureDifferencePa'] = $LobePressureDifferencePa
        }
        if ($B06R10ControlRows) { $launch['b06R10ControlRows'] = $true }
        if ($B06VentAffine -ne 'None') { $launch['b06VentAffine'] = $B06VentAffine }
        if ($B03bObserve) { $launch['b03bObserve'] = $true }
        if ($B03bLive) { $launch['b03bLive'] = $true }
        if ($B03bTransport) { $launch['b03bTransport'] = $true }
        if ($B03bWeightedJacobi) { $launch['b03bWeightedJacobi'] = $true }
        if ($B03bCandidate) { $launch['dynamicPort'] = $true; $launch['dynamicPortCoarse'] = [bool]$B03bCandidateCoarse; $launch['dynamicPortFault'] = $B03bCandidateFault }
        if ($GuardedPortBlock) { $launch['guardedPortBlock'] = $true }
        if ($GuardedPortBlock) { $launch['guardedPortFault'] = $GuardedPortFault }
        $launch | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath (Join-Path $root 'launcher.json') -Encoding UTF8
        # Record tracked changes for dirty test builds; the MVID/hash remain authoritative for the binary.
        if ($dirty) { & git -C $repo diff --binary HEAD | Set-Content -LiteralPath (Join-Path $root 'tracked-diff.txt') -Encoding UTF8 }
        $vals = @{OPERATION=$operation;ROOT=$root;MVID=$assembly.MVID;FIXTURE=$Fixture;SCENARIO=$Scenario;SOLVER=$Solver;PROFILE=$Profile;WARMUP=$Warmup;MEASURE=$launchMeasure;ROOM_WIDTH=$RoomWidth;ROOM_HEIGHT=$RoomHeight;CORRIDOR_LENGTH=$CorridorLength;CORRIDOR_WIDTH=$CorridorWidth;DUCT_PRESSURE_PA=$DuctPressurePa;LOBE_PRESSURE_DIFFERENCE_PA=$LobePressureDifferencePa;SAVE_BASE=$(if ($seed) { '0' } else { '1' });BASE_SHA256=$seedHash;FAN_SCHEDULE=$FanSchedule;VENT_SCHEDULE=$VentSchedule;DOOR_SCHEDULE=$DoorSchedule;GRILLE_PORT=$GrillePort;GRILLE_SCHEDULE=$GrilleSchedule;DUCT_SCHEDULE=$DuctSchedule;MATRIX_TRACE=$(if ($MatrixTrace) { '1' } else { '0' })}
        $vals['JACOBI_SWEEPS'] = $JacobiSweeps
        $vals['STIFFNESS_DIVISOR'] = $StiffnessDivisor
        $vals['TEMPORAL_PROBE'] = $(if ($TemporalProbe) { '1' } else { '0' })
        $vals['NATIVE_PROBE'] = $NativeProbe
        $vals['FROZEN_PRESSURE'] = $(if ($FrozenPressure) { '1' } else { '0' })
        $vals['FROZEN_COUPLED'] = $(if ($FrozenCoupled) { '1' } else { '0' })
        $vals['FROZEN_POST_SMOOTH'] = $(if ($FrozenPostSmooth) { '1' } else { '0' })
        $vals['FROZEN_TERMINAL_PROJECTION'] = $(if ($FrozenTerminalProjection) { '1' } else { '0' })
        $vals['ATMOSPHERIC_CORRECTION'] = $(if ($AtmosphericCorrection) { '1' } else { '0' })
        $vals['VENT_TRANSITION'] = $(if ($VentTransition) { '1' } else { '0' })
        $vals['MULTI_AGGREGATE'] = $(if ($MultiAggregate) { '1' } else { '0' })
        $vals['E4_TIMING'] = $(if ($E4Timing) { '1' } else { '0' })
        $vals['B07_TIMING'] = $B07Timing
        $vals['B07B_PACING'] = $(if ($B07bPacing) { 'PreTickV1' } else { 'Off' })
        $vals['B10_CYCLE_FAULT'] = $B10CycleFault
        $vals['B10_IMMEDIATE_FAULT'] = $(if ($B10ImmediateFault -ne 'None') { $B10ImmediateFault } else { '' })
        $vals['B10_PORT_FLOOR'] = $(if ($B10PortFloor) { '1' } else { '' })
        $vals['B10_MATCHED_R10'] = $(if ($B10MatchedR10) { '1' } else { '' })
        $vals['B10_COMPLETED_MIST'] = $(if ($CompletedMist) { '1' } else { '' })
        $vals['B10_SPEED'] = [string]$SpeedProbe
        $vals['B10_PAUSE'] = $(if ($B10PauseCollector) { '1' } else { '' })
        $vals['B10_MIC_INTERVAL'] = $(if ($B10MicIntervalGate) { '1' } else { '' })
        $vals['B10_MAP_OWNER'] = [string]$launch['b10MapOwner']
        $vals['B10_DELIVERY'] = [string]$launch['b10Delivery']
        $vals['B10_SAVE'] = $deliverySave
        if ($B10PendingCheckpoint) { $vals['B10_PENDING'] = '1' }
        if ($resumeCheckpoint) { $vals['B10_RESUME'] = '1' }
        if ($B10ResumeSeries) { $vals['B10_RESUME_SERIES'] = '40' }
        if ($B10PoweredService) { $vals['B10_POWERED_SERVICE'] = '1' }
        if ($B10StoppedService) { $vals['B10_POWERED_SERVICE'] = 'StoppedFan' }
        if ($B10PartialDelivery) { $vals['B10_PARTIAL'] = '1' }
        $vals['B10_FRAME_CLOCK'] = $(if ($B10BoundedCoast) { 'Coast' } elseif ($B10ElapsedVent) { 'ElapsedVent' } elseif ($B10FrameClock) { '1' } else { '' })
        $vals['B10_MIC_TIMING'] = $(if ($B10MicTimingOnly) { '1' } else { '' })
        $vals['B10_SCHEDULE'] = $(if ($B10BoundedProjection) { 'BoundedInterior' } elseif ($interiorReplay) { $interiorSchedule } elseif ($B10ImmediateGmres) { 'ImmediateGmres' } elseif ($B10StagedNoCoarse) { 'DetachedNoCoarse192Then100' } else { 'Off' })
        $vals['B09_TRACER'] = $(if ($B09TracerControl) { '1' } else { '0' })
        $vals['B09_TRACER_REPEAT'] = $(if ($B09TracerRepeat) { '1' } else { '0' })
        $vals['B07B_ACCOUNTING'] = $(if ($B07bAccounting) { 'SelectedV1' } elseif ($B10SelectedAccounting) { 'SelectedOrdinaryV1' } else { 'Off' })
        $vals['C_BASE_SWEEP'] = $(if ($CBaseSweep) { '1' } else { '0' })
        $vals['B05_AFFINE'] = $(if ($B09R01HighSeedTracer) { 'v13-r01-high-seed-tracer' } elseif ($B09R01HighSeedDetached) { 'v12-r01-high-seed-detached' } elseif ($B09R01RecordEnvelope) { 'v11-r01-record-envelope' } elseif ($B09R01Initialization) { 'v10-r01-initial-coarse' } elseif ($B08R01Transport) { 'v9-r01-first-transport' } elseif ($B08R01Detached) { 'v8-r01-detached' } elseif ($B08R01Admission) { 'v7-r01-admission' } elseif ($B05Affine -and $Scenario -eq 'R10') { 'v6-r10-aggregate' } elseif ($B05Affine -and $Scenario -eq 'R12Jet') { 'v4-jet' } elseif ($B05Affine -and $Scenario -eq 'R12Zero') { 'v2-zero' } elseif ($B05Affine -and $Scenario -in @('R12Inlet','R12Outlet')) { 'v3-source' } elseif ($B05Affine) { 'v1' } else { '' })
        $vals['B06_AGGREGATE_OVERFLOW'] = $(if ($B06AggregateOverflow) { '1' } else { '0' })
        $vals['B06_PROJECTION'] = $(if ($B06Projection) { 'v1' } else { '' })
        if ($B06R10ControlRows) { $vals['B05_CONTROL_ROWS'] = 'v2-r10' }
        if ($B06VentAffine -ne 'None') { $vals['B04_AFFINE'] = 'v3-b06-vent'; $vals['B04_ARM'] = $B06VentAffine }
        $vals['B03B_OBSERVE'] = $(if ($B03bObserve) { '1' } else { '0' })
        # Retired probe: keep the reserved protocol field explicitly disabled.
        $vals['B03B_MANUFACTURED'] = '0'
        $vals['B03B_LIVE'] = $(if ($B03bLive) { '1' } else { '0' })
        $vals['B03B_TRANSPORT'] = $(if ($B03bTransport) { '1' } else { '0' })
        $vals['B03B_WEIGHTED_JACOBI'] = $(if ($B03bWeightedJacobi) { '1' } else { '0' })
        $vals['DYNAMIC_PORT'] = $(if ($B03bCandidate) { '1' } else { '0' })
        $vals['DYNAMIC_PORT_PROTOCOL'] = $(if ($B03bCandidate) { 'B03b-v1' } else { '' })
        $vals['DYNAMIC_PORT_COARSE'] = $(if ($B03bCandidateCoarse) { '1' } else { '0' })
        $vals['DYNAMIC_PORT_FAULT'] = $B03bCandidateFault
        $vals['DYNAMIC_PORT_LIMIT_PA'] = '2000'
        $vals['DYNAMIC_PORT_LIMIT_Q'] = '0.1'
        $vals['GUARDED_PORT'] = $(if ($GuardedPortBlock) { '1' } else { '0' })
        $vals['B05_JET_FAULT'] = $(if ($B05JetFault -eq 'None') { '' } else { $B05JetFault })
        $vals['GUARDED_PORT_FAULT'] = $GuardedPortFault
        # Explicitly load the copied baseline for repeats; no implicit autostart file.
        foreach ($k in $keys) { [Environment]::SetEnvironmentVariable('AO_REGRESSION_' + $k,[string]$vals[$k],'Process') }
        [Environment]::SetEnvironmentVariable('AO_R02_V1', $(if ($B10R02V1) { '1' } else { $null }), 'Process')
        $args = @('-savedatafolder="' + $root + '"')
        if (-not $seed) { $args += '-quicktest' }
        Write-Host "Isolated run $i/$Repeat : $root"
        $proc = Start-Process -FilePath $exe -ArgumentList $args -WorkingDirectory $game -PassThru
        $result = if ($b10PendingCapture) { Join-Path $root 'b10-checkpoint.txt' } elseif ($b10PendingRestore) { Join-Path $root 'b10-pending-resumed.txt' } elseif ($restoreCheckpoint) { Join-Path $root 'b10-reloaded.txt' } elseif ($failureProbe) { Join-Path $root 'result\native-probe.txt' } elseif ($PrepareFixture) { Join-Path $root 'fixture-base.txt' } else { Join-Path $root 'result\run.json' }; $err = Join-Path $root 'bootstrap-error.txt'
        $releaseReceipt = if ($B10RestoreDelivery) { Join-Path $root 'result\b10-delivery-release.csv' }
        $watch = [Diagnostics.Stopwatch]::StartNew()
        $progressPath = Join-Path $root 'result\progress.tsv'
        $lastProgress = ''; $lastChangeSeconds = 0.0; $nextNoticeSeconds = 15.0
        while ((-not (Test-Path -LiteralPath $result) -or ($releaseReceipt -and -not (Test-Path -LiteralPath $releaseReceipt -PathType Leaf))) -and ($NativeProbe -eq 'Arm' -or $B10CycleFault -notin @('None','OrdinaryNominal','OrdinaryUnsupported','OrdinaryDirect','OrdinaryDirectSky','OrdinaryDirectFan','OrdinaryDirectJet') -or -not (Test-Path -LiteralPath $err)) -and -not $proc.HasExited -and $watch.Elapsed.TotalSeconds -lt $TimeoutSeconds) {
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
        if ((Test-Path -LiteralPath $err) -and ($B10CycleFault -in @('None','OrdinaryNominal','OrdinaryUnsupported','OrdinaryDirect','OrdinaryDirectSky','OrdinaryDirectFan','OrdinaryDirectJet')) -and ($NativeProbe -ne 'Arm' -or -not (Test-Path -LiteralPath $result))) { throw "Bootstrap failed. Read $err (client left open)." }
        if (-not (Test-Path -LiteralPath $result)) {
            $stage = if (Test-Path -LiteralPath (Join-Path $root 'autoload-dispatched.txt')) { 'explicit load dispatched' } elseif (Test-Path -LiteralPath (Join-Path $root 'autoload-requested.txt')) { 'explicit load requested' } elseif ($seed) { 'explicit load not reached' } else { 'Quicktest' }
            $why = if ($proc.HasExited) { "client exited (code $($proc.ExitCode))" } else { 'timeout; client left open' }
            throw "Run incomplete ($why; $stage). Last milestone: $lastProgress. Inspect $root (no automatic kill)."
        }
        $ready = Join-Path $root 'isolated-ready.txt'
        if (-not (Test-Path -LiteralPath $ready) -or (Get-Content -LiteralPath $ready -Raw).Trim() -ne $assembly.MVID) { throw 'Isolation handshake missing; client left open.' }
        if (-not (Test-Path -LiteralPath (Join-Path $root 'background-confirmed.txt')) -or (Get-Content -LiteralPath (Join-Path $root 'background-confirmed.txt') -Raw).Trim() -cne 'true') { throw 'Background execution not confirmed; client left open.' }
        if ($seed) {
            $dispatched = Join-Path $root 'autoload-dispatched.txt'
            $confirmed = Join-Path $root 'autoload-identity-confirmed.txt'
            if (-not (Test-Path -LiteralPath $dispatched) -or (Get-Content -LiteralPath $dispatched -Raw).Trim() -ne $assembly.MVID -or -not (Test-Path -LiteralPath $confirmed) -or (Get-Content -LiteralPath $confirmed -Raw).Trim() -ne (Get-Content -LiteralPath (Join-Path $root 'baseline.txt') -Raw).Trim()) {
                throw 'Explicit replay dispatch/loaded identity handshake missing; client left open.'
            }
        }
        if ($B10ImmediateFault -ne 'None') {
            & python (Join-Path $PSScriptRoot 'inspect_b10_immediate_fault.py') $root $B10ImmediateFault $assembly.MVID $assembly.SHA256
            if ($LASTEXITCODE -ne 0) { throw "Immediate failure evidence invalid. See $root (client left open)." }
            if ($CloseOnCompletion -and -not $proc.HasExited) {
                if (-not $proc.CloseMainWindow() -or -not $proc.WaitForExit(10000)) { throw "Failed client still open: $root" }
            }
            Write-Host "Expected immediate quarantine: $root"
            continue
        }
        if ($B10CycleFault -eq 'OrdinaryUnsupported') {
            $rejected = Get-Content -LiteralPath $result -Raw | ConvertFrom-Json
            $receipt = Join-Path $root 'result\b10-preflight-rejected.txt'
            $confirmation = Join-Path $root 'fixture-replay-confirmed.txt'
            if ($rejected.assemblyMvid -ne $assembly.MVID -or $rejected.status -ne 'aborted' -or $rejected.reason -ne 'affine_preflight_rejected' -or $rejected.measurementCompleted -ne 0 -or -not (Test-Path -LiteralPath $receipt) -or (Test-Path -LiteralPath $err) -or -not (Test-Path -LiteralPath $confirmation) -or (Get-Content -LiteralPath $confirmation -Raw).Trim() -cne $descriptor) { throw 'Unsupported topology did not stop at preflight; client left open.' }
            $lines = Get-Content -LiteralPath $receipt
            foreach ($required in @('schema=ao.b10.preflight-rejected.v1','stage=registry','route=Reject','failure=False','collections=0','localConsumed=True','patchConsumed=True','pendingGas=False','settled=True')) {
                if ($lines -cnotcontains $required) { throw "Preflight receipt missing $required; client left open." }
            }
            if (-not ($lines -ccontains 'reason=SkyBranch' -or $lines -ccontains 'reason=NonFloorGrille')) { throw 'Unexpected unsupported reason; client left open.' }
            Write-Host 'Expected unsupported topology rejection before source capture; not a failed cycle.'
            if ($CloseOnCompletion -and -not $proc.HasExited) {
                if (-not $proc.CloseMainWindow() -or -not $proc.WaitForExit(10000)) { throw "Rejected client still open: $root" }
            }
            Write-Host "Evidence: $root\result"
            continue
        }
        if ($B10CycleFault -notin @('None','OrdinaryNominal','OrdinaryDirect','OrdinaryDirectSky','OrdinaryDirectFan','OrdinaryDirectJet')) {
            & python (Join-Path $PSScriptRoot 'inspect_b10_cycle_fault.py') $root --fault $B10CycleFault --mvid $assembly.MVID --sha256 $assembly.SHA256
            if ($LASTEXITCODE -ne 0) { throw "B10 failure evidence invalid. See $root (client left open)." }
            Write-Host "Expected quarantined abort: $B10CycleFault; no completed cycle; NOT a successful solver run."
            # Never use the nominal force-kill path for an expected failed cycle.
            if ($CloseOnCompletion -and -not $proc.HasExited) {
                if (-not $proc.CloseMainWindow() -or -not $proc.WaitForExit(10000)) { throw "Failed client still open: $root" }
            }
            Write-Host "Evidence: $root\result"
            continue
        }
        if ($b10PendingRestore) {
            if ((Test-Path -LiteralPath (Join-Path $root 'result\run.json')) -or
                (Test-Path -LiteralPath (Join-Path $root 'result\b10-delivery-release.csv')) -or
                (Test-Path -LiteralPath (Join-Path $root 'result\failure.txt')) -or
                (Test-Path -LiteralPath (Join-Path $root 'bootstrap-error.txt'))) {
                throw 'Unexpected replay, payment, or bootstrap error during pending restore; client left open.'
            }
            $resumed = Read-PendingReceipt $result
            Assert-DeliveryReceiptMatch $capture.Receipt $resumed
            $capturedLines = (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $capture.Root 'b10-checkpoint.txt'))) -join "`n"
            $resumedLines = (Get-Content -LiteralPath (Get-DeliveryPath $result)) -join "`n"
            $restoredBaseline = (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $root 'baseline.txt')) -Raw).Trim()
            $restoredIdentity = (Get-Content -LiteralPath (Get-DeliveryPath (Join-Path $root 'autoload-identity-confirmed.txt')) -Raw).Trim()
            if ($resumedLines -cne $capturedLines -or $restoredIdentity -cne $restoredBaseline) {
                throw 'Pending restore receipt order or loaded baseline identity mismatch; client left open.'
            }
            $expected = 150 - $capture.Pending.Steps
            Assert-PendingStepsCsv (Join-Path $root 'b10-pending-steps.csv') $expected
            $ports = Get-DeliveryPath (Join-Path $root 'b10-pending-ports.csv')
            if ((Get-Content -LiteralPath $ports -TotalCount 1) -cne 'end,sync,id,cell,q,opening' -or
                @(Import-Csv -LiteralPath $ports).Count -ne 4 * $expected) {
                throw 'Missing pending port joins.'
            }
            Write-Host "Pending checkpoint resumed through absolute cut 900: $root"
        } elseif ($B10RestoreCoast) {
            if ((Test-Path -LiteralPath (Join-Path $root 'result\run.json')) -or
                (Test-Path -LiteralPath (Join-Path $root 'result\b10-delivery-release.csv'))) {
                throw 'Unexpected replay or payment during Coast restore; client left open.'
            }
            Assert-DeliveryReceiptMatch $capture.Receipt (Read-DeliverySaveReceipt $result -Coast -CoastDelivery:$coastDeliveryCheckpoint)
            if ($B10PartialDelivery) { Assert-PartialDeliveryReceipt $root }
            & python -B (Join-Path $PSScriptRoot 'audit_b10_coast_checkpoint.py') $capture.Root $root @coastAuditArgs
            if ($LASTEXITCODE -ne 0) { throw 'Coast resume audit failed; client left open.' }
            if ($B10ResumeSeries) {
                & python -B (Join-Path $PSScriptRoot 'audit_b10_resume_series.py') $root
                if ($LASTEXITCODE -ne 0) { throw 'Resume series audit failed; client left open.' }
            }
            Write-Host "Coast checkpoint restored and resumed: $root"
        } elseif ($B10RestoreDelivery) {
            if (-not (Test-Path -LiteralPath $releaseReceipt -PathType Leaf) -or
                (Test-Path -LiteralPath (Join-Path $root 'result\run.json'))) { throw 'Restore payment receipt missing or a replay started; client left open.' }
            if ((Get-Item -LiteralPath (Get-DeliveryPath $releaseReceipt)).Length -le 0) { throw 'Restore payment receipt empty; client left open.' }
            Assert-DeliveryReceiptMatch $capture.Receipt (Read-DeliverySaveReceipt $result)
            if ($B10PartialDelivery) { Assert-PartialDeliveryReceipt $root }
            $deliveryArgs = @()
            if ($poweredSeries) { $deliveryArgs += '--inflight-grille' }
            & python -B (Join-Path $PSScriptRoot 'audit_b10_bounded_delivery.py') $capture.Root @deliveryArgs --restore $root --output (Join-Path $root 'delivery.json')
            if ($LASTEXITCODE -ne 0) { throw 'Restored delivery audit failed; client left open.' }
            if ($B10ResumeDelivery) {
                & python -B (Join-Path $PSScriptRoot 'audit_b10_resume.py') $capture.Root $root
                if ($LASTEXITCODE -ne 0) { throw 'Restored delivery resume audit failed; client left open.' }
                if ($poweredSeries) {
                    & python -B (Join-Path $PSScriptRoot 'audit_b10_resume_series.py') --r07 $capture.Root $root
                    if ($LASTEXITCODE -ne 0) { throw 'Powered continuation audit failed; client left open.' }
                }
                Write-Host "Delivery checkpoint restored and resumed: $root"
            } else { Write-Host "Paused delivery checkpoint restored: $root" }
        } elseif ($failureProbe) {
            & python (Join-Path $PSScriptRoot 'inspect_native_probe.py') $root
            if ($LASTEXITCODE -ne 0) { throw "Native failure-path evidence invalid. See $root (client left open)." }
        } elseif ($PrepareFixture) {
            $prepared = (Get-Content -LiteralPath $result -Raw).Trim().Split(',')
            $preparedSave = Join-Path $root 'Saves\ao-regression-fixture.rws'
            if ($prepared.Count -ne 13 -or $prepared[0] -cne $fixtureSchema -or ($prepared[1..5] -join ',') -cne "$Fixture,$RoomWidth,$RoomHeight,$CorridorLength,$CorridorWidth" -or
                -not (Test-Path -LiteralPath $preparedSave -PathType Leaf) -or (Get-FileHash -LiteralPath $preparedSave -Algorithm SHA256).Hash -ne $prepared[12]) {
                throw 'Prepared save/manifest verification failed; client left open.'
            }
            if ($independentFixture -and (($prepared[10..11] -join ',') -cne '250,250' -or
                @($prepared[6..11] | Where-Object { $_ -notmatch '^\d+$' }).Count -or
                $prepared[12] -eq $independentRawSha256 -or $prepared[12] -eq $pinnedBv4Descriptor.Split(',')[-1])) {
                throw 'BIndependent preparation did not produce a distinct v5 save identity; client left open.'
            }
            Write-Host "Prepared Fixture $Fixture : $root"
            Write-Host "Use -FixtureBase '$root' for all measurement runs."
        } elseif ($b10PendingCapture) {
            $captured = Read-PendingCapture $root
            Write-Host ("Pending checkpoint staged at tick {0}; {1} completed and {2} waiting intervals plus one open interval; no completed regression window." -f
                $captured.Pending.Numbers.tick,($captured.Pending.Numbers.committed / 6),$captured.Pending.Numbers.waiting)
        } else {
            $run = Get-Content -LiteralPath $result -Raw | ConvertFrom-Json
            if ($B10PauseCollector -and ($run.b10PauseCollector -ne $true -or
                -not (Test-Path -LiteralPath (Join-Path $root 'result/b10-paused.csv') -PathType Leaf))) {
                throw 'Pause collector receipt missing; client left open.'
            }
            if ($saveCheckpoint -and $run.b10Save -cne 'Capture') { throw 'Capture run identity missing; client left open.' }
            if ([bool]$run.b10ElapsedVent -ne [bool]$B10ElapsedVent) { throw 'Unexpected vent command clock.' }
            if ([bool]$run.b10FrameClock -ne $frameClockRequested) { throw 'Unexpected frame clock mode.' }
            if ([bool]$run.b10Coast -ne [bool]$B10BoundedCoast -or
                ($B10BoundedCoast -and ($run.b10Coast -isnot [bool] -or $run.b10FrameClock -isnot [bool]))) {
                throw 'Unexpected coast mode.'
            }
            if ($run.assemblyMvid -ne $assembly.MVID) { throw 'Unexpected loaded MVID; client left open.' }
            $confirmation = Join-Path $root 'fixture-replay-confirmed.txt'
            if (-not (Test-Path -LiteralPath $confirmation) -or (Get-Content -LiteralPath $confirmation -Raw).Trim() -cne $descriptor) { throw 'Prepared fixture replay verification missing; client left open.' }
            try {
                if ($B10StoppedService) {
                    if (-not $b10Direct -or $run.b10StoppedService -ne $true -or $run.measurementCompleted -ne $Measure -or
                        $run.status -cne 'completed' -or $run.reason -cne 'target_reached' -or
                        (Test-Path -LiteralPath (Join-Path $root 'result/evidence.json'))) { throw 'Invalid stopped service completion.' }
                    & python -B (Join-Path $PSScriptRoot 'audit_b10_elapsed_vent.py') $root --stopped-service --output (Join-Path $root 'stopped-vent.json')
                    if ($LASTEXITCODE -ne 0) { throw 'Stopped service audit failed.' }
                } elseif ($B10PoweredService) {
                    if (-not $b10Direct -or $run.b10PoweredService -ne $true -or $run.measurementCompleted -ne $Measure -or
                        $run.status -cne 'completed' -or $run.reason -cne 'target_reached' -or
                        (Test-Path -LiteralPath (Join-Path $root 'result/evidence.json'))) { throw 'Invalid powered service completion.' }
                    & python -B (Join-Path $PSScriptRoot 'audit_b10_powered_service.py') $root
                    if ($LASTEXITCODE -ne 0) { throw 'Powered service audit failed.' }
                } elseif ($b10Direct) {
                    # Direct trace is not coupled diagnostics or a Legacy residual record.
                    $dispatch = Get-Content -LiteralPath (Join-Path $root 'result\evidence.json') -Raw | ConvertFrom-Json
                    if ($run.status -ne 'completed' -or $run.reason -ne 'target_reached' -or $run.measurementCompleted -ne $Measure -or $run.measurementTarget -ne $Measure -or -not $run.b10DirectAffine -or $run.b05Affine -or $dispatch.schema -ne 'ao.b10.independent-dispatch.v1' -or $dispatch.completedSolves -ne $Measure -or $dispatch.samples.Count -ne $Measure) { throw 'Direct affine completion/trace mismatch.' }
                    if ([string]$run.b10MapOwner -cne [string]$launch['b10MapOwner'] -or
                        @($dispatch.samples | Where-Object { [string]$_.mapOwner -cne [string]$launch['b10MapOwner'] }).Count) {
                        throw 'Unexpected or missing bounded map owner.'
                    }
                    if ([string]$run.b10Delivery -cne [string]$launch['b10Delivery']) { throw 'Unexpected delivery tracer mode.' }
                    $expectedSweeps = if ($B10ImmediateGmres) { 7 } else { 24 }
                    if ($B10ImmediateGmres -and $run.b10Schedule -cne 'ImmediateGmres') { throw 'Missing immediate run identity.' }
                    if ($B10MatchedR10 -and ($run.b10MatchedR10 -isnot [bool] -or -not $run.b10MatchedR10)) { throw 'Missing matched R10 run identity.' }
                    if ($B10BoundedR01 -and $run.b10MatchedR10) { throw 'Unexpected matched clock for bounded R01.' }
                    if ($boundedPassive -and ($run.b07bAccounting -cne 'SelectedOrdinaryV1' -or $run.b07bPacing -or
                        -not (Test-Path -LiteralPath (Join-Path $root 'result\b10-accounting-cycles.csv') -PathType Leaf))) {
                        throw 'Missing bounded passive ordinary accounting receipt.'
                    }
                    if ($interiorReplay) {
                        if (([bool]$run.b10MicIntervalGate) -ne [bool]$B10MicIntervalGate) { throw 'Unexpected MIC interval mode.' }
                        if (([bool]$run.b10MicTimingOnly) -ne [bool]$B10MicTimingOnly) { throw 'Unexpected MIC timing mode.' }
                        if ($run.b10Schedule -cne $interiorSchedule -or $run.pressureIterations -ne 24 -or
                            ($run.pressureIterations -isnot [int] -and $run.pressureIterations -isnot [long]) -or
                            $run.jacobiConfigured -isnot [bool] -or $run.jacobiConfigured) {
                            throw 'Missing InteriorMic run identity.'
                        }
                        $interiorMicCounters = @{sweeps=@(24,24); windows=@(7,7); callbacks=@(6,6); coarseCorrections=@(0,0);
                            factorBuilds=@(1,7); micSteps=@(0,1536); micCapped=@(0,24);
                            micRows=@(1, ([int]$fields[10] * [int]$fields[11]))}
                        if ($boundedInterior) {
                            foreach ($key in @('micRows','micSteps','micReuses','micCapped')) { $interiorMicCounters[$key] = @(0,0) }
                            $interiorMicCounters.boundedRows = @(1, ([int]$fields[10] * [int]$fields[11]))
                            $interiorMicCounters.boundedBuilds = @(1,7)
                            $interiorMicCounters.boundedNonzeros = @(1, (1048576 + [int]$fields[10] * [int]$fields[11]))
                            $interiorMicCounters.boundedWork = @(0,112000000)
                            $interiorMicCounters.triangularVisits = @(1,[long]::MaxValue)
                            $interiorMicCounters.liftVisits = @(1,[long]::MaxValue)
                        }
                    } elseif ($run.b10Schedule -in @('InteriorMic','BoundedInterior')) {
                        throw 'Unexpected InteriorMic run identity.'
                    }
                    for ($i=0; $i -lt $Measure; $i++) {
                        $sample = $dispatch.samples[$i]
                        if ($B10ImmediateGmres -and $sample.numericalSchedule -cne 'ImmediateGmres') { throw 'Missing immediate sample.' }
                        if ($sample.cycle -ne ($i+1) -or $(if ($Scenario -eq 'R09') { $sample.path -notin @('Sor','PackedSor') } else { $sample.path -ne 'CoupledRhsSor' }) -or $sample.sweeps -ne $expectedSweeps) { throw 'Direct affine dispatch mismatch.' }
                        if ($interiorReplay) {
                            $expectedComponents = if ($boundedPassive) { '0,0' }
                                elseif ($B10BoundedR02 -and $Fixture -eq 'B2') { '0,0,0' }
                                elseif ($b10ImmediateBv4FanDuctRequest -and $i -ge 10 -and $i -lt 30) { '0,0,1,1' }
                                else { '0,0,0,0' }
                            $expectedSeed = if ($B10BoundedR01 -and $i -eq 0) {
                                if ($DuctPressurePa -eq 4000) { 'HighInitialCoarse' } else { 'InitialCoarse' }
                            } elseif ($B10BoundedR02 -and $Fixture -eq 'B' -and $i -eq 0) { 'DetachedFourPort' }
                            elseif ($boundedPassive -or $B10BoundedCoast -or $B10BoundedR02 -or $B10BoundedFanLong -or $stoppedFanMapInterval) { 'WorkingOnly' }
                            if ($sample.numericalSchedule -cne $interiorSchedule -or $sample.generation -ne ($i+1) -or
                                ($sample.generation -isnot [int] -and $sample.generation -isnot [long]) -or
                                @($sample.components | Where-Object { $_ -isnot [int] -and $_ -isnot [long] }).Count -or
                                ($sample.components -join ',') -cne $expectedComponents -or
                                ($expectedSeed -and $sample.seedPolicy -cne $expectedSeed) -or
                                (($B10BoundedR01 -or $B10BoundedR10 -or $B10BoundedR02 -or $B10BoundedFanLong) -and
                                    $null -ne $sample.PSObject.Properties['portFloorMask'])) {
                                throw "InteriorMic cycle $($i+1) schedule or duct preparation mismatch."
                            }
                            foreach ($counter in $interiorMicCounters.Keys) {
                                $value = $sample.$counter
                                $lower, $upper = $interiorMicCounters[$counter]
                                if (($value -isnot [int] -and $value -isnot [long]) -or $value -lt $lower -or $value -gt $upper) {
                                    throw "InteriorMic cycle $($i+1) invalid $counter receipt."
                                }
                            }
                            $solveMs = $sample.solveMs
                            if (($solveMs -isnot [double] -and $solveMs -isnot [decimal] -and $solveMs -isnot [int] -and $solveMs -isnot [long]) -or
                                [double]::IsNaN($solveMs) -or [double]::IsInfinity($solveMs) -or $solveMs -lt 0) {
                                throw "InteriorMic cycle $($i+1) invalid solveMs receipt."
                            }
                        } elseif ($sample.numericalSchedule -in @('InteriorMic','BoundedInterior')) {
                            throw 'Unexpected InteriorMic sample.'
                        }
                    }
                    Write-Host "Direct selection: $Measure synchronized solves; no B05 evidence session."
                } elseif ($B09R01HighSeedDetached) {
                    & python (Join-Path $PSScriptRoot 'inspect_b08_r01_detached.py') $root --high-seed
                    if ($LASTEXITCODE -ne 0) { throw "B09 high seed detached evidence invalid. See $root." }
                } elseif ($B08R01Detached) {
                    & python (Join-Path $PSScriptRoot 'inspect_b08_r01_detached.py') $root
                    if ($LASTEXITCODE -ne 0) { throw "B08 R01 detached evidence invalid. See $root." }
                } elseif ($B08R01Admission) {
                    & python (Join-Path $PSScriptRoot 'inspect_b08_r01_admission.py') $root
                    if ($LASTEXITCODE -ne 0) { throw "B08 R01 initial admission evidence invalid. See $root." }
                } elseif ($B06AggregateOverflow) {
                    & python (Join-Path $PSScriptRoot 'inspect_b06_aggregate_rollback.py') $root
                    if ($LASTEXITCODE -ne 0) { throw "B06 aggregate rollback evidence invalid. See $root." }
                } elseif ($B06Projection) {
                    if ($B10BoundedProjection) {
                        if ($run.b10Schedule -cne 'BoundedInterior') { throw 'Missing bounded projection identity.' }
                        & python -B (Join-Path $PSScriptRoot 'inspect_b10_bounded_epoch.py') $root $B06CheckpointArchive --engine $deployed $game --output (Join-Path $root 'summary.json')
                    } elseif ($immediateProjection) {
                        & python (Join-Path $PSScriptRoot 'inspect_b06_immediate.py') $root $B06CheckpointArchive --output (Join-Path $root 'summary.json')
                    } else {
                        & python (Join-Path $PSScriptRoot 'inspect_b06_projection.py') $root
                    }
                    if ($LASTEXITCODE -ne 0) { throw "B06 projection evidence invalid. See $root." }
                } elseif ($B05JetFault -ne 'None') {
                    & python (Join-Path $PSScriptRoot 'inspect_b05_jet_rollback.py') $root --fault $B05JetFault
                    if ($LASTEXITCODE -ne 0) { throw "B05 Jet rollback evidence invalid. See $root." }
                } elseif ($B03bTransport) {
                    & python (Join-Path $PSScriptRoot 'inspect_b03b_transport.py') --run-root $root
                    if ($LASTEXITCODE -ne 0) { throw "B03b transport evidence invalid. See $root." }
                } elseif ($B03bCandidateFault -ne 'None') {
                    & python (Join-Path $PSScriptRoot 'inspect_b03b_rollback.py') --run-root $root
                    if ($LASTEXITCODE -ne 0) { throw "Candidate rollback evidence invalid. See $root." }
                } elseif ($B03bCandidate) {
                    & python (Join-Path $PSScriptRoot 'inspect_b03b_candidate.py') --run-root $root
                    if ($LASTEXITCODE -ne 0) { throw "Candidate projection evidence invalid. See $root." }
                } elseif ($B03bLive) {
                    & python (Join-Path $PSScriptRoot 'inspect_b03b_live.py') --run-root $root
                    if ($LASTEXITCODE -ne 0) { throw "Live projection evidence invalid. See $root." }
                } elseif ($GuardedPortFault -ne 'None') {
                    & python (Join-Path $PSScriptRoot 'inspect_guarded_port.py') $root --expect-rejection
                    if ($LASTEXITCODE -ne 0) { throw "Expected-rejection evidence failed. See $root." }
                    Write-Host 'Expected injected rejection; restoration verified, NOT a successful solver run.'
                } else {
                    & python (Join-Path $PSScriptRoot 'inspect_run.py') (Join-Path $root 'result') --expect-launcher (Join-Path $root 'launcher.json') --expect-mvid $assembly.MVID --expect-fixture $Fixture --expect-duct-pressure-pa $DuctPressurePa --expect-lobe-pressure-difference-pa $LobePressureDifferencePa
                    if ($LASTEXITCODE -ne 0) { throw "Evidence validation failed. See $root." }
                }
                if ($MatrixTrace) {
                    & python (Join-Path $PSScriptRoot 'inspect_matrix_trace.py') (Join-Path $root 'result\matrix-trace.json') --expect-mvid $assembly.MVID --expect-mode $Solver --expect-solves $Measure
                    if ($LASTEXITCODE -ne 0) { throw "Matrix trace incomplete or invalid. See $root." }
                }
                if ($NativeProbe -eq 'WallLeak') {
                    & python (Join-Path $PSScriptRoot 'inspect_native_probe.py') $root
                    if ($LASTEXITCODE -ne 0) { throw "Wall-leak evidence invalid. See $root (client left open)." }
                }
            } catch {
                $completedWindow = $run.status -eq 'completed' -and $run.reason -eq 'target_reached' -and $run.measurementCompleted -eq $Measure -and $run.measurementTarget -eq $Measure
                # A guarded trial may abort unexpectedly. Preserve the failure,
                # but close only our handshake-verified terminal client.
                $abortedFaultWindow = ($B08R01Admission -or $GuardedPortBlock -or $B03bLive -or $B06Projection -or $B06AggregateOverflow -or ($B05JetFault -ne 'None')) -and $run.status -eq 'aborted' -and $run.reason -eq 'simulation_failed' -and $run.measurementCompleted -eq 0 -and $run.measurementTarget -eq $Measure
                if ($CloseOnValidationFailure -and ($completedWindow -or $abortedFaultWindow) -and -not $proc.HasExited) {
                    # This is the owned, handshake-verified process. Do not
                    # force-kill on failure; if graceful shutdown fails, stop
                    # the matrix rather than destroying the live evidence.
                    try {
                        if ($proc.CloseMainWindow() -and $proc.WaitForExit(10000)) { Write-Warning "Validation failed; closed isolated client. Evidence retained: $root" }
                        else { Write-Warning "Validation failed; client still open. Evidence: $root" }
                    } catch { Write-Warning "Could not close isolated client: $_" }
                }
                throw
            }
            if ($B08R01Detached) {
                Write-Host 'Expected detached R01 stop before Record; no completed cycle or transport; NOT candidate admission.'
            } elseif ($B08R01Admission) {
                Write-Host 'Expected pre-sweep R01 witness stop; zero completed cycles, no transport, NOT candidate admission.'
            } elseif ($B06AggregateOverflow) {
                Write-Host 'Expected B06 aggregate cap rejection; no completed cycle or transport.'
            } elseif ($B06Projection) {
                Write-Host 'B06 projection evidence collected; zero completed cycles, no transport.'
            } elseif ($B05JetFault -ne 'None') {
                Write-Host 'Expected B05 Jet rollback; no completed cycle or transport.'
            } elseif ($B03bTransport) {
                Write-Host 'One isolated transport cycle completed; physical verdict still requires matched review.'
            } elseif ($B03bCandidateFault -ne 'None') {
                Write-Host 'Expected injected fault; rollback evidence verified; no completed cycle or transport.'
            } elseif ($B03bLive) {
                Write-Host 'Expected pre-gradient stop; zero completed cycles, no transport.'
            } elseif ($GuardedPortFault -ne 'None') {
                Write-Host ("Expected abort: {0}; measured {1}/{2}; end tick {3}" -f $run.reason,$run.measurementCompleted,$run.measurementTarget,$run.endTick)
            } else {
                Write-Host ("Completed: warmup {0}/{1}, measured {2}/{3}, end tick {4}" -f $run.warmupCompleted,$run.warmupTarget,$run.measurementCompleted,$run.measurementTarget,$run.endTick)
            }
            if ($saveCheckpoint -and -not $b10PendingCapture) {
                $checkpoint = Join-Path $root 'b10-checkpoint.txt'
                while (-not (Test-Path -LiteralPath $checkpoint) -and -not (Test-Path -LiteralPath $err) -and
                    -not $proc.HasExited -and $watch.Elapsed.TotalSeconds -lt $TimeoutSeconds) {
                    Start-Sleep -Milliseconds 500
                    $proc.Refresh()
                }
                if ((Test-Path -LiteralPath $err) -or -not (Test-Path -LiteralPath $checkpoint -PathType Leaf)) {
                    throw "Capture checkpoint incomplete. Inspect $root (no automatic close)."
                }
                if ($B10SaveCoast) {
                    $captured = Read-CoastCapture $root -DeliveryCheckpoint:$coastDeliveryCheckpoint
                    & python -B (Join-Path $PSScriptRoot 'audit_b10_coast_checkpoint.py') $root @coastAuditArgs
                } else {
                    $captured = Read-DeliveryCapture $root
                    $deliveryArgs = @()
                    if ($poweredSave) { $deliveryArgs += '--inflight-grille' }
                    & python -B (Join-Path $PSScriptRoot 'audit_b10_bounded_delivery.py') $root @deliveryArgs --output (Join-Path $root 'delivery.json')
                }
                if ($LASTEXITCODE -ne 0) { throw 'Capture producer audit failed; client left open.' }
                if ($B10SaveCoast) { Write-Host "Paused Coast checkpoint saved: $($captured.Save)" }
                else { Write-Host "Paused delivery checkpoint saved: $($captured.Save)" }
            }
        }
        if ($CloseOnCompletion -and -not $proc.HasExited) {
            # Only the process we launched and whose isolation/MVID were confirmed.
            if (-not $proc.CloseMainWindow() -or -not $proc.WaitForExit(10000)) {
                if ($deliverySave) { throw "Isolated delivery client still open: $root" }
                Stop-Process -Id $proc.Id -ErrorAction Stop; $proc.WaitForExit()
            }
        }
        if ($b10PendingCapture) { Write-Host "Pending checkpoint evidence: $root" }
        elseif (-not $PrepareFixture) { Write-Host "Evidence: $root\result (physical verdict still requires review)" }
    }
}
finally {
    foreach ($k in $keys) {
        if ($k -cin @('B10_PARTIAL','B10_RESUME_SERIES','B10_POWERED_SERVICE','B10_PENDING')) {
            [Environment]::SetEnvironmentVariable('AO_REGRESSION_' + $k,[NullString]::Value,'Process')
        } else {
            [Environment]::SetEnvironmentVariable('AO_REGRESSION_' + $k,$old[$k],'Process')
        }
    }
    [Environment]::SetEnvironmentVariable('AO_R02_V1',$oldR02V1,'Process')
}
