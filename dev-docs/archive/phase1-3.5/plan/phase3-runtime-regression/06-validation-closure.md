# Phase 3 closure — performance reference and numerical follow-up

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

Date: 2026-12-06. Status: measurement plan complete; close the controlled
evidence-collection phase, NOT a solver release gate or physical validation
PASS. Keep the experimental mode opt-in. No numerical algorithm changes in
Commit 06. The gates and limits below supersede the proposed/not-run status
in the [performance procedure](06-performance-baseline.md).

## Provenance and reproducibility

- Source HEAD `ad440484a65bb01577c8d0015dbc2543251298dd`; dirty status
  lists only the four staged performance-tooling/documentation additions.
  All 21 captured tracked diffs are byte-identical. Do not identify the DLL
  solely by the checkout diff or HEAD.
- AO MVID `b81c4f02-0a72-4677-80df-414312c1773e`; SHA-256
  `7EC4A55DAD2A192D2917566B13D8663DF2449243726EA7A50353EA847945F762`.
- Prepared C v1 SHA-256
  `66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D`.
- RimWorld `1.7.5028 rev893`; i5-13600KF, 20 logical processors,
  34207727616 bytes RAM, Windows NT 10.0.26300.0, Balanced power plan.
- Pilot: `ao-performance-Pilot-20261206-163456-266.zip` and its `.batch.json`.
  Three 500-cycle numerical replays, all completed, same DLL and save.
- Timing: `ao-performance-All-20261206-164149-365.zip` and its `.batch.json`.
  ZIP SHA-256 `a7944ef1ef6627418b7438b41c33a3a9605656ec7c7245971d722a6b8b6d1599`;
  sidecar SHA-256 `985dc0229d721f57a419f42a30563200e017aa09821a506931e930d83880eb5e`.
  All 384 listed original files match size and SHA-256; no extra members or
  archive CRC errors. All 21 run IDs and cases match the ordered sidecar
  plan/attempts (`launcher_pass`). Manifest validatorStatus is not_recorded;
  the batch records the launcher result, not a standalone unit-test log.
- Independent aggregation of the actual 21-run ZIP succeeds after correcting
  the summarizer's C v1 geometryVersion compatibility. Native fixture.json
  omits that optional v1 field; treat absence as 1, as inspect_run.py does,
  but continue checking explicit versions and the launcher version.
  The 15 summarizer tests pass (including two added schema tests).
  C# and PowerShell are not re-executed in the analysis environment.

All timing sessions: same C v1 geometry (250x250, 58946–58947 active cells,
35-cell duct room, 144+9+144 nonducted space, two grille ports, eight duct
nodes, one duct graph component), +200 Pa initial duct-room pressure,
200 Pa lobe pressure difference, 100 warmup + 400 measurement cycles.
Six-game-tick interval, dt=0.200000003 model seconds, 24 actual sweeps,
SOR, adaptive off, pressure acceleration 2, deflation cadence 8, choke
cadence 4. All measurement windows span exactly 2400 game ticks; session
wall duration is approximately 40 s. Numerical tracing, temporal probe,
residual diagnostic, temporal domain and global subcycling are inactive.

## Summary reference

Values below are medians of per-run statistics, not pooled quantiles.
Brackets show the observed range of per-run means; SD is sample standard
deviation of those means. Three repeats per group.

| Scenario / solver | Step mean ms [range] / SD | Solve mean ms [range] / SD | Step P95/P99 ms | Solve P95/P99 ms | Process allocated B/cycle |
| --- | --- | --- | --- | --- | ---: |
| Default / CoupledCoarse | 7.4034 [7.0874, 7.4549] / 0.1990 | 2.6544 [2.5630, 2.7506] / 0.0938 | 9.5008/11.9448 | 3.7971/4.7346 | 5326751 |
| Default / Legacy | 6.4181 [6.2243, 6.5887] / 0.1823 | 1.6143 [1.4642, 1.6318] / 0.0921 | 8.7422/11.5393 | 2.3857/3.7813 | 4628509 |
| Default / RhsOnly | 7.2008 [7.1653, 7.5584] / 0.2175 | 2.4286 [2.3558, 2.4799] / 0.0624 | 9.8743/13.2818 | 4.0215/5.3523 | 4635943 |
| R09 / CoupledCoarse | 6.3537 [6.3423, 6.5631] / 0.1243 | 1.5637 [1.5375, 1.6517] / 0.0598 | 8.6195/11.4984 | 2.3128/3.8034 | 4572446 |
| R09 / Legacy | 6.2238 [6.2234, 6.5015] / 0.1604 | 1.5384 [1.5189, 1.5902] / 0.0369 | 8.4607/10.2920 | 2.3961/3.3814 | 4576592 |

Active C: CoupledCoarse/Legacy ratios 1.15351 (step), 1.64426 (solve);
RhsOnly/Legacy 1.12194 and 1.50439; CoupledCoarse/RhsOnly 1.02814 and
1.09298. Thus approximately +0.9853 ms/step and +1.0400 ms/solve vs
Legacy; +0.2026 and +0.2258 ms vs RhsOnly. These are whole-path comparisons,
not causal estimates of individual functions. The interval-normalized
additional step duration is 0.1642 ms/game tick, not main-thread MSPT or
CPU utilization. R09 uses PackedSor in both selectors (1200/1200 solves each),
no correction calls; step and solve ratios 1.02086 and 1.01644 are within
observed run-to-run ranges. Do not claim a zero-overhead equivalence proof.

Active Summary paths: PackedSor, CoupledRhsSor and CoupledCoarseSor,
1200 solves each. CoupledCoarse: 3599 accepted / 3600 corrections, one
rejected, zero errors. Detailed: 2399 accepted / 2400, one alreadyConverged,
zero errors. No detailed reason/rollback trace for the Summary rejection;
do not infer why it was rejected. All 21 sessions are valid timing evidence;
this does not certify every correction physically.

## Detailed reference (separate instrumentation, two repeats per group)

| Solver | Step mean ms | Solve mean ms | Solve P95/P99 ms | Process B/cycle | Solve thread B/cycle |
| --- | ---: | ---: | --- | ---: | ---: |
| CoupledCoarse | 7.6290 | 2.8289 | 4.2286/6.5839 | 5378880 | 876120 |
| Legacy | 6.4609 | 1.6106 | 2.4387/3.8168 | 4513915 | 123833 |
| RhsOnly | 7.0995 | 2.4109 | 3.7471/5.1722 | 4731764 | 122383 |

Detailed stage costs, median inclusive total per measured cycle:
PackedSorExecution (Legacy) 1.2282 ms; SorPass (RhsOnly/CoupledCoarse)
2.1818/2.3568 ms. Coarse correction itself 0.2363 ms in CoupledCoarse;
its nested assembly 0.2264 ms, dense solve 0.0022 ms. RHS prepare 0.0202,
RHS refresh 0.0028 and flow refresh 0.0039 ms. The major timing difference
is associated with bypassing PackedSor rather than the tiny dense system;
this is not an isolated attribution experiment. Prioritize restoring a
compatible packed sweep path only after numerical correctness is established.

Assembly allocates about 752352 current-thread bytes/cycle (about 250784
per correction at three per cycle), out of 753384 inclusive bytes/cycle
in coarse correction and 876120 in the whole solve. Legacy and RhsOnly
solve allocate 123833 and 122383 bytes/cycle. Investigate reusable assembly
buffers, topology-dependent caches and matrix construction; do not assume
which allocation site is responsible without allocation tracing.
Process-wide allocated bytes increase ~15.1% vs Legacy in Summary,
but include unrelated activity, not retained memory or solver-only bytes.

Caveats: n=2 or 3, one PC and one map, not formal significance/equivalence;
slightly different active cell count, asynchronous scheduling/world activity,
no per-cycle trajectory/physical abort guards in timing runs. Pilot guards
do not transfer to timings. Top-level event percentiles cover 400 samples;
frequent child events may retain only 512 recent samples. Never sum nested
inclusive times or mix Detailed and Summary. No fan, real colony, natural
temporal patches or global subcycling performance baseline yet.

## Pilot and physical interpretation

The weighted A+B+corridor mean gauge pressure at cycle 500 is -2305.0503
Pa (Legacy), -49.8564 (RhsOnly), -49.8086 (CoupledCoarse), from initial
weighted mean zero. Region extrema bound the final cell-weighted mean
temperature; these are not measured means. Cooling explains most of the
Legacy pressure change under a fixed-volume, fixed-mass ideal-gas model.
The experimental paths cool substantially while pressure remains near
ambient. This is consistent with missing collective correction in
nonducted regions; it is NOT proof of actual dry-air mass conservation or
a quantitative physical error without cell state, vapor and boundary flux.
Legacy still reproduces the separate duct-connected multi-aggregate defect
(see Commit 02). Do not restore the old enclosure correction indiscriminately.

## Consolidated scenario verdicts

Read these bounded verdicts together with the linked evidence, not as
unconditional PASS claims. Numerical failure is not an evidence-collection
failure. The canonical scenario definitions remain in
[Phase 2 regression procedure](../phase2-native-duct-pressure/02-regression.md).

| ID | Verdict and limitation |
| --- | --- |
| R01 | Conditional PASS for 35-cell R01-style controls, original 31-cell high-overpressure matched case NOT RUN; separate B v3 reproduction of Legacy multi-aggregate defect. |
| R02 | PASS bounded tested passive two/three-room controls. |
| R03 | PASS bounded tested fan controls, not full steady-state proof. |
| R04 | PASS bounded tested shutdown/recovery; longer recovery open. |
| R05 | PASS short topology/evidence gates; physical opening transient remains unresolved. |
| R06 | PASS short indoor grille closure/reopen. |
| R07 | PASS short exterior grille closure/reopen. |
| R08 | PASS short stationary-fan network rebuild; running fan NOT RUN. |
| R09 | PASS inactive dispatch and zero-flow control; timing matched. |
| R10 | FAIL nonselected-region convergence/thermal pressure response; eligible duct correction PASS. |
| R11Sky | PASS bounded eligible projection/sky dispatch, nonselected regression persists. |
| R11Open | PASS exclusion/evidence; elevated transient flow, physical gate unresolved. |
| R12 | PASS manufactured inlet/outlet/zero-rate exclusions; elevated flows and omitted nozzle residual terms leave physical gate unresolved; actual jet transport NOT RUN. |
| R13 | PASS controlled local patch compatibility; natural activation, global subcycling and full conservation NOT RUN. |
| R14 | A/B PASS tested 23-sweep B v4; C FAIL stability at divisor 128. Stop escalation; scalar kappa >9 and B2 variants NOT RUN. |

Evidence: [02 basic controls](02-basic-duct-controls.md),
[03 advanced](03-advanced-scenarios.md), [04 settings](04-special-settings.md),
[04 stiffness](04-stiff-port.md), [05 temporal](05-temporal-validation.md),
and the two performance batches above.

## Phase 3.5 priorities and entry gates

1. Nonselected pressure convergence and thermal response (R10, R11Sky,
   B bathroom): separate eligible duct-coupled, excluded duct-coupled and
   genuinely uncoupled enclosures using actual incidence/connectivity.
   Test a scoped legacy aggregate/enclosure correction for uncoupled
   domains only, or an equivalent shared coarse operator. Prove no double
   correction or duct-response omission; retain frozen Legacy and current
   experimental reference. Add matched no-duct/thermal manufactured cases
   and comparable full local residual. Measure absolute pressure,
   cellwise temperature/vapor/density and flux ledger.
2. Excluded regions and transient physical gates (R05, R11Open, R12):
   resolve boundary/nozzle terms; assess choke updates and true final
   pressure-flow consistency. Distinguish manufactured pressure edges
   from real nozzle transport. No skip reason constitutes physical PASS.
3. Stiffness (R14-C): reproduce divisor 128 with bounded intra-sweep
   observation; investigate coupled iteration operator, local implicit
   treatment, admissibility guards and adaptive relaxation. Do not
   escalate live stiffness until a justified safety mechanism is in place.
4. Mass/energy accounting: define consistent discrete control volume,
   source/transport ledger, timing and units. The existing dry-mass proxy
   and frozen equation residual are not conservation certificates.
   Expand the observation contract before a broader temporal refactor.
5. Repeat this performance baseline after each numerical milestone; retain
   Summary and Detailed separately. Optimize packed execution and coarse
   assembly allocation after correctness gates, preserving reference data.
   Compare identical builds/settings/save/hardware as appropriate across
   revisions, with actual dispatch and sweep counts reported.

No default-mode change or claim of unconditional stability. Phase 3
evidence collection is complete for this bounded plan, with explicit
failed/unrun gates carried forward. Numerical changes should be separately
reviewed and tested; do not silently waive these findings.
