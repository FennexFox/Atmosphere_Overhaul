# B10-0058 — Passive R02 v1 Native replay

B2 completed the bounded two-room check. B remains on HOLD at the first raw working-flow guard. No three-room candidate trajectory exists. Neither run changes production eligibility, the Choke law or physical acceptance.

## Results

- **B2** reached 100 synchronized solves, 100 passive registry/graph pairs, and 100 drained collections. All 300 port-cycle exact, recorded and synchronized standard flows agreed. No pending gas. Peak absolute gauge was 200 Pa and maximum room-mean spread was 100 Pa including the seed. Final means were -1.74901 and -1.73691 Pa. Final inside / outside / insideA flows were -0.1008743 / +0.2026751 / -0.1018008 m³/s. Peak absolute flow was 2.11823 m³/s. These receipts establish recorded flow, not accepted nonzero species.
- At solves 1/20/40/100 the open ports were (96,9), (103,9) exterior and (96,19). Both duct groups exactly matched their separate 35-cell rooms. The joint basis also included a disjoint 163-cell atmospheric group. Against the represented sparse direct system the worst pressure error was 0.000146511 Pa and flow error 1.39134e-7 Q. These are observations under the original bounded R02 question. No new numerical or physical threshold.
- **B** loaded the three full 35-cell rooms, with the additional open branch at (96,29), and reached passive registry and graph selection. At launch tick 6, the raw initial flow at port 0 was 23.50424017790281 Q against 20 Q. RunCore rejected before correction. The worker fault was collected at tick 23. Zero completed or observed steps, no synchronized solve, no pending gas, settled and paused, reentry and save blocked. This verifies containment only. No retry or switch. Retain the failed control.

## Cost and integration

B2 took 26.981 seconds from measurement to export. At interval 6, 100 cycles spanned 1574 ticks, versus 631/643/649 for historical B2 Legacy/CoupledCoarse/RhsOnly in [169](169-b10-original-gate-evidence-reconciliation.md). Historical binaries, clocks and observation overhead differ. This is evidence of a cadence risk, not a controlled solver slowdown ratio. The asynchronous scheduler checks worker completion. Solve-to-sync time includes transport and polling, so it cannot quantify main-thread stalls.

Median / maximum prepared solve time was 199.94 / 380.06 ms, total 20.594 s. End-of-solve to synchronized observation was 10.27 / 131.44 ms. Process-wide generation-zero collection counts increased by 20 during solve spans. No attribution to individual allocations or retained-memory claim. All solves stayed at epoch 1. Totals were 100 factor builds, 3600 Krylov steps, 5000 full products, 4300 grid solves, 8600 projections and 700 SOR sweeps, with 24 energy skips. See [188](188-b10-immediate-cost.md) for allocation evidence. Require a matched gameplay comparison before production selection. Defer optimization to Phase 4.

## Decision at 0058

Approved and exercised in [190](190-b10-immediate-r02-entry.md). The original rejection below remains a control.

The two-port exception in [187](187-b10-immediate-r01-native.md) excludes this four-port network. Recommend a regression-only extension of detached first-entry inspection to the pinned B v1 start, with finite, connected, passive, distinct open ports and exact group membership. Keep the ordinary 2000 Pa / 200 Q detached ceiling, require the first stored correction and all later entries to satisfy 2000 Pa / 20 Q, and retain 6 Q Record. Verify rejection and restoration before one fresh 100-cycle B launch. Stop on guard failure. Alternatively retain the unsupported nominal start. Lowering the seed would leave the original 200/200 Pa case unresolved.

## Reproduction

Base cb5ef39 plus the C# changes here, RW1.7 1.7.5028 rev893, Release SDK 10.0.404. Immediate DLL SHA256 2E6E79D9712B3C1D8C06292F39C88B20D000886FF9DE458AC7131B37B47EB4C7, MVID 1cfc0947-03a9-440c-86f1-fedb35dd91bd. Default build also passed. RuntimeRegression 23/23 groups passed. Python discovery ran 1009 tests with two skips. Both receipts inspected offline. Negative controls rejected reversed dispositions, changed duct membership and a 99-cycle request.

Use the isolated game copy, matching Immediate build manifest and preparation roots under %LOCALAPPDATA%/AO-DuctDiagnostics/isolated-regression. Two launches planned at 1–2 minutes each, 100 cycles of seven guarded sweeps and up to 36 Krylov steps per cycle. No warmup, 200/200 Pa, profile Off, no fan. The first B launcher recorded dormant partition schedule defaults. Subsequent launcher metadata omits them. Neither fixture contains a partition or fan.

| Fixture | Preparation root | Run root |
| --- | --- | --- |
| B2 | 20261206_112421_819_f1e811c8dc5648f58bd87ed532b33a49 | 20261213_121302_135_98f4508646e0452dbc83de7b203cf1e9 |
| B | 20261206_112526_220_0c9d6edcf5b54dff8d4ea7c8fa161eae | 20261213_121427_680_c3fba23cdf9e438f99fe92f7efb12e29 |

~~~powershell
./Tests/RuntimeRegression/RunRegression.ps1 -GameDir $game -BuildManifest $manifest -FixtureBase $base -Fixture $fixture -Solver RhsOnly -B10R02V1 -B10ImmediateGmres -B10CycleFault OrdinaryDirect -Measure 100 -CloseOnCompletion
python Tests/RuntimeRegression/inspect_b10_immediate_r02.py $b2Root --output "$b2Root/summary.json"
python Tests/RuntimeRegression/inspect_b10_immediate_r02.py $bRoot --expect-seed-rejection --output "$bRoot/summary.json"
~~~
