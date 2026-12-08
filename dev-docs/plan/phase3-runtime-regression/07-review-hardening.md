# Phase 3 — PR #2 evidence hardening

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

Base reviewed: `35e8c3bf3daac380177cad4d0630a01cc8395470`.
Status: candidate changes; native build, Windows export verification and
fresh game replays remain required. Do not resolve review findings merely
because a patch is available. No pressure equation, default, or tuning change.

## Changes and scope

- Initial automatic arming requires a successfully written `armed` milestone
  before ownership is committed. Subsequent progress logging stays best effort.
  A bootstrap failure pauses gameplay, clears state and attempts error export;
  a wholly unwritable output directory can still prevent the error file, so
  the isolated Player.log/launcher timeout remains necessary evidence.
- Collect completed temporal tasks before replacement, retain fault evidence,
  and do not launch a new regression task while an old handle is unconsumed.
  Stop run-owned capture before fallible evidence export.
- Rebuild native wall-leak pairs after fixture mask initialization, on door
  transitions and on scheduled ordinary vent transitions. This changes the
  fixture's simulation inputs, not the solver equations. Do not silently mix
  trajectories or performance data from before and after this fix.
- Common matrix envelope checks include capture errors, MVID, and the actual
  measurement window when available. Fixed coupled schedules require all
  corrections up to the declared capture cap. Advanced runs require fixed
  sweep counts and both final flow vectors. The legacy/adaptive schedule is
  not forced into the experimental eight-sweep cadence.
- R09 numerical runs require a fixture even if the requested mode is
  CoupledCoarse; R14 stiffness checks require connected ports; Jacobi checks
  reject failed capture. R13 requires a publication after each observable
  contiguous fine-step batch and requires the merge clock to match the steps
  already reached. V1 has no explicit batch ID: deletion of an intermediate
  publication between otherwise contiguous steps can be indistinguishable
  from one larger batch. Stronger completeness would require a producer batch
  identity or expected batch boundary in a future schema. Do not claim it now.
- The exporter enumerates actual log directories, rejects case-folded archive
  member collisions, and uses atomic no-replace hard-link publication of a
  completed sibling ZIP. Unsupported filesystems fail closed; no overwrite
  or partial-copy fallback. Windows/NTFS verification remains necessary.

## Gate 1 — local tests and build

From the repository root, after applying all four review patches in order:

```powershell
python -m unittest discover -s Tests/RuntimeRegression -v
if ($LASTEXITCODE -ne 0) { throw 'Python tests failed' }
dotnet run --project Tests/RuntimeRegression/RuntimeRegression.Tests.csproj -c Release
if ($LASTEXITCODE -ne 0) { throw 'Runtime harness tests failed' }
dotnet run --project Tests/CoupledPressure/CoupledPressure.Tests.csproj -c Release
if ($LASTEXITCODE -ne 0) { throw 'Coupled pressure tests failed' }
git diff --cached --check
```

Run the existing 51 model-documentation checks as a separate suite (NumPy
required). Commit the reviewed source, then rebuild and deploy using the
existing `AO_DevTools/BuildAndDeploy.ps1` workflow; confirm manifest HEAD,
assembly MVID/hash and game version. Never stage build products via `git add .`.

Additional native failure-path checks in disposable isolated replays:

| Case | Required observation |
| --- | --- |
| Initial arm progress write failure | no successful ownership or Normal-speed start; paused, bootstrap failure in file or isolated log |
| Fine task completes/faults between scheduler checks | old handle consumed, failure recorded and window invalidated; no replacement loses exception |
| Observation/progress/export I/O failure | capture stopped, owner cleared, no later ordinary solve continues run-owned diagnostics; no false completed run |
| Fixture reload before first solve | non-null wall-leak table built from current masks; verify relevant wall/door pairs rather than assuming a nonzero total |
| Open/close door or vent | table rebuilt from refreshed masks before subsequent solve; blocked/open endpoints reflect actual geometry |

The race and failure cases require a controlled native test seam or fault
injection; these Python tests do not execute the game scheduler. Use only a
disposable instance and do not simulate a PASS by clearing a fault flag.

## Gate 2 — historical evidence

Run hardened `inspect_run.py --expect-launcher ... --expect-mvid ...` on each
retained completed run with its original launcher, and the independent matrix
inspector where applicable. Re-run the performance summary using the original
ZIP and batch metadata. Retain original failures, unavailable evidence and
build IDs. Offline consistency cannot prove that native wall leakage or a
lost task was correctly handled in the old executable. Keep the old reports
as historical results; do not overwrite them with new verdicts.

## Gate 3 — targeted matched replays

Use the already prepared B v4 and C v1 roots (`$fixtureB` and `$fixture` in
local commands below), identical pressure seeds, and the rebuilt binary.
Start with bounded 10–20 cycle smoke cases; retain aborted clients/evidence
and close the client before any other run. Do not automatically proceed after
an unexpected failure. R14-C escalation is prohibited pending stability guards.

```powershell
# C v1: active/nonducted and inactive dispatch controls
foreach ($solver in @('Legacy','CoupledCoarse')) {
    foreach ($scenario in @('R09','R10')) {
        .\Tests\RuntimeRegression\RunRegression.ps1 `
            -FixtureBase $fixture -Solver $solver -Scenario $scenario `
            -MatrixTrace:($scenario -eq 'R10') -Measure 10 -CloseOnCompletion
        if ($LASTEXITCODE -ne 0) { throw 'C replay failed; preserve evidence' }
    }
}
# Explicit R13 compatibility probes; the preceding runs are unflagged controls.
foreach ($solver in @('Legacy','CoupledCoarse')) {
    foreach ($scenario in @('R09','R10')) {
        .\Tests\RuntimeRegression\RunRegression.ps1 `
            -FixtureBase $fixture -Solver $solver -Scenario $scenario `
            -TemporalProbe -MatrixTrace:($scenario -eq 'R10') `
            -Profile Off -Warmup 0 -Measure 10 -CloseOnCompletion
        if ($LASTEXITCODE -ne 0) { throw 'R13 replay failed; preserve evidence' }
    }
}
```

B v4: first smoke a 20-cycle normal replay. Repeat the original R05 door
schedule (`0:0,10:1,30:0`, fan `0:100`, 40 cycles, MatrixTrace), and the
ordinary vent schedule (`0:0,10:1,30:0`) separately. Match Legacy and
CoupledCoarse; capture and preserve both outcomes. The known Legacy duct
instability can abort: this is a reproducer, not a new expected PASS. Reuse
R09/R10 and R13 40-cycle comparison windows only after the shorter runs
are reviewed. Record ambient state and actual elapsed simulation ticks.

Review whether wall-leak changes alter the matched performance comparison;
if so repeat the baseline with the hardened harness before using it for
Phase 3.5-A. Static model documentation and independent manufactured tests
are not evidence of native solver validation. Do not merge before the
review fixes and relevant runtime gates have been assessed.
