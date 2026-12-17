# Local producer inventory and stage-resolved ledgers

Status: source-derived interface inventory for the duct solver scope.
Pinned source: `ad440484a65bb01577c8d0015dbc2543251298dd`. Not an exhaustive audit of every building,
third-party Harmony patch, or mod API caller. Use the actual applied
quantity, not a command's nominal rate, for each ledger.

## 1. Producer families and routing

| Producer / input | Native representation | Where it takes effect | Balance treatment |
| --- | --- | --- | --- |
| Ambient weather and altitude | Pa, Celsius, RH, velocity | PreparePendingFieldDeltasUnsafe | record ambient reference change separately from exchange |
| Outdoor temperature and humidity relaxation | pending temperature/vapor deltas | worker ApplyTemperatureDeltas/ApplyMoistureDeltas | external reservoir; record applied deltas |
| Legacy thermal-pressure source | divergence request | preparation then ApplyDivergenceDeltas | roofed cells skipped in compressible mode; outdoor selected-cell mean removed |
| External temperature queue | Celsius | drain into pending buffer | source producer and consumed/pending counts |
| External moisture queue | model vapor (hPa-like) | drain into pending buffer | same; do not assume kg |
| Released-gas heat mix | weight and weighted temperature | DrainExternalIncomingDeltasUnsafe, AddTemperatureDelta | direct applied temperature change |
| External mist / ground temperature | model mist / Celsius | direct Read-field and ground writes during drain | track clamps and actual delta |
| External velocity | cell velocity impulse | direct mask-weighted write during drain | momentum proxy, not SI impulse without mass |
| External pressure | display-scale pressure delta | AddStoredPressurePa in compressible mode; Pressure.Read otherwise | explicit pressure source, conversion 1000 Pa/unit in pinned source |
| External oxygen | percentage | AddOxygenPercent | include residual/quantization where applicable |
| Continuous source | rates per game tick | ApplyContinuousSourcesUnsafe using owner cell and elapsed ticks | record actual owner and interval; core routed separately |
| Explosion/residue and target wind | velocity/pressure/residue | queue, local or patch route, post-solve forcing | distinguish residue from stored gauge pressure |
| Ground, roof, plant transpiration | temperature / vapor changes | ground-energy stage | separate capacity proxy from reservoir source |
| Phase change | vapor/mist/temperature | thermodynamic kernel and phase-change capture | record transfer and latent adjustment, not joules by assumption |
| Thermal expansion and vapor volume | equivalent source ledger | AddThermalExpansionSources | consumed thermalStep versus pending thermalExpansion |
| Point-volume injection | cell volume convention | ApplyPointVolumesUnsafe / AddPointVolume | compressible sourceVolumeByComponent and divergence |
| Ordinary mover / shaft / nozzle | rates, volume and accepted flow | before projection, then selected transport and forcing stages | signed source, accepted volume, actual scalar change separately |
| Wall leakage | pressure and scalar exchange | after projection | next-step pending source must be retained |
| Duct flow / transport | standard m3/s, solver units, cell mixture | pressure solve then CompleteDuctStep | exact affine flow, actual transported amount, gas handoff |
| Beam / vortex / shaft postprocessing | direct state targets | LocalForcing.AfterSolve / ApplyShafts | do not attribute these changes to pressure solver |
| Geometry / room or region holds | topology or state overwrite | preparation or main-thread completion | account membership/state changes separately |
| Registered gas | density representation / queued transfers | gas manager tasks and completion | separate pending transfer, extinction, purge, rounding |
| Temporal ownership | source journal, local state and scope | fine advance, merge, rebase | separate owner, scope and ledger consumption |

Sources:
[prepare and drain order](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L1090-L1142),
[external deltas](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L1182-L1277),
[direct and pending writes](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L1286-L1420),
[continuous source ownership](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L1854-L1962),
[outdoor source mean removal](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L2904-L3018),
[map worker and publication](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L2340-L2435),
[thermal/source ledger](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs#L374-L434),
[thermal expansion](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs#L563-L625).
See chapters 04–10 for subsystem-specific equations and limitations.

## 2. A budget is a statement about an operation and support

For a fixed support E, representation X and consecutive stage boundaries:

    defect_X = sum_E(X_after - X_before)
               - applied_sources + applied_sinks
               - accounted_boundary_exchange
               - accounted_clipping_or_overwrite

A signed term is positive when it adds X to E; avoid counting a paired
exchange twice. Record pending ledger before/after separately: pending is
not a completed flux. Report membership changes independently instead of
subtracting sums over different cell sets. For pressure, use the frozen
operator balance in chapter 02, not a temperature/mass budget substituted
for it. For mass proxies, record Pamb, gauge and absolute pressure,
temperature, cell count and declared volume/weight convention at both ends.
Do not silently add or subtract vapor partial pressure without stating
which proxy is being calculated.

Not all producers can be converted into an additive physical mass or SI
energy ledger. Direct relaxation and target-state overwrites, the
pressure/temperature reference conventions, and nonconservative transport
require explicit classification. A numerical defect of a scoped budget
is not automatically a violation of a physically conservative model.

## 3. Required stage boundary sequence

Use the ordinary primary compressible path in chapter 03 for the initial
capture. No patch, nozzle, shaft, explosion or registered gas forcing in
the manufactured closed-region case. Disable or account for floor, wall
and outdoor forcing separately. A fixed temperature experiment must
apply a known source, not overwrite final temperature after projection.

Capture preparation/ambient change, pre- and post-provisional scalar
correction, pressure setup (after all RHS sources and initial choke),
post-sweeps before gradient/storage, post-storage/adiabatic, post-wall,
post-jet/duct, post-forcing, publication and main-thread completion.
Gas handoff may finish later; report completion explicitly and do not
treat an unfinished queue as a zero transfer.

For Phase 3.5-A only the first pressure-system and scoped thermal checks
are required. The full producer budget is a later Phase 3.5-D deliverable;
instrument only the selected fixture stages, with bounded capture size.
