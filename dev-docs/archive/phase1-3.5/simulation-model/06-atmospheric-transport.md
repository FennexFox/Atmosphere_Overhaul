# 06 — Atmospheric scalar and registered gas transport

Status: source-derived primary-path analysis. Duct transport is separately
documented in [06-duct-transport.md](06-duct-transport.md). Temporal gas
integration and external/global exchanges remain incomplete.

## 1. Local engine advection

`AdvanceProvisional` performs velocity diffusion/advection and Coriolis,
then `BeginScalarConservation`, temporary wall-limited scalar trace,
temperature/vapor/mist/oxygen advection, velocity restoration, and
`EndScalarConservation`. Temperature, moisture and oxygen diffusion follow;
phase changes and clamps occur afterward.

For an interior open cell i at (x,z), the scalar departure point is
(x-t ux,z-t uz), clamped to [.5,W-1.5] and [.5,H-1.5]. Bilinear weights
are multiplied by obstacle mask and renormalized; if total weight <=.0001
the current cell value is the fallback. This is semi-Lagrangian sampling,
not flux-form conservative advection.

`LimitScalarTraceToWalls` temporarily caps each velocity component using
precomputed cardinal distances through faces with positive FaceOpen.
It restores original velocities after scalar advection. This limits axial
departure displacement, not a general swept diagonal ray or face-weighted
flux. Positive conductance magnitude is not used in that distance test.
Velocity advection uses a separate unbounded trace and open-boundary sampling.

For non-edge-connected/non-sky components the engine already restores
sum(Pabs/T) using a uniform Kelvin rescaling and independently adjusts vapor,
mist and oxygen sums. See [05](05-thermodynamics.md). The operation is scoped
to advection, not the complete split step. Oxygen is quantized in bytes,
with a fractional residual used by other oxygen operations; advection also
sets borders to ambient and calls `DropMovedOxygenResidual`.

## 2. Three different diffusion operators

Let a_i be obstacle mask, f_ij the face openness, and x_i a scalar value.

### Local temperature and moisture (Implemented)

    x_i' = x_i + (min(d,.24)/4) a_i sum_j a_j(x_j-x_i)

All four cardinal neighbor cells contribute by obstacle mask, not FaceOpen.
The simultaneous interior update has symmetric edge weights a_i a_j.
It preserves the unweighted sum on an isolated set of updated cells with
no external stencil edges (floating point excepted). It is a convex update
for mask values in [0,1] and d>=0. It does not preserve sum(P/T) or physical
energy simply because sum(x) is preserved.

### Local oxygen (Implemented)

    x_i' = clamp(x_i + min(d,.24) sum_j f_ij(x_j-x_i),0,100)

Here x_i = byte + fractional residual. The update uses face openness,
unlike temperature/moisture diffusion. With symmetric nonnegative faces,
f<=1, no boundary overwrite, no clipping and exact residual representation,
the unweighted sum is conserved in an isolated updated set. The default
tuning GasDiffusion=.4 is capped to .24 by this kernel (runtime settings may
differ). Border oxygen is reset to ambient on each iteration.
Outdoor advection includes ambient relaxation and a quantized one-step
nudge when rounding would prevent change.

### Registered gas (Implemented)

`AtmosphereGasManager.DiffuseGas` uses obstacle-weighted neighbor averages:

    w_i = sum_j a_j
    x_i' = (1-d)x_i + d sum_j a_j x_j / w_i
    d = min(d_config,.24)

for w_i>0, restricted to work buckets; boundary cells are zeroed. The
normalization by the destination's neighbor weight generally makes this
operator nonsymmetric. For binary masks, a closed fully updated graph with
nonzero vertex degree, the degree-weighted sum sum(degree_i*x_i) is invariant
in exact arithmetic; the ordinary unweighted sum is not.

Three-cell path counterexample, d=.2, no boundaries or clipping:

    [1,0,0] -> [.8,.1,0]  (sum .9)
    [0,1,0] -> [.2,.8,.2] (sum 1.2)

A constant field is unchanged. A constant-field test alone cannot establish
extensive conservation. The independent check reproduces both examples.

## 3. Ordinary gas manager budget

The batch sequence is:
1. Build active/work buckets from source densities.
2. Semi-Lagrangian advection using gas-specific advection rate; zero edges.
3. Optional normalized diffusion, updating buckets between sweeps.
4. `EnforceNonIncreasingGasMass`: sum nonnegative source and updated values
   over arrays; if updated exceeds source by >.001, multiply updated by
   source/updated and clamp to configured cap. Losses are not restored.
5. Dissipation, extinction cutoff, maximum density; bridge rounding.
6. Build dirty result; apply through managed float storage or packed vanilla
   gas bridge.

This is a one-sided numerical budget in gas-density units, not a proof of
species mass conservation. It is not a per-component budget, cannot
distinguish redistribution across barriers from valid transport, and may
remove values at unrelated locations after an artificial gain. Actual dirty
bucket and concurrent delta application must be accounted for separately.

For dissipation the scalar kernel subtracts a linear loss, then multiplies
unroofed values by exp(-unroofedRelativeVanishPerTick*intervalTicks) for
positive relative rate. Extinction and cap are additional sinks. The exact
linear loss in `Dissipated` is:

    x -= naturalRate*((roofed ? roofedVanishFactor : 1)
                     + vacuumFactor*vacuumMultiplier)*intervalTicks

The code calls quantities `density`; the storage is a gameplay scalar
(managed float or vanilla byte). No SI gas mass conversion follows from the
name. Duct gas transfer uses pressure-volume proxy conversion and carry
arrays, as documented separately.

## 4. Geometry inconsistency candidate

A wall-mounted open vent creates a passable cell with transverse FaceOpen
set to zero. If a transverse neighboring cell is also passable, the pressure
and local oxygen diffusion stencil have zero coupling there, while temperature,
moisture and ordinary registered gas diffusion have positive mask coupling.
This is a conditional counterexample supported by the code, not a claim that
every vent has such an open transverse neighbor in actual fixtures.

Similarly the scalar advection departure trace is limited by positive-face
connectivity but the interpolation weights use obstacle masks. Full barrier
consistency needs a manufactured diagonal/vent test. Ordinary gas manager
advection uses its own trace and mask sampling; do not assume it inherits
the local scalar wall limiter.

A vent can also have small but positive axial conductance: pressure solves
use its magnitude; local scalar diffusion uses neither axial orientation
nor its magnitude except via cell mask; oxygen uses face magnitude.

## 5. Temporal gas path (bounded observation)

`AdvanceOnePatchGas` samples patch velocities and topology, uses normalized
face-weighted diffusion, computes a before/after sum over core cells, scales
only if after exceeds before by .001, then applies dissipation and writes
core cells. This is a different budget support and geometry rule from the
ordinary gas batch. Global gas result application skips temporal core cells
at the inspected call sites. No full cross-domain conservation claim is
made; exact cadence/ownership/halo exchange is reserved for the temporal
analysis.

## 6. Validation priorities

- Use 3-cell paths, asymmetric graph degrees and constant/pulse fields to
  separate positivity, constant preservation, and extensive conservation.
- Record pre-advection, post-advection, post-restoration, post-diffusion,
  post-dissipation/rounding, actual applied result. Use the operator's own
  native scalar units; no silent conversion to kg.
- Compare pressure graph, thermal diffusion graph and gas diffusion graph,
  including oriented vents and boundary cells.
- Verify clipping, oxygen fractional residual, bridge integer carry/rounding,
  active/work buckets and external boundary removal independently.
- Do not change gas algorithms in Phase 3.5-A just to make a global mass
  proxy match. Preserve preexisting behavior and isolate solver-introduced
  regressions.

## Sources (pinned)

- [Local provisional ordering](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L206-L241)
- [Local scalar and oxygen advection](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L846-L928)
- [Oxygen diffusion](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L930-L977)
- [Temperature/moisture diffusion](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L1253-L1298)
- [Trace and interpolation](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L1563-L1642)
- [Wall trace limiter and scalar budget](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Transport.cs#L12-L155)
- [Gas storage and patch path](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Gases/AtmosphereGasManager.cs#L99-L201)
- [Gas batch and one-sided budget](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Gases/AtmosphereGasManager.cs#L884-L927)
- [Gas advection, diffusion and dissipation](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Gases/AtmosphereGasManager.cs#L967-L1081)
- [Vent mask construction](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/MapObstacleMaskBuilder.cs)
