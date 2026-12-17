# Phase 3.5-A — E1b restricted coupled capture

Status: instrumentation candidate, not native validated. Base E1a tested
revision `e0ba60dfa1da35fc0267fb9835763c4fde42b008`. No candidate atmospheric
correction or default change in this increment.

## Scope

The original E1a flag and sidecar retain their meanings. `-FrozenCoupled`
requires `-FrozenPressure`, one prepared C Default cycle, CoupledCoarse,
Profile Off, zero warmup, original 12x12/9x1 geometry, no other probes.
The existing isolated sidecar describes 297 cells (A/B/corridor).
The new `result/frozen-coupled.json` sidecar
`ao.frozen-pressure-coupled-restricted.v1` adds the 35-cell duct room,
the two actual ordered port cells, F0, Y, pressure/flow scales, native
port pressure, exact/working/recorded flows and recorded pressures.
Before/after every coupled correction and initial/final snapshots record
actual base row inputs, full cell pressure and partition metadata for
both supports. The before hook receives the actual native coarse system
and residual from the correction assembly, not a second reconstructed
native basis. The after hook observes the returned outcome after any
rollback. Neither hook writes pressure, flow, topology, or source arrays.
A diagnostic exception stops capture and leaves an invalid evidence
record. No diagnostic I/O on the worker. Existing capture stop and
run-owned export order is reused. The request is in the launcher, run
manifest and exporter dedup key. Prior E1a archives remain valid.

The external grille belongs to the large exterior component. **It is
not solved in this reference.** Capture its actual pressure at each
stage. The two atmospheric supports must each be complete, connected,
roofed interior enclosures with zero crossing physical/effective faces,
uniform positive alpha, no sky/nozzle, complete aggregates and only
one duct-room port. The exterior port pressure is allowed to change
between sweeps, but not within a coarse correction. The test does not
claim independence from the exterior duct response. All other unknowns
remain uncaptured; no whole-map or full B reference claim. No broad
eligibility algorithm or source-linked support implementation beyond
the existing row capture is introduced here.

For the duct room, let S_D scatter ports in that support, and let p_ext
contain observed external port pressure (zero for internal ports). Use

    B_D = A_D + S_D Y S_D^T
    g_D = b_D - S_D (F0 + Y p_ext)
    r_D = g_D - B_D p_D

Evaluate conditional float64 reference per snapshot. For nonducted
support A_I and b_I remain independent. Verify the actual native group
is the complete duct room, native C = Z^T B_D Z, native projected
residual and applied float32 shift, accepted/rejected outcome, energy
change, recorded pressure/flow at final refresh. Require unchanged
isolated pressure bit pattern and external port pressure across each
duct correction. Distinguish exact affine, working lagged and recorded
flow; do not infer transport volume or physical conservation. Check the
frozen row inputs and prepared response on each captured stage. The
snapshot comparison cannot prove that coefficients never transiently
changed between captured stages. Nominal Default CoupledCoarse has no
iterative choke updates. A rejected/error/skip outcome fails this
nominal baseline gate; do not relax thresholds to pass it.

The capture is capped at 512 cells, 18 snapshots, 800,000 UTF-8 bytes
per snapshot and 16 MiB for the new sidecar. Default 24 sweeps yield
8 snapshots (initial, 8/16/24 before+after, final). Nozzle, sky, dynamic
topology, R14-C and full-map spectral analysis remain out of scope.
A comparison of initial and final conditional duct error is not a
same-RHS convergence test when the external pressure has changed.

## Verification

From repository root on the E1a branch after applying the patch:

```powershell
python -m unittest discover -s Tests/RuntimeRegression -v
dotnet run --project Tests/FrozenPressure/FrozenPressure.Tests.csproj -c Release
dotnet run --project Tests/RuntimeRegression/RuntimeRegression.Tests.csproj -c Release
dotnet run --project Tests/CoupledPressure/CoupledPressure.Tests.csproj -c Release
```

The source-linked CoupledPressure harness stubs the new observation
hooks (capture off), as for MatrixTrace; it is not a test of live capture.
Manufactured Python tests check the independent validator and mutations.
Commit before build/deploy. The ordinary launcher invokes both
isolated and coupled validators when requested.

```powershell
$since = Get-Date
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureC -Solver CoupledCoarse -FrozenPressure -FrozenCoupled -Measure 1 -CloseOnCompletion
```

Stop on failure and preserve all evidence; do not repeat blindly.

```powershell
.\Tests\RuntimeRegression\ExportRegression.ps1 -Since $since -AllRuns -IncludeIncomplete -IncludePlayerLog
```

Offline: `python Tests/RuntimeRegression/inspect_frozen_coupled.py $runRoot`.
Use the preceding E1a run as the baseline comparison; initial support
inputs must be compared, not assumed to match. Inspect stage coverage,
coarse outcome, conditional residual/energy, isolated pressure and
final exact/recorded flow before any A implementation. The standalone
restricted reference does not satisfy all frozen-system and thermal
budget gates of chapter 13. Additional source-linked support and
actual rounded correction application tests are still required for the
candidate. No default switch or pressure algorithm modification.
