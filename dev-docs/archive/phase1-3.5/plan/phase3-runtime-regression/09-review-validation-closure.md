# Phase 3 — PR #2 review validation closure (2026-12-06)

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

**Disposition:** the eleven inline review findings are addressed in source and
have targeted verification evidence. The post-hardening runtime and performance
baseline is accepted for planning subsequent phases. This is not a declaration
of complete physical validation or of a regression-free performance change.
This report supersedes the candidate / NOT RUN status in [07](07-review-hardening.md)
and [08](08-native-failure-probes.md) only for the checks explicitly recorded below.
Preserve earlier reports and their build identities.

## 1. Tested revisions and workload identity

| Role | Source revision | Assembly MVID |
| --- | --- | --- |
| Pre-hardening performance | `ad440484a65bb01577c8d0015dbc2543251298dd` | `b81c4f02-0a72-4677-80df-414312c1773e` |
| Review fixes, normal replays | `609d9ff9cf16da81b29c46f9ffd227f97a2d69c1` | `407e9e3f-2cab-41bc-9e94-4d92e96090b2` |
| Native probes and refreshed performance | `c5e37363da8bdcbde82b4f359e2d538940437993` | `cdf16c13-4af4-4706-a0a4-59301047d6d4` |

Final measured DLL SHA256:
`1FE669CB566B5BF766B77294B48213AC32217342A8C940AAE722EDE16F749947`.
Historical performance DLL SHA256:
`7EC4A55DAD2A192D2917566B13D8663DF2449243726EA7A50353EA847945F762`.
Game 1.7.5028 rev893; original prepared C v1 SHA256
`66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D`.
Normal B replays use the original B v4 prepared fixture.
Performance host: i5-13600KF, 20 logical CPUs, 34,207,727,616 bytes RAM,
Balanced power plan. Current All batch: clean Git status, 58,946 active cells,
fixed 24 sweeps, six-tick nominal interval, adaptive/temporal/subcycling off.
The Pilot/probe dirty entries were generated build artifacts, not an alternative
production source revision. This document is a documentation-only follow-up;
the tested binary identities above do not change to the documentation commit.

## 2. Evidence inventory and verification scope

Archive names identify locally retained developer evidence; these are not files
committed to Git. Preserve original ZIPs and matching batch JSON files.

| Archive suffix (all dated 20261206) | Evidence | Count |
| --- | --- | ---: |
| ao-regression-All-202155-902 | C R09/R10 with and without R13, 10 cycles | 8 |
| ao-regression-All-202813-204 | B smoke + R05 door, matched solvers | 3 |
| ao-regression-All-203245-066 | B ordinary vent, matched solvers | 2 |
| ao-regression-All-203856-429 | C R10 and R13, 40 cycles | 4 |
| ao-regression-All-205931-921 | Arm, Export twice, WallLeak | 4 |
| ao-regression-All-210220-384 | FineFault | 1 |
| ao-performance-Pilot-210436-072 | Profile Off, three 500-cycle runs | 3 |
| ao-performance-All-210936-576 | Summary 15 / Detailed 6 | 21 |

Full names include the date between the stage and suffix, e.g.
`ao-performance-All-20261206-210936-576.zip`. Historical compact regression
archives: 152325-524, 161405-616, 161953-569; historical performance: Pilot
163456-266 and All 164149-365. Also retain the three raw isolated-regression
archives (053226, 054908, 055544). The current and historical compact ZIPs
(13 archives, 1,701 listed member files) passed exact member coverage,
case-folded name uniqueness, size and SHA256 checks in this review.
Deduplicating by run ID across compact and raw archives yields 99 completed
measurement runs and four deliberately non-completed native probes.
This is the earlier compact/raw archive inventory, not 99 full CLI PASS results.
The subsequent developer-side CLI sweep covers a larger retained local inventory;
see section 2.1. The two inventories must not be added together.

The exact current Git blobs of the standalone matrix inspector
(`73a69cedf014237923d62c6cdb06fa5c60bc0c44`), temporal inspector
(`635f3787d8ddaeaf6da6f50d1517c16c324ec9da`) and native probe inspector
(`5afcfd66e6c8996586a2ce9c9f7bfaca0ac149ae`) were matched to the local copies
used in the independent replay. Results:

| Revision cohort | Completed | Matrix inspector PASS | Temporal inspector PASS |
| --- | ---: | ---: | ---: |
| Historical (before 609d9ff) | 57 | 26 | 6 |
| 609d9ff | 17 | 12 | 6 |
| c5e3736 | 25 | 1 | 0 |
| Total | 99 | 39 | 12 |

The dedicated native inspector separately passed 5/5 (including the completed
WallLeak run counted above and four expected failure runs). Its 17 synthetic
unit tests were rerun, 17/17 PASS. Local Python and C# test/build success was
reported by the developer; the native build and execution are corroborated by
the manifests and probe outputs. Do not infer that the separate 51 manufactured
model checks were rerun on this build. The initial analysis did not have a
complete checkout for the full historical CLI replay. That gap has now been
addressed by the developer-side official CLI sweep documented below. Fresh
Windows launches used their ordinary or dedicated validation paths, and
performance batch attempts explicitly record launcher_pass. An exporter
validatorStatus=not_recorded is not itself a PASS. No claims about physical
correctness follow from evidence integrity.

### 2.1. Final official CLI revalidation — Gate 2

Retained result archive: `ao-revalidation-20261206-215750-810517.zip`.
SHA256: `28d95f568771ee087ee5b061afc216115ffea356c7479d867f4c303724481331`.
The archive CRC check passed. The developer executed the official validators
from clean revision `651018a25e0b82ae243bc15c1829dafc991a9489`, using Python
3.14.3 on Windows and the original launcher's expected MVID and fixture
parameters for each run. The returned metadata, results.csv, per-check logs,
and both official performance reports were reviewed. This is a recorded
developer-side CLI execution, not a claim that every CLI was rerun again
inside the analysis environment.

| Check | PASS | FAIL | UNAVAILABLE | SKIP_PREPARE |
| --- | ---: | ---: | ---: | ---: |
| Ordinary inspect_run (includes requested temporal/advanced checks) | 149 | 6 | 1 | 0 |
| Standalone matrix inspector | 65 | 0 | 0 | 0 |
| Dedicated native probe inspector | 5 | 0 | 0 | 0 |
| Performance summarizer (old and new separately) | 2 | 0 | 0 | 0 |
| Inventory | 0 | 0 | 6 | 9 |
| Total | 221 | 6 | 7 | 9 |

175 distinct retained run/prepare roots, 243 check records. Checks overlap;
221 is not a count of distinct passing runs. Ordinary executions: 149/155
PASS, plus one unavailable. The five dedicated native probe PASS records
preserve their expected failure classifications. No separate additional
temporal PASS count is inferred from this table.

All six ordinary FAIL logs have exit code 1, revision
`f7a85a452f8ff70a1a8c7b93448a6b5c471651a1`, MVID
`ecbdbe70-6efb-419a-86e6-cfaf4716e903`, and the identical error pattern:
120 missing/invalid traced coarse outcomes, 15 traced outcome/sample
mismatches, one traced outcome/summary mismatch. The affected run IDs are:

| Failed run ID |
| --- |
| 20261206_142827_242_ef88d7c2c0394b2ca873937d156e76f2 |
| 20261206_142913_659_8058e98d557b4b469c6769533dabe716 |
| 20261206_143559_625_3e2c2ae270414813a8ba9a5d15c50b5c |
| 20261206_143649_081_d94c85307ae64c41bbac47809bc6566e |
| 20261206_143738_958_e727a371e63d4341a0f9659bb693a5aa |
| 20261206_143826_616_b9cdfc0a9d584e3584abb6d96c4f24d5 |

The first two original traces (R10/R11Sky, in the 053226 raw archive)
directly confirm the missing coarseOutcome field in all 120 corrections.
The remaining four are attributed to the same historical evidence-format
deficiency based on their matching revision/MVID and identical CLI errors;
their original traces were not independently inspected. This is a valid
rejection of incomplete evidence, not an established new solver defect.
Do not waive the field or change these FAIL records to PASS.

The later CoupledCoarse R09–R12 replay set in the 054908 raw archive,
MVID `50bb3461-d051-4358-a521-e67efaec853a`, has official ordinary PASS
records for all seven scenarios. The six active-scenario traces were
directly inspected and contain 120 explicit outcomes each:

| Scenario | Accepted | Rejected | Skipped | Official ordinary CLI |
| --- | ---: | ---: | ---: | --- |
| R10 | 120 | 0 | 0 | PASS |
| R11Sky | 118 | 2 | 0 | PASS |
| R11Open | 0 | 0 | 120 | PASS |
| R12Inlet | 0 | 0 | 120 | PASS |
| R12Outlet | 0 | 0 | 120 | PASS |
| R12Zero | 0 | 0 | 120 | PASS |

The seven matching Legacy replays in the 055544 raw archive also have
ordinary PASS records. Rejected/skipped coarse corrections are native
outcomes, not necessarily validator failures. Use the later complete
evidence for these scenario checks, retaining the earlier failed records.

All seven UNAVAILABLE records are from revision
`f46bc2013edd7182094cce39f3a6e3184e088c13`: six unknown legacy launcher
operations and one missing run.json. The nine preparation roots were
excluded intentionally. Do not invent terminal evidence or convert any
of these records to PASS. The official performance reports both mark
completePlan=true, with 21 runs each. The old report warns of a dirty
checkout and varying activeCells; the new report has no warnings.

**Gate 2 disposition: execution and assessment complete, with documented
historical evidence limitations.** The six failed records are not accepted
as evidence of their original outcomes, but the corresponding scenario
coverage is supplied by the later passing replays. The seven unavailable
records remain unavailable. No additional merge-blocking finding was
identified in this scoped review. This is not an all-runs PASS or a physical
validation verdict.

## 3. Review finding disposition

All changes are in the two source commits between 35e8c3b and c5e3736.
Source was rechecked at c5e3736 against the actual eleven inline findings.

| Review comment | Fix and targeted validation |
| --- | --- |
| [4816156398](https://github.com/FennexFox/Atmosphere_Overhaul/pull/2#discussion_r4816156398) | Collect completed fine tasks before replacing handles; block outstanding regression tasks. FineFault proves collection, one failure observation and abort without another primary cycle. |
| [4816156409](https://github.com/FennexFox/Atmosphere_Overhaul/pull/2#discussion_r4816156409) | Enumerate actual log directories once; case-fold collision rejection. Normal Windows ZIP publication succeeded; all compact members unique case-insensitively. Synthetic alias/collision checks; actual populated Logs/logs alias stress case is not asserted. |
| [4816156442](https://github.com/FennexFox/Atmosphere_Overhaul/pull/2#discussion_r4816156442) | Complete fixed coupled eight-sweep/final-partial correction sequence up to declared capture cap. Standalone matrix inspector passes retained completed traces and rejects missing corrections in negative tests. |
| [4816156457](https://github.com/FennexFox/Atmosphere_Overhaul/pull/2#discussion_r4816156457) | Require matching publication after each observable contiguous fine-step batch and merge clock ordering. Retained observations pass; missing publications are rejected. V1 lacks explicit batch identity, so deletion between otherwise contiguous steps may be indistinguishable from one larger batch. |
| [4816191463](https://github.com/FennexFox/Atmosphere_Overhaul/pull/2#discussion_r4816191463) | Required arm write precedes ownership; refused arm pauses bootstrap. Actual unauthorized-access failure, zero completed cycles, no owner/run retained. |
| [4816191468](https://github.com/FennexFox/Atmosphere_Overhaul/pull/2#discussion_r4816191468) | Refresh wall-leak table after fixture mask initialization and door/vent changes. Native pair inspection confirms initial table and exact inspected pair removal/restoration. |
| [4816191472](https://github.com/FennexFox/Atmosphere_Overhaul/pull/2#discussion_r4816191472) | Advanced solve ends must match fixed pressure iteration budget, in addition to correction schedule. R10 matched replays and negative-test coverage. |
| [4816191478](https://github.com/FennexFox/Atmosphere_Overhaul/pull/2#discussion_r4816191478) | Require two entries in both final flow vectors, with numerical comparison and common finite-vector validation. R10 active two-port replays and negative-test coverage. |
| [4816191486](https://github.com/FennexFox/Atmosphere_Overhaul/pull/2#discussion_r4816191486) | Requested matrix trace envelope checked against run schema/errors/MVID/map/measurement window before topology inspection. B door/vent matched replays and independent envelope checks. |
| [4816191487](https://github.com/FennexFox/Atmosphere_Overhaul/pull/2#discussion_r4816191487) | Require fixture validation for numerical R09 regardless of requested Legacy/CoupledCoarse. R09 ordinary and temporal smoke exercise inactive dispatch. |
| [4816191492](https://github.com/FennexFox/Atmosphere_Overhaul/pull/2#discussion_r4816191492) | Jacobi inspector rejects invalid schema/capture errors via common envelope before checking schedule. Retained matrix captures and negative-test coverage; no new R14-C escalation. |

## 4. Native probe results

All five dedicated inspectors passed, including the intentionally duplicated
Export probe. Raw terminal classifications must be retained.

| Probe | Raw outcome | Key observations |
| --- | --- | --- |
| Arm | bootstrap_failed | UnauthorizedAccessException; arm refused; zero new primary cycles; paused, owner/run/fixture/tasks cleared; all captures off. |
| FineFault | aborted / conditions_changed | Faulted handle injected at game tick 31 after one measured cycle; native collector consumes it; one fine_task_failed event, last published physical tick 6; no additional primary cycle; paused and clean. |
| Export (two runs) | incomplete | All ten measurement cycles reached; captures active before finish; actual observation write failed with UnauthorizedAccessException; no normal run.json; all captures, ownership and tasks cleared, paused. |
| WallLeak | completed | Five cycles; stored table exists before first solve (400 pairs); inspected one-cell barrier pairs disappear on open and return on close. |

WallLeak actual conductances (native model units):

| Checkpoint | Door air | Door heat | Vent air | Vent heat |
| --- | ---: | ---: | ---: | ---: |
| Initial | 14.0625 | 2.8125 | 3 | 3 |
| Door opened | 0 | 0 | 3 | 3 |
| Door closed | 14.0625 | 2.8125 | 3 | 3 |
| Vent opened | 14.0625 | 2.8125 | 0 | 0 |
| Vent closed | 14.0625 | 2.8125 | 3 | 3 |

FineFault represents the already-completed faulted-handle scheduler state
deterministically; it is not a real worker-fault or OS interleaving stress test.
The wall check observes stored pairs, not a regenerated table, and is not a
whole-map or integrated heat/mass ledger. The two I/O failures test specific
file paths, not loss of the entire output filesystem. Isolated Player.log
availability varies; retain warnings. These limitations are not regressions.

## 5. Normal runtime replays and open numerical findings

17/17 normal runs, 420/420 measured cycles, completed on 609d9ff. R09 requested
CoupledCoarse correctly dispatches PackedSor when the grilles are inactive.
R13 passes bounded forced activation and synchronization/publication checks,
not natural temporal activation, retirement, global subcycling or conservation.

R10 (C v1, 40 cycles, 297 nonducted cells; initial ambient 90,883.65 Pa):

| Condition | Final mean gauge Pa | Mean temperature C | Ideal dry mass proxy change kg |
| --- | ---: | ---: | ---: |
| Legacy | -300.99 | 20.017 | +0.04779 |
| CoupledCoarse | -5.45 | 20.362 | +3.38044 |
| Legacy + temporal | -297.69 | 20.028 | +0.04730 |
| CoupledCoarse + temporal | -5.39 | 20.369 | +3.34336 |

Final ductRoom RMS residual improves from 1.72145e-3 to 3.92896e-8; A/B/corridor
residuals instead grow by approximately 856/413/1,279 times. This supports
Phase 3.5-A's restricted atmospheric collective-mode correction, not globally
restoring Legacy enclosure correction. Proxy is not a complete dry mass ledger;
actual game-tick durations vary. The wall-leak refresh changes fixture inputs;
do not pool old and new trajectories. B v4 ordinary vent replay reproduces
Legacy oscillation during the open interval; peak intermediate affine flow
137.436 vs 1.275 m3/s and max post-correction projected residual L2 19.438 vs
2.776e-7 (Legacy/CoupledCoarse). Intermediate affine flow is not transported
volume. R05 door opening still exhibits stronger CoupledCoarse transient
wind/cooling; topology and matrix consistency pass, physical transient validation
remains open. Do not treat the Legacy instability reproducer as a new harness
failure. R14-C stiff-port escalation remains prohibited.

## 6. Refreshed performance baseline

Pilot: 3/3 completed, 1,500 measured cycles with Profile Off; numerical
preflight only. All: 21/21 completed, 8,400 measured and 2,100 warmup cycles;
batch identity/plan, dispatch, profile event counts and statistics checked
independently for both old and new 21-run batches, then confirmed with both
complete official summarize_performance CLI reports (section 2.1). Median of per-run mean
inclusive milliseconds per completed cycle; Summary n=3, Detailed n=2 per
condition. Percentiles below are medians of per-run percentile values, not
pooled samples. Preserve separate profile modes.

| Profile | Scenario | Solver | Old step | New step | Old solve | New solve |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Summary | Default | Legacy | 6.418134 | 6.264285 | 1.614345 | 1.570618 |
| Summary | Default | RhsOnly | 7.200776 | 7.334683 | 2.428608 | 2.442663 |
| Summary | Default | CoupledCoarse | 7.403401 | 8.195334 | 2.654409 | 3.126984 |
| Summary | R09 | Legacy | 6.223831 | 6.585235 | 1.538391 | 1.643655 |
| Summary | R09 | CoupledCoarse | 6.353677 | 6.246190 | 1.563676 | 1.506948 |
| Detailed | Default | Legacy | 6.460942 | 6.379528 | 1.610604 | 1.520810 |
| Detailed | Default | RhsOnly | 7.099450 | 7.302382 | 2.410930 | 2.489298 |
| Detailed | Default | CoupledCoarse | 7.628983 | 7.659567 | 2.828919 | 2.820061 |

Summary CoupledCoarse relative to current Legacy: +30.8% step, +99.1% solve.
Compared with old CoupledCoarse: +10.7% step, +17.8% solve; solve P95
3.7971 -> 4.8825 ms, P99 4.7346 -> 6.8119 ms. All three new Summary solve
means (3.126984, 3.293004, 2.937765) exceed all three old means (2.563023,
2.750593, 2.654409). Detailed solve is essentially unchanged (-0.31%),
so the Summary shift is an unresolved measured observation, not proof that
hardening introduced an algorithmic regression. Workload inputs, environment
and timing can differ; no controlled same-input A/B attribution was performed.

| Detailed inclusive substage (ms/cycle) | Old | New |
| --- | ---: | ---: |
| Legacy packed SOR | 1.228173 | 1.158103 |
| RhsOnly SOR pass | 2.181762 | 2.266874 |
| CoupledCoarse SOR pass | 2.356778 | 2.353775 |
| CoupledCoarse correction | 0.236295 | 0.242184 |
| Coarse assembly | 0.226398 | 0.231976 |
| Dense solve | 0.002207 | 0.002299 |

Summary solve current-thread allocated bytes/cycle: Legacy 123,827,
RhsOnly 122,571, CoupledCoarse 876,145 (7.08x Legacy).
Detailed assembly allocation: 752,352 B/cycle, 250,784 B/correction,
unchanged byte-for-byte, 85.9% of CoupledCoarse solve allocation.
Assembly accounts for about 96% of coarse correction time; dense solve is
not the main cost. Current 6,000 profiled coarse attempts: 5,999 accepted,
one alreadyConverged, no rejected. R09 dispatch remains PackedSor, with
no coarse attempts and no observed extra cost from requesting CoupledCoarse.
All times are simulation-step scopes, not total game MSPT or TPS.

Phase 4 priorities remain allocation/workspace reuse, compatible packed
execution, and structural caching after numerical correctness; do not
optimize the tiny dense solve first. If necessary, retest the Summary
timing shift with interleaved same-build/same-input controls before attributing
a regression. This is the refreshed baseline for future comparisons, not a
performance acceptance threshold or a claim of parity.

## 7. Gate disposition and remaining work

- Gate 1: developer-reported local tests/build; native evidence and manifests
  confirm deployed execution. Separate 51-check model suite rerun not confirmed.
- Gate 2: official CLI sweep and assessment complete (section 2.1), with
  six historical evidence FAIL and seven UNAVAILABLE records retained.
  Both complete official performance summaries pass.
- Gate 3: targeted replay, four native probe types and refreshed performance
  collection complete within their stated scope.
- All eleven addressed inline review discussions have been resolved with
  individual evidence replies. No outstanding inline finding identified in
  the reviewed set requires a new pressure operator change.

Offline reproduction commands (already executed in the developer-side sweep),
using the original run roots (or extracted ZIP run roots), the hardened
checkout and each historical launcher/MVID:

```powershell
# $runRoot is a retained completed ordinary measurement directory.
$l = Get-Content (Join-Path $runRoot 'launcher.json') -Raw | ConvertFrom-Json
python Tests/RuntimeRegression/inspect_run.py (Join-Path $runRoot 'result') --expect-launcher (Join-Path $runRoot 'launcher.json') --expect-mvid $l.assemblyMvid --expect-fixture $l.fixture --expect-duct-pressure-pa $l.ductPressurePa --expect-lobe-pressure-difference-pa $l.lobePressureDifferencePa
if ($LASTEXITCODE -ne 0) { throw 'Historical CLI validation failed; retain evidence' }
# For applicable matrix traces, use the separate matrix inspector as in the launcher.
# For expected-failure probes, use inspect_native_probe.py, not ordinary completion.
python Tests/RuntimeRegression/summarize_performance.py $oldPerformanceZip --output $oldReportPath
if ($LASTEXITCODE -ne 0) { throw 'Historical performance summary failed' }
python Tests/RuntimeRegression/summarize_performance.py $newPerformanceZip --output $newReportPath
if ($LASTEXITCODE -ne 0) { throw 'Refreshed performance summary failed' }
```

Use distinct new report paths and never overwrite historical results. Preserve
original failures, unavailable captures and diagnostics; do not convert incomplete
evidence to a PASS. Consult the associated batch JSON plans, as in section 6.
The inline resolutions and the completed CLI assessment support merging PR #2
into develop with the recorded limitations; no additional runtime replay is
required for these review findings. Keep the Summary timing shift unresolved
rather than asserting performance parity. This recommendation is limited to
the scoped Phase 3 review/validation work; it does not approve the open physical
or numerical issues. The merge itself is a separate maintainer action.
Phase 3.5-A must still start with native frozen-system capture/reference (E1),
then strictly disjoint atmospheric correction and physical/energy acceptance
checks. Phase 3.5-B dynamic topology/forcing, C stiffness guards and D physical
ledger remain open. No production solver changes or merge are included in this
documentation follow-up.
