# Local pressure operator and coarse correction

> Historical implementation delta (2026-12-08, B04 closure): B03b retained the rounded diagonal, implicit port block and exact window identity. B04 now verifies ordered affine Y/F0, bounded raw skew handling and disjoint joint atmospheric/duct coarse indicators in scoped SOR24 R05–R08. Raw Y/F0 remain authoritative for residual and Record; only the correction preconditioner is symmetrized when required. Actual changing affine epochs and excluded conditions remain open. See [B04 closure / B05 entry](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md) and [current gates](../plan/phase3.5-compatible-deflation/02-regression-matrix.md).

**Implemented / Derived**, first pass on the compressible primary engine.
This chapter reconstructs the discrete algebra; it does not claim a validated
continuum PDE or that the solver stencil equals the actual velocity correction.

## 1. Frozen atmospheric equation

For interior air cell i, let w_ij be the shared open-face weight to a
four-neighbor cell j. Use `a`, `dt`, `rho0`, `L`, `c`, `Pref` from
[chapter 01](01-state-variables.md).

Code coefficients (including floors):

```text
h = max(0.001, a/2)
alpha = rho0*L / (dt^2*h*Pref)
beta_i = max(0, CompressibleSkyCoupling) if RoofMask_i <= 0.5 else 0
pn_i = c*s_old_i
q_i = w_R*(u_i+u_R)/2 - w_L*(u_L+u_i)/2
    + w_U*(v_i+v_U)/2 - w_D*(v_D+v_i)/2
rhs_i = (externalDivergence_i*ObstacleMask_i - q_i)/h
d_i = sum_j w_ij + alpha_i + beta_i
```

Vent conductance and initial choke preparation precede setup; sky choke modifies
beta afterwards. Subsequent choke updates in Legacy can change the frozen
operator. Blocked and map-edge rows receive zero setup coefficients, with
edge pressure fixed at zero; do not include zero rows as free unknowns.

Define positive graph Laplacian `Lw` by
`(Lw*p)_i = sum_j w_ij*(p_i-p_j)`, including fixed-zero boundary values.
The base cell equation is

```text
A = Lw + diag(alpha + beta)
b = rhs + alpha * pn
A p = b
r = b - A p
```

Jacobi uses neighboring previous-buffer values; red-black SOR uses
`p_i <- p_i + omega_i*(p_GS_i - p_i)` in two colors. For frozen symmetric
nonnegative face weights, alpha > 0 and beta >= 0, the free-cell base
matrix is SPD by its quadratic form. This is a statement about the base
matrix, not the full duct/nozzle/choke iteration or the runtime operator.

Sources:
[current setup and sweeps](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L1938-L2011),
[current setup sequence](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs#L188-L243),
[pre-project setup](https://github.com/FennexFox/Atmosphere_Overhaul/blob/8cf4e0a51135a073114ad859d6751949a60caac5/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L1917-L1940),
[pre-project coefficients](https://github.com/FennexFox/Atmosphere_Overhaul/blob/8cf4e0a51135a073114ad859d6751949a60caac5/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs#L176-L199).
Generated managed Burst kernel has a matching setup/sweep structure; native
binary execution and numerical equivalence are not established by this review.

## 2. Closed-region summed balance (derived)

Take a fixed set E of interior active cells with no open face to its
complement, no sky beta, and no duct/nozzle coupling. Shared internal face
terms in Lw and q cancel in the sum. If coefficients remain fixed and alpha
is uniform, then an exact solution of the discrete equation satisfies

```text
alpha * sum_E(p - pn) = sum_E(rhs)
                     = sum_E(mask * externalDivergence)/h
```

For a nonzero final residual `r = b - A*p`, the exact identity is

```text
alpha * sum_E(p - pn) = sum_E(rhs) - sum_E(r).
```

Under unclipped inverse pressure conversion, above-floor a and h, and with
only a ledger source `v_i` added as `externalDivergence_i += v_i/(dt*a*mask_i)`,
one obtains

```text
sum_E(s_new - s_old) = Pref * sum_E(v_i)
                      - sum_E(r)/(alpha*c).
```

The algebra uses `alpha*c = 1/(dt*h*a*Pref)`. It applies to the
projection stage, before post-solve state updates. It is a strong testable
**pressure/source balance**, not a physical mass invariant. A large
signed regional residual can cause a systematic pressure response error
even if a duct-connected coarse projection residual is tiny. RMS and signed
sum answer different questions.

For a uniform shift delta over E, `A*1_E = alpha*1_E`, so

```text
delta = sum_E(r)/(N_E*alpha).
```

This removes the constant-mode residual in exact arithmetic without
requiring a large iteration budget. For multiple aggregates, constant
enclosure shifts and aggregate shifts are distinct modes.

## 3. Why this is not an exact finite-volume projection proof

The implemented gradient is a weighted average of one-sided cell
pressure differences for each axis; the corrected velocity is stored per
cell, then boundary and other adjustments are applied.
The provisional outflow uses arithmetic averages of neighboring cell velocities.

For an ideal interior uniform open grid in one dimension, the implemented
gradient is `(p[i+1]-p[i-1])/2`, and the outflow divergence is
`(u[i+1]-u[i-1])/2`. Composition gives a distance-two stencil
`(p[i+2]-2*p[i]+p[i-2])/4`, not the nearest-neighbor Laplacian used by the
pressure equation. This derivation is restricted to unmodified interior
faces, and is not by itself a defect verdict: the model may intentionally
use a surrogate pressure operator.

Therefore a small cell residual of A does not prove the actual velocity
field satisfies an exact discrete continuity equation. Test separately:
equation residual; velocity-based divergence with the implemented flux
definition; boundary/source budgets; postprocessing changes.

Source: [pressure gradient and store sequence](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L1129-L1183).

## 4. Legacy hierarchy and the original duct issue

`BuildAggregates` separates passage cells and groups other connected cells.
`DeflateEnclosures` first sums cell residual contributions and boundary
faces into aggregate equations; it performs 24 coarse sweeps when the
coarse system is enabled. `DuctsCoarseBegin/Block` handle duct-related
aggregates. The later enclosure shift uses a residual adjusted for
aggregate shifts, boundary faces, nozzle rates and evaluated duct flows;
the denominator is the atmospheric enclosure weight (alpha, beta,
boundary faces), without the duct derivative. It then applies the sum of
aggregate shift and enclosure shift.

An atmospheric-only closed enclosure can use the constant-mode correction
in section 2. A duct-connected enclosure generally cannot: its shift also
changes flow. Treat the observed Legacy amplification on a multi-aggregate
duct-connected enclosure separately from useful nonducted acceleration.

The upstream/pre-project code already contains this enclosure denominator:
[base deflation](https://github.com/FennexFox/Atmosphere_Overhaul/blob/8cf4e0a51135a073114ad859d6751949a60caac5/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Enclosures.cs#L235-L332).
[current implementation](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Enclosures.cs#L223-L353).
[duct enclosure recording and finalization](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Ducts.cs#L479-L557).

## 5. Experimental frozen coupled equation

Define S as a scatter from port space to atmospheric cells (multiple ports
can map to one cell). With a frozen duct response in solver units,
`F(p)=F0+Y*S^T*p`, positive F leaves the atmosphere.

```text
B = A + S*Y*S^T
B*p = b - S*F0
r_c = b - A*p - S*F(p)
C = Z^T*B*Z
C*delta = Z^T*r_c
p_new = p + Z*delta
```

The explicit RHS path uses lagged relaxed port flow during sweeps.
The coarse path corrects eligible group modes every eight completed sweeps
and at the final sweep, using the frozen coupled residual. It bypasses
legacy deflation, packed/adaptive SOR and iterative choke updates; initial
setup and final pressure storage remain shared. Final flow is reevaluated
with relaxation 1 before recording. A projected residual is not full-cell
convergence or a guarantee of bounded intermediate iterates.

Nozzle response is an additional operation, not represented by the above
duct-only B. Choke, nonlinear preparation and transport are not included in
this frozen equation. Do not infer symmetry/positive definiteness for the
complete nonlinear update from the base A or a sampled symmetric Y.

Source: [coupled iteration and final flow](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.CoupledDucts.cs#L144-L223);
[Phase 2 design](../plan/phase2-native-duct-pressure/01-implementation.md).
The detailed construction/eligibility of Z and all network unit conversions
remain a separate audit.

## 6. Consequences for Phase 3.5-A (proposed)

- Retain original reference paths and characterize full regional and
  signed residual before changing the iteration.
- Restore correction only for provably compatible subspaces. Excluding
  just the port cell or port aggregate is insufficient; consider complete
  enclosure membership, boundary faces, nozzle influence and topology.
- Verify that the pressure correction changes only its declared support
  and that the resulting full residual actually improves.
- Include uniform cooling/heating, multi-aggregate sealed and single-room
  nonducted controls; repeat the original duct-connected reproducer.
- Do not adopt a universal stiffness bound based on a single scalar model.
