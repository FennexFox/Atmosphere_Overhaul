# B03b — native sweep and choke observation (before candidate arming)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: instrumentation prepared, Python synthetic checks 11/11 PASS and
existing baseline synthetic checks 7/7 PASS in review; RW17 compile and
instrumented Native execution NOT RUN. Prior B03b compile and four baseline
observations retain their dispositions. No candidate authorization, new
physical bounds, B04 entry, C reopening or default solver change.

## Scope and execution contract

Apply 0006 through 0009 before this increment. The branch base remains
`29632fd7a93382f42420e8267a0ded770829ab80` (dirty source allowed; no automatic
commit). Repeat the four nominal controls of [09](09-b03b-baseline-observations.md)
with the same prepared C save SHA256
`66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`,
RimWorld `1.7.5028 rev893`, 200 Pa/200 Pa, one measured cycle, no warmup,
no active fan/nozzle/duct-sky, no topology change, divisor 1. Existing
Legacy PackedSor24 and Jacobi23, CoupledCoarse Sor24 and Jacobi23; fixed
sweeps only. Retain matrix trace and ordinary validators. No dynamic or
guarded candidate switches. Do not use a substitute fixture or game version
without a separate matched baseline protocol.

`B03bObserve` is an explicit launcher switch, false otherwise. The C#
observer is attached only to the single measurement-owned MatrixTrace solve;
ordinary solve calls return without allocations or file export. The actual
Legacy UpdateChoke call sites are wrapped, preserving invocation order,
return value and the packed repack condition. Existing CoupledCoarse has
no iterative UpdateChoke calls; do not add one to its actual solve. Capture
setup, after every completed local sweep including its duct action (before
choke/coarse), after each actual correction, final record and restored
terminal record. This is sampled whole-grid coverage, not every red/black,
coarse internal iteration or intermediate arithmetic operation. Preserve
23/24 sweeps, corrections at 8/16/final and Legacy choke calls at
4/8/12/16/20/final. Full-grid pressure maxima include boundary/solid cells.
The observation path is explicitly not a performance measurement.

## Evidence and independent checks

`result/b03b-observation.bin`, little-endian version 1 (magic 0x42303342).
Header binds MVID, run ID, mode, dimensions, sweep count, fixed stamps,
h/dt/toPa/k/ambient/discharge, duct scales, grille cell identity and affine
matrix, mask/roof/enclosure membership, holes, alpha/pn and base X/Z/beta.
All arrays are full represented binary32 except integer/boolean membership
and binary64 duct response/flows. The header and fixed arrays are checked
at update/terminal boundaries; no topology rebuild is requested by the
observer. File cap 128 MiB, grid cap 131072 cells. Each state includes actual
candidate stamp/list, holes, flags, represented faces/beta/RHS and all three
multipliers. For each update preserve pressure, velocity, temperature and
pre/post state; no report derived solely from the returned relative change.

After the actual final Record, run one **hypothetical** UpdateChoke using
its final pressure. A B-only checkpoint restores all choke fields/cache,
pressure buffers, Fs, recorded arrays/flag, sweep count and duct coarse flag
in `finally`, with bitwise and reference checks. Record the restored state
and sample again. No extra sweep, repack, flow record or transport is part
of the probe. It is an additional diagnostic call, not proof that the
accepted pressure satisfies a nonlinear fixed point. A rejection is an
isolated-run failure, not permission to resume the game. This probe tests
restore of the known mutation set, not arbitrary full-cycle rollback.

The independent Python parser reconstructs exact affine flows at all
sampled boundaries, verifies MatrixTrace port identity and values, checks
schedule and raw state continuity, and replays the scalar UpdateChoke
branch arithmetic from captured inputs with float32 rounding after each
operation. It reproduces actual candidate-reset behavior, including reset
without restoring represented face/beta/RHS. Report representation mismatch
counts before/after, rather than silently fixing a stale multiplier. Tests
include a manufactured stale-row reset, nonunit face/sky update and multiplier
recovery. Strict replay mismatches stop collection; do not loosen arithmetic
checks after a runtime failure without investigating native arithmetic.
Initial/final/hypothetical represented pressure-row residual is recomputed
with a rounded diagonal and binary64 evaluation, including exact duct flow;
not a bound on native packed arithmetic error or a transport ledger.

The wrapper preserves the original runtime archive, checks the full
manifest, compares before/after source snapshots and the actual staged
AO_DevTools core source identities from the build manifest's DLL path.
The copied source tree must remain available. This improves dirty-build
provenance but does not independently attest to all build inputs or DLL
bytes. Copy the build manifest before checking its fields, preserve failure
reasons, stop after the first failed arm or invalid observer record.
Observation status is OBSERVATIONS_COLLECTED, never candidate PASS. Default
output is Downloads; the archive includes raw observer files and per-arm
and combined derived metrics. The nominal save may have no nonunit choke
updates; if so, this is a no-op control and a separate controlled transition
fixture is still required. No physical acceptance limits are set here.

## Local execution

```powershell
python .\Tests\RuntimeRegression\test_b03b_baseline.py -v
python .\Tests\RuntimeRegression\test_b03b_observation.py -v
# Build and deploy the current accumulated source using AO_DevTools RW17.
python .\Tests\RuntimeRegression\run_b03b_baseline.py --fixture-base "$fixtureC" --observe-choke
```

Expect 7 and 11 unittest methods (the latter contains four wire subcases).
New C# code requires actual RW17 compilation; no SDK/PowerShell/game in the
review environment. Review the generated `AO-phase35-b03b-observation-*.zip`
using `inspect_b03b_observation.py` and compare the previous four baseline
observations before specifying separate intermediate safety, final regional,
residual and nonlinear drift criteria. Candidate Native remains NOT RUN.
