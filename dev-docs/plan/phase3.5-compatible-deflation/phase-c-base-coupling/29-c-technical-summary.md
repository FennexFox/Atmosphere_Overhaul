# Phase 3.5-C — retained base coupling and B inheritance

[C closure](28-c-consolidated-disposition.md) | [Maintenance handoff](30-c-handoff.md).
All C# paths relative to `1.6/Source/AtmosphereOverhaul/`. Current layout
retains both the fixed-operator C candidate and B's dynamic extension.

## Algebra and reason for the port block

Given frozen represented atmospheric A, `b=rhs+alpha*pn`, ordered port
incidence S, passive affine response `F(p)=F0+Y S^T p`, the combined Hessian
is `B=A+S Y S^T`, residual `b-Ap-S F(p)`. The legacy lagged iteration
separates the pressure sweep and working-flow relaxation (.2); stiff port
modes can amplify even if coarse modes are corrected. A stationary spectral
radius is evidence only for its frozen real-arithmetic map. For a fixed
SPD B the exact principal-block correction `B_PP delta_P=r_P` has energy
change `-0.5 r_P^T B_PP^-1 r_P`. P indexes **unique cells**, not grilles;
duplicate and cross-port effects must accumulate before factorization.

`Simulation/GuardedPortBlock.cs` holds port cells fixed during nonport
smoothing, then assembles/factors the unique-port block from the sequential
float32 native diagonal and ordered face weights. It uses the current
neighbor values and affine flow, not a stale lagged RHS. Supports passive
symmetric response and positive represented row storage within explicit
bounds, zero F0 in the current accepted guarded scope. Cholesky uses positive
pivot/condition guard; outward interval energy on actual float32 block stores
rejects uncertain/positive ascent. Optional coarse groups use the same
represented operator and current residual; exact block-store energy is not
a certificate for every rounded nonport sweep. The no-coarse path remains
first-class. `Evaluate` is observational; record only the accepted final flow.

B extended the same core with explicit `JacobiWeight`, unit direct-store
compatibility and weighted nonport updates (`old+w*(gs-old)`, 2f/3f for
Weighted23); no damping of direct port or coarse corrections. Omega and
Jacobi weight are separate. `DynamicOperatorEpoch`, `DynamicGuardedSolve`
and `DynamicStateCheckpoint` provide new per-window operator and transaction
semantics. A changing operator cannot reuse C's frozen factorization across
windows. See [B03b technical summary](../phase-b-dynamic-topology/44-b03b-technical-summary.md).

## Native adapter and shared dependencies

`Regression/PhaseC/LocalAtmosphereEngine.GuardedPortBlock.cs` retains the
original fixed adapter `RunGuardedPortBlock` and evidence helpers. The C path
is dispatched from `Simulation/LocalAtmosphereEngine.CoupledDucts.cs` only
under a measurement-owned explicit GuardedPortBlock request (RhsOnly).
Nominal fixture C has one passive two-grille component, no sky/nozzles or
running fan, divisor 1 and one 200 Pa cycle; SOR24/Jacobi23 no coarse. Historical
B v4 R14-C is explicitly gated by its save identity, four ports, stopped fan,
Jacobi23, divisors 1/128 and 1 Pa seeds; uses coarse groups. Do not confuse
fixture B with Phase B. The request guard rejects conflicting probes. C adapter
checkpoints pressure read/write, working and recorded flow, PortEvalUnits,
recorded flag, sweep and duct scratch state; computes detached, validates,
copies final pressure/flow, invokes `DuctsEndSolve` and verifies actual Record.
Fault rejection restores its owned mutation set before propagation. Coefficient
and whole-step rollback were not in C's ownership.

`GuardedPortRequest`, `GuardedSame`, `GuardedNumbers`, `GuardedVector`,
`GuardedWriteEvidence` and `GuardedCoarseEvidence` are also used by B03b
partial classes and/or Native adapter. Preserve them; file isolation is not
an assembly dependency boundary. B collector's source pin follows the same
unchanged blob to its new path. Shared `MatrixTrace` CBaseSweep and generic
regression hooks are still useful for baseline replay; do not delete them.
Core `GuardedPortBlock.cs` remains in Simulation and all source-linked test
projects keep their original paths. No new production mode or default.
