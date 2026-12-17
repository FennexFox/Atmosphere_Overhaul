# Temporal patches and global time integration

Status: fourth source analysis increment. Pinned Phase 3 source
`ad440484a65bb01577c8d0015dbc2543251298dd`; see [README](README.md).
"Global" below refers to the full **local map** engine unless explicitly
stated otherwise. It is not the planetary weather solver.

## Activation and spatial topology

**Implemented.** `ScaleForInterval` explicitly sets EnableTemporalPatches
to zero when CompressiblePressure > 0. Therefore the normal configured
compressible path does not enable this local patch scheme. R13 deliberately
overrides the resulting settings for its isolated probe; this does not
establish normal production compatibility.

`ConsiderCell` requires enabled patches and coarse interval at least the
activation threshold. It measures the maximum normalized magnitude of
target divergence, temperature increment and velocity impulse. The
outer `sourceRisk >= 1` condition means velocity travel risk alone cannot
activate this branch; the nested max(sourceRisk,transportRisk) test adds
no new qualifying cases once the outer condition holds. Expansion of an
existing patch can additionally be requested when a coupling warning
band exceeds the travel threshold.

The topology is a union of square seed footprints restricted by
ObstacleMask; coupling and halo are face-connected dilations. The core
has ownership weight 1, halo 0, coupling uses smoothstep of
`t=1-distance/(couplingWidth+1)` clamped to [0,1]. It is **temporal**
refinement, not a smaller spatial cell size. The topology stores active
map-to-slot indexing, component labels and face arrays. Multiple seeds
can share one domain. Footprint creation does not itself flood-fill
within each square; walls are subsequently respected by dilation/labels.

`CommitDetection` incorporates journal entries, handles dirty topology,
expansion, retirement after safe cycles, and falls back to full-map
subcycling when activeFraction >= PatchGlobalFallbackFraction.
Existing domain state can be merged before reconfiguration or retirement.
Exact source ownership and repeated merge under changing topology warrant
separate tests; persistent probe overlap is not enough.

Sources:
[manager detection](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Patches/TemporalPatchManager.cs#L93-L218),
[topology construction](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Patches/TemporalPatchTopology.cs#L66-L140),
[tuning guard](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/AtmosphereTuningManager.cs#L297-L310).

## Time conventions and scaling

**Implemented.** Fine cadence is 3, 6 or 12 game ticks; schedule partitions
the elapsed interval into nominal steps followed by one positive exact
tail if needed. Manager advances from the domain's own simulation clock,
not an assumed fixed count of fine steps. Journal entries are applied
before each fine advance. Fine settings are selected by step length,
with exact-tail scaling for the final short step; selected ambient
settings and Coriolis are inherited from the coarse settings.

Let r = intervalTicks/baseIntervalTicks, with lower bound 0.1 for normal
scaling and 1/baseIntervalTicks for exact tail. Then:

```
dt' = dt * r
probability(k,r) = 1-(1-k)^r    # 0<k<1, endpoints clamped
EulerRate(k,r) = probability(k,r)/r
```

The probability scaling preserves repeated isolated relaxation over equal
total r when the target is fixed. Euler-rate scaling is normalized by r
and is used for terms subsequently multiplied by dt. This algebra is not
general step-size invariance of the nonlinear/split model. In particular
the configured base dt, rate units, clamp, changing targets and geometry
matter. Ground energy uses `30 * dt` in some rates; wall leakage uses
actual elapsed ticks; these are different clocks/conventions.

Pressure sweep budget is max(4,round(baseSweeps*r)) except when
CompressibleSolver >= 0.5, in which case it is max(4,round(baseSweeps*
(1.5 if r<=0.45 else 1))). This setting-based override can affect a patch
whose actual projection is Jacobi. Other scalar diffusion iteration
counts are not rescaled in this function. Thermal-pressure source gain is
scaled by ratio of effective boundary-sink probabilities (or r in the
degenerate case); latent temperature budget scales by r.

**Derived.** Exact schedule coverage does not imply identical numerical
work or physical response across schedules. Finite sweep budgets, changed
operator splitting and clipping can all alter the trajectory. A comparison
must match actual elapsed ticks and report exact substep schedule,
effective settings, and cumulative sweep counts.

Sources:
[schedule](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Patches/TemporalPatchSubstepSchedule.cs),
[advance loop](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Patches/TemporalPatchManager.cs#L219-L253),
[scaling](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/AtmosphereTuningManager.cs#L297-L375).

## Fine domain equations and state

**Implemented.** Fine arrays include velocity, pressure, temperature,
vapor, mist, humidity, floating oxygen, ground temperature, explosion
residue and target divergence. They are independent local buffers, not
aliases of the full-map pressure solver.

Each advance:
1. ground energy and outdoor scalar relaxation (nonhalo cells, gated by
   ground heating);
2. velocity diffusion, semi-Lagrangian velocity advection, Coriolis,
   explosion residue evolution;
3. scalar advection then temperature/vapor/oxygen diffusion;
4. phase change and oxygen relaxation;
5. target divergence scaling and local pressure projection;
6. damping, coupling-band nudging, velocity clamp;
7. display pressure baseline and explosion residue; advance clock.

The fine diffusion operator uses normalized face-weighted neighbor
averages, unlike the full-map temperature/vapor explicit mask Laplacian.
See [atmospheric transport](06-atmospheric-transport.md) for a normalized
diffusion counterexample. Fine scalar traces use mask-weighted bilinear
sampling and do not call the global scalar trace limiter. Temperature,
vapor, mist and velocities can use global snapshots outside the active
domain; oxygen passes a null boundary array. `ValueAt` then uses the
call-site fallback (destination scalar during sampling, zero for
diffusion's default). This asymmetry is a test target, not a verified
physical boundary condition.

Target divergence is not computed from a new compressible storage law.
The coarse target array is multiplied by the ratio of fine/coarse
thermal-pressure gain or loss for roofed/unroofed cells, or set to zero
if the coarse denominator is too small.

### Pressure projection is not the global compressible operator

For local slot i, define face weights f_ij and the source d_i constructed
from neighboring velocity samples and target divergence. The patch
resets pressure to zero and performs Jacobi sweeps:

```
d_i = -0.5*(u_R*f_R-u_L*f_L+w_U*f_U-w_D*f_D)+target_i
p_i(next) = (d_i + sum_j f_ij*p_j)/sum_j f_ij
```

with zero if denominator <= 0, and pressure outside the patch sampled as
zero (not the global display-pressure snapshot). Velocity correction uses
face-normalized pressure differences and PressureAccelerationScale.
There is no global compressible alpha/pn storage term, beta sky term,
duct Y response, nozzle solve, packed SOR, or enclosure deflation in
this fine pressure method. Do not apply the full-map compressible
residual validator to this different operator.

The local pressure unknown is then converted to the display representation:
ambient pressure (or ambient * T/Tambient under roof) plus the scaled
local pressure and SealedPressurePa + PressureOddityPa, clamped at zero
absolute, normalized against 100000 Pa. The global compressible display
path instead uses ambient + StoredPressurePa (before later forcing).
The two displayed states need not agree even if velocity and temperature
are identical. This is one reason not to infer physical validity from
forced compressible/temporal compatibility tests.

Sources:
[fine step](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Patches/TemporalPatchDomain.cs#L62-L87),
[ground and diffusion](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Patches/TemporalPatchDomain.cs#L313-L387),
[transport/projection](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Patches/TemporalPatchDomain.cs#L388-L453),
[coupling/thermodynamics/baseline](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Patches/TemporalPatchDomain.cs#L454-L518),
[sampling](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Patches/TemporalPatchDomain.cs#L569-L623).

## Synchronization: overlap blending and aggregate reflux

Fine substeps evolve the domain against the previously published map
snapshot. Before the global projection the map provisional state is
blended with the patch using topology CoreWeight. Velocity, T, moisture,
mist, RH, ground T, explosion residue and quantized oxygen are merged;
**pressure is not merged**. Then the map applies air movers, shaft
sources, jets, ducts, global projection and subsequent transport.
Afterward rebase copies global velocity, display pressure and explosion
residue into every active slot; only noncore scalar/ground states are
overwritten by the general rebase. Air-mover outlet handoff separately
copies selected scalar fields (including core). Do not assume fine core
temperature and all other scalars exactly equal global at synchronization.

`ExcludeOwnedSources` zeros core temperature, moisture and velocity
impulse buffers, **not targetDivergence**, despite accepting that
parameter. The source-journal ownership and coarse/fine divergence
interaction require explicit audit; the signature alone does not establish
deduplication. Publication and rebase are distinct from the physical
application stages.

For vapor and mist let C0 be the stored initial core sum, Cc the
premerge global core sum, Cf the fine core sum, S and L the ledger
sources and sinks. Implemented aggregate correction is

```
fineFlux = Cf - C0 - S + L
coarseFlux = Cc - C0
remaining = coarseFlux - fineFlux
          = Cc - Cf + S - L
```

It distributes the difference equally among eligible coupling cells,
clipping to nonnegative values, for up to three passes. Oxygen uses
integer rounded difference, [0,100] bounds and up to 100 passes.
This is a sum-based correction, not an explicit interface face-flux
register. Temperature has ledger fields but no corresponding reflux in
MergeIntoGlobal; neither pressure nor ground heat, momentum, or
registered gas is refluxed by that routine.

**Derived, restricted case.** If core replacement is exact, coupling
preblend changes sum by B and the correction is fully applied, the
total map scalar change relative to the premerge state is B+S-L.
It equals S-L only when B=0 (or separately accounted for). If a
negative remaining exceeds eligible coupling inventory, the correction
cannot all be applied. Oxygen adds quantization. This identity does not
include other simulation operations or claim a physical mass balance.

**Open, source-grounded scope mismatch.** ResetExchangeLedger records
initial core sums only. `ApplyGroundEnergy` records contributions across
nonhalo cells, and `UpdateThermodynamics` records phase-change/oxygen
contributions across all active slots. The fineFlux computation subtracts
these ledger values from core-only changes. For example a positive
moisture source exclusively in halo/coupling enters S even if Cf is
unchanged. This is a counterexample to interpreting fineFlux as a
core-only physical boundary flux. Actual consequences depend on the
full evolving state, clipping and source ownership. Test region-scoped
ledgers and record the coupling blend delta and unapplied correction.
Do not silently change reflux in the duct solver project.

Sources:
[merge/rebase/outlet handoff](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Patches/TemporalPatchDomain.cs#L144-L214),
[ledger initialization and correction](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Patches/TemporalPatchDomain.cs#L624-L704),
[ledger fields](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Patches/PatchExchangeLedger.cs),
[source routing and publication](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Patches/TemporalPatchManager.cs#L295-L338),
[global map step](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L2374-L2424).

## Full-map subcycling is a distinct fallback

When fallback is selected, the full local engine runs a schedule of
substeps rather than creating the fine patch domain. Each substep
rebuilds ground energy, applies proportional pending temperature,
moisture and divergence deltas, runs provisional update, air movers,
shaft sources, jet and duct preparation, projection, wall leakage and
jet/duct completion. The common outer post-solve forcing and publication
are not simply repeated inside that loop. The source sequence and tuning
differ from the patch model and from repeated independent ordinary cycles.
No R13 probe exercised fallback.

Source: [global substep loop](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L2450-L2489).

## R13 compatibility vs model validation

The Phase 3 probe sets EnableTemporalPatches=1, activation interval=6,
cadence=3 after normal settings scaling and supplies a manufactured
detection-only risk at the fixture's interior duct port. No actual
thermal or pressure impulse is injected by the detection seed.
The final active R10 tests completed 40 primary cycles per run;
the two probe runs recorded 109/91 fine steps and 306/264 elapsed
fine ticks (Legacy/CoupledCoarse). All observed stages were ordered,
both had 210 active cells and persistent core overlap; no fallback.
Both CoupledCoarse runs accepted 120 corrections; final recorded/
reevaluated flow gap zero. See the exact
[R13 evidence report](../plan/phase3-runtime-regression/05-temporal-validation.md).

This supports bounded scheduling and interaction compatibility, not
accuracy of the fine projection, mass/energy conservation, comparable
endpoints at identical physical time, natural activation, expansion,
retirement, global fallback or full device/gas transport. Do not change
the normal compressible/temporal exclusion as part of Phase 3.5-A/C.

Sources:
[probe override and detection](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.RegressionTemporal.cs),
[R13 procedure](../plan/phase3-runtime-regression/05-temporal-compatibility.md).

## Pre-change diagnostic specification

Before any temporal refactor, define:
- exact tick schedule and effective dt/sweeps, source journal ownership,
  fallback, activation and topology stamps; distinguish simulation tick
  from publication tick;
- core/coupling/halo inventories and per-stage source/sink counts;
  face weights, interpolation boundary policy and pre/post projection
  residual using the correct operator for each domain;
- core replacement, coupling blend delta, requested/applied/unapplied
  aggregate reflux, rounding/clipping and core-vs-global rebase differences;
- duct/nozzle rates, direct forcing and gas handoff before/after the
  global solve, including any pending source ledgers;
- ordinary supported noncompressible run first, then isolated forced
  compatibility and global fallback separately. Match elapsed physical
  time, geometry and initial state. Do not escalate stiff-port probes.

The [manufactured checks](checks/check_temporal_sources.py) establish
algebraic properties and counterexamples only. They do not execute the
native engine or test actual temporal snapshots.
