# Phase 3.5-A — standalone maintenance handoff

A is numerically investigated within bounded scopes, not globally accepted.
Read [disposition](21-a-consolidated-disposition.md), [technical summary](22-a-technical-summary.md),
[master plan](../00-master-plan.md) and [matrix](../02-regression-matrix.md).
Use [B04 closure / B05 entry](../phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md)
for current next work, and [historical B04 entry](../phase-b-dynamic-topology/45-b04-handoff.md)
for original Windows build/deploy provenance. No prior chat is required.

## Reproduction map (existing modes only)

Tests below are source-linked; runtime uses prepared isolated roots, never
an ordinary save. `RunRegression.ps1` and `inspect_run.py` own mode guards,
launcher identity and independent evidence checks. For historical archive
reproduction use the exact original revision/fixture/DLL identified by the
linked report; current-source smoke tests do not recreate old bytes.

```powershell
# Run from repository root (SDK 10; see B04 handoff for build/deploy).
foreach ($project in @('AtmosphericSupport','AtmosphericCorrection','FrozenPressure','CoupledPressure','RuntimeRegression')) {
    dotnet run --project "Tests/$project/$project.Tests.csproj" -c Release
    if ($LASTEXITCODE -ne 0) { throw "Managed failure: $project" }
}
python -B -m unittest discover -s Tests/RuntimeRegression -p 'test_*.py'
if ($LASTEXITCODE -ne 0) { throw 'RuntimeRegression Python failure' }
python -B -m unittest discover -s Tests/CoupledPressure -p 'test_*.py'
if ($LASTEXITCODE -ne 0) { throw 'CoupledPressure Python failure' }
# After verified RW17 build and deployment:
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureC -Solver CoupledCoarse -AtmosphericCorrection -MultiAggregate -MatrixTrace -Measure 1 -CloseOnCompletion
.\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureC -Solver CoupledCoarse -FrozenPressure -FrozenCoupled -AtmosphericCorrection -FrozenPostSmooth -FrozenTerminalProjection -Measure 1 -CloseOnCompletion
```

These last two are layout smoke tests, not a new matched matrix. Full 07c/07d
uses the exact 38-run matrix in [08](experiments/08-expanded-multi-aggregate-regression.md)
and [10](verification/10-multi-aggregate-runtime-verification.md); fixture A
or B may be needed for genuinely refined support. Full 08i/08j needs the eight
matched arms and two seeds in [19](experiments/19-frozen-terminal-projection-experiment.md).
`audit_native_terminal.py <export root>` checks all eight, not one smoke run.

Offline tools: `compare_atmospheric_roundoff.py`, `audit_roundoff_history.py`,
`audit_sor_arithmetic.py`, `audit_coarse_arithmetic.py`,
`audit_precision_candidates.py`, `audit_correction_schedule.py`,
`audit_schedule_holdout.py`, `audit_schedule_native.py`, `audit_post_smooth.py`,
`audit_terminal_projection.py`, `audit_terminal_guard_replay.py`,
`audit_native_terminal.py`. Use the argument form in each original experiment
or `--help`; distinguish counterfactual from actual Native execution.
`inspect_atmospheric_support.py`, `inspect_atmospheric_correction.py`,
`inspect_runtime_atmospheric.py`, `inspect_multi_aggregate.py`,
`inspect_multi_regression.py`, `inspect_frozen_pressure.py`,
`inspect_frozen_coupled.py` validate retained schemas. Keep archived failures.

## Next integration responsibilities

B04 now reuses A's strict classifier for disjoint constant joint indicators
in the bounded SOR24 adapter. This is not A integrated acceptance or general
MultiAggregate qualification. In B05/B06, capture current operator and complete
membership, then specify numerical/reference acceptance before a candidate run.
Do not inherit an A fixture's group IDs, a frozen geometry cap,
old serialized snapshots or a previous epoch residual as a live solve input.
Check inactive dispatch, open/sky/nozzle exclusions, rounded-store energy,
actual final flow/Record and disjoint correction ownership. Broad Legacy
non-regression, long refined runs, matched elapsed time/source histories and
physical accounting remain unresolved. No production default, precision,
cadence or performance policy change is authorized by this handoff.
