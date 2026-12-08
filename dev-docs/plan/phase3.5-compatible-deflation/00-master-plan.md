# Phase 3.5 — Numerically consistent deflation integration

Status: implementation in progress. **This directory is the canonical Phase
3.5 implementation plan.** Keep the scoped static model analysis in
[Phase 3.5-0](../phase3-model-analysis/00-master-plan.md); physics derivations
and producer ledgers remain in the [simulation model reference](../../simulation-model/README.md).

## Navigation and document ownership

- [Current progress and handoff](01-progress-and-handoff.md): read first when resuming; update on every logical work increment.
- [Regression matrix and original gates](02-regression-matrix.md): predeclared criteria and observed dispositions; preserve historical failures and NOT RUN items.
- [Decisions and backlog](03-decisions-and-backlog.md): algorithm choices, rejected alternatives and deferred work; no implicit new prerequisites.
- [Phase A records](phase-a-atmospheric-correction/README.md), [Phase C records](phase-c-base-coupling/README.md), [Phase B](phase-b-dynamic-topology/README.md), [Phase D](phase-d-physical-accounting/README.md), and [common evidence](evidence/README.md).

- [A/C integration and cleanup audit](04-ac-integration-and-cleanup.md): consolidated maintenance boundary and inherited implementation; does not close A's integrated gate or reopen C.

## Fixed execution order

| Stage | Status / gate |
| --- | --- |
| 3.5-0 static reconstruction | COMPLETE within documented scope |
| 3.5-A atmospheric correction and MultiAggregate | Bounded numerical investigations complete; integrated candidate acceptance remains open |
| E4 | Measurement milestone COMPLETE; no performance parity claim |
| 3.5-C base coupling | COMPLETE within frozen passive scope: nominal and injected rollback passed; historical no-coarse control FAIL retained; integrated bounded R14-C divisor 1 and 128 PASS; managed no-coarse dense-reference 8/8 and full suite 29/29 PASS |
| 3.5-B dynamic/excluded conditions | B01–B03b bounded complete; B04 inter-step SOR24 scoped closure committed `3fb1da7`; powered WeightedJacobi23 deferred HOLD; actual changing affine epoch gate carried to B05/B06; B05a 10/10 controls accepted; B05b bounded Sky/Open SOR24 and R05 sentinel PASS (0004/0005 same binary); B05c next, B06 NOT RUN |
| 3.5-D physical accounting and integrated regression | NOT RUN pending B/C |
| Phase 4 | BLOCKED pending accepted numerical operator |

Phase 3.5-C precedes B because the base solver must not depend on eligible coarse
support. E4 remains closed. New experiments may be added only if needed to close
an existing gate or explicitly approved; do not expand the critical path with
optional optimization. Keep Legacy default and production promotion blocked.

## Scope amendment (user decision, 2026-12-07)

The historical `AO_Test` save and its exact 31-cell reproduction are excluded
from acceptance across all phases (including B, D and final review). They
remain historical observations, not PASS. Generalized R01 high-pressure
decay, B v3 defect reproduction, R14-C and other controlled regressions remain
in scope. No requirement to obtain or replay the original save. This explicit
amendment supersedes historical plan language without deleting its evidence.

## Scope amendment (owner decision, 2026-12-08; 0018)

The B04 inter-step SOR24 candidate is the critical path. Powered/dynamic
WeightedJacobi23 qualification is explicitly deferred, not passed; keep the
existing managed and passive B03b support and reject unsupported Native
selection. It is not a prerequisite to B05/B06/D for the bounded SOR path.
Do not infer actual changing in-solve affine epochs from six no-op updates
(epoch 1). Carry this mandatory gate into B05, resolve by B06 before B/D
integrated acceptance. See [59](phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md).
No change to original numerical gates, production default or physical scope.

## Goal

Restore the useful convergence acceleration of the existing AO enclosure/
aggregate hierarchy on duct-enabled engines without reintroducing inconsistent
pressure/flow updates. Treat this as numerical compatibility, not merely a
runtime optimization. Preserve the validated isolated v4 path for A/B and rollback.

## Design and investigation

At fixed linearization, write `B = A + S Ys S^T`, `r = b - Ap - S F(p)`, with
`F(p) = F0 + Ys S^T p`. Each retained coarse level with basis Z must use
`Z^T B Z` and `Z^T r`, evaluated on the actual current pressure, including
boundary couplings and exact duct contributions. No extra unit conversion.

Inspect `DeflateEnclosures`, `DuctsCoarseBegin/Block/Enclosures/End`, and
`DeflateRegionMeans`. Reuse connectivity/aggregate arrays where valid; the
legacy first aggregate block already approximates the coupled operator, but
its later independent enclosure shift omits duct response in the denominator.
The fallback region-mean residual also omits ducts. Do not simply enable either
unchanged alongside the new correction or perform both legacy and native port
adjustments. Nozzle-touched groups and sky/open boundaries need explicit handling.

Compare candidate designs:

- A consistent coupled aggregate solve, including unducted aggregates; refresh
  residual after each correction and record final flow only once.
- A two-level hierarchy with coupled enclosure correction using the same
  operator and fresh residual after aggregate updates, if justified by measured
  finite-iteration convergence. An exact aggregate solve whose basis spans the
  enclosure basis makes an additional enclosure projection redundant in exact
  arithmetic; a limited approximate solve need not. Test, do not assume.
- A conservative hybrid acceleration for unrelated regions only, if coupling
  boundaries and exclusion rules can be proven consistent. Avoid independent
  scalar shifts that ignore cross-block response.

Choose the simplest design that meets the measured numerical gates. Review
fixed-linearization assumptions, topology changes, nozzle/choke interactions,
pressure-buffer ownership, and rollback/flow consistency before implementation.
Keep algorithm changes isolated from packed SOR, adaptive scheduling, broad
caching and physical model changes. Initial legacy fallback is not a general
safety fallback for the original unstable duct case.

## Acceptance and deliverables

Derive matrix/residual identities and verify against independent dense reference
or numerical derivative; test cross-level coupling, multiple networks, open
boundaries, singularity, cap and rollback. Re-run Phase 3 scenarios, especially
mixed maps, large rooms/narrow passages, nozzle/sky/temporal and topology changes.
Show restored nonselected-region convergence compared with the isolated reference
without loss of stability or exact final flow; no-duct dispatch stays unchanged.
Choose numerical tolerances and baselines from Phase 3 before implementation.
Deliver design decision record, isolated code/test commits, and controlled
comparison. Keep Legacy default until final review. Phase 4 entry requires
accepted numerical design and regression results, not merely faster timing.

## B03b and B04 closure boundaries (2026-12-08)

The [bounded B03b closure](phase-b-dynamic-topology/43-b03b-closure.md),
[technical summary](phase-b-dynamic-topology/44-b03b-technical-summary.md)
and [historical B04 entry](phase-b-dynamic-topology/45-b04-handoff.md) preserve
prior evidence. The [B04 closure and B05 entry](phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md)
is the scope closure companion; [B05a control contract](phase-b-dynamic-topology/60-b05a-boundary-controls.md) records the control procedure; [B05a/b closure and B05c handoff](phase-b-dynamic-topology/63-b05b-open-implicit-block.md#0005-reviewed-result-and-b05c-entry) is the current execution entry. B04 scope amendment does not
satisfy the entire B gate. B05/B06 and D require their original evidence,
including actual changing affine epochs. No production promotion, C reopen,
Phase 4 entry or common-source relocation.
