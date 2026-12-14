# Runtime regression harness — historical protocols

> **Before choosing a run**, read the [live decision](../../dev-docs/plan/phase3.5-compatible-deflation/01-progress-and-handoff.md#current-decision)
> and [playability review](../../dev-docs/plan/phase3.5-compatible-deflation/05-playability-review.md).
> The [vent control check](../../dev-docs/plan/phase3.5-compatible-deflation/05-playability-review.md#archived-comparison-inputs)
> reads existing files without launching RimWorld. All “Current” and
> “NOT RUN” labels below belong to their original checkpoints. For example,
> [B10-0042 already has archived results](../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/170-b10-r10-content.md).
> No command here authorizes a new run or changes acceptance.

## Phase 3 entry increment

**Development-only, not a game release.** Does not change default solver or
scribe new fields. The initial generated R01/R10 fixture candidates were not
completed scenario tests. Subsequent Phase 3 runs collected bounded R02–R09
passes, R10 failure, R11/R12 observations and R13/R14 results. See the
[consolidated closure](../../dev-docs/plan/phase3-runtime-regression/06-validation-closure.md)
for tested, failed and untested conditions; this is not a physical or release
readiness verdict. The Windows/RimWorld 1.7 path has been exercised. See the
[initial validation record](../../dev-docs/plan/phase3-runtime-regression/01-validation.md)
for build-specific evidence, outstanding checks and limits. Phase 3 onward targets RimWorld 1.7 only; 1.6 validation is out of scope.
The shared `1.6/Source` tree is still compiled by the 1.7 project.

For compact, byte-preserving submission ZIPs, see [Evidence export](EXPORT.md).

## Archived bounded integration checkpoint

The terminal R07Release and R07Replace launch modes retired after
[removal](../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/288-b10-retired-grille.md)
and [replacement](../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/297-b10-replacement-owner.md).
Use the offline delivery auditor for those receipts. The R07Bridge checkpoint
and linked receiver tests still exercise payment and ownership.

See [B10 execution boundary](../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/137-b10-execution-boundary-checkpoint.md) and the canonical handoff for current test scope. Dated command sequences below are historical reproduction contracts, not new authorization. B05 request/policy source-linked tests are in `Tests/AffineRegressionRequest`; v12 detached and v13 transport retain separate rights and original receipts. B10 cycle fault selectors are isolated authenticated replay only: AfterQueue/AfterDrain use PreTickV1; OrdinaryAfterQueue/OrdinaryAfterDrain/OrdinaryNominal use the actual ordinary collection branch without pacing. These are containment/ownership checks, not whole-step recovery, full save cancellation or arbitrary-map admission. On expected abort, retain original evidence; do not retry or save partial state.

## Local verification / first run (Windows, RimWorld 1.7)

From the Atmosphere_Overhaul repository root, with the game closed:

```powershell
dotnet run --project Tests/RuntimeRegression/RuntimeRegression.Tests.csproj -c Release
dotnet run --project Tests/CoupledPressure/CoupledPressure.Tests.csproj -c Release
python Tests/RuntimeRegression/test_inspect_run.py
python Tests/CoupledPressure/test_check_diagnostics.py
..\AO_DevTools\BuildAndDeploy.ps1 -RepoRoot (Get-Location).Path
# Prepare a fixture once. Record the directory printed by the launcher.
.\Tests\RuntimeRegression\RunRegression.ps1 -PrepareFixture -Fixture A -CloseOnCompletion
# Run it in a separate client using that directory, not an earlier raw base.
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase '<prepared A root>' -Solver CoupledCoarse -Measure 100
```

Use `-GameExe 'C:\...\RimWorld.exe'` if the installed executable has a different
name. The script checks the game version, build manifest, local deployed AO DLL
SHA256, git HEAD and actual loaded AO MVID. It creates a NEW directory under
`%LOCALAPPDATA%\AO-DuctDiagnostics\isolated-regression\<unique-id>` with a minimal
Harmony/Core/AO mod list and launches with `-savedatafolder` and `-quicktest`.
No personal save or ordinary mod configuration is read/copied. The runtime
verifies the resolved save-data directory and marker, loaded MVID, exact mod
set and non-permadeath status before modifying the new map. It refuses a mismatched
base tick/map identity. These APIs/launch options are based on RimWorld source
and documented testing switches; the explicit replay path was exercised on 1.7.5028 rev893.
The existing dev/Workshop duplicate package ID may select the wrong DLL; in
that case no fixture can start. Do not delete Workshop content; select only
one dev AO copy before retrying. The first isolated launch may fail if Harmony
is unavailable or DLCs are automatically activated. Keep the diagnostic output.

### Prepare once, replay many times

`-PrepareFixture` creates a Quicktest map, or explicitly loads an older raw
`-BaseRun` if supplied. The harness pauses, drains outstanding local tasks,
selects a clear site, constructs the fixture once and validates building,
roof, duct and atmospheric connectivity. The site search checks every origin
against the actual fixture footprint rather than requiring the entire bounding
rectangle to be clear. Only plants and filth may be removed; natural rock,
existing buildings and roofs are not cleared. A fresh Quicktest map can still
be necessary if no site fits. No automatic fallback shrinks the geometry.

Preparation seeds the fixture cells at zero gauge pressure, 21 C, 21% oxygen
and zero velocity. This is a prescribed neutral initialization, not a measured
steady-state or a thermal equilibration run. It saves `Saves/ao-regression-fixture.rws`
while paused, without arming a measurement window. A versioned `fixture-base.txt`
sidecar is written last with geometry parameters, origin, exact tick/map identity
and SHA-256 of the saved bytes. The launcher verifies the sidecar and save before
reporting preparation success. The earlier `Saves/ao-regression-base.rws` and
`baseline.txt` refer to the unmodified raw map during preparation; they are not
the prepared fixture. Retain the prepared root, not just the `.rws` alone.

`-FixtureBase '<prepared root>'` is required for measurement. Each run copies
that prepared save to a **new** isolated directory under the replay loader's
existing `ao-regression-base.rws` name, together with the descriptor and its
map identity. The original is not changed. Geometry parameters are inherited
from the descriptor; explicitly conflicting geometry is rejected. Pressure
and solver settings are independent measurement options. The explicit loading
API, SHA-256, actual save-data path, mod set, current build MVID and replay tick
barrier are checked as before. Runtime validates the descriptor and the loaded
building/roof/duct topology without finding a site or spawning anything. Only
then are the experimental pressures seeded, the solver selected, and the window
armed. `fixture-replay-confirmed.txt` records this handshake; it is required in
addition to a completed, consistent `run.json`. Saves serialize some atmosphere
fields with quantization and do not guarantee bitwise-identical solver caches;
record the exact source hash and actual seeded values for each comparison.

`-Repeat 3 -CloseOnCompletion` loads a fresh copy of the same prepared save for
each process. Only a successfully validated isolated client may be closed by
the launcher; failed/timeout runs are left open. Normal close may fall back to
terminating that exact test process. No other process, Workshop file or personal
save is touched. Preparation accepts geometry arguments, not measurement options.
Old raw saves without a fixture sidecar may be used with `-PrepareFixture -BaseRun`
only; they cannot be used as measurement baselines. Do not use a measurement run
root as `-FixtureBase`: use the original preparation root.

```powershell
# Try the previously generated raw map with the improved footprint search.
.\Tests\RuntimeRegression\RunRegression.ps1 -PrepareFixture -Fixture C -BaseRun '<old raw root>' -CloseOnCompletion
# If no site fits, prepare C on a new isolated Quicktest instead.
.\Tests\RuntimeRegression\RunRegression.ps1 -PrepareFixture -Fixture C -CloseOnCompletion
# Replays never rebuild the fixture.
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase '<prepared C root>' -Solver CoupledCoarse -Measure 100 -Repeat 2 -CloseOnCompletion
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase '<prepared C root>' -Solver CoupledCoarse -Profile Detailed -Warmup 100 -Measure 400 -Repeat 3 -CloseOnCompletion
```

## Fixture definitions

A: roofed 7x5 interior (35 cells), +200 Pa gauge by default, passive floor grilles inside
and outside joined through an actual under-wall duct. It is not the historical
31-cell reproducer. B2 and B extend A with respectively one and two additional
independent 7x5 sealed rooms. Each has one floor grille; the shared exterior
trunk connects all three or four ports. B2 v2 and B v3 include an east-facing
exhaust fan between the trunk and exterior grille. B v3 splits the third room
with four wall tiles and one ordinary vanilla Vent (not a duct grille), into
15 + 1 + 15 cells. Old B v1/v2 and B2 v1 results remain interpretable; their
prepared bases cannot be replayed by this version. C adds two separate 12x12 interior lobes joined by a
**one-cell-wide, nine-cell-long open corridor**, with no door; the three pieces
must be a single sealed atmospheric component, separate from the duct room.
A/B receive +100/-100 Pa by default (200 Pa total difference), corridor 0 Pa.
`-DuctPressurePa` sets the duct room gauge relative to ambient; the exterior
port cell is explicitly seeded at 0 Pa gauge, not held there throughout a run.
`-LobePressureDifferencePa` sets the total A-minus-B difference for C and B (each
receives half with opposite sign). B2 has only the positive A room. Both parameters are integer Pa in
1..4000, default 200. The launcher records both inputs, the fixture records
resolved pressures, and the checker verifies the requested values. The runtime
checks seeded cell pressures even in profiling mode. All seeded cells start
at 21 C, 21% oxygen and zero velocity, retaining their existing vapor values.
These are proposed reference perturbations, not measured real-map conditions.
Run a low-load baseline first; the 4000 Pa stress case is opt-in, not a safety
threshold. Keep structural effects active and stop if topology or flow diverges.

```powershell
# Ordinary C: 200 Pa across duct room/exterior port and 200 Pa across A/B.
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase '<prepared C root>' -DuctPressurePa 200 -LobePressureDifferencePa 200 -Measure 100
# R01-style high overpressure after successful low-load validation:
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase '<prepared A root>' -DuctPressurePa 4000 -Measure 100
```

Change
`-RoomWidth`, `-RoomHeight`, `-CorridorLength`, `-CorridorWidth` for C; large
rooms may require roof support (not implemented in this increment). Actual
RimWorld and AO topology is validated independently of pure layout geometry.

### Fan-equipped multi-room controls (B2/B)

```powershell
.\Tests\RuntimeRegression\RunRegression.ps1 -PrepareFixture -Fixture B2 -BaseRun $raw -CloseOnCompletion
.\Tests\RuntimeRegression\RunRegression.ps1 -PrepareFixture -Fixture B -BaseRun $raw -CloseOnCompletion
# Assign the printed preparation roots to $fixtureB2 and $fixtureB respectively.
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB2 -Solver CoupledCoarse -DuctPressurePa 200 -Measure 20 -CloseOnCompletion
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver CoupledCoarse -DuctPressurePa 200 -Measure 20 -CloseOnCompletion
```

If the old raw map has no clear footprint, prepare without `-BaseRun` on a fresh
Quicktest. B2 rooms and the first two B rooms are 35 cells; current B v4
retains the partitioned third room. Width/height/corridor options are only meaningful for C.
B2 uses `ao.fixture-base.v2`, B uses `ao.fixture-base.v4`; A/C retain v1.
Prepare B v4 for new B replays; archived older B roots are historical.
Never overwrite old results.
Default seeded pressures for `ductRoom`, `A`, `B` are +200, +100, -100 Pa
respectively (B2 omits B); B v3 seeds both halves and its open vent at -100 Pa
by default. Exterior port is seeded at 0 Pa. At preparation,
all fixture air is neutral. Each replay and each numerical completion validates
sealed atmospheric component membership, exact network node positions, one
common visible duct component, all ports open, exactly one connected fan
facing east and no cowls. The existing
trajectory and flow schemas identify rooms `ductRoom`, `A`, `B`, and B v3
`bathroom` (fixed 15-cell geometric regions independent of open state), and ports
`inside`, `insideA`, `insideB`, `outside` as applicable. Port coordinates
relative to origin are (7,5), (7,15), (7,25), (16,5); fan at (15,5). Checker independently
requires correct region sizes, port coordinates and complete per-cycle rows.
The default `-FanSchedule '0:0'` keeps the installed fan commanded off. Its
body resistance differs from a passive duct. For numerical runs only, pass
ordered `completedCycle:percent` entries, starting at 0; each boundary is
strictly before the target count and takes effect on the NEXT launched cycle.
Example: `0:0,50:10,100:50,150:100,250:0` with `-Measure 350` applies 0% for
cycles 1–50, 10% for 51–100, 50% for 101–150, 100% for 151–250 and 0% for
251–350. No mid-run pressure reset or topology rebuild is allowed. Cycle 0
is an unsolved seed (zero fan readouts). The actual native rotor spin fraction
has a two-second time constant and is not identical to commanded speed.
`fan.csv` records command, sampled effective speed, actual spin, fan head,
fan local volumetric flow, signed chain standard flow and computed fan watts.
Fan readout flow is zero at zero spin in native AO; the chain can still carry
passive flow. The checker validates cycle alignment, commands, finite state and
spin response direction, not physical accuracy or a full fan energy balance.

The isolated harness imposes `CompPowerTrader.PowerOn = true` at the launch
boundary (ideal electrical supply); it does not construct or validate a RimWorld
power grid. Real fan geometry, body resistance, effective-speed sampling and
native spin/head/flow remain in use. The reported watts are model readouts, not
metered electrical energy. No production save receives this control. Fan B2/B
currently require Profile Off, zero warmup. Use A/C for timing-only windows
until a dedicated fan profiling control is added.

```powershell
# Short smoke, including spin-up and spin-down:
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver CoupledCoarse -FanSchedule '0:0,10:100,40:0' -Measure 70 -CloseOnCompletion
# Full staircase (after short smoke succeeds):
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver CoupledCoarse -FanSchedule '0:0,50:10,100:50,150:100,250:0' -Measure 350 -CloseOnCompletion
```

Isolated launcher writes windowed `Prefs.xml` with background execution on and
runtime explicitly confirms `Application.runInBackground` at bootstrap. The
launcher requires `background-confirmed.txt`; focus/minimization behavior and
actual timing noise must still be checked on Windows. For timing comparisons
keep focus, window size and competing CPU load matched.

This increment does not implement D, automatically actuated grille/door/duct topology
sequences, separate nozzle/temporal engines, comparable Legacy equation residuals,
nonselected-region full equation residuals, or fixed-tuning override. Actual
pressure iterations/settings from the installed tuning are recorded; do not
assume the historical 24-sweep budget. Legacy is available for isolated numerical controls (`-Profile Off`) and
Summary/Detailed timing controls. Start with a supervised short 200 Pa run;
only extend after reviewing the trajectory. Off mode leaves both the native
profiler and coupled diagnostics disabled for Legacy, but traces the actual
completed pressure dispatch and sweeps once per solve. The synchronized sample
count, paths, sweep counts and ticks must match the requested window. The same
fixture trajectory and flow CSVs and abort guards apply to all three solvers.
Adaptive Legacy may use a different number of sweeps; report that explicitly.
Do not compare Legacy with coupled-only residual or exact final flow-gap gates.
Failed/aborted controls are not passes and remain open for inspection.

```powershell
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase '<prepared A root>' -Solver Legacy -DuctPressurePa 200 -Measure 20
# Extend to 100 only after reviewing the short run. A high-pressure Legacy
# control is a separate supervised stress run, not a timing benchmark.
```
 No automatic physical PASS threshold has been set.
The numerical capture has conservative abort guards (absolute gauge pressure
>20 kPa, wind >50 m/s or nonfinite values, invalid topology), not stability
proofs or general engineering limits. Profiling windows exclude per-cycle
trajectory measurement and have only initial/final topology checks; supervise
unsafe controls manually. The client is unpaused at Normal speed; world/pawn
activity and elapsed interval jitter are not yet fully frozen. Engine scheduling
and all usual AO physics remain active.

## Existing map measurement (manual mode, optional)

Only use a paused disposable non-production save. Select solver with the existing
`Local: ...` debug action, then choose `Regression: numerical 100 cycles (no
warm-up)` / `400 cycles`, `Regression: Summary 100 warm-up + 400 cycles`, or
`Regression: Detailed 100 warm-up + 400 cycles`. Unpause manually. The harness
counts successful synchronized global cycles launched after arm, excluding any
pre-arm task, resets instruments at the measurement boundary, pauses at the
last measured completion before launching another task, and exports.
Legacy Off is supported only for the isolated generated fixture, not manual mode.
Cancel with `Regression: cancel and export partial evidence`. Partial data is
never a PASS. No map generation is enabled in the normal client. Manual mode
stores files under `%LOCALAPPDATA%\AO-DuctDiagnostics\regression\<unique-id>`.

## Output / analysis

- `launcher.json`: revision, build and load identity, dirty-status and input
  parameters; `tracked-diff.txt` for dirty tracked changes (not untracked file
  content). The dirty diff describes the checkout at launch, not necessarily the bytes
  used to build the DLL. MVID/hash identify the deployed binary; use clean
  committed builds for formal comparisons.
- `baseline.txt`: identity of the raw map during preparation, or the actual prepared save during replay.
- `fixture-base.txt`: prepared save schema, geometry, origin, tick/map identity and SHA-256; saved alongside `Saves/ao-regression-fixture.rws` in the preparation root and copied for measurement.
- `fixture-replay-confirmed.txt`: loaded prepared fixture validated without construction.
- `result/fixture.json`, `mods.txt`: generated fixture extent/origin and mods.
- `result/progress.tsv`: append-only best-effort automatic-run milestones (arm,
  first launch, measurement boundary, every 10 completed cycles, export/abort).
  Columns: phase, warmup completed/target, measured completed/target, game tick,
  game speed, UTC timestamp. Launcher displays the latest milestone and reports
  no new milestone after 15 seconds; this is advisory, not a stall verdict.
  Progress is written outside measured solver scopes but may affect wall-clock
  scheduling; keep instrumentation identical for matched profile comparisons.
  `exporting` is not success: wait for `run.json` and validation. Polling can
  skip milestones; the launcher prints final validated counts separately.
- `result/run.json`: completion/abort, cycle targets/counts and boundaries.
  Written last through a temporary file. Missing file means incomplete.
- `result/evidence.json`: existing native coupled diagnostic or profile schema;
  Legacy Off uses `ao.legacy-regression.v1` with synchronized per-cycle actual
  solver path, sweep count and game tick. This is not a residual diagnostic.
- `result/trajectory.csv`, `flows.csv`: numerical windows only, initial and
  every completed measured cycle. Region pressure is stored gauge Pa, not
  pre-storage solver residual; `standardVolumeFlow` is native `GrilleQ`
  (standard-reference volume flow, positive into duct per native convention).
- `bootstrap-error.txt`: startup failures; inspect Player.log too.

```powershell
python Tests/RuntimeRegression/inspect_run.py '<root>\result' --expect-launcher '<root>\launcher.json' --expect-fixture C --expect-mvid '<build MVID>' --expect-duct-pressure-pa 200 --expect-lobe-pressure-difference-pa 200
```

Checks measurement counts, mode/path, native diagnostic gates, timing fields,
launcher-requested solver/profile/counts/MVID/geometry/pressure, and finite/complete
per-cycle rows with matching timestamps and grille coordinates. A successful check means
**evidence consistency only**. It does not establish physical correctness,
pressure recovery targets, reproducibility, full conservation or performance
parity. Use the canonical R01–R14 matrix for actual verdicts and review.

References for launch options: https://rimworldwiki.com/wiki/Modding_Tutorials/Testing_mods
and RimWorld decompiled `GenFilePaths`, `GameDataSaveLoader`, `MapComponent`
interfaces. Native AO source remains authoritative for engine behavior.

### Aborted windows and asynchronous task completion

A completed but not yet consumed local or patch task prevents another
launch, now also outside the harness (B10). Ordinary collection rejects
settled worker failures, latches quarantine, and owns successful duct drain
before completion. Historical regression paths retain their scoped abort contracts.

First isolated Fixture A smoke run: 2 recorded cycles of 100, 3 completed
coupled solves, 9 accepted coarse corrections, zero reported solve failures.
The run aborted with `harness_exception`; the exact exception was not included
in the supplied archive. The task-handle race is a source-confirmed candidate,
not a confirmed cause of that particular abort. Subsequent A and C runs completed; the exact first-abort exception remains unknown.
Exceptions caught during regression synchronization/launch now also write
`result/failure.txt` (stage, counts, task state and exception/stack trace).
Retain this file if a run aborts.

### Explicit replay loading

The initial replay attempt did not automatically load under the 1.7 client;
the exact vanilla startup failure is not established. Explicit replay loading
uses an opt-in startup callback after long events, with no hook on ordinary
clients. The callback is one-shot and does not retry or generate a substitute
map when loading fails. Load dispatch is not proof of successful map load.
The client may be left at the menu if loading is blocked; inspect startup
markers, `bootstrap-error.txt` and the actual game log. The explicit callback subsequently loaded the prepared A/C saves on 1.7.

### Replay initialization tick barrier

A replay reached the game but failed the pre-fixture identity check. Its copied
save XML has tick 1, map ID 0, dimensions 250 x 250, matching `baseline.txt`,
and its SHA-256 matched the launcher. The old exception omitted actual runtime
identity, so advancement before the first map update is a candidate, not a
proven cause. The replay-only `Game.LoadGame` postfix pauses at load return;
a verified replay holds gameplay ticks until fixture setup arms the window.
Ordinary clients do not install these hooks. No tick rewind or tolerance is
introduced. `autoload-load-returned.txt` records tick/map at load return;
`autoload-identity-observed.txt` records expected and actual identity at
bootstrap. If identity still differs, the run fails before spawning buildings.
A successful replay must retain exact identity. Subsequent 1.7 replays confirmed the exact saved identity.

### Prepared fixture follow-up

The earlier A replay completed 100 measured cycles / 100 coupled solves and
300 accepted coarse corrections. The following C attempt loaded the same raw
map but could not find the required clear rectangular site, aborting before
construction. This motivated separating preparation and measurement. The
updated footprint search and neutral-mode correction subsequently enabled C
preparation, restoration and two completed 100-cycle repeats. Pure C# tests
cover geometry/footprint and prepared identity roundtrip/rejection; rerun all
eight groups before committing. Keep the earlier successful A evidence as a
smoke test, not a prepared-save comparison.

### Neutral fixture pressure-mode initialization

The first C preparation reached initial pressure validation but aborted before
saving. The error did not identify the cell or pressure values. The supplied
raw baseline save from tick 1 contains sealed/oddity pressure fields, but no
compressible-pressure field. `NotifyCompressiblePressureRestored` only activates
compressible mode if a stored value is nonzero, so an all-zero neutral seed can
leave the engine reading the old sealed/oddity fields. The normal first
`AdvanceProvisional` would then migrate those fields over the seed. This is a
source-confirmed initialization defect and plausible cause of the reported
error, not a confirmed runtime diagnosis. Preparation and replay now explicitly
perform the existing pressure-mode transition before seeding, without stepping
the simulation; the original 0.1 Pa validation remains. Failure details include
cell, expected/actual gauge pressure, ambient, pressure mode, all pressure
fields and obstacle mask. No change to ordinary pressure-mode transition or
save encoding. Existing Int16 save quantization remains; fixture pressures are
reseeded after load. Subsequent C preparation and replay passed; no direct failing-cell evidence
exists for the original exception.

## Bounded coarse matrix trace (investigation, not benchmarking)

`-MatrixTrace` is an optional, separately validated numerical measurement for
Legacy and CoupledCoarse, not RhsOnly or a timing window. It records at most the
first 40 main-engine pressure solves and 120 coarse corrections (64-port limit).
Use a short measurement and start the fan immediately if its ramp is of interest:

```powershell
foreach ($solver in @('CoupledCoarse','Legacy')) {
    .\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver $solver -Profile Off -FanSchedule '0:100' -VentSchedule '0:1' -MatrixTrace -Measure 40 -CloseOnCompletion
}
```

For the original disposable AO_Test save, retain the ordinary mod list and
settings; pause before selecting the solver using the existing debug action.
With the profiler Off and temporal patches/global subcycling inactive, choose
`Local: coarse matrix trace start/reset (paused)`, briefly unpause and pause
again, then `Local: coarse matrix trace stop/export (paused)`. If a solve is
still in flight, wait while paused and retry. The cap stops collection, **not
simulation**. Do not save over the original or reset pressures for this test.
Repeat from a fresh copy with the other solver. If the first 40 solves miss the
instability, rearm closer to onset or start from a preserved pre-onset copy.
Export path: `%LOCALAPPDATA%\AO-DuctDiagnostics\native\matrix_*.json`. Automatic
runs write `result/matrix-trace.json`. Keep the save identity, actual tuning and
mod list; manual mode does not enforce matched conditions or pause automatically.

```powershell
python Tests/RuntimeRegression/inspect_matrix_trace.py '<matrix trace.json>' --expect-mode Legacy
python Tests/RuntimeRegression/test_inspect_matrix_trace.py
```

Each correction contains the frozen port response Y/F0, actual component and
chain keys, room/aggregate membership, port opening, fan state and scaling;
reference ZtAZ, ZtSYSZ, C on the **coupled air-mover basis**; and before/after
exact and working flows, recorded flow/pressure and projected residual. Legacy
also records the actual enclosure denominator, residual and shift, aggregate
port shift and the flow recorded at the intermediate aggregate stage. End of
solve records the actual dispatch and sweeps, and exact vs recorded flow at the
final pressure. A `recorded=false` intermediate vector is not a valid final
record. JSON null denotes a nonfinite value, not zero; retain failed/partial
exports for investigation. The trace is bounded and does not stop the game on
an anomaly. It adds allocations and CPU work when enabled; never use it to
measure performance. No solver changes or new saved state are intended.

The checker independently verifies Y/F0 flow reconstruction, coarse matrix
projection/split, actual Legacy division, session order and path. It reports
Y_ii / local port diagonal, and if NumPy is installed, the spectral radius of
D_e^-1 Y_e on the port-touched Legacy enclosure basis, with D_e the actual
legacy enclosure denominator and Y_e the projected duct response. The latter
is an **idealized enclosure-only**, fixed-outside-pressure, fixed-linearization
indicator, not the full aggregate+enclosure+SOR iteration eigenvalue or a
proof of instability. Zero/absent basis groups and nozzle exclusions limit
comparison. The Legacy and coupled choke update schedules also differ, so
compare captured coefficients rather than assuming the same matrix. No
physical PASS follows from a consistency PASS.


### Partitioned B v3: ordinary vent schedule / reproducer (historical geometry)

Current B v4 retains this ordinary vent and its schedules; prepare v4 using the section below. Archived v3 evidence is still readable.

Use a prepared B v4 baseline; keep older B roots and their evidence archived. The
prepared vent is closed (AO speed limit zero). The initial command is applied
before reseeding on each replay; subsequent commands are applied after the
specified number of successful completed cycles and before the next pressure
solve. `0:1` means open from the seed, `0:0` closed. The vent uses the existing
`CompAirVent.ApplySpeedLimit` path at 10 m/s (open) or zero (closed), without
flick jobs or pressure resets during the run. The existing room/duct topology
is rebuilt using normal cached-map invalidation on each change. The fan
network must remain the same; the grille room resistance is recalculated by
the normal pressure setup. Actual solver enclosure/aggregate membership is
asserted, not inferred from the geometric room layout.

```powershell
# First verify both stationary topologies, with identical pressure seeds.
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver CoupledCoarse -FanSchedule '0:0' -VentSchedule '0:0' -Measure 20 -CloseOnCompletion
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver CoupledCoarse -FanSchedule '0:0' -VentSchedule '0:1' -Measure 20 -CloseOnCompletion
# Then verify an actual close/open/close transition within the bounded trace.
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver CoupledCoarse -FanSchedule '0:100' -VentSchedule '0:0,10:1,30:0' -Measure 40 -MatrixTrace -CloseOnCompletion
```

Compare Legacy under the same schedule separately. A guard abort is preserved
as an aborted run, not converted to PASS; the launcher leaves that client
open, so export/archive its directory and close it before starting another.
For `-MatrixTrace`, every requested vent event must be before completed cycle
40; the trace is bounded to 40 solves and 120 corrections. Longer trajectory
windows should omit `-MatrixTrace`. Use a fresh replay for each comparison.

B v3 additionally exports `vent.csv` with commanded and observed state,
actual component cell counts on both sides, validated aggregate count (2
across the two separate closed enclosures, 3 in the joined enclosure),
actual speed limit, vent-cell gauge pressure and wind. Closed vent pressure
and wind fields are zero sentinels for a blocked cell. Cycle zero is seeded
in the first commanded vent state; cycle 11 is the first result of `10:1`.
The inspector cross-checks every traced correction's port topology with the
launcher schedule. The trace inspector reports whole-correction and Legacy
enclosure-stage residual amplification above an explicit noise floor (post
L2 greater than max(1e-6, 1.001 times pre L2)); no reproduction is assumed.
The provisional 20 kPa / 50 m/s region guard also covers the open vent cell;
B v3 additionally aborts at recorded grille flow above 1000 standard m3/s.
These are experiment guards, not physical acceptance thresholds or measures
of all within-solve excursions. RhsOnly may run trajectories without a
matrix trace. No solver algorithm changes, general door events, or duct
graph split/rejoin automation are included in this increment.


### B v4: dynamic door, duct grille and duct graph (R05–R08)

Prepare a new B v4 (`ao.fixture-base.v4`) from a raw map. The original B v3
vent reproducer is preserved in geometry except for one external wall now
being a vanilla steel door at relative (2,5), west of `ductRoom`. Its
outside neighbour (1,5) must be clear, unroofed and connected to the exterior
port's air component. B2/A/C remain unchanged. Archived v3 output can still
be inspected, but v3 prepared saves cannot be used to launch v4 runs.

All schedules apply after the indicated number of completed cycles. Start
with `DoorSchedule '0:0'`, `GrilleSchedule '0:1'`, `DuctSchedule '0:1'`;
1 means open/connected. `GrillePort` selects `insideA` or `outside`.
The ordinary `VentSchedule` remains independent (default closed). These
are isolated-only operations. The door uses the vanilla DoorOpen(int) and
DoorTryClose() methods resolved at runtime; absent API, obstructed door or
unexpected air connectivity aborts instead of editing the solver mask.
Grille opening uses the same boolean state as the normal toggle. R08
removes and restores one common duct cell (13,10) via actual destroy/spawn
and the production network rebuild/state transfer, not a solver override.
The next launch is deferred until the old gas work is idle and drained.
Fan command must remain zero throughout a duct-split run, since production
rebuild does not transfer fan spin state. This does not establish R08
under a running fan or conservation of gas inventory across duct edits.

Smoke the fresh B v4 for 20 cycles before the following **separate** windows:

```powershell
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver CoupledCoarse -Measure 20 -CloseOnCompletion
# First run CoupledCoarse, then repeat with Legacy or RhsOnly after closing any aborted client.
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver CoupledCoarse -FanSchedule '0:100' -DoorSchedule '0:0,10:1,30:0' -MatrixTrace -Measure 40 -CloseOnCompletion
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver CoupledCoarse -FanSchedule '0:100' -GrillePort insideA -GrilleSchedule '0:1,10:0,30:1' -MatrixTrace -Measure 40 -CloseOnCompletion
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver CoupledCoarse -FanSchedule '0:100' -GrillePort outside -GrilleSchedule '0:1,10:0,30:1' -MatrixTrace -Measure 40 -CloseOnCompletion
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver CoupledCoarse -FanSchedule '0:0' -DuctSchedule '0:1,10:0,30:1' -MatrixTrace -Measure 40 -CloseOnCompletion
```

RhsOnly does not support MatrixTrace; omit it for that path. For longer
recovery runs also omit MatrixTrace, e.g. transitions after 50 and 150
completed cycles, with 250 total. Do not infer physical PASS solely from
successful launch/export. `topology.csv` records every cycle, observed door
and sealed-room state, room cells, target grille state, actual graph size
and each named port's actual component ID. The C# guard validates graph
node positions/layers, port partitions, actual sampled grille opening and
closed-port flow. Python uses launcher commands independently, validates
ticks and component equality (never absolute IDs), checks zero closed-port
flow, and with MatrixTrace additionally checks eligible door-group
membership, graph partitions, grille opening and zero closed response row,
column and F0. Retain `topology.csv`, `flows.csv`, `trajectory.csv`, `fan.csv`,
`vent.csv`, `matrix-trace.json`, `evidence.json`, `run.json`, launcher and
failure files; include Player.log on abort. Build and runtime validation
are still required before R05–R08 can be marked PASS.

## Advanced C replay scenarios (R09–R12; bounded runtime evidence recorded)

Reuse the prepared **C v1** root. A new preparation is not required. `-Scenario`
selects an isolated replay perturbation after normal save and geometry validation.
No edits are made to the prepared save. Run both Legacy and CoupledCoarse.
R09 uses actual Legacy dispatch evidence with the experimental switch enabled;
all other advanced cases use Profile Off and MatrixTrace (up to 40 solves).

```powershell
# $fixture is the previously prepared C root, not a measurement run root.
$solver = 'CoupledCoarse'
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixture -Solver $solver -Scenario R09 -Measure 40 -CloseOnCompletion
foreach ($scenario in @('R10','R11Sky','R11Open','R12Inlet','R12Outlet','R12Zero')) {
    .\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixture -Solver $solver -Scenario $scenario -MatrixTrace -Measure 40 -CloseOnCompletion
}
```

| Scenario | Required observation |
|---|---|
| R09 | Both floor grilles closed, no sky path, zero grille flow, all solves use Legacy dispatch despite the experimental switch. |
| R10 | One ducted sealed room eligible; the connected unducted A/B lobes and corridor are excluded. Record the same frozen-stencil residual by region for both solvers. |
| R11Sky | Replace the exterior floor grille with a constructed-roof cowl; close its room grille but keep its sky terminal active. Interior grille remains open and eligible. |
| R11Open | Same sky terminal; remove one exterior wall segment to open the duct room to the map-edge-connected component. No eligible closed duct group. |
| R12Inlet | Native manufactured pressure nozzle from a spread inlet footprint overlapping the duct port to exterior; exclude the touched component. |
| R12Outlet | Native manufactured pressure nozzle from exterior to duct port; exclude the touched component. |
| R12Zero | Same spread inlet as R12Inlet with requested rate zero; exclusion still required. |

R12 injects a native pressure-only nozzle after ordinary jet preparation. It
exercises actual pressure-edge iteration and footprint exclusion, not real jet
building registration, power, transport, pinned-room logic or mass balance.
R10–R12 log final region residuals on the frozen stencil, excluding nozzle
pressure terms; R12 residuals are therefore **partial**, not convergence gates.
`thermo.csv` reports mean temperature and a dry ideal-gas mass proxy
(sum of cell volume times absolute pressure divided by 287.05 and Kelvin).
This is not an actual inventory of gas species or conservation accounting.
`scenario.csv` records synchronized prepared topology and final sky standard
flow (the solve-end trace records prepared sky activity, not stale SkyQ).
The independent verifier checks scenario identity, row coverage, expected
openings, basis/skip reason, nozzle footprints/rate, final coupled recording
and finite region diagnostics. No physical or performance pass is implied.
R11Open/R12 deliberately expect skipped coarse corrections; a skipped outcome
is not a numerical error in these cases. Do not compare timings from traced runs.

## Phase 3.5-B03b bounded candidate regression

See the [current B03b record](../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/42-b03b-regression-isolation.md)
for the exact scope, identity gates and historical checkpoint. `run_b03b_baseline.py`
collects disposable fixture-C projection, rollback and one-cycle transport
trials; the `inspect_b03b_*` scripts validate the recorded evidence independently.
Legacy remains production default. Do not use these fixture-only opt-ins on a
normal save. The detached manufactured Native probe is retired; its inspector
and synthetic controls are historical offline tools, not a runnable Native mode.
The `B03B_MANUFACTURED` protocol field is reserved and explicitly set to zero.

### Historical B03b commands (bounded closure)

Use the [B04 handoff](../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/45-b04-handoff.md)
for the exact fixture identity, build checks, managed/Python suites and modes.
The collector requires the checked-out branch
`feat/phase35-a-atmospheric-correction`, not `develop`, a B04 branch,
or detached HEAD, even when source blobs match. The exporter-only
pin amendment is documented in [EXPORT.md](EXPORT.md).
Other pin or branch changes require an explicit verification protocol.
Do not run on an ordinary save.
All six post-cleanup Native arms passed; historical archive readers are retained.

## Phase 3.5-B04 scoped acceptance (0018)

See [B04 closure and B05 entry](../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md)
and [0017 evidence identities and replay commands](../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/58-b04d-sor-acceptance-and-handoff.md).
The B04 Native adapter is fixture-bound and SOR24-only. RhsOnly is a diagnostic
carrier, not the actual numerical method; do not pass its historical v1/v2
flags to an arbitrary map or reuse them for R11/R12. R09 Legacy is historical
0010a evidence; B04 active reference and rollback readers are retained in
`inspect_b04_candidate.py`, `audit_b04d_reference.py`, `check_b04_rollback.py`.
Powered weighted qualification is owner-deferred; B05/B06 use separate
explicit protocols. Keep old B03b collector pins unchanged.

## Historical Phase 3.5-B06 maintenance

Use the [current handoff](../../dev-docs/plan/phase3.5-compatible-deflation/01-progress-and-handoff.md)
and [gate/layout review](../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/81-b06-repository-audit-and-evidence-layout.md).
`RhsOnly` remains an explicit isolated carrier, not production selection.
Retain B05/B06 independent readers and historical schemas. B06 actual
coefficient projection, R10 and vent aggregation, temporal compatibility and
manufactured group-cap rollback have bounded evidence; high pressure and long
fan are OPEN/HOLD. `test_phase35_b_layout.py` checks evidence partial ownership;
actual RW17 build and layout smoke are separate from source-linked tests.

## Phase 3.5-A/C retained regression entry points

See [A maintenance handoff](../../dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/23-a-handoff.md)
and [C maintenance handoff](../../dev-docs/plan/phase3.5-compatible-deflation/phase-c-base-coupling/30-c-handoff.md).
The frozen partials are under Regression/PhaseA and the guarded fixed Native
adapter under Regression/PhaseC; existing launcher flags, schema readers and
source-linked numerical core paths remain unchanged. Use the exact original
revision for historical archive reproduction; a layout smoke check is not a
rerun of the original full matrix. `test_phase35_ac_layout.py` checks the
relocated file ownership, source-linked paths and B03b collector pin.
All six 0046 Native layout smoke arms passed; the A/C integration audit
records the evidence and the CoupledPressure harness-only fix.

### B07a bounded R10 timing (diagnostic only)

See `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/83-b07a-performance-and-cadence-attribution.md`. `-B07Timing Summary` records pressure setup/dispatch/finish for the exact C-v1 R10 40-cycle protocol. `Detailed` is affine-only and adds sequential spans and nested epoch timing. Existing evidence and numerical gates remain active. `b07-timing.csv` at the isolated root is separate from physical evidence. PR4 Review-0009 writes v2 timing/core/evaluation headers with the same capture GUID, bound to `result/run.json` (`b07TimingCaptureId`). The reader still supports historical v1 headers, explicitly `HISTORICAL_UNBOUND`; mixed v1/v2 or mismatched capture identity is rejected. Never interpret timings as physical acceptance or retroactive archive authentication.

## B07c-0005 review / B07b-0001 (2026-12-09)

B07b historical cadence screen: `inspect_b07_cadence.py --baseline <B07a-0001a ZIP> --candidate <B07c-0005 ZIP> --output <JSON>`. Read-only full manifest, R10 run/fixture/DLL identity, complete aligned trajectory/thermo/flow/scenario rows and actual before/after samples at game ticks 120/240/260. No interpolation, mass-conservation or matched-gate claim. See [84](../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/84-b07b-matched-physical-comparison.md).

### B07b PreTickV1 pacing pilot
Opt-in `-B07bPacing` only for pinned C v1 R10/SOR24/40, timing Off, exact existing control/candidate flags. Existing replay tick prefix withholds next tick while local/gas tasks are live; never consumes handles or blocks on workers. `result/b07b-ticks.csv` and `b07b-cycles.csv` validated by `inspect_b07b_pacing.py`. Clock match only, not full source or gas ledger. See dev-docs Phase B 85.

**B07b-0004 review / 0005 next:** 0004 source pins, matched-observation replay, four managed suites, 787 Python tests (2 skip) and identical RW17 assembly PASS; zero Native runs. [87 — SelectedV1 accounting](../../dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/87-b07b-selected-accounting.md) defines a separate opt-in on PreTickV1, three paced R10 arms x40, NOT RUN. Selected source/transport evidence only; wall accepted flux and full exogenous/physical ledger remain OPEN, no physical HOLD release, no Phase 4 entry or commit.
