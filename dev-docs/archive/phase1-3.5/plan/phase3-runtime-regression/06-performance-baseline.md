# Phase 3 — Matched performance baseline (Commit 06)

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

Status: proposed measurement tooling; native profiling results NOT RUN in this
increment. This is not a change to the pressure algorithm or default mode.
Complete and commit the R13 documentation before rebuilding the reference DLL.
Keep the R14-C stiffness failure and R10 nonselected-region convergence issue
open for Phase 3.5; do not infer numerical accuracy from this timing baseline.

## Workload and design

Reuse the same prepared C v1 root and hash, with the 35-cell sealed duct room
and the independent lobes/corridor. Use `Default` for active passive ducts:
`R10` is deliberately limited to numerical MatrixTrace windows in the existing
launcher; `Default` has the matching C geometry without that diagnostic.
Use `R09` for closed grilles/inactive duct coupling on the same geometry.
R09 does not accept the RhsOnly selector. Fan-equipped B/B2 profiles and
TemporalProbe/Global subcycling timing are out of scope for this baseline.

Before timing, run three 500-cycle `Profile Off` pilot replays on active C
(Legacy, RhsOnly, CoupledCoarse). This is a *separate* numerical window, not
a warm-up for a later run. The pilot exercises existing physical abort guards
and per-cycle observations; stop on a failed validator or unsafe response.
Even a passing pilot does not prove that asynchronous timing runs will be
stable. Review the pilot's actual trajectories and supervise timing runs.
Timing windows omit per-cycle trajectory capture/physical guards; do not
declare physical PASS from timing evidence.

| Profile | Scenario | Solver | Warm-up | Measured | Repeats |
| --- | --- | --- | ---: | ---: | ---: |
| Summary | Default | Legacy | 100 | 400 | 3 |
| Summary | Default | RhsOnly | 100 | 400 | 3 |
| Summary | Default | CoupledCoarse | 100 | 400 | 3 |
| Summary | R09 | Legacy | 100 | 400 | 3 |
| Summary | R09 | CoupledCoarse | 100 | 400 | 3 |
| Detailed | Default | Legacy | 100 | 400 | 2 |
| Detailed | Default | RhsOnly | 100 | 400 | 2 |
| Detailed | Default | CoupledCoarse | 100 | 400 | 2 |

Total: 15 Summary sessions and 6 Detailed sessions (21 timing sessions);
three additional numerical pilot runs. Initial duct and lobe differences:
200 Pa. No MatrixTrace, temporal probe, Jacobi/stiffness override or
legacy residual diagnostics in timing windows. No setting changes between
runs. Actual solver settings and sweeps are reported, not assumed. Do not
force Legacy into a slower path simply to match the experimental solver.

A fresh client and identical prepared save are used for each case.
`RunPerformanceBaseline.ps1` rotates cases across repeat blocks, and reverses
the Detailed order in block two. This limits order effects, but is not
randomization, thermal stabilization or a frozen world simulation.
Summary is the primary baseline; Detailed has more instrumentation and is
only a stage-cost diagnostic. Never pool the two modes. No-duct dispatch
cost is measured via R09; closed grilles are not literally a map with no
duct buildings. The C fixture is not a representative production colony.
The RhsOnly comparison isolates differences between experimental paths,
not a strict additive causal attribution to a single function.

## Reproduction (Windows, repository root)

Run the existing C# and Python tests and deploy a single Release build from
the committed R13 reference. Run the new Python tests as part of
`python -m unittest discover -s Tests/RuntimeRegression`.
Ensure the deployed assembly matches the build manifest and HEAD.
Use one physical machine, matching power plan, background CPU/GPU load,
window/focus/minimization state and game speed. Close other RimWorld clients.
Do not edit tuning, fixtures or source, rebuild or swap assemblies during
a measurement batch. If the checkout contains generated `obj` changes,
inspect them rather than staging them into a source commit.

```powershell
# $fixture is the original prepared C root used by R09-R13, NOT a run root.
.\Tests\RuntimeRegression\RunPerformanceBaseline.ps1 -FixtureBase $fixture -Stage Pilot
# Review pilot trajectories/validator results first; only then run:
.\Tests\RuntimeRegression\RunPerformanceBaseline.ps1 -FixtureBase $fixture -Stage All
```

`-Stage Summary` and `-Stage Detailed` permit separate measurement batches
on the same build and save. Keep machine and settings matched; pass both
export ZIPs to the summarizer. Optional GameDir, GameExe, BuildManifest and
TimeoutSeconds are forwarded to RunRegression.ps1. The runner leaves all
native validation to the existing launcher and stops on its first failure.
It never closes a failed client or deletes evidence. The batch sidecar
`*.batch.json` records plan, attempts, exact run IDs, optional CPU/OS/RAM/power
plan, and completion state. It is separate from the byte-preserving
`ExportRegression.ps1` ZIP. The runner exports exact newly created run IDs
with `-AllRuns -IncludeTrackedDiff`, not all recent sessions. Avoid concurrent
regression launchers. If a run failed or a directory is ambiguous, review
the sidecar, then after closing the test client export the listed IDs:

```powershell
$b = Get-Content '<batch.json path>' -Raw | ConvertFrom-Json
$ids = @($b.attempts | ForEach-Object { $_.runIds } | Where-Object { $_ })
.\Tests\RuntimeRegression\ExportRegression.ps1 -RunIds $ids -AllRuns -IncludeIncomplete -IncludePlayerLog -IncludeTrackedDiff
```

Do not delete failed attempts or silently replace slow repeats. Retain abort
evidence and identify any subsequent retry as a separate batch.
If a pilot fails, examine the data before authorizing timing on that workload.

## Independent aggregation

```powershell
python Tests/RuntimeRegression/summarize_performance.py '<All ZIP>' --output '<new report.json>'
# Or pass Summary and Detailed ZIPs together, without the pilot:
python Tests/RuntimeRegression/summarize_performance.py '<Summary ZIP>' '<Detailed ZIP>' --output '<new report.json>'
```

The tool verifies archive membership and file hashes, run/launcher/manifest
identity, profile mode, fixture and replay confirmation, exact measurement
counts, actual dispatch, coarse outcomes, sweep budget and event metrics.
It refuses to pool different assembly/save/revision/game/context settings
and duplicate run IDs. For a stopped or separate partial batch, use
`--allow-partial` explicitly; an incomplete plan cannot become a complete
baseline. A failed timing window is not eligible for aggregation. Report
any exclusions and re-run decisions explicitly; do not discard aborts.
Non-timing windows are integrity checked but not used in statistics.

For each group report every run's metrics, median/mean/range/sample stdev
across sessions, and relative cost against matched Legacy and RhsOnly
groups. Quantify repeat-to-repeat noise; two or three repeats are not
a significance test. The profiler stores 512 timing samples per event.
For 400 global steps/solves, those events should cover the entire window;
frequent Detailed child events may only retain the latest 512 samples.
A median of run P95 values is *not* the pooled P95 across all solves.
No synthetic session pooling or interpolation of missing scopes.

Primary measures (Summary): localSimulationStep and solveCompressible
inclusive ms, mean/median/P95/P99/max per invocation; run-level medians
and dispersion. Report session wall time per measured cycle separately
(it includes scheduler/game activity). Report actual elapsed game ticks;
equal cycle count does not imply equal physical time. Record actual paths
and sweep counts, correction outcomes and contextual workload variation.
No strict percentage acceptance threshold is prescribed: this is the
pre-Phase-3.5 reference, not a performance optimization or release gate.

Allocation metrics: process-wide managed allocated bytes per cycle and
GC collection deltas; current-thread inclusive allocated bytes per cycle
for top scopes. Process-wide includes concurrent unrelated activity and
profiler overhead; it is not solver-specific or retained heap growth.
Current-thread scope allocation excludes other workers. Detailed scopes
also report inclusive/exclusive ms per measured cycle with observed event
coverage. Never sum inclusive nested scopes; overlapping scopes and
parallel workers cannot be interpreted as serial shares of total wall time.

## Follow-up and closure

After real runtime results are available, record exact source/build/save
identity, hardware and observed settings, table of matched results and
limits, and attach the evidence/report reference. Review unexpected
dispatch, coarse rejects, high repeat variability, and workload changes.
Close Phase 3 with per-scenario PASS/FAIL/NOT RUN/BLOCKED and a separate
Phase 3.5 issue list. Do not treat the stiff-port failure, existing
nonselected-region convergence issue, untested global subcycling or
unmeasured full conservation as resolved by a timing PASS.
