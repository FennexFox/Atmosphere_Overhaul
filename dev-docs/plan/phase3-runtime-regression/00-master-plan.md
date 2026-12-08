# Phase 3 — Controlled runtime regression

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

Status: entry harness committed at `b44c45e62aa9dffe8655b42ac39c7861b0aa9ff8`
and exercised on RimWorld 1.7.5028 rev893. Phase 3 onward targets 1.7 only;
1.6 compatibility verification is out of scope (retain the shared source tree).
Commit 02 starts with Legacy trajectory support and matched basic duct controls. Prepared A/C,
repeat replay, warm-up/measurement, progress and 4 kPa smoke evidence are recorded
in [01-validation](01-validation.md). See [01-runtime-harness](01-runtime-harness.md)
and [usage](../../../Tests/RuntimeRegression/README.md). Phase 2 merged into
`develop` at `f46bc2013edd7182094cce39f3a6e3184e088c13`. No R01–R14 scenario
PASS or solver change is claimed by this increment.

## Goal and dependencies

Establish whether the native reference solver fixes the original instability and
preserves appropriate pressure/flow/temperature response under controlled
conditions; identify the effect of bypassing existing coarse acceleration on
unrelated regions. Complete Phase 2 linked C# tests and build/deploy before entry.
Use the frozen native reference revision as a comparison path for later phases.

## Plan

1. Run the standalone native-linked harness and Python checks, record exact
   source and build/deploy identity. Freeze disposable starting saves, settings,
   mods and scripted/manual event sequence. Reuse a matched initial save per run.
2. Execute R01–R14 from the canonical
   [regression procedure](../phase2-native-duct-pressure/02-regression.md).
   Prioritize original large overpressure, fan shutdown, grille closure,
   disconnection/reconnection, no-duct/inactive control, mixed unducted large
   rooms/narrow passages, open/sky regions, nozzle and temporal patch paths,
   and Jacobi/nonmultiple-of-eight iteration budget. Repeat smoke scenarios in
   controlled runs; existing samples are evidence, not completed R01–R14 tests.
3. Compare Legacy, RhsOnly, CoupledCoarse and (where safe and available) Harmony
   v4. Stop destructive legacy runs early; do not mix those with steady-state
   performance comparisons. Observe pressure/flow/temperature trajectories,
   local residuals, projected residual and recorded exact flow. Compare regions
   by stable coordinates, not regenerated component IDs. Explicitly check
   pressure recovery time and local spatial gradients, not only final residual.
4. Record any gaps in instrumentation. For mixed maps, measure nonselected
   regions with the same equation scope; add narrowly scoped diagnostics if
   required, separately reviewed. Nozzle-excluded residuals are not the full
   equation; primary-engine diagnostics do not cover every temporal engine.
5. Run matched warm-up and fixed-window Summary/Detailed performance sessions
   with numerical diagnostics disabled; report separately by mode and workload.
   Use median/mean/tails, allocation and path counts; repeat to quantify noise.

## Automation increment and follow-up sequence

The first increment combines a single-map completed-cycle state machine,
isolated Quicktest/explicit replay launcher, and initial A/C generated fixtures.
Prepare the fixture once, save neutral geometry and a hash-bound sidecar, then
reload that exact fixture in each measurement process; never reconstruct on
measurement replay. The neutral initialization is not a steady-state proof.
C has two large sealed lobes joined by a parametrized narrow open corridor,
with an independent duct room on the same engine. The default duct/exterior
port pressure difference and A/B difference are each 200 Pa; both are
configurable, with a separate opt-in 4000 Pa duct stress case for R01.
The initial A/C harness functionality has been exercised and committed. A matched
three-way A control at 200 and 4000 Pa completed; neither condition reproduced
Legacy runaway. Passive B2/B two/three-room controls have been exercised.
The next follow-up extends those fixture names to v2 with an exhaust fan and
cycle-boundary commands; retain v1 evidence, prepare new B2/B bases. See
[02-basic-duct-controls](02-basic-duct-controls.md). Fan implementation requires
1.7 build and runtime validation. The rest of the sequence is dynamic grille/door/duct actions; no-duct/open and mixed-region diagnostics;
nozzle/temporal/Jacobi and stiffness; controlled performance; consolidated
scenario report and Phase 3.5 requirements. Keep measurement instrumentation
separate from numerical algorithms and do not mark scenarios complete solely
from a successfully exported window. The new launcher does not yet support
all scenarios or freeze external world/pawn behavior. The next increment should add matched basic duct controls and scripted events;
retain separate numerical and timing windows.

## Gates and deliverables

Use the canonical matrix's gates, including bounded physical response, no
nonfinite values/errors, correct final recordings, and expected legacy dispatch
for inactive ducts. The projected threshold 1e-6 is an empirical reference,
not a universal criterion; document valid caps/rejections rather than conceal
them. Compare cell-level residuals and recovery against a matched legacy or
high-iteration reference when feasible, with explicit tolerances chosen before
judging results. Do not claim full conservation from pressure diagnostics.

Deliver a per-scenario PASS/FAIL/NOT RUN/BLOCKED report with revision, evidence,
settings and caveats; matched performance baseline; prioritized regression
list and Phase 3.5 requirements. Investigate any unexplained instability before
advancing. Known nonselected-region convergence regression may be carried
explicitly into Phase 3.5 with reproducible evidence and review; not silently
waived. Do not start performance tuning or change default solver here.
