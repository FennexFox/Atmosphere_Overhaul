# Phase 3.5 — Numerically consistent deflation integration

The [development roadmap](../README.md) owns the project goal and sequence.
This plan describes the Phase 3.5 design. The [static reconstruction](../phase3-model-analysis/00-master-plan.md)
and [model reference](../../simulation-model/README.md) document the original equations and producers.

## Navigation and document ownership

- Start with [01 — live handoff](01-progress-and-handoff.md#current-decision). Read [05 — playability review](05-playability-review.md) for rationale and [03 — owner decisions](03-decisions-and-backlog.md#owner-decisions) for scope.
- Use [02 — acceptance contract](02-regression-matrix.md) for the exact gates. Trace supporting observations through the [B topic index](phase-b-dynamic-topology/README.md).
- See [A](phase-a-atmospheric-correction/README.md), [C](phase-c-base-coupling/README.md), [A/C integration](04-ac-integration-and-cleanup.md), [D](phase-d-physical-accounting/README.md) and [evidence](evidence/README.md) for stage-specific records.

## Fixed execution order

3.5-0 reconstruction → A atmospheric correction → E4 measurement → C base coupling → B dynamic conditions and integrated A/B → D physical accounting and consolidated regression → Phase 4 optimization.
C precedes B because the base solver must work without an eligible coarse basis.
Use new experiments to close an identified gate or pursue an explicitly approved investigation.
See [scope and platform decisions](03-decisions-and-backlog.md#owner-decisions) for exclusions and deferrals.

## Goal

Prevent growing duct oscillations while keeping mixed maps playable.
Retain the useful convergence of the enclosure and aggregate hierarchy
where needed for accurate pressure and transport. The
[reviewed comparison](05-playability-review.md#work-order-after-challenge)
is a proposal subject to owner decisions. Test feasibility
early because delayed updates change the inputs. Production optimization
still requires numerical acceptance. Retain isolated v4 for controlled
comparisons on fresh state. Never switch paths on a partially mutated step.

## Design and investigation

The designs below explain the original alternatives and mathematical
constraints. The [handoff](01-progress-and-handoff.md) identifies which
questions still affect delivery. Do not restart the full design search
or repeat past runs on the strength of this section.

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
