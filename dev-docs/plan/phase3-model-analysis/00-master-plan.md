# Phase 3.5-0 — model reconstruction before numerical changes

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

Status: historical static-analysis closure. Scoped Phase 3.5-0 static
analysis and verification design complete. The NOT RUN entries below are
retained as the original closure snapshot, not the current implementation status.
See the [authoritative Phase 3.5 plan](../phase3.5-compatible-deflation/00-master-plan.md)
and [current handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).
See [simulation model reference](../../simulation-model/README.md).
Phase 3 benchmark evidence is the frozen comparison, not a claim that
every physical scenario passed.

## Goals and boundaries

Understand AO's implemented model and its invariants before modifying
deflation, coupling, or transport. Keep analysis broad and changes narrow.
This increment adds documentation only, with no source, tuning, build,
runtime or branch changes. Preserve upstream approximations separately
from introduced regressions. Do not silently redesign AO as a conservative
compressible CFD solver.

## Work sequence

1. **0a: model inventory and discrete equations.** Current increment:
   local state variables and pressure representations; base compressible
   stencil, signed closed-region balance, Legacy hierarchy; primary
   execution order and thermal/scalar ledgers. Pinned source references
   and original-vs-current source comparison. Second increment:
   [duct network](../../simulation-model/08-duct-network.md),
   [coupling units and stability](../../simulation-model/08-duct-coupling.md),
   [nozzle/choke pressure operators](../../simulation-model/08-nozzle-and-choke.md),
   and [duct transport/gas handoff](../../simulation-model/06-duct-transport.md).
   Third increment: [ground/roof/wall exchange](../../simulation-model/04-ground-and-wall-energy.md),
   [atmospheric transport](../../simulation-model/06-atmospheric-transport.md),
   and [boundary geometry](../../simulation-model/07-boundary-geometry.md).
   Fourth increment: [air movers, jets, shafts and forcing](../../simulation-model/08-air-movers-and-forcing.md)
   and [temporal integration](../../simulation-model/09-temporal-integration.md).
   Fifth increment: [planetary weather and map coupling](../../simulation-model/10-planetary-weather-and-map-coupling.md)
   and [preliminary integrated audit](../../simulation-model/11-integrated-model-audit.md).
   Sixth increment: [local producer inventory](../../simulation-model/12-local-source-and-ledger-contract.md),
   [verification contract](../../simulation-model/13-verification-contract.md),
   [A design](../phase3.5-compatible-deflation/phase-a-atmospheric-correction/design/01-phase35-a-design.md) and [C/B/D gates](../phase3.5-compatible-deflation/02-regression-matrix.md).
   Full planetary physics/shader audit and exhaustive third-party
   producer audit are deferred outside the duct fix.
2. **0b: mathematical audit.** Identify exactly which invariants are
   algebraic consequences of the implemented model and under what
   assumptions. Audit gradient/divergence consistency, source units,
   operator splitting, time scaling and coupled iteration stability.
   Keep separate observed regressions, upstream behavior, mathematical
   implications, and hypotheses requiring evidence. Frozen duct Y admits a
   Schur-complement derivation; its PSD property does not establish stability
   of the lagged sweep. Distinguish absence of duct response on a correction
   support from exclusion by coarse eligibility. Audit the h-dependent
   pressure/transport conversion, which agrees at the measured Phase 3 a=2
   but is not verified for other settings. Keep thermal capacity proxies,
   delayed wall leakage, unweighted scalar budgets and normalized gas
   diffusion distinct. Pressure, oxygen and scalar diffusion do not all
   share the same face geometry; audit oriented vents. Distinguish ordinary
   mover demand-limited mixing from the nozzle's solved rate and actual
   transported volume. Record shaft/beam/vortex pressure writes after
   projection. The temporal domain has a different pressure operator,
   not a finer compressible solve; audit source ledger scopes, coupling
   blend, reflux clipping and core/global rebase disagreement. Preserve
   the production compressible/temporal exclusion. Freeze or log the
   planetary frame and ambient reference pressure for local balance checks;
   distinguish a reference-gauge shift from actual boundary exchange.
3. **0c: diagnostic and verification specification.** Start with pure
   manufactured operator checks: closed-region signed residual/thermal
   balance, scoped advection proxy restoration, then duct/nozzle/boundary
   interactions. Define stage/units/reference/geometry and independent
   checker before instrumenting. Use existing simulation observation
   contract. Establish a matched baseline before algorithm changes.
   Only request live replays for questions not resolved by source and
   deterministic tests. The independent
   [duct algebra checks](../../simulation-model/checks/check_duct_model.py)
   cover the derived frozen model only. The independent
   [ground/transport checks](../../simulation-model/checks/check_ground_transport.py)
   cover scoped exchange identities and diffusion counterexamples. The
   [temporal/source checks](../../simulation-model/checks/check_temporal_sources.py)
   cover relaxation, schedule, device and reflux identities/counterexamples.
   The [planetary boundary checks](../../simulation-model/checks/check_planetary_boundary.py)
   cover selected dry-coordinate, publication and gauge-reference identities.
   The [integrated manufactured checks](../../simulation-model/checks/check_integrated_model.py)
   test restricted coarse correction and support counterexamples.
   None of these are native source-linked tests. The proposed schemas,
   reference solver and predeclared numerical gates are specified in
   chapter 13; native capture and live baseline remain NOT RUN.

## Implementation gates before changing the Phase 3.5-A solver

- Frozen operator and source conventions documented and independently
  reproducible; all assumptions and excluded terms identified.
- Explicit correction support for nonducted regions, with boundary/nozzle
  interactions and active/inactive duct dispatch considered.
- Independent tests of signed regional residual, full local residual and
  relevant state/ledger response. Tolerances to be established from the
  precision, units and reference solver, not selected after observing a pass.
- Do not equate projected residual, pressure-flow recording consistency,
  Q_air proxy, actual mass conservation, or runtime success.
- Phase 3 reproducer and performance artifacts retained; no change of
  default solver. R14-C failure remains open. No higher stiffness live
  escalation until a safe protocol exists.

## Static study closure

| Work | Status |
| --- | --- |
| 0a model inventory within duct project scope | COMPLETE (static) |
| 0b scoped mathematical audit | COMPLETE (static and manufactured checks) |
| 0c reference/capture and validation design | COMPLETE (design only) |
| Native capture implementation and reference baseline | NOT RUN |
| A implementation / runtime gates | NOT RUN |
| Inherited-model and full planetary/GPU audits | DEFERRED |

The five independent Python check scripts were rerun in the sixth
documentation increment: 51/51 manufactured checks passed (9 duct,
8 ground/transport, 12 temporal/device, 10 planetary, 12 integrated).
These counts exclude any earlier ad hoc notebook tests and native tests.
A baseline-first implementation gate remains mandatory. The project must
not infer physical-model validity, upstream approval, or new runtime PASS
from static closure. Review the proposed tolerances and implementation
scope before native candidate runs.

## Follow-up order (proposed)

3.5-A: compatible nonducted convergence acceleration.
3.5-C: robust base pressure-flow coupling (not dependent on coarse eligibility).
3.5-B: excluded/open/nozzle conditions and dynamic/choke integration.
3.5-D: scoped physical budgets and comprehensive numerical regression.
Phase 4: optimize a validated operator, using the Phase 3 performance baseline.

If analysis shows that exact physical conservation requires changing
fundamental state variables, document that as a separate design decision,
not an implicit requirement to rewrite the entire simulation in this fix.
