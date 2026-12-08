# Phase 3.5-A — retained implementation and invariants

Read [disposition](21-a-consolidated-disposition.md) and [handoff](23-a-handoff.md).
Current paths are relative to `1.6/Source/AtmosphereOverhaul/`; 1.7 consumes
that source recursively. File relocation below does not change a method body.

## Represented operator and support

At fixed linearization use p in solver units, `r=b-Ap-SF(p)`,
`F(p)=F0+Y S^T p`, `B=A+S Y S^T`. For the strictly isolated nonducted
support S vanishes on that support. A restricted aggregate indicator basis R
forms `C=R^T A R` and `g=R^T r`. Compute aggregate shifts using the existing
24-step coarse GS policy, then recompute the residual after the actual store.
The constant correction is proportional to the remaining signed residual over
storage; in the exact closed uniform-alpha case internal face terms cancel.
Nested aggregate and constant indicators are linearly dependent; do not
assemble both as independent columns of a single solve. The retained detached
proposal checks actual rounded pressure, finite shifts and energy/residual
acceptance. Reject or skip with reasons, without partial pressure changes.
Do not invoke global Legacy enclosure shifts on interacting port cells.
The detached helper's actual energy gate is `energy <= 64*eps64*max(1,abs(linear),abs(quadratic))`, with `energy=-linear+quadratic/2`, and signed residual bound `64*eps32*scaleSum`; it is not the stricter coupled MultiAggregate nonpositive guard or C's interval certificate. The proposal uses one direct aggregate shift if m=1 and checks the existing 20,000 Pa shift caps. Retain the 4096-cell support cap.

`RestrictedAtmosphericSupport.Classify` checks full native enclosure and
aggregate reverse membership, interior/active/roofed cells, positive uniform
alpha and zero beta, symmetry/physical/effective/base face closure, grille
cells (including closed), nozzle endpoints/spread and disjoint native coarse
basis membership. Current face fields matter even if a topology stamp is
unchanged. `LocalAtmosphereEngine.RestrictedAtmosphericSupport` adapts actual
native arrays; it also emits the historical frozen classification report.
The core classifier and `FrozenPressureRows` are used by runtime proposals;
neither is disposable capture code. Exact details remain in
[04 support design](design/04-restricted-atmospheric-support.md) and
[05 first correction](design/05-atmospheric-correction-first-increment.md).

## Native call paths and separation

- `Simulation/LocalAtmosphereEngine.CoupledDucts.cs`: normal coupled iteration
  and existing correction cadence at 8/16/final. No active duct R09 stays
  Legacy. RhsOnly does not execute the new atmospheric/coarse combination.
- `Simulation/LocalAtmosphereEngine.CoupledCoarse.cs`: `BuildCoupledCoarseSystem`
  builds a fresh native closed-component basis; `TryRefineCoupledComponent`
  optionally uses a complete aggregate partition, capped at 128 groups and
  4096 refined cells with slots reserved for other components. Never clip
  a cross-component aggregate to force eligibility. `ExperimentalMultiAggregateBasis`
  is measurement-owned, off by default.
- `Simulation/LocalAtmosphereEngine.CoupledCoarseSolve.cs`:
  `ApplyCoupledCoarseCorrection` builds the system, calls
  `ApplyRuntimeAtmosphericCorrection` even on an explicit coarse skip, then
  (if a system exists) frozen-only `ApplyRestrictedAtmosphericCorrection`
  and evaluates the current coupled residual. Its existing coupled matrix
  is Galerkin `Z^T B Z` with fresh `Z^T r`; LU and backtracking are the
  original coupled path, not C's guarded implicit port block. The MultiAggregate
  stored-energy guard additionally requires nonpositive actual midpoint energy
  and decreasing projected residual; uniform lattice fallback uses exact
  addition/store and the same caps. Compensated double summation is not an
  exact proof; independent Fraction auditing remains necessary. Rejected trials
  restore pressure and do not publish trial Fs.
- `Simulation/LocalAtmosphereEngine.RuntimeAtmosphericCorrection.cs`: separate
  measurement-owned session snapshots physical faces before vent/choke,
  classifies fresh supports and commits detached proposals to eligible
  cells; retains existing report and failure handling. Real candidate
  arithmetic and evidence currently coexist in this partial. Leave here
  until the integrated contract is agreed; it is not a default feature.
- `Simulation/FrozenPressureRows.cs`, `RestrictedAtmosphericCorrection.cs`,
  `RestrictedAtmosphericSupport.cs`: source-linked reusable helpers.
- `Regression/PhaseA/LocalAtmosphereEngine.FrozenPressure.cs`,
  `LocalAtmosphereEngine.FrozenCoupled.cs`, `LocalAtmosphereEngine.RestrictedAtmosphericCorrection.cs`:
  historical one-solve capture, conditional rows, frozen-only correction,
  post-smoothing and terminal experiments. Opt-in post-smoothing applies
  three coupled/atmospheric correction calls at 4/12/20 followed by four
  ordinary SOR sweeps; terminal adds the guarded uniform shift after sweep
  24 on the two captured supports, before existing exact final flow refresh.
  Neither schedule is a general runtime policy. Their fixture admission and
  actual arithmetic are unchanged. Still compiled into the same assembly.
- `LocalAtmosphereEngine.Compressible.cs` and shared regression/MatrixTrace
  partials retain calls and lifecycle ownership. No env flag may be used
  to bypass the measurement runner. Shared matrix trace and E4 are not
  disposable A-only code.

## Relationship to C and B

C introduced `GuardedPortBlock` (port block independent of coarse eligibility)
with the *represented float32* diagonal and actual store guards. Its optional
coarse path is not the old A coupled LU/backtracking implementation. B03b
uses that C core in per-epoch windows, with fixed existing component support
in the bounded passive fixture. B03b does not certify general MultiAggregate,
A's isolated runtime correction or its frozen terminal projection on a
changing operator. Reuse principles (complete support, consistent Galerkin,
fresh residual, exact final affine flow, actual stored energy), not a copied
old correction schedule or simultaneous independent region shifts. Do not
apply both Legacy and candidate corrections to the same DOF. See
[C summary](../phase-c-base-coupling/29-c-technical-summary.md) and
[B03b summary](../phase-b-dynamic-topology/44-b03b-technical-summary.md).
