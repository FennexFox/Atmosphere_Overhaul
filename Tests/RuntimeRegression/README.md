# Runtime regression harness — Phase 3 entry increment

**Development-only, not a game release.** Does not change default solver or
scribe new fields. The two initial generated fixtures are candidates for R01
and R10, not completed scenario tests. All other scenario gates remain open.
The Windows/RimWorld 1.7 path has been exercised on the developer machine.
See the [validation record](../../dev-docs/plan/phase3-runtime-regression/01-validation.md)
for build-specific evidence, outstanding checks and limits. RimWorld 1.6 is unverified.

## Local verification / first run (Windows, RimWorld 1.7)

From the Atmosphere_Overhaul repository root, with the game closed:

```powershell
dotnet run --project Tests/RuntimeRegression/RuntimeRegression.Tests.csproj -c Release
dotnet run --project Tests/CoupledPressure/CoupledPressure.Tests.csproj -c Release
python Tests/RuntimeRegression/test_inspect_run.py
python Tests/CoupledPressure/test_check_diagnostics.py
..\AO_DevTools\BuildAndDeploy.ps1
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
31-cell reproducer. C adds two separate 12x12 interior lobes joined by a
**one-cell-wide, nine-cell-long open corridor**, with no door; the three pieces
must be a single sealed atmospheric component, separate from the duct room.
A/B receive +100/-100 Pa by default (200 Pa total difference), corridor 0 Pa.
`-DuctPressurePa` sets the duct room gauge relative to ambient; the exterior
port cell is explicitly seeded at 0 Pa gauge, not held there throughout a run.
`-LobePressureDifferencePa` sets the total A-minus-B difference for C (each
lobe receives half with opposite sign). Both parameters are integer Pa in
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

This increment does not implement B/D, automatically actuated fan/grille/door
sequences, separate nozzle/temporal engines, full Legacy numerical diagnostics,
nonselected-region full equation residuals, or fixed-tuning override. Actual
pressure iterations/settings from the installed tuning are recorded; do not
assume the historical 24-sweep budget. Legacy is available for Summary/Detailed
controls, but may be unstable, so do not automate long Legacy runs until a safe
control has been checked. No automatic physical PASS threshold has been set.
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
- `result/evidence.json`: existing native diagnostic or profile schema.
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

During a regression window, a completed but not yet synchronized local task
(or patch task) prevents another launch. The ordinary scheduler is unchanged
outside the harness. This prevents the launch state machine from receiving
a new launch before it observes the previous completion.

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
