# Duct pressure coupling — development roadmap

Start with the [live decision](phase3.5-compatible-deflation/01-progress-and-handoff.md#current-decision)
and [next action](phase3.5-compatible-deflation/01-progress-and-handoff.md#resume).
The handoff owns work order. This roadmap owns the destination and dependencies.

## Goal and sequence

Stop growing airflow reversals and cooling when ducts connect complex rooms.
Deliver a reviewable RW1.7 fix that preserves AO's physical model, unrelated
rooms, inactive paths and existing saves. A player must be able to open a
vent, operate a fan, change a connection and keep playing without runaway
flow, accumulating simulation delay or lost transfers. Demonstrate those
properties together on an identified build.

**Continue at Phase 3.5-B.** The [playability review](phase3.5-compatible-deflation/05-playability-review.md)
shows why this phase needs an early ordinary-play check. In the B v4 control,
Immediate GMRES calmed the vent but took 730 game ticks for the same 40
cycles that took Legacy 276. Different elapsed time changes the forcing.
Check whether a safe, accurate path can keep up before broad validation.

### Remaining delivery plan

| Phase | Decision and output for the next phase | If evidence falls short |
| --- | --- | --- |
| [3.5-B — dynamic coupling and integrated A/B](phase3.5-compatible-deflation/00-master-plan.md#phase-b--from-reproduction-to-play) | Which implementation can safely address the failure in play? Compare on identical inputs, challenge known failures, then seek an ordinary Normal-speed RW1.7 demonstration on B v4 and a second complex layout. Verify [Normal recovery](phase3.5-compatible-deflation/03-decisions-and-backlog.md#b10-0263-owner-decision--2026-12-14) including control response, material inputs and actual transfers. Deliver one identified candidate with the applicable B/C and integrated A/B results. | Stop an unpromising approach early. Bring unresolved cost, coverage or safety trade-offs to review before expanding scope. |
| [3.5-D — physical accounting and regression](phase3.5-compatible-deflation/phase-d-physical-accounting/README.md) | Does the same path preserve accepted transfers and physical behavior over time? Deliver D01–D10 accounting and R01–R14 dispositions with explicit limitations. | Trace the first discrepancy. Return numerical or execution failures to B. Review model changes separately. |
| [4 — sustained performance](phase4-performance-optimization/00-master-plan.md) | Can the accepted implementation sustain the proposed play conditions? Deliver matched timings, supported workload evidence and reviewed limits. Include whole-simulation work for Fast and Superfast under [0231](phase3.5-compatible-deflation/03-decisions-and-backlog.md#b10-0231-owner-decision--2026-12-14). Include the [bounded variable TimeStep comparison](phase4-performance-optimization/00-master-plan.md#bounded-variable-timestep-for-accelerated-play) in 4-B. Optimize only demonstrated bottlenecks. | Revisit affected gates or seek a decision on the measured trade-off. |
| [5 — final verification, upstream contribution and release preparation](phase5-upstream-review/00-master-plan.md) | Does the staged package still solve the problem? Prepare the upstream patch and PR, release candidate, installation checks, player notes and tested rollback. Report review and release readiness separately. | Return regressions to their owning phase. PR submission, activation and publishing each need authorization. |

This sequence assigns work. The [owner decisions](phase3.5-compatible-deflation/03-decisions-and-backlog.md#owner-decisions)
govern scope and the [regression matrix](phase3.5-compatible-deflation/02-regression-matrix.md)
governs acceptance. A promising result supports the next review. It grants
no new run, default change or waiver. Keep the historical AO_Test save
excluded and generalized R01 in scope.

### Groundwork to reuse

| Phase | What carries forward |
| --- | --- |
| [0 — development environment](phase0-development-environment/00-master-plan.md) | Isolated RW1.7 build and deployment. Preserve shared sources under the [platform decision](phase3.5-compatible-deflation/03-decisions-and-backlog.md#owner-platform-priority-2026-12-09). |
| [1 — instrumentation](phase1-native-performance/00-master-plan.md) | Reuse the protocol. Its [smoke evidence](phase1-native-performance/02-validation-status.md) left the original controlled comparison open. Measure matched baselines for the actual candidate. |
| [2 — Native duct pressure solver](phase2-native-duct-pressure/00-master-plan.md) | Merged v4 reference, 7/7 harness checks, [original failure](phase2-native-duct-pressure/03-experiment-history.md#problem-and-reference-experiments) and [canonical R01–R14 procedures](phase2-native-duct-pressure/02-regression.md). |
| [3 — runtime regression](phase3-runtime-regression/00-master-plan.md) | Bounded RW1.7 [closure](phase3-runtime-regression/06-validation-closure.md) and [post-review baseline](phase3-runtime-regression/09-review-validation-closure.md). Retain FAIL and NOT RUN wherever later evidence did not resolve them. |
| [3.5-0, A, E4 and C](phase3.5-compatible-deflation/00-master-plan.md#starting-point) | [Static reconstruction](phase3-model-analysis/README.md), support and storage checks, cost measurements and bounded base coupling. Reopen only dependencies affected by the candidate. |

## Document ownership

Use the [Phase 3.5 guide](phase3.5-compatible-deflation/00-master-plan.md#navigation-and-document-ownership)
for stage records. Keep a single live handoff. Update it at each verified
boundary and record approvals or gate changes in their owning documents.
Historical plans and results retain their original revision and scope.

## Shared working rules

Use small, reviewable commits. Record the revision, relevant dirty inputs
and test results. For runtime evidence include loaded DLL identity, game
version, mod list, solver configuration, clocks and save or scenario.
Keep a clean Legacy/reference path available for comparison on fresh state.
Keep local tools, saves, logs, binaries, generated objects and machine-specific
paths outside upstream changes. Do not mutate Workshop files or activate both
AO copies sharing the same package ID. Use disposable saves.

Preserve shared 1.6/1.7 sources and existing runtime layout. No new save fields
or physical-model changes without explicit design review. Keep numerical
and performance diagnostics separate and off by default. Distinguish a
projected residual from full-cell convergence and both from physical mass/energy
conservation. Do not silently change old metric definitions. Record PASS, FAIL,
NOT RUN, HOLD or BLOCKED per scenario. Verify the requested outcome directly.

Proceed to the next phase only after review of the previous phase's gates.
Phase 3.5 and Phase 4 require separate design/implementation review. No automatic
upstream submission, production default switch, or release is authorized by this
roadmap.
