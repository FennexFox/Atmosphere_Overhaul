# Phase 3.5-A — E1a isolated native baseline instrumentation

Base: merged Phase 3 `fb0acc6e6fbb66e3e7de46031dbef7486896cf7d`.
Status: candidate instrumentation, Python manufactured checks only; native
build, source-linked C# test and game runs pending. The verification contract
names source-linked tests E1 and native frozen capture E2. This first increment
implements a narrow subset of both, before any atmospheric correction.

## Scope

Opt-in `-FrozenPressure` on a prepared C v1 Default numerical replay, one
cycle, zero warmup, no MatrixTrace, TemporalProbe, NativeProbe, Jacobi or
stiffness overrides. C Default is used so all three existing requested solver
modes are available with the same fixture geometry. The nonducted A/B/corridor
support is selected by the actual fixture cells, then checked against native
raw pre-vent faces and effective solve faces, not presumed isolated from a room
label. All grille cells are forbidden (including closed ones); no nozzles are
allowed anywhere for this first capture. Require one complete native enclosure
and complete aggregate memberships by native IDs and counts. No topology cache
is rebuilt solely by the capture. Missing/stale/unsupported data fails closed.
No pressure, flow, tuning, default, save or production iteration changes.

`result/frozen-pressure.json`, schema `ao.frozen-pressure-isolated.v1`, is a
separate restricted schema, not the full proposed `ao.frozen-pressure-system.v1`.
It binds to the original run ID, loaded assembly MVID, map, dimensions and
measurement window. The launcher and prepared replay descriptor supply the
revision, binary/save hashes and geometry; the existing exporter hashes the
sidecar in the manifest. One solve, at most 4096 cells, 64 ports and 16 MiB.
No worker I/O. Export after stopping the measurement-owned session. A capture
exception stops only the instrument, records a reason, and the independent
validator rejects the completed run as evidence. Byte cap failure prevents
normal export completion; do not relabel missing evidence as success.

Pre-vent face weights are exported; initial capture occurs after setup,
initial choke and duct preparation; final capture is after native solver
iterations/final flow recording, before final jet handling or pressure storage.
Rows carry raw masks, effective face weights, alpha/beta/pn/rhs, solver p,
stored gauge Pa, native enclosure/aggregate IDs and counts, external divergence
and temperature. `diag32` reconstructs the managed sweep float expression;
it is not a separately sampled packed/Burst denominator. The source-linked
helper is tested on actual arrays passed to it, not the full engine scheduler.
The checker requires identical non-pressure rows at both capture stages,
initial p=pn, the native gauge conversion, finite values, independent fixture
geometry, connected support, symmetry, SPD and reference backward error.
It solves A*p=b in float64 and reports residuals, signed regional and aggregate
sums, pressure error in Pa, energy error and condition number. It intentionally
has no baseline convergence-quality PASS threshold. Native float arithmetic
and the real-valued reference are distinct.

Not included: full-map/coupled B assembly, all-port F0/Y and exact flow samples,
actual per-correction captures, actual native partition list audit beyond IDs
and counts, per-sweep coefficient-version tracking, full stage/thermal ledgers,
or candidate correction. Equal initial/final coefficients do not prove that
no intermediate Legacy choke change occurred. Independent comparisons across
solver runs are only matched if the captured initial rows and reference
conventions actually agree; do not pool differing trajectories. No R14-C run.

## Local validation

```powershell
python -m unittest discover -s Tests/RuntimeRegression -v
dotnet run --project Tests/FrozenPressure/FrozenPressure.Tests.csproj -c Release
dotnet run --project Tests/RuntimeRegression/RuntimeRegression.Tests.csproj -c Release
dotnet run --project Tests/CoupledPressure/CoupledPressure.Tests.csproj -c Release
```

NumPy is required for the new reference checker. Commit only reviewed source
and rebuild/deploy with the existing AO_DevTools workflow. Confirm manifest
HEAD and DLL MVID/hash. First collect one CoupledCoarse capture and inspect it
before the other two modes. Do not retry or alter tuning automatically on failure.

```powershell
$since = Get-Date
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureC -Solver CoupledCoarse -FrozenPressure -Measure 1 -CloseOnCompletion
.\Tests\RuntimeRegression\ExportRegression.ps1 -Since $since -AllRuns -IncludeIncomplete -IncludePlayerLog
```

On successful capture, repeat individually with Legacy and RhsOnly, same
fixture/default settings, and export all three. Preserve failures. `inspect_run`
invokes the frozen checker when the launcher requests the sidecar, so the
existing launcher will not close on an invalid capture. The same checker can
be called directly: `python Tests/RuntimeRegression/inspect_frozen_pressure.py
<isolated-run-root>`. It prints reference metrics; the validator PASS applies
only to capture consistency and reference quality, not physical accuracy.

Next: inspect actual rows and conditioning, test the disabled path with a
normal isolated replay, add full coupled frozen capture and source-linked
operator/support tests as required by the design. E1/E2 are not closed by
this patch alone. No atmospheric correction implementation until the native
baseline and reference gates have been evaluated.
