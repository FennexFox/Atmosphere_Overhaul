# Commit 03 — R09–R12 advanced C scenarios

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

Status: matched 14-run runtime evidence review completed; physical follow-ups remain open.
See Tests/RuntimeRegression/README.md for commands and scope. Reuse prepared C
v1; advanced edits are applied only to the isolated replay. R09 numerical
dispatch control can also use a separate Summary/Detailed window. R10 compares
per-region frozen-stencil residuals and dry ideal-gas proxies without claiming
conservation. R11 checks an active sky terminal with an eligible sealed room
and then a map-edge-connected open room. R12 checks inlet footprint, outlet
and zero-request exclusions using manufactured native pressure edges; real
building jet/transport integration remains a separate validation gate.

No solver numerical algorithm is changed. Diagnostics include nozzle count,
requested/achieved rate, inlet/outlet components, footprint cells and their
components, final region residuals and prepared sky activity. Final sky flow
is measured after synchronization, not before duct finalization. For R12,
region residuals omit the nozzle response and cannot be interpreted as full
cell equation residuals. Keep R05 transient and nonducted pressure drift
open for Phase 3.5; R13/R14 and long/repeated validation are still pending.

Before committing: compile both C# harnesses, build/deploy on RimWorld 1.7,
run the seven scenarios in both modes and review `scenario.csv`,
`thermo.csv`, `trajectory.csv`, `flows.csv`, `matrix-trace.json` (except R09),
`evidence.json`, `run.json`, and launcher manifest. Preserve any failure
report. Python and synthetic reference tests are not substitutes for runtime.

R11Sky first replay: 119 Accepted, one no_projected_residual_decrease
rejection; unique unchanged trace at solve 24 / sweep 16, L2 3.21e-10.
The native 1e-10 solver tolerance is unchanged. Advanced validation now
requires every traced outcome to match summary counts and retained samples.
A rejection is acceptable only for the no-decrease reason below the existing
1e-6 diagnostic floor with identical before/after trace state. Other rejects,
unexpected skips, missing outcome evidence and errors still fail. Rebuild and
repeat numerical scenarios with the new trace fields; earlier traces remain
archival evidence, not silently upgraded. R10/R11Sky nonducted oscillation
and dry ideal-gas proxy drift remain Phase 3.5 investigation items.

## Runtime closure — 2026-12-06

Matched 7 CoupledCoarse and 7 Legacy runs, fixture C v1, RimWorld 1.7.5028
rev893, zero warmup, 40 measured solves, 24 sweeps, six-tick interval.
All manifests have the same base-save SHA256, assembly SHA256, dirty-status
listing and base revision `f7a85a452f8ff70a1a8c7b93448a6b5c471651a1`.
Assembly MVID: `50bb3461-d051-4358-a521-e67efaec853a`.
Evidence archives: `isolated-regression(20261206-054908).zip` (CoupledCoarse)
and `isolated-regression(20261206-055544).zip` (Legacy). The review is based
on original JSON/CSV; the full validator suite and C# test harness commands
were not independently rerun during this review.

All 14 windows completed; 560 solves, 13,440 sweeps and 1,440 recorded
matrix corrections (R09 has no trace). No matrix trace errors. CoupledCoarse
R09 dispatched PackedSor with zero flow; Legacy R09–R11 dispatched PackedSor
and R12 dispatched Sor. R10 had 120 accepted corrections; R11Sky had 118
accepted and two unchanged no-decrease rejections (solve 24/sweep 16 and
31/24, below the diagnostic floor). R11Open and R12 each skipped all 120
corrections as designed. R10/R11Sky showed zero projected-residual
amplification above the trace noise floor in both modes.

| Scenario | Peak recorded standard flow L / C (m3/s) | Final duct-room mean gauge L / C (Pa) | Nonducted dry mass proxy change L / C (kg) |
| --- | ---: | ---: | ---: |
| R09 | 0 / 0 | -71.352 / -64.865 | 0.0369 / 0.0360 |
| R10 | 1.503 / 1.501 | 0.523 / 0.448 | 0.0369 / 2.7778 |
| R11Sky | 1.341 / 1.340 | -3.291 / -3.328 | 0.0360 / 2.7593 |
| R11Open | 0.885 / 4.535 | 2.358 / 2.417 | 0.0360 / 2.8336 |
| R12Inlet | 1.512 / 12.955 | -22.691 / 2.646 | 0.0382 / 2.7593 |
| R12Outlet | 1.494 / 12.969 | 23.256 / 1.888 | 0.0374 / 2.9080 |
| R12Zero | 1.503 / 12.970 | 0.529 / 4.098 | 0.0374 / 2.7964 |

L = Legacy; C = CoupledCoarse. Mass proxy summed A, B and corridor,
initially 1598.401 kg, not a measurement of actual transported gas mass.
The six active-duct C runs have about 0.173–0.182% proxy growth versus
0.00225–0.00239% for L. Maximum nonducted wind is 6.936 m/s versus
0.577 m/s. At solve 40 in R10, RMS residuals for A/B/corridor are
0.020877/0.019198/0.004476 (C), versus 2.461e-5/4.724e-5/3.337e-6 (L).
The duct-room RMS is 9.952e-8 (C) versus 1.749e-3 (L). R12 regional
residuals omit nozzle response and are not full cell-equation residuals.

### Open Phase 3.5 investigations

- Isolate missing legacy enclosure/region correction and iterative choke
  updates in the common coupled iteration path. The nonducted regression
  persists with the unpacked Legacy R12 control and with zero applied
  coarse corrections, so neither packed dispatch nor the applied coarse
  shift alone explains it. Preserve duct-coupled stability while restoring
  nonducted convergence; measure actual mass and energy balances.
- Investigate excluded-basis fallback: C first-cycle peak flow is 4.535
  m3/s for R11Open and about 13 m3/s for R12, versus Legacy peaks of 0.885
  and about 1.5. R12Zero retains elevated final flow (0.740 vs 0.0745),
  so the discrepancy is not solely a first-cycle transient or nonzero
  nozzle forcing. Compare exact/lagged flow convergence, eligibility,
  fixed-sweep residuals and safe fallback strategies. Do not enable
  overlapping nozzle correction without validating its operator.
- Preserve R05 transient investigation and real nozzle-building transport
  verification; no claim of physical conservation or unconditional stability.
- Runs differ in game-tick end boundaries despite equal solve counts;
  repeated matched and longer windows remain necessary. R13/R14 pending.

Commit 03 closes the advanced regression instrumentation and scenario
coverage, not these numerical/physical defects. No solver change is needed
for this documentation closure. Confirm local test-suite results before
committing.
