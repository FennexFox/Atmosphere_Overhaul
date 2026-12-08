# 0007a: restricted coupled multi-aggregate basis

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

Base: `5d86db8bc1e4cc3ffb1d0140f66b7b03054e03cc`.

The B vent transition showed a missing relative-pressure mode. Reuse existing
native aggregates as disjoint indicator columns of Z; leave assembly
`Z^T (A + S Y S^T) Z`, exact-flow residual, dense LU, correction schedule,
backtracking and flow commit unchanged. No new solver or vent physics.
The enclosing component is still the eligibility unit (including existing
open/nozzle exclusions). A partition is refined only if the complete native
aggregate ranges match the actual component membership, with no overlap,
cross-component clipping, or missing cells. One-aggregate components have
a no-allocation selection fast path. Preserve the 128-group global limit,
reserving one slot per remaining component, and limit refinement candidates
to 4096 cells. Otherwise retain the original single component indicator.
No caching changes.

## First native gate

`-MultiAggregate` requires the prepared B v4 40-cycle vent-transition
experiment, CoupledCoarse, AtmosphericCorrection, VentTransition and
MatrixTrace, default grille target. The measurement owns the flag, initially
off and reset on normal/abort cleanup. The two rooms and passage must be
three bases when the vent is open, and the B room alone when closed.
Expected total group counts: 3/5/3. The existing isolated atmospheric
correction remains disjoint from all coupled bases.

The matrix trace adds group identity and complete bounded rows only when
requested. Row columns: cell, alpha, beta, pn, rhs, p, left/right/down/up
effective face weights, left/right/down/up neighbour pressure. Captures
both endpoints of each correction. `inspect_multi_aggregate.py` reconstructs
the restricted operator action, projection, affine duct flows and actual
float32 energy difference. Positive-weight external neighbour pressures and
outside port pressures must stay fixed; rejected corrections must leave
selected pressure unchanged. The validator is a gate, not an additional
production acceptance rule. The native coupled backtracking still requires
projected residual norm decrease (not a new energy criterion).

Compare an identical flag-off run from the same revision. Assess cycle 11
conditional reference error and observed vent speed, cycles 11–30, duct
flow consistency, and topology on close. Do not treat an energy audit
failure as passed, tune its tolerance, or assume frozen conditional
results are full-map physics. Follow with broader regression before
expanding the opt-in beyond B. Performance measurements must wait until
diagnostic serialization and verification are decoupled from numerical work.
The Legacy comparison roundoff-propagation gate remains open.
