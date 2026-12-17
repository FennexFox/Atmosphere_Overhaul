# Commit 01 — Validation record (2026-12-06)

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

Status: functional 1.7 smoke evidence accepted; final review patch and clean
commit checks pending. This is not a physical R01–R14 verdict or a performance
comparison. Baseline HEAD `f46bc2013edd7182094cce39f3a6e3184e088c13`; the
experiment builds used local staged/dirty changes. Preserve the actual MVID,
not HEAD alone, to distinguish those builds. Runtime RimWorld 1.7.5028 rev893,
.NET SDK 10.0.404, reference pack 10.0.15 (initial developer build report).

## Build and evidence checks

- Developer initial C# window harness 6/6, native-linked 7/7, Python 6/6;
  1.7 Release deployment 0 errors, five pre-existing warnings. Later builds
  loaded the revised MVIDs in the table. Two additional C# groups (fixture
  base identity/footprint) exist; no final eight-group output was supplied.
- Review environment: cumulative non-obj patch applied to reconstructed Phase 2
  baseline; source diff check passed. Final Python runtime checker 7/7,
  existing diagnostic checker 11/11, NumPy synthetic identities 3/3.
  Five archived completed runs independently revalidated, including all
  copied source-save hashes. No local .NET/PowerShell/RimWorld runtime here;
  final local commands remain required. 1.6 build/runtime not verified.

## Archived completed runs (KST directory timestamp prefixes)

| Run prefix | Fixture / initial duct gauge | Warmup / measured | MVID | Outcome |
|---|---|---:|---|---|
| 094613 | A raw-map replay, 200 Pa | 0 / 100 | `00ff6876-5e84-445b-8869-5ab53c47a04b` | 100 coupled solves, 300 accepted |
| 100507 | C preparation | — | See preparation launcher | Save + sidecar hash verified |
| 100717 | C prepared, 200 Pa, A-B 200 Pa | 0 / 100 | `ddacf2b6-48e3-4c49-98e6-5bbce2562cc3` | 100 solves, 300 accepted |
| 100809 | C repeat, same base | 0 / 100 | `ddacf2b6-48e3-4c49-98e6-5bbce2562cc3` | 100 solves, 300 accepted |
| 101501 | C Detailed | 100 / 400 | `ddacf2b6-48e3-4c49-98e6-5bbce2562cc3` | 400 profiled solves, 1199 accepted, 1 rejected, 0 errors |
| 101835 | C Detailed, progress smoke | 20 / 40 | `740bd156-7bec-4d90-8637-917e704191bc` | Developer console PASS; archive not supplied |
| 102246 | A prepared, 4000 Pa | 0 / 100 | `740bd156-7bec-4d90-8637-917e704191bc` | 100 solves, 300 accepted, final Paused |

All five archived completed windows used 24 pressure sweeps and a nominal
6-tick interval. C source save hash:
`66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D`.
A 4 kPa source save hash:
`8F55E37F4D2216410BD22175AAE4865474390B58D4C65CCE8DB269D5842A4358`.
Both C runs arm/start/end at ticks 1/6/637; the long Detailed run starts at
637 and ends at 3037, and contains 400 measured pressure solves. Short progress
run console records 20/20 warmup and 40 measured cycles. A stress progress
file ends with exporting, 100/100, tick 637, speed Paused. The old raw-map A
run predates the `operation=run` manifest and was revalidated without the new
request binding; other four archived runs passed with it.

## Findings to retain, not solver verdicts

- C: both repeats maximum accepted projected residual 1.044e-8. Duct-room
  mean pressure tracks closely (maximum repeat difference about 0.019 Pa),
  not bitwise identical; completion ticks also differ. Nonducted lobes show
  damped oscillation and shared mean pressure drift. At cycle 100 their means
  are about -11.8/-11.9 Pa. R10 and Phase 3.5 need matched controls, spatial
  residuals and thermal/leakage accounting before attributing cause.
- A 4 kPa: mean gauge 4000 -> 543.388 -> 105.624 -> 38.714 -> -3.172 Pa
  at cycles 0..4; cycle 100 -2.437 Pa. Peak recorded wind about 1.229 m/s;
  max accepted projected residual 6.875e-8, 300 accepted, no errors. Initial
  temperature 21 C drops to about 16.87 C at cycle 1, then ~15 C at cycle 100.
  No mass-conservation or heat-model validity claim; no matched Legacy run.
- C Detailed 100/400: local step mean 8.07066 ms, median 7.4172, P95 11.7272,
  P99 17.1024; pressure mean 2.98404 ms, median 2.6161, P95 5.4043, P99 7.6792.
  One rejected correction is not an error. Short progress run 20/40 mean
  local/pressure 20.6927/6.69376 ms; unmatched warmup and different DLL, so not
  evidence of a regression from progress I/O. Phase 4 allocation work remains.

## Failure history

- First A run: 2 measured cycles, 3 coupled solves, no solve failures;
  `harness_exception`. Task-handle race confirmed in source, exact exception
  not supplied. Subsequent runs passed with synchronization guard.
- Implicit autostart failed; explicit loader then hit baseline identity mismatch
  (actual runtime value not logged). Replay tick barrier preserves exact
  baseline; later runs validated identity. No proven root cause for initial
  vanilla autostart failure or original tick mismatch.
- C rectangular site search failed; actual-footprint search and prepare-once
  approach resolved the observed preparation issue. Neutral seed initially
  failed pressure verification; source mode activation depends on nonzero
  restore; explicit existing pressure-mode transition enabled later preparation.
  Original per-cell failing value unavailable.
- 101135 Detailed run exited about 50 seconds after arm, without completion
  evidence. Later full run passed; likely premature close, not proven stall.
  Progress milestones now make the window observable. Shutdown native-allocation
  warnings in that log are not attributed to the local pressure solver here.

## Before committing and formal regression

Run both linked C# harnesses (expect 8 and 7 groups), both Python suites
(expect 7 and 11 tests), and `git diff --check`. Run one short prepared A
numerical window and one C timing window through the final launcher to verify
request binding and final counts. C# binaries unchanged by final review; rebuild
if needed for correct source/deployment identity. Remove tracked obj changes
from staging only (do not include generated files); inspect the staged diff.
After commit, build/deploy from clean HEAD before collecting formal comparisons.
If local tools generate tracked obj changes, ensure source identity is clean
and record/exclude those build-only changes explicitly. Do not silently carry
untracked source files. Full R01–R14, 1.6, manual-window runtime, Legacy/RhsOnly
and Summary controls, hard stall handling and frozen settings remain unverified.
