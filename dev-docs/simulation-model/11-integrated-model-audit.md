# Integrated model audit — initial disposition and test gates

> Historical implementation delta (2026-12-08, B04 closure): The original static-study dispositions below remain historical. Bounded C, B03b and B04 inter-step SOR24 are closed in their respective scopes; full B/A integrated and D physical gates remain open, including actual changing affine epochs. Powered WeightedJacobi23 is deferred HOLD. See [B04 closure / B05 entry](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md) and [current gates](../plan/phase3.5-compatible-deflation/02-regression-matrix.md).

Status: sixth increment, scoped static synthesis complete. The verification
contract and A design supersede the preliminary test outline where more
specific. Native validation remains NOT RUN. Read chapters 01–10 and the
Phase 3 scenario reports; this is not authorization for broad model changes.

## 1. Distinguish mathematical claims from physical claims

| Object | Checkable quantity | What the check cannot establish |
| --- | --- | --- |
| Frozen local pressure equation | signed cell residual and regional sum | continuity of final published velocity or conservation of true mass |
| Coupled coarse correction | projected residual Z^T r | full-space convergence, transient stability, physical state response |
| Frozen duct network | affine flow consistency, internal nodal balance, symmetry/PSD | nonlinear choke convergence or scalar inventory |
| Local scalar advection | scoped Q_air, vapor/mist/O2 sums | full-cycle mass/energy budget |
| Wall/floor exchange | pair sum or relative heat capacity proxy | SI energy including reservoirs and clipping |
| Device and duct transport | accepted volume, actual scalar/gas exchange, pending ledger | exact dry-air mass or enthalpy budget |
| Temporal patch | time tiling, merge/rebase order, scoped ledger | compressible fine-model equivalence or conservative flux matching |
| Planetary weather | session inventory and published boundary inputs | conservation across planetary/local interface |

The appropriate reference is the implemented operator and its explicit
assumptions, not the claim that AO solves fully conservative Navier–Stokes.
Physical validity and numerical equation fidelity require separate tests.

## 2. Disposition matrix

| Finding | Evidence class | Disposition |
| --- | --- | --- |
| R10 nonducted collective correction lost | Phase 3 comparative trace/Pilot + operator analysis | 3.5-A required |
| Legacy duct aggregate/enclosure correction interaction | Phase 3 trace + source | preserve reproducer; do not restore on coupled support blindly |
| R14-C stiff-port instability | controlled runtime failure + frozen iteration model | 3.5-C required; no unsafe escalation |
| R11Open/R12 excluded/nozzle transient response | Phase 3 measurements + selection logic | 3.5-B required |
| R05 topology-change transient and transport | limited runtime evidence | 3.5-B/D required checks |
| Duct pressure scaling vs scalar volume for a != 2 | derived conditional identity | measure before deciding; not explanation of fixed-a Phase 3 |
| Ambient gauge-reference change | direct assignment + conditional algebra | freeze/log ambient in 3.5 tests; separate baseline question |
| Projection L versus D G stencil mismatch | existing operator counterexample | baseline limitation; quantify, no automatic rewrite |
| Normalized gas/patch diffusion nonconservation | existing code + manufactured counterexample | separate transport study unless new regression demonstrated |
| Ground solar roof term always zero | existing code in managed and generated kernel | separate thermal-model review |
| Wall leakage ledger delayed | existing execution order | include pending source in validation; not necessarily defect |
| Duct equipressure/mixing approximation | existing source | preserve for this project unless explicit scope expansion |
| Temporal ledger scope mismatch and post-rebase scalar differences | existing source and counterexample | separate temporal review; preserve normal compressible exclusion |
| Planetary GPU parity and climate physics | partial source trace, no runtime checks | separate study; not a release requirement for duct solver |

An inherited behavior is not automatically deliberate, harmless, or acceptable;
an observed difference is not automatically a new regression. Keep disposition
separate from confidence. The proposed priorities are not upstream design approval.

## 3. First experiment design for 3.5-A (proposed, not executed)

Use existing C/R10 geometry and R09 inactive dispatch as a starting point.
Before modifying the solver, establish a manufactured frozen pressure-system
test at native coefficient scale and a matching runtime observation contract.

* Stage A: capture exact frozen A, b, pn, alpha/beta, face weights, S, F0, Y,
  native initial p, nozzles, choke/vent state, active mask, actual dt and a.
  Record the residual convention and actual precision; store full quantities
  or a lossless sparse representation, not only coarse residual.
* Identify correction support by graph, not a room name: no overlapping
  duct port response, nozzle footprint or dynamic coefficient assumptions.
  Check `S^T Z=0` on a proposed purely atmospheric support and cross-face
  terms; a region excluded by coupled-coarse eligibility is not necessarily
  duct-free. Connected enclosure/aggregate ownership can change after a
  door opens. Record topology version.
* Solve the same frozen linear system with an independent high-accuracy
  reference (small manufactured systems first). Compare signed per-region
  residual, norm of full residual, pressure error versus reference, and
  exact affine flow evaluations, not just correction acceptance.
* Compare Legacy/RhsOnly/CoupledCoarse and the proposed variant using
  the same initial state, actual simulation elapsed ticks and source inputs.
  Check R09 dispatch, R10 nonducted collective modes, the original
  duct-connected multi-aggregate reproducer, and topology transitions.
* For the thermal check capture absolute and gauge pressure, absolute
  temperature, consumed and pending thermal/volume ledgers, wall leakage,
  ambient frame identity and Pamb before/after. Freeze climate for a
  pure closed-region case; use an additional reference-shift case if needed.
  Use true closed or explicitly accounted boundary exchange.
* For local relative residuals use a defined denominator with a
  near-zero absolute fallback. Set numerical gates from reference accuracy,
  native float accumulation and scales before candidate runs. The earlier
  projected coarse threshold is not a universal full-system tolerance.

Do not require exact ideal-gas conservation of the entire local engine
as a prerequisite for 3.5-A. First establish that the modified solver
does not degrade the scoped pressure-equation and physical-proxy budgets.
Do not modify the default or change the tuning in the same comparison.

## 4. Later verification

For 3.5-C, assemble the frozen base-sweep error operator and examine
both spectral radius and finite-sweep gain; model changing nozzle/choke
coefficients separately. Verify against small exact solves. Test locally
implicit coupling or port blocks without relying on eligible coarse modes.
Define rollback/guard semantics before severe live runs. R14-C is a FAIL,
not a justification for escalating the manufactured stiffness limit.

For 3.5-B, compare dynamic choke/vent coefficient changes, rebuild
invalidation, open/sky boundaries and nozzle pump accepted rates versus
transport. Do not reuse a frozen reduced matrix after its coefficients
change. For 3.5-D, use independent stage-resolved ledgers, distinguish
transport from mixing/explicit sinks and external sources; record clipping
and pending queues. Full energy in joules may require additional model
decisions; do not invent an SI conversion for every scalar.

## 5. Closure and remaining evidence

The scoped local producer inventory is chapter 12; the independent
reference and diagnostic contract is chapter 13. The first A implementation
design and C/B/D gates are now under the [Phase 3.5 implementation plan](../plan/phase3.5-compatible-deflation/00-master-plan.md).
The following closure text is the historical static-study snapshot; see the
[current handoff](../plan/phase3.5-compatible-deflation/01-progress-and-handoff.md) for later evidence.
Phase 3.5-0a/b/c static reconstruction, algebraic audit and verification
design are complete within the duct project boundary. The required
source-linked checks, frozen native capture and matched runtime baseline
have not been implemented or executed. The next commit is instrumentation
and validators only, followed by A candidate implementation after those
gates. Full planetary physics, shader parity, exhaustive external producer
call-site audit and inherited physical-model redesign are deferred.
