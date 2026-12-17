# B03b repository documentation and cleanup audit — 0043

> Historical audit at the B03b boundary; subsequent B04 scope and audit are recorded in [59](59-b04-closure-and-b05-handoff.md).

## Audit scope and method

Review source: `B03b-closure-review-20261208-122818.zip`, actual developer
HEAD `b5d346c7fcc18dfc6fb76513a9f3e79d6496e252` plus 0041 worktree;
617 selected text/source members (129 document-like members, 128 Markdown
and one text metadata file), 1391 tracked paths, no omissions/symlinks within
export selection. Apply exact 0042 patch on those source files and verify the
actual final regression archive diff: 20 tracked postimages/deletions and
nine new-file identities agree, including CRLF/LF normalization for the
Windows checkout. The audit covers all 130 Markdown documents at that point
and `About/PublishedFileId.txt` (Workshop metadata; no change). Binary assets,
generated outputs and external developer tools are not documentation targets.

All Markdown files were read for status/phase/solver/command references and
local Markdown-link destinations; current gate/status/navigation, B03b
technical descriptions and relevant existing model/validation docs were
reviewed against the retained code and accepted records. Historical files
are deliberately not rewritten as if later experiments had happened at
that earlier date; add a current-status pointer where stale instructions
could be read independently. Unchanged documents remain either unrelated,
pinned source-model derivations, historical evidence with existing context,
or future plans with still-valid restrictions. This is a project-status,
source-interface and documentation consistency audit, not a new proof of
every equation or external URL. The local-link scan checks repository path
and simple heading anchors; it is not a full Markdown renderer. The single
apparent missing link `Tg-Ta` in the indented thermal equation in
`04-ground-and-wall-energy.md` is mathematical notation, not a link.

## Current documentation ownership

- [Closure report](43-b03b-closure.md): accepted gates, actual evidence IDs,
  numerical outcomes, failed attempts and limits.
- [Technical summary](44-b03b-technical-summary.md): retained equations,
  schedule, ownership, call paths, reset fix and regression boundaries.
- [B04 handoff](45-b04-handoff.md): standalone next-agent instructions,
  reproducible commands, original scenario gates and owner non-goals.
- [Master plan](../00-master-plan.md), [handoff](../01-progress-and-handoff.md),
  [matrix](../02-regression-matrix.md) and [decisions](../03-decisions-and-backlog.md)
  own live status. All dated experiment records retain original FAIL/HOLD/NOT RUN.

## Temporary-file and structure disposition

| Category | Final treatment |
| --- | --- |
| One-shot Native manufactured probe | Removed in 0042; override entry removed; `B03B_MANUFACTURED` reserved zero, reject stale nonzero request. Reproduce historical execution at pre-cleanup checkpoint. |
| Stale original B03b locations | Seven partials relocated to `Regression/B03b/`; eight old C# paths removed (including retired manufactured file); actual build-staged identities verified. |
| Core | GuardedPortBlock, DynamicGuardedSolve, DynamicOperatorEpoch, DynamicStateCheckpoint, Native adapter and ordinary choke reset fix retained. No unrelated relocation. |
| Regression hooks | Retain explicit owned-fixture authentication, observation, candidate, rollback and transport partials. Still in shared assembly, not a general production API; deleting them would invalidate reproducibility. |
| Offline historical scripts | Retain `screen_b03b_*`, manufactured inspectors/tests and accepted evidence readers. Pretransport helper is imported by transport verifier; do not remove shared dependencies. |
| Historical records | Retain in Git; distinguish snapshot status from live handoff. No external ZIP bytes committed. |
| Local artifacts | Downloads patches, ZIPs, exporter/verifier are external work artifacts, not repository sources. Preserve accepted evidence archives in a dedicated external archive directory with their original hashes; optional deletion of superseded download copies only after verifying backups. Do not delete user saves or unrelated files. |
| Generated tracked bin/obj and assembly changes | 0042 archive shows 301 status lines, 29 approved source/docs paths and 272 generated-path lines. Exclude all generated files from commits; do not silently revert pre-existing or unrelated generated changes. Use owner-approved artifact cleanup separately, never `git clean -fdx` or blanket reset. |

The reviewed cleanup changes are complete within B03b scope. B04 is responsible
for generalizing the Native adapter/prepare identity, not silently bypassing
its remaining regression restrictions. Source/assembly separation beyond the
retained regression layout, production optimization, and C#/WebGPU relocation
remain separate tasks. No further Native campaign is required merely for
closure documentation. Final commits are explicitly staged by verified paths.

## Per-file Markdown disposition (130 reviewed inputs)

Paths are repository-relative. `Updated` includes current-status and historical
context pointers; `Retained` means no B03b-specific edit needed in this pass.
Three new technical/closure/handoff documents and this audit are additional
outputs, not part of the input count.

| Document | Disposition |
| --- | --- |
| `1.6/Source/AtmosphereOverhaul/Regression/B03b/README.md` | Retained — 0042 current layout |
| `README.md` | Updated — current status/navigation or implementation delta |
| `Tests/CoupledPressure/README.md` | Retained — still-valid procedure or unrelated reference |
| `Tests/RuntimeRegression/EXPORT.md` | Updated — current status/navigation or implementation delta |
| `Tests/RuntimeRegression/README.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/plan/README.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/plan/phase0-development-environment/00-master-plan.md` | Retained — prior development/measurement phase |
| `dev-docs/plan/phase1-native-performance/00-master-plan.md` | Retained — prior development/measurement phase |
| `dev-docs/plan/phase1-native-performance/01-implementation.md` | Retained — prior development/measurement phase |
| `dev-docs/plan/phase1-native-performance/02-validation-status.md` | Retained — prior development/measurement phase |
| `dev-docs/plan/phase2-native-duct-pressure/00-master-plan.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase2-native-duct-pressure/01-implementation.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase2-native-duct-pressure/02-regression.md` | Retained — still-valid procedure or unrelated reference |
| `dev-docs/plan/phase2-native-duct-pressure/03-experiment-history.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-model-analysis/00-master-plan.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-model-analysis/README.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/00-master-plan.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/01-runtime-harness.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/01-validation.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/02-basic-duct-controls.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/03-advanced-scenarios.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/04-special-settings.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/04-stiff-port.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/05-temporal-compatibility.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/05-temporal-validation.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/06-performance-baseline.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/06-validation-closure.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/07-review-hardening.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/08-native-failure-probes.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3-runtime-regression/09-review-validation-closure.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/00-master-plan.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/plan/phase3.5-compatible-deflation/01-progress-and-handoff.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/plan/phase3.5-compatible-deflation/02-regression-matrix.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/plan/phase3.5-compatible-deflation/03-decisions-and-backlog.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/plan/phase3.5-compatible-deflation/evidence/E4/21-e4-performance-protocol.md` | Retained — historical evidence / E4 closed |
| `dev-docs/plan/phase3.5-compatible-deflation/evidence/E4/22-e4-performance-results.md` | Retained — historical evidence / E4 closed |
| `dev-docs/plan/phase3.5-compatible-deflation/evidence/README.md` | Retained — historical evidence / E4 closed |
| `dev-docs/plan/phase3.5-compatible-deflation/evidence/baseline/03-e1-isolated-baseline.md` | Retained — historical evidence / E4 closed |
| `dev-docs/plan/phase3.5-compatible-deflation/evidence/baseline/03-e1b-restricted-coupled-capture.md` | Retained — historical evidence / E4 closed |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/README.md` | Retained — A scope unchanged |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/design/01-phase35-a-design.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/design/04-restricted-atmospheric-support.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/design/05-atmospheric-correction-first-increment.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/design/07-coupled-multi-aggregate-first-increment.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/experiments/06-multi-aggregate-roundoff-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/experiments/06a-rejection-and-roundoff-diagnostics.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/experiments/08-expanded-multi-aggregate-regression.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/experiments/09-multi-aggregate-stored-energy-guard.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/experiments/11-frozen-roundoff-history-audit.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/experiments/12-frozen-sor-arithmetic-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/experiments/13-frozen-coarse-arithmetic-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/experiments/14-frozen-precision-intervention.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/experiments/15-frozen-correction-schedule-experiment.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/experiments/16-frozen-schedule-holdout.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/experiments/17-native-frozen-post-smoothing.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/experiments/18-native-post-smoothing-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/experiments/19-frozen-terminal-projection-experiment.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/verification/10-multi-aggregate-runtime-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/verification/20-native-terminal-projection-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/01-dynamic-operator-audit.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/02-coefficient-epoch-contract.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/03-b02-managed-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/04-b03a-windowed-epoch-schedule.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/05-b03a-managed-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/06-b03b-native-transaction.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/07-b03b-rw17-compile-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/08-b03b-native-baseline-protocol.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/09-b03b-baseline-observations.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/10-b03b-native-sweep-choke-observation.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/11-b03b-native-observation-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/12-b03b-detached-nonunit-protocol.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/13-b03b-detached-nonunit-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/14-b03b-reset-reconciliation.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/15-b03b-reset-reconciliation-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/16-b03b-live-input-screen.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/17-b03b-live-projection-pilot.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/18-b03b-live-first-rejection.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/19-b03b-live-background-pressure.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/20-b03b-live-projection-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/21-b03b-pretransport-screen.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/22-b03b-candidate-projection-gate.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/23-b03b-native-candidate-projection.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/24-b03b-native-candidate-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/25-b03b-native-rollback-protocol.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/26-b03b-native-rollback-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/27-b03b-limited-native-transport.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/28-b03b-transport-region-guard.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/29-b03b-native-transport-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/30-b03b-jacobi-smoothing-screen.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/31-b03b-weighted-jacobi-projection.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/32-b03b-weighted-jacobi-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/33-b03b-weighted-jacobi-rollback.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/34-b03b-weighted-jacobi-rollback-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/35-b03b-weighted-jacobi-transport.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/36-b03b-weighted-jacobi-transport-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/37-b03b-nominal-no-op-control.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/39-b03b-nominal-no-op-verification.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/42-b03b-regression-isolation.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/README.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-c-base-coupling/README.md` | Retained — C closure and reference unchanged |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-c-base-coupling/design/23-base-coupling-stationary-study.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-c-base-coupling/design/25-guarded-implicit-port-candidate.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-c-base-coupling/experiments/24-native-base-sweep-probe.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-c-base-coupling/experiments/26-r14-c-bounded-protocol.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-c-base-coupling/experiments/27-c-closure.md` | Updated — historical snapshot pointer |
| `dev-docs/plan/phase3.5-compatible-deflation/phase-d-physical-accounting/README.md` | Retained — D remains NOT RUN |
| `dev-docs/plan/phase4-performance-optimization/00-master-plan.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/plan/phase5-upstream-review/00-master-plan.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/simulation-model/01-state-variables.md` | Retained — pinned model reference; no B03b equation change |
| `dev-docs/simulation-model/02-pressure-operator.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/simulation-model/03-execution-order.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/simulation-model/04-ground-and-wall-energy.md` | Retained — pinned model reference; no B03b equation change |
| `dev-docs/simulation-model/05-thermodynamics.md` | Retained — pinned model reference; no B03b equation change |
| `dev-docs/simulation-model/06-atmospheric-transport.md` | Retained — pinned model reference; no B03b equation change |
| `dev-docs/simulation-model/06-duct-transport.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/simulation-model/07-boundary-geometry.md` | Retained — pinned model reference; no B03b equation change |
| `dev-docs/simulation-model/08-air-movers-and-forcing.md` | Retained — pinned model reference; no B03b equation change |
| `dev-docs/simulation-model/08-duct-coupling.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/simulation-model/08-duct-network.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/simulation-model/08-nozzle-and-choke.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/simulation-model/09-temporal-integration.md` | Retained — pinned model reference; no B03b equation change |
| `dev-docs/simulation-model/10-planetary-weather-and-map-coupling.md` | Retained — pinned model reference; no B03b equation change |
| `dev-docs/simulation-model/11-integrated-model-audit.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/simulation-model/12-local-source-and-ledger-contract.md` | Retained — pinned model reference; no B03b equation change |
| `dev-docs/simulation-model/13-verification-contract.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/simulation-model/README.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/simulation-validation/README.md` | Updated — current status/navigation or implementation delta |
| `dev-docs/simulation-validation/architecture.md` | Retained — existing validation contract; current delta in index |
| `dev-docs/simulation-validation/extension-guide.md` | Retained — existing validation contract; current delta in index |
| `dev-docs/simulation-validation/observation-contract.md` | Retained — existing validation contract; current delta in index |
