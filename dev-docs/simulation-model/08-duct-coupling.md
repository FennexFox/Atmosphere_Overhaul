# Atmospheric/duct pressure coupling: units, iteration and stability

> Historical implementation delta (2026-12-08, B04 closure): Frozen passive C and bounded B03b remain closed. B04 adds inter-step preparation identity, nonzero affine F0 and joint restricted support with scoped SOR24 acceptance; historical failures remain. Powered WeightedJacobi23 is deferred HOLD, actual changing affine epochs are open. Legacy remains default. See [B04 closure / B05 entry](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md) and [current gates](../plan/phase3.5-compatible-deflation/02-regression-matrix.md).

Status: **Implemented / Derived** for frozen conductance and fixed atmospheric
stencil. This is an analysis document, not a selected replacement algorithm.

## 1. Conversion audit

Use chapter 01 notation: a=PressureAccelerationScale, dt=TimeStep
with applicable floors, c=dt/(a*rho0*L) off the floors,
h=max(0.001,a/2), Pref=100000 Pa. Duct preparation uses a positive
floor on a. On the ordinary positive branch:

```text
PaPerUnit = a*rho0*L/dt = 1/c
FPerQ = Pstd/(Pref*CellVolume*a)
Ys = PaPerUnit*FPerQ*Y_Q
F0s = FPerQ*Q0
F(p) = F0s + Ys*S^T*p
Q = F/FPerQ
```

S scatters port flows to atmospheric cells. Repeated ports on a single
cell must be summed. Y_Q is the physical-pressure-to-standard-flow
derivative from the duct-network chapter; `Ys` is already converted.
Do not apply PaPerUnit or FPerQ to Ys a second time.
Recorded port pressure uses the projection representation, not the
published pressure field.

### Regional pressure/transport conversion

For a region E isolated by its atmospheric faces, no sky/nozzle terms,
uniform alpha, constant ambient and unclipped conversion, with thermal
or other explicitly equivalent source v, define the full frozen residual
`r_c = b - A*p - S*F(p)`. Summing the discrete equation yields:

```text
alpha*c * sum_E(delta_s)
    = sum_E(v)/(dt*a*h) - sum_ports_in_E(F) - sum_E(r_c)

sum_E(delta_s) = Pref*sum_E(v)
               - h*dt*Pstd/CellVolume * sum_ports_in_E(Q)
               - sum_E(r_c)/(alpha*c)
```

This follows from alpha*c=1/(dt*h*a*Pref), using the native FPerQ.
The duct term is expressed using exact affine flow at p; the identity
requires that residual definition, not the lagged flow or an atmospheric-only
diagnostic. A pressure clamp, changing coefficients, or nonzero boundary
flux requires additional terms.

**Open audit item:** in the hypothetical equal-cell-volume pressure-only
amount `V*Pabs/Pstd`, projection implies an exchange of h*Q*dt, whereas
duct transport explicitly uses Q*dt. This is a comparison of two native
proxy conventions, not proof of physical mass imbalance. With a=2, h=1
and the terms agree algebraically. With other a they do not in this
simplified setting; assess intended acceleration/time scaling before
changing a factor. Do not modify FPerQ in isolation.

The submitted Phase 3 performance archive
`ao-performance-All-20261206-164149-365.zip` records a=2 and dt≈0.2
in its profile context; this potential scaling issue is not an explanation
for the observed Phase 3 nonducted regression or stiff-port failure.
Record actual a, dt, h, alpha, reference pressures and both flow
representations in any future unit audit.

## 2. Legacy splitting and enclosure-stage defect

`DuctsAfterSweep` first subtracts `omega_i*F_old/d_i` after the
atmospheric relaxation pass, then computes a local port update:

```text
free = p_i + F_old/d_i
F_new = (F0_g + sum_{j != g} Y_gj*p_port_j + Y_gg*free)
        / (1+Y_gg/d_i)
p_i = free - F_new/d_i
```

Here d is the atmospheric diagonal including alpha and beta. This is
a diagonal implicit port formula *inside a split update*, not an implicit
solve of the full coupled cell equation. For omega != 1, the subtract/add
sequence is not a cancellation; neighboring SOR colors see pressure values
before the duct correction. Multiple ports on a cell and cross-port
dependencies require care. The local denominator does not prove global
stability.

Legacy deflation includes `DuctsCoarseBegin/Block`: it sums exact duct
residuals over port aggregates and adds the pairwise Y terms to the aggregate
block. It then evaluates duct flows at aggregate-shifted pressure in
`DuctsCoarseEnclosures`, subtracts their enclosure sum from the enclosure
residual and records those flows and pressures. The later enclosure
shift uses only atmospheric weights, not the corresponding duct derivative.
`DuctsCoarseEnd` updates Fs but not the recorded pair; `DuctsEndSolve`
skips recording after that coarse stage.

For a frozen enclosure basis Z_E, treating the preceding aggregate result
as a fixed state, let D_E be the diagonal atmospheric enclosure weight
and C_E = Z_E^T B Z_E with B=A+S*Y*S^T.
The idealized enclosure correction using only D_E gives projected error
operator `I-C_E*D_E^-1` on residuals. For one isolated enclosure mode with
atmospheric coefficient d_E and duct derivative y_E, the residual multiplier
is `-y_E/d_E`. It may be large even if the aggregate correction itself is
well behaved. This simplified derivation assumes the numerator is the
actual projected residual and other shifts are fixed; the actual legacy
boundary/aggregate/nozzle accounting is more complicated. The Phase 3
B vent reproducer establishes amplification, not this scalar bound as a
complete description of the iteration.

## 3. Coupled coarse basis: exact eligibility and its limits

The experimental path operates when the engine detects active duct
coupling. BuildCoupledCoarseSystem selects air-mover component IDs from
interior positive-mask grille port cells; it excludes map-edge-connected
components and all components touched by nozzle inlet, outlet or spread
footprint (even a zero-rate nozzle). Sky is not an independent exclusion:
beta is retained. Closed grilles can still nominate candidates. Each
valid group must consist entirely of interior air cells of that component;
the candidate-count cap is 128. Group labels are not legacy enclosures
or aggregates. Support outside groups is fixed during a coarse correction.

The indicator basis Z leads to

```text
B = A + S*Y*S^T
C = Z^T*B*Z
C*delta = Z^T*(b - A*p - S*F(p))
p_new = p + Z*delta
```

A group shift sees storage, sky and only crossing atmospheric faces
plus all port-pair terms within the selected support. Exact port
evaluation still includes ports outside the basis. Duplicate ports
sum, rather than overwrite. For frozen SPD A, PSD Y and independent
group columns, C is SPD in exact arithmetic; numerical safeguards are
still required. A valid reduction of this residual certifies only
projected modes. It says nothing about excluded regions or the errors
between correction boundaries.

For Phase 3.5-A, distinguish **no duct response on the proposed support**
from **not selected in Z**. Open/nozzle-touched/limited-out components
may still have nonzero duct sensitivity. A closed grille has zero direct
response in the prepared matrix but other ports, atmospheric faces and
nozzle footprints can connect to the same region. Use operator support
and topology, not a single port flag or an ID comparison. A safe first
nonducted correction can be restricted to a fixed, isolated complete
atmospheric component with no active duct/nozzle response or external
face coupling. Extensions to open boundaries or cross-support couplings
need a consistent projected operator. Do not just call Legacy deflation
globally after the coupled correction.

## 4. Full fixed-sweep error map (derived, not implemented)

The current experimental implementation updates lagged F with
omega_F=0.2 after an atmospheric sweep. To study stiffness without
coarse correction, nozzles, changing choke or nonlinear preparation,
write the atmospheric sweep as

```text
p_next = M*p + N*(b-S*F)
F_next = (1-w)*F + w*(F0 + Y*S^T*p_next)
```

Here M,N are the actual frozen sweep maps. For Jacobi with D=diag(A),
M=I-D^-1*A, N=D^-1. For red-black SOR derive M,N from the two color
passes with their individual relaxation coefficients. Do not substitute
the Jacobi map for SOR.

Subtract the exact coupled fixed point and form the block error map:

```text
T = [ M           -N*S
      w*Y*S^T*M   (1-w)*I - w*Y*S^T*N*S ]
```

The spectral radius is an asymptotic linear criterion for this fixed
map; nonnormal transient growth can still be large with rho(T)<1.
A coarse correction changes the iteration map and must be composed
with the actual sweep schedule and flow refresh. Rejections/backtracking,
nozzle pressure operations, state-dependent conductance and choke
make the real update piecewise/nonlinear.

In the isolated scalar case with all other pressures fixed and exact
local atmospheric update, M=0, N=1/d. The nonzero multiplier is
`lambda = 1-w*(1+Y_gg/d)`. For w=0.2 this is stable only for
0 <= Y_gg/d < 9 (assuming nonnegative response).
This is a special case, not a sufficient test for the full map.
The R14-C probe at divisor 128 failed with measured max diagonal
ratio 5.696066 and normalized port-block eigenvalue 7.469760, both below
9; do not treat either scalar or port-block value as the full spectral
radius. The result is consistent with coupling beyond this scalar
model and does not by itself identify its dominant unstable eigenmode.

### Candidate exact local/block updates (proposed)

For frozen B=A+S*Y*S^T and fixed complement, solve a port-cell block
`B_PP*delta_P = r_c[P]` rather than lagging flow in that block. A scalar
port cell would have diagonal d_i+(S*Y*S^T)_ii, which includes duplicate
ports and cross-terms; treating each grille separately is not equivalent.
If B is SPD, exact coordinate/block correction decreases the frozen
quadratic energy, under an appropriate sequential update. This is not
a proof for parallel updates, overrelaxation, nonlinear caps, or total
simulation stability. Compare such candidates with adaptive relaxation
in a small independent model before touching runtime code.

Useful analysis metrics: actual A/B matrix residual, signed regional
balance, spectral radius of frozen iteration on small cases, finite
sweep transient amplification in pressure and flow norms, coarse
accept/reject behavior, exact recorded vs lagged flows and final physical
response. Preserve R14-C failure; do not run higher impedance-divisor
stress probes without a bounded protocol.

## 5. Final consistency is stage-specific

Current RHS Only and Coupled Coarse reevaluate the affine port flow at
final projection p (relaxation 1) before DuctsEndSolve. That establishes
a particular pressure/flow recording invariant, not exact consistency
with the later clipped StoredPressurePa, a newly linearized network,
updated choke state or transported gas amounts.
A validator must identify which pressure representation and which
prepared matrix version it uses.

## Sources
- [native unit conversion](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Ducts.cs#L20-L42)
- [Legacy port update and final recording](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Ducts.cs#L51-L131)
- [Legacy aggregate and enclosure stages](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Ducts.cs#L373-L516)
- [Legacy enclosure denominator](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Enclosures.cs#L252-L353)
- [coupled basis and assembly](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.CoupledCoarse.cs#L39-L195)
- [coupled sweep and finalization](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.CoupledDucts.cs#L144-L223)
- [pre-project FPerQ](https://github.com/FennexFox/Atmosphere_Overhaul/blob/8cf4e0a51135a073114ad859d6751949a60caac5/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Ducts.cs#L20-L40)
- [R14-C observations](../plan/phase3-runtime-regression/04-stiff-port.md)
