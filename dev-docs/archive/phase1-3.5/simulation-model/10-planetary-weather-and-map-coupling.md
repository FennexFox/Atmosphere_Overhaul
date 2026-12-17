# Planetary weather model and local-map boundary coupling

Status: fifth model-analysis increment, source-derived initial reference.
Scope: selected production engine, dry state/coordinate, integration guards,
published frame and local inputs. This is **not** a complete audit of the GPU
shaders, moist physics, radiative transfer, ocean/ice or cyclone dynamics.
No runtime, backend agreement or new physical validity claim is made.

## 1. Two different physical models and clocks

**Implemented.** `GlobalClimateEngineRegistry.Configured` returns the
GPU autodrive engine. `FillFrame` creates an `AutodriveSession` at mesh
frequency 81, in `BoundedThermal` mode, using the separate GlobalEngine source
tree and WebGPU backend. Its state is not LocalAtmosphereEngine's field
buffers. Do not use the word "global" ambiguously: the full *local map*
projection and the *planetary* weather integration are different engines.

The planetary model uses an icosahedral mesh and eight pressure layers,
with a fixed top of 5000 Pa, reference 100000 Pa, radius 6371000 m,
dry-air R=287.05 J/(kg K), cp=1004 J/(kg K), g=9.80665 m/s².
The dry state contains surface pressure in Pa, potential temperature in K,
and edge-normal wind in m/s. Moisture, surface and tracer state are held
separately by the core/session. These are not the Local Engine's
temperature, vapor partial-pressure-like scalar, or oxygen percentage.

One planetary frame interval is 2500 game ticks = 3600 model seconds.
The scheduler's 24-frame lead includes the current frame (up to 23 future
frames). Local simulation intervals and local `TimeStep` are separate;
do not interpret the two time scales as the same physical seconds.
`TryGetFrameForTick` resolves the frame-start tick, with no interpolation
between frames in this reader path; missing frames return false.
The world clock gate can hold game advancement when a required frame is
not available. The map additionally caches a sample for 2500 ticks from
its query time; the local sampling transition need not be aligned to an
hour boundary.

Sources: [registry](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Global/GlobalClimateEngine.cs#L29-L37),
[session creation and clock](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Global/GpuAutodriveGlobalClimateEngine.cs#L167-L313),
[constants](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/GlobalEngine/GlobalAtmosphereV2Constants.cs),
[state](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/GlobalEngine/V2/GlobalAtmosphereV2State.cs),
[frame timing](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Global/GlobalClimateConstants.cs),
[reader](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Global/GlobalForecastReader.cs#L70-L107),
[ring lookup](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Global/GlobalForecastRingBuffer.cs#L83-L99),
[scheduler](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Global/GlobalSimulationScheduler.cs#L137-L190),
[clock gate](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/Global/GlobalAtmosphereWorldComponent.cs#L59-L91),
[map cache](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L3106-L3125).

## 2. Hydrostatic pressure-coordinate dry model

**Implemented and derived.** For interface k=0..8, p_k=A_k+B_k*p_s.
The initial fixed-top coordinate uses A_k=p_top*(1-B_k) and
B=(0,10,20,33,47,61,75,87,95)/95, so
p_k=p_top+B_k*(p_s-p_top). Layer pressure thickness is
dp_k=(B_{k+1}-B_k)*(p_s-p_top), and center pressure is the arithmetic
mean of adjacent interfaces. At p_s=100000 Pa the interfaces are
5000,15000,25000,38000,52000,66000,80000,92000,100000 Pa.
The constructor's legacy error string says 11 interfaces; the actual
constant/array validation requires nine.

For cell area A_c, the layer dry mass diagnostic is

    m_ck = A_c * dp_ck / g.

Thus sum_k m_ck = A_c*(p_s-p_top)/g. At the reference surface pressure
the column inventory is about 9687.3 kg/m² for the modeled depth;
the omitted mass above the fixed top is not part of this inventory.

The hydrostatic reconstruction uses

    T_ck = theta_ck * (p_center/100000)^(R/cp)
    Phi_upper = Phi_lower + R*T_ck*ln(p_lower/p_upper)

with the lower surface geopotential g*z_surface. This is a hydrostatic
layer reconstruction, not a resolved vertical acoustic/velocity equation.
The reviewed state has edge-normal horizontal winds and diagnosed
vertical mass flux, rather than a prognostic vertical wind array.

In the managed dry RHS, let D_ck denote horizontal divergence of layer
pressure-thickness flux in Pa/s. The surface pressure tendency and
vertical interface pressure flux satisfy

    ps_dot_c = -sum_k D_ck
    W_c0 = 0
    W_c,k+1 = W_ck - deltaB_k*ps_dot_c - D_ck.

Since sum deltaB=1, W_c8=0 algebraically. Potential-temperature content
tendency uses the divergence of horizontal upwind reconstructed
pressure-thickness * wind * theta flux plus vertical upwind theta flux.
For a closed sphere, antisymmetric shared-face fluxes and area weights
give a zero global sum of horizontal mass tendencies, subject to
consistent implementation and roundoff. This is a conditional algebraic
property, not a GPU verification. Momentum RHS includes pressure-gradient
and Coriolis/transport terms; a vector-invariant path is also provided.

Sources: [hybrid coordinates](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/GlobalEngine/V2/HybridPressureCoordinateV2.cs),
[hydrostatic reconstruction](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/GlobalEngine/V2/HydrostaticReconstructionV2.cs),
[dry core RHS](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/GlobalEngine/V2/GlobalAtmosphereV2DryCore.cs#L197-L399),
[layer mass](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/GlobalEngine/V2/GlobalAtmosphereV2DryCore.cs#L778-L786).

## 3. Integration and numerical acceptance

**Implemented.** The session enables GPU waves and native dynamics;
vector-invariant momentum defaults on. The normal implicit entry uses
`UseArs232=true`; it has an alternative predictor/corrector path.
The managed RHS above is a reference path, not proof of shader equality:
`EvaluateNativeDynamics` intercepts full dry options and dispatches
GPU dynamics after hydrostatic reconstruction. The source tree includes
DynamicsVI, Waves and Surface WGSL kernels. Their full discretization,
linear solver, energy consistency, and actual binary agreement remain open.

`AdvanceHour` advances to a target 3600 seconds ahead with an initial
allowed step of 300 s. Each candidate snapshots a rollback state,
applies half-step sources, calls implicit integration, applies half-step
sources, then validates the candidate. Failure rolls back; an invalid
candidate above 150 s can be retried at 150 s, with bounded retries;
otherwise the session throws instead of silently advancing. CFL above
0.6 reduces the next allowed step. Healthy-hour logic can restore a
configured maximum. After the hour the slow surface and gas steps execute.

Hourly inventory acceptance checks the reported normalized water
budget (vapor + cloud + precipitated - evaporated - initial water)
against 1e-8 and the dry mass ratio against 1e-6, and rejects nonfinite
combined diagnostics. The energy defect is measured against work/source
ledgers; the health criterion includes a kinetic-energy-based threshold,
not a claim of exact conservation. The WebGPU setup changes internal
agreement thresholds and sets `MassClosureTolerance=1e30`; this is
distinct from the explicit hourly inventory guard. Do not conflate them.
Checkpoint is published with the frame; a same-mode prior frame without
checkpoint is rejected rather than silently resetting climate.

These safeguards are useful design precedents for Phase 3.5-C:
candidate validation, rollback and separately budgeted diagnostics.
They do not imply that a global implicit-wave solver can simply replace
the Local Engine's pressure-flow iteration. Different operators,
units, boundary conditions and computational budgets apply.

Sources: [session initialization](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/GlobalEngine/AutodriveSession.cs#L106-L143),
[hour loop](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/GlobalEngine/AutodriveSession.cs#L184-L259),
[implicit entry](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/GlobalEngine/ImplicitWaves.cs#L27-L115),
[native dynamics](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/GlobalEngine/GpuDynamics.cs),
[GPU tolerances](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/GlobalEngine/AutodriveGpuBackend.cs),
[frame checkpoint guard](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Global/GpuAutodriveGlobalClimateEngine.cs#L174-L183).

## 4. From column state to a map weather frame

**Implemented.** World tiles are mapped to nearest climate columns.
Surface parameters (base T, albedo, heat capacity, roughness, moisture
availability, ocean/ice fraction, elevation and seasonal coefficients)
are accumulated and configured on the session. Publication is a separate
diagnostic mapping: up to seven contributions from the tile and its
neighbors, with normalized weights. The tile's own nearest column has
weight 2/max(1,mean neighbor distance) before normalization; neighbors
have weights 1/max(1,distance). Several tiles can map to the same column.
This preserves constant fields; it is not shown to preserve area-integrated
mass/energy. It should not be treated as a conservative remap.

For elevation difference dz=tile aerodynamic elevation - blended column
elevation, the published near-surface temperature and pressure apply

    factor = exp(-g*dz/(Rd*max(150,T10_before)))
    T10_tile = T10_before - 0.0065*dz
    P10_tile = P10_blended * factor
    Ps_tile = Ps_blended * factor

where Rd=287.04 in TenMeterDiagnostics. Distinguish surface pressure
(Ps_tile, which supplies the map boundary) from the separately published
10 m pressure (P10_tile). The 10 m diagnostics also contain a log-height
wind scaling and latitude/ocean-dependent turn, a temperature blend
towards ground temperature, and a mixing-ratio-to-relative-humidity
conversion using saturation. Near-surface sea and land diagnostics are
selected by underlying ocean. The bottom *published* layer is a 10 m
diagnostic replacing the eighth layer entry in the output, not an
additional prognostic layer. Seven other layers are published directly
from layer diagnostic arrays. Lower mass anomaly, upper pressure solver,
upper mass anomaly and lower vorticity are populated with encoded zero
in this initial publication pass; these are not proof of zero physical
anomalies in the solver.

The frame is quantized to byte/ushort fields:

| Value | Encoded range | Increment |
| --- | --- | --- |
| Lower temperature (C) | -80..70 | 150/255 = 0.588235 C |
| Lower RH | 0..1 | 1/255 |
| Wind component (m/s) | -90..120 | 210/255 = 0.823529 m/s |
| Lower pressure solver units | -64..64 | 128/65535 |
| Decoded lower surface pressure (Pa) | 36000..164000 | 128000/65535 = 1.953155 Pa |
| Layer pressure (Pa) | 5000..105000 | 100000/65535 = 1.525902 Pa |

The increments are spacing, not accuracy bounds for the physical
model. Nearest rounding gives a half-bin bound only within the
unclamped range. Frame values can additionally be modified by
`PublishCycloneCores`/`PaintCyclone` (winds, lower pressure, cloud and
precipitation among others), so the values read by a map are not
necessarily raw cell-average GPU states. Frame painting does not itself
write the core state at these call sites.

Sources: [tile mapping, publication and checkpoint](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Global/GpuAutodriveGlobalClimateEngine.cs#L225-L409),
[publication stencil](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Global/GpuAutodriveGlobalClimateEngine.cs#L429-L469),
[10 m diagnostics](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/GlobalEngine/TenMeterDiagnostics.cs),
[quantization](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Global/GlobalQuantization.cs#L13-L138),
[cyclone painting](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Global/GpuAutodriveGlobalClimateEngine.cs#L925-L1037).

## 5. Planet-to-map boundary contract

| Input | Current map consumption |
| --- | --- |
| LowerTemperatureCelsius | outdoor temperature |
| LowerHumidity01 | ambient RH; local kernel converts to its vapor scale |
| LowerWindEast/North | local x/z wind, capped at MaxWindSpeed |
| LowerPressureSolver | ambient Pa = max(1000,100000+1000*p) for GPU sample |
| GroundTemperature - LowerTemperature | ground skin excess anchor, clamped -30..50 C |
| Global tracers/precipitation | game weather/conditions and other couplings; not a direct local gas inventory transfer |

No per-local-cell global air mass or energy inventory is provided in this
input contract. The global reference 100000 Pa / 1000 Pa per unit is
the published pressure convention; it is not the native local projection
unit or the duct reference Pstd. `CurrentSolverPressureToPascals` returns
1000, so encode/decode scales agree off clipping.

Fallbacks: vacuum gives ambient pressure 0, RH 0, wind 0 and a
vacuum-specific outdoor temperature. Otherwise, without a GPU sample,
pressure is 100000*exp(-max(0,elevation)/8434) over non-water tiles,
and surface elevation is zero on water tiles in this fallback.
Temperature can fall back to vanilla outdoor temperature and humidity to
rainfall/weather-derived settings. Wind can use vanilla derivation or
cached ambient wind; noAmbientWind biome suppresses it. Source
availability and fallback choice must be recorded, not inferred from
an outdoor temperature value alone.

Reverse-direction effects exist: the world component registers working
AtmosphericHeaters as global cell commands (5 K/hour per working heater,
thermostat target, radius based on one tile, sync every 250 ticks).
The global input registry also supports atmospheric/surface heat flux,
sunlight transmission and tracer emission commands. This is explicit
forcing, not evidence of conservative two-way local-global coupling.
Global gas coupling samples planetary tracer quantities and uses them
for map conditions/weather episodes. No general equal-and-opposite
local boundary flux feedback to the planetary solver was found in the
reviewed interface/consumer paths. Full producer/API inventory is open.

Sources: [map ambient pressure](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L74-L102),
[ground skin](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L949-L957),
[boundary input preparation](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L2904-L2920),
[ambient sample consumers](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L3021-L3125),
[interface](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/GlobalAtmosphereInterface.cs),
[pressure decode](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereColorUtility.cs#L183-L208),
[heater](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/Global/AtmosphericHeaterCoupling.cs),
[registry](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Global/GlobalAtmosphereCellInputs.cs),
[gas conditions](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/Global/GlobalGasMapCoupling.cs).

## 6. Reference-pressure changes and sealed-room diagnostics

**Derived, conditional.** The local stored pressure is a gauge relative to
Pamb (see chapter 01). `PreparePendingFieldDeltasUnsafe` assigns a new
`AmbientSurfacePressurePa` directly. The field is a public float, not
a setter with automatic gauge rebasing. At that assignment, for an
unchanged stored gauge s, before subsequent pressure/temperature updates,

    Pabs_new - Pabs_old = Pamb_new - Pamb_old
    Delta Q_air = (Pamb_new-Pamb_old) * sum_i(1/T_i)

for fixed T and a fixed cell set. In an idealized closed, rigid
room, merely changing the reference should instead preserve absolute
pressure by s_new=s_old+Pamb_old-Pamb_new. This is an algebraic
reference-shift test, not a recommendation to apply that change to all
cells: open regions must respond to the actual ambient pressure change,
and existing leak/sky/duct coupling and storage semantics matter.
The reviewed assignment does not perform this rebase. No claim is made
that the final post-solve room pressure must change by exactly that
amount: subsequent source, clamp, projection and transport operations
can change it. Need a stage-resolved matched experiment.

For example, fixed 293.15 K, Pabs=90000 Pa, ambient falling 500 Pa
at unchanged gauge implies a -0.556% ideal dry-mass proxy change at
the assignment alone. A 500 Pa weather change is a manufactured example,
not a measurement from Phase 3 or a claim about typical weather.

This creates a separate candidate baseline effect, preexisting at the
reviewed interface, not an established cause of R10. Phase 3.5-A
comparisons should freeze ambient or record each exact frame/sample,
Pamb before/after, gauge and absolute pressure, source ledger, and
thermodynamic state at the appropriate stage. Do not conclude that
the difference between Legacy and CoupledCoarse is caused by this
effect without matched evidence. Do not conflate real weather-induced
exchange with a pure reference change.

Sources: [ambient field and pressure baseline](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L1436-L1482),
[stored pressure and bounds](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs#L365-L411),
[map assignment](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L2904-L2920).

## 7. Scope and follow-up

The 84 selected non-generated-artifact blobs under shared GlobalEngine
and the planetary Simulation/Global, RimWorld/Global C# directories plus
GlobalAtmosphereInterface are identical between the two pinned
revisions (exclude obj/bin). This is a source-byte comparison, not
proof of identical runtime behavior or a semantic diff of all consumers.
Local map component differs between revisions; the direct ambient
assignment is observed in the tested revision; do not attribute its
behavior to the solver changes without a matched comparison.

The relevant boundary contract and selected planetary equations are
documented sufficiently to begin designing frozen-local fixtures.
Full planetary GPU/shader parity, energy and moist/ocean/ice/tracer
operators, weather producer inventory and source-linked tests remain
separate open tasks; none is a mandatory rewrite for the duct fix.
