# Nozzle pressure edges and atmospheric choke

> Historical implementation delta (2026-12-08, B04 closure): B03b reset reconciliation restores represented face/sky coefficients and signed RHS before cache reset; detached manufactured override retired. B04 SOR24 executes six native updates but the accepted live affine windows remained epoch 1. Nontrivial changing affine coefficients, open/sky and actual nozzle pressure/transport remain B05/B06 gates. See [B04 closure / B05 entry](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md) and [current gates](../plan/phase3.5-compatible-deflation/02-regression-matrix.md).

Status: focused reconstruction of the pressure-side native operators.
Building-level jet preparation, transport amounts and effect application
are not yet fully reconstructed. Duct throttle and atmospheric opening
choke must not be conflated.

## 1. Nozzle pressure response

`NozzlePump` stores inlet/outlet, requested rate, head, previous solved
Rate, optional pinned pressures, weighted inlet footprint, and a
SweptPerPa limit. `Project` clears Rate at the start of projection.
Requested is clamped nonnegative and head positive.

For a nozzle with positive requested rate Qr and head H, the response
in native solver units is:

```text
g = Qr/H
Rate = clamp((Qr - g*(b_free-a_free))/(1+g*(ra+rb)), 0, Qr)
```

The pressure difference is outlet minus inlet. For a single unpinned
endpoint, resistance r=1/NozzleDiagonal. For pinned endpoint, r=0 and
the supplied pressure is used. **NozzleDiagonal sums face weights only:
it omits alpha and beta in the compressible branch.** For spread inlet,
with weights w_i, `ra=sum(w_i^2/d_i)` and
`a_free=sum(w_i*(p_i+oldRate*w_i/d_i))`.

The first pass of SolveNozzlePressureEdges subtracts old rate at the
inlet and adds old rate at the outlet, with the atmospheric SOR weights
if supplied. A second pass reconstructs free endpoint pressures and
calculates the new rate, updating the affected pressure cells. For
compressible unpinned inlet with SweptPerPa>0 it additionally limits

```text
Rate <= SweptPerPa * max(0,Pamb+a_free*PaPerUnit)
        / (1+SweptPerPa*ra*PaPerUnit)
```

NozzleDiagonals must be positive for the divisions: call-site and mask
validity are a separate audit item. The standalone response is a clipped
affine function plus an inlet-availability bound. The full split operation
is not automatically the same as adding a conductance term to A.
With SOR, the first pass includes omega but the free-pressure recovery
uses unweighted 1/d. This resembles the split duct issue and deserves
a manufactured check; not a confirmed nozzle bug.

The experimental duct-only B omits nozzle terms; both experimental
modes call the original nozzle pressure-edge routine every sweep.
Coupled coarse eligibility conservatively excludes all touched
components even for zero requested rate. Do not simply remove the
exclusion without testing source, derivative, pinning and footprint
behavior. Report nozzle-free stencil residual separately from a full
nozzle-coupled equation residual. A zero achieved rate can result
from pressure limits, not a zero derivative; zero requested rate is
a different condition. Confirm the whole call sequence before relaxing
eligibility.

## 2. Atmospheric opening choke

`BeginChoke` snapshots face weights, reapplies retained choke factors
and initializes/reset state when required. `ApplySkyChoke` does the
same for beta. These factors are independent of the hydraulic network
grille/chain/sky throttle.

`UpdateChoke` visits relevant enclosure faces and unroofed hole cells.
For an internal face, base opening b, averaged provisional velocity ubar,
and p in projection units:

```text
phi = ubar/h + p_i - p_j
p_up_abs = Pamb + p_up*PaPerUnit
p_down_abs = Pamb + p_down*PaPerUnit  (ambient for a free outdoor down cell)
k = PaPerUnit/(alphaBase*Pref)
```

The direction of phi selects upstream. The code uses no finite choke
cap when downstream pressure > 0.9 upstream pressure, and relaxes toward
unthrottled state if upstream pressure <=1000 Pa. Otherwise it evaluates
a choked-flow-inspired bound:

```text
cap = 0.42 * P_up_abs * sqrt(1.4/(287*max(20,T_K)))
      * 0.5787 * dt * areaPerVolume / rho0
factor_next = clamp(min(1, cap/(k*abs(phi)*b), 2*factor_old), 1e-4, 1)
```

The expression assumes positive trial flux; code handles zero/under-cap
flow as factor 1 before rise limiting. AreaPerVolume=1 for faces and 0.2
for sky. The pressure-ratio threshold 0.9 is the implemented criterion,
not the ideal gas critical pressure ratio (about 0.528 for gamma=1.4).
This is a limiter/heuristic, not proof that all actual gas transport
satisfies a physical sonic bound. The returned cap uses an equivalent
volume-fraction scale including dt, not the duct standard-volume rate.

Updating a face from f to f+df modifies both the pressure stencil and
provisional RHS: `rhs_i -= df*ubar/h`, `rhs_j += df*ubar/h` for valid
interior neighbor j. Sky hole updates modify beta. Hence the atmospheric
operator is not frozen across a Legacy solve when choke changes.
RecordChokedJets consumes the resulting state and EndChoke restores
base face weights; later jet imprint and velocity limits alter the
velocity field. Full jet and boundary geometry audit is outstanding.

Legacy updates choke at every ChokeEvery (4) and final sweep on the
fixed enclosure-deflation path, repacking if needed. Adaptive scheduling
has a different cadence. The Phase 3 experimental iteration keeps initial
choke setup and final jet processing but skips iterative UpdateChoke.
Consequently its difference from Legacy in open/high-gradient scenarios
cannot be attributed only to new duct coupling. Test the coefficient/RHS
update and residual evaluation together if restoring choke updates.
A cached coarse matrix must reflect any changed coefficients.

## Sources
- [nozzle definition, rate and pressure updates](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Nozzles.cs#L10-L100)
- [nozzle footprint](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Nozzles.cs#L101-L162)
- [opening choke setup and cap](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Choke.cs#L9-L65)
- [opening choke candidate and update](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Choke.cs#L70-L169)
- [jet recording and restoration](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Choke.cs#L177-L299)
- [Legacy iteration schedule](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs#L246-L309)
- [experimental iteration schedule](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.CoupledDucts.cs#L144-L223)
