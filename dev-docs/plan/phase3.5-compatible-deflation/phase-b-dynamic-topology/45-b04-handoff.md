# B04 standalone agent handoff — after B03b closure

> Historical B04 entry contract, superseded for current work by [59 — B04 closure and B05 entry](59-b04-closure-and-b05-handoff.md). The old branch and commands below are historical replay instructions only.

Date: 2026-12-08. This was the B04 entry guide at that checkpoint. No prior
chat, patch download or earlier experimental next-action instruction is needed
to understand the retained implementation. Raw evidence ZIPs are external
archives; obtain the identified files if independent historical replay is
needed. The [closure](43-b03b-closure.md) and [technical summary](44-b03b-technical-summary.md)
are mandatory companions. Start B04 only after the reviewed cleanup and final
closure documents are committed; no remote push is implied.

## 1. Current state and fixed decisions

- Repository `FennexFox/Atmosphere_Overhaul`, development branch
  `feat/phase35-a-atmospheric-correction`. Last verified runtime HEAD
  `3d4697b1984377d0611f53eee74175b263793015` plus reviewed 0042 worktree;
  pre-cleanup checkpoint `b5d346c7fcc18dfc6fb76513a9f3e79d6496e252`.
  Read actual local HEAD/status; final commit hashes are not predeclared.
- Read [master plan](../00-master-plan.md), [current progress](../01-progress-and-handoff.md),
  [gate matrix](../02-regression-matrix.md), [decisions](../03-decisions-and-backlog.md),
  [C closure](../phase-c-base-coupling/experiments/27-c-closure.md),
  [B audit](01-dynamic-operator-audit.md), [B03a schedule](04-b03a-windowed-epoch-schedule.md).
- B01/B02/B03a/B03b accepted within scope; C and E4 closed. A's bounded
  numerical experiments complete, integrated acceptance pending. B04/B05/B06
  and D NOT RUN. Phase 4/5 remain blocked. Legacy stays production default;
  do not reopen C without a concrete new defect. Unit Jacobi23 quality HOLD;
  SOR24 and WeightedJacobi23 bounded candidates only.
- User scope decision: original AO_Test save/exact 31-cell replay excluded;
  generalized R01 and controlled B v3 defect evidence remain required. Do
  not expand the critical path with a general low-pressure feature, production
  pressure codec rewrite, new transport equations, performance refactors,
  higher live stiffness divisor or common C#/WebGPU relocation. Source
  relocation is a separate future task.

- Read the [A technical summary](../phase-a-atmospheric-correction/22-a-technical-summary.md),
  [C technical summary](../phase-c-base-coupling/29-c-technical-summary.md) and
  [A/C integration audit](../04-ac-integration-and-cleanup.md). The latter
  records the pre-merge A/C layout change, harness fix and 0046 six-arm
  smoke-check PASS. A integrated acceptance is still OPEN; no new B gate.
  The C adapter blob is unchanged but its current path is Regression/PhaseC;
  the pinned collector path follows the move. The original B03b 50/23
  source-count evidence is historical, not a certificate for an untested DLL.
  After a merge or source relocation, use the exact verified branch/revision
  for historical collection (runner requires the named branch and ancestry);
  design a new explicit source protocol for B04 rather than bypassing guards.

## 2. What to inspect first in B04

Current adapter still accepts one prepared passive two-port C solve. Do not
turn off those restrictions to run arbitrary maps. Establish the actual
preparation/ownership contract across cycles first: `PrepareDuctStepUnsafe`,
`DuctNetwork.PrepareStep`, prepared serial/response, `BuildCoupledCoarseSystem`,
`DynamicOperatorEpoch`, `SolveDynamicGuardedNative`, `DuctsEndSolve`,
`FinishStep`, topology/cache invalidation and main-thread consumption.
`DuctPrepareSerial=1` is only a single-transaction placeholder. Design an
actual generation identity across preparations; do not treat identical
array length, air stamp or relative changes as proof of the same operator.

Proposed next implementation sequence (not yet approved runtime results):

1. Audit the real R05 door, R06/R07 grille, R08 disconnect/reconnect
   (fan-stopped baseline) event cadence and affected topology/support/response
   arrays. Enumerate owned mutation set, fixed fields and exact boundaries;
   capture pre/open/after/reconvergence. Generalize across inter-step topology
   first, not unreviewed mutation inside a solve. Preserve no-active-duct R09
   dispatch and existing A exclusion. Use existing phase-3 fixture procedures
   and matched controls in the [canonical R01–R14 matrix](../../phase2-native-duct-pressure/02-regression.md)
   and [basic controls](../../phase3-runtime-regression/02-basic-duct-controls.md).
2. Extend source-linked exact-reference cases for changed ordered ports,
   duplicate port cells, multiple components, actual nonzero affine F0 and
   topology generations. F0 affects residual/energy gradient/Record but not
   linear Hessian. Certify represented combined operator and passive/symmetry
   bounds explicitly; do not simply remove C's F0 guard. Reject unsupported
   state without unsafe fallback. Ensure closed ports, support removal/rebuild
   and cache reset restore consistent rows/RHS; verify no stale factor or
   residual after any relevant change. Keep C isolated closure behavior.
3. Define versioned evidence and frozen scenario-specific numerical/physical
   limits from matched pre-change controls plus independent reference BEFORE
   candidate results. Existing low-pressure 0022/0027 limits are fixture
   specific, not general B04 tolerances. Reuse current runtime harness/inspectors
   where valid; do not reuse frozen canonical payload digests for new topology.
   Test actual response and epoch transitions, exact terminal Record, transport
   acceptance, finite intermediates and rollback for all new owned mutation
   state. Do not infer live nonzero RHS/sky behavior from manufactured evidence.
4. Only after B04: B05 R11Open/R11Sky, R12Inlet/Outlet/Zero with actual jet/
   nozzle acceptance, pressure-side and transport-side rate accounting and
   support exclusion. B06 generalized R01–R04/B v3 defect and integrated
   B gate; preserve R09/R10/R13/R14 dispositions for B/D review. D remains
   staged physical accounting. No Phase 4 until numerical acceptance.

These are ordering recommendations constrained by existing plan, not new
mandatory experiments outside the original gate. Stop on concrete blocker,
record evidence and get review before widening scope. Slow pressure decay and
high wind in the bounded B03b fixture are observations, not a license to tune
physics or relax predeclared limits. They inform later B/D physical comparison.

## 3. Reproduce current accepted B03b (Windows)

Use the actual developer repo root. The neighboring `AO_DevTools` project is
external to this repo; keep tools, save/log/ZIP, DLL and build outputs out of
upstream changes. Do not mutate Steam Workshop files or load two AO copies
with the same package ID. Tested game 1.7.5028 rev893, SDK 10.0.404, .NET 10
ref pack 10.0.15; RW17 compiles shared C# from 1.6. No independent RW16 result.
`$fixtureC` is a prepared fixture directory, not `$fixture`; require fixture
C Default 12x12 rooms/9x1 corridor, exact save SHA-256
`66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`.
Do not manually arm Native environment flags. Runner owns normalized seed,
ambient, authorization and quarantine. Close prior isolated game if failed.

```powershell
$ErrorActionPreference = 'Stop'
$repoRoot = (Get-Location).Path
if (-not (Test-Path -LiteralPath $fixtureC -PathType Container)) { throw 'Fixture C required' }
foreach ($project in @(
    'Tests/GuardedPortBlock/GuardedPortBlock.Tests.csproj',
    'Tests/DynamicOperatorEpoch/DynamicOperatorEpoch.Tests.csproj',
    'Tests/DynamicGuardedSolve/DynamicGuardedSolve.Tests.csproj',
    'Tests/DynamicNativeTransaction/DynamicNativeTransaction.Tests.csproj'
)) {
    dotnet run --project $project -c Release
    if ($LASTEXITCODE -ne 0) { throw "Managed regression failed: $project" }
}
Push-Location Tests/RuntimeRegression
try {
    python -B -m unittest -v test_b03b_baseline test_b03b_observation `
        test_b03b_manufactured test_b03b_live_screen test_b03b_live_projection `
        test_b03b_pretransport test_b03b_candidate test_b03b_rollback `
        test_b03b_transport test_b03b_weighted
    if ($LASTEXITCODE -ne 0) { throw 'Python regression failed' }
} finally { Pop-Location }
$buildStarted = [DateTime]::UtcNow
$buildScript = (Resolve-Path '..\AO_DevTools\BuildAndDeploy.ps1').Path
& $buildScript -RepoRoot $repoRoot
$manifestPath = '..\AO_DevTools\artifacts\build\1.7\build-success.json'
if (-not (Test-Path -LiteralPath $manifestPath)) { throw 'Missing build manifest' }
if ((Get-Item -LiteralPath $manifestPath).LastWriteTimeUtc -lt $buildStarted) { throw 'Stale build manifest' }
$m = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
if ($m.BuildExitCode -ne 0 -or $m.ErrorCount -ne 0 -or
    $m.SourceCommit -ne (git rev-parse HEAD).Trim() -or
    $m.RimWorldVersion -ne '1.7.5028 rev893') { throw 'Invalid manifest' }
$ao = @($m.Assemblies | Where-Object Name -eq 'AtmosphereOverhaul.dll')
if ($ao.Count -ne 1) { throw 'AO assembly missing' }
if ((Get-FileHash -LiteralPath $ao[0].Path -Algorithm SHA256).Hash -ne $ao[0].SHA256) { throw 'Build DLL mismatch' }
$dll = 'C:\Program Files (x86)\Steam\steamapps\common\RimWorld\Mods\Atmosphere_Overhaul_Dev\1.7\Assemblies\AtmosphereOverhaul.dll'
if ((Get-FileHash -LiteralPath $dll -Algorithm SHA256).Hash -ne $ao[0].SHA256) { throw 'Deployed DLL mismatch' }
# Reproduce accepted limited post-cleanup matrix; do not run needlessly.
foreach ($mode in @('--candidate-transport','--weighted-jacobi-transport','--nominal-no-op')) {
    python -B .\Tests\RuntimeRegression\run_b03b_baseline.py --fixture-base "$fixtureC" $mode
    if ($LASTEXITCODE -ne 0) { throw "Retain rejected evidence: $mode" }
}
```

Collector requires the checked-out branch
`feat/phase35-a-atmospheric-correction` and checks pinned source map,
build-source staging and DLL/save identity, then reports per-mode ZIP in
Downloads. It rejects develop, B04 branches and detached HEAD.
The PR #3 review follow-up changes only the exporter pin relative
to the consolidated A/C source map. Historical evidence is unchanged. 144 Python tests accepted; test names
include historical manufactured readers, not live manufactured launch. Other
retained modes: `--candidate-projection` (four arms), `--weighted-jacobi-projection`
(six arms), `--candidate-rollback` and `--weighted-jacobi-rollback` (three each),
`--observe-choke` and `--live-choke` for matched control diagnostics. Retired
`--manufactured-choke` is not available; use pre-cleanup checkpoint for Native
historical reproduction. B04 will need a new explicitly versioned protocol
and updated source checks, not edits to historical evidence identities.

## 4. Evidence and commit discipline

Every change must preserve exact source/preparation/assembly/save identity,
actual run status, raw/recorded/accepted flows and independent reference.
Store archives outside Git with hashes in evidence records; distinguish
reported managed/build results from independently rerun Python/raw replay.
When a run fails keep the original archive; use explicit run IDs with
`export_regression.py --include-incomplete` as needed (see
[export guide](../../../../Tests/RuntimeRegression/EXPORT.md)). Never turn
aborted into completed. Freeze tolerance before result, preserve HOLD and
NOT RUN; no automatic fallback or production promotion. Check real HEAD,
empty staging, explicit approved paths and staged whitespace/blob checks
before each logical code/test and evidence/docs commit. No `git add .`,
`commit -a`, destructive clean/reset or automatic push. Generated bin/obj,
external ZIP/log and unrelated changes stay outside commits. Record exact
commits once created, not guessed SHA. On a new defect, state reproducer,
owned mutation boundary and minimal correction rather than restarting all
closed phases. User preference: inline PowerShell with complete build/deploy
when C# changes; docs-only changes need no new build.
