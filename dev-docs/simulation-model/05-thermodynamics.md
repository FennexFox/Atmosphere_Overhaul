# Thermodynamic coupling and scoped conservation

Initial source reconstruction. Do not interpret the pressure equation as a
complete equation of state or the budgets below as SI mass/energy accounting.

## 1. Thermal expansion as a pressure source

**Implemented.** `NoteThermalExpansion(i, deltaT)` accumulates

```text
v_i += (deltaT / Tref_i) * max(0, Pamb + s_i)/Pref
```

`Tref` is cell Kelvin (floor 50 K) or the cached arithmetic mean Kelvin
for a closed, non-sky air-mover component when available.
`NoteVaporVolume(i, deltaHpa)` adds `100*deltaHpa/Pref`.
`AddThermalExpansionSources` injects `v/(TimeStep*a*ObstacleMask)` into
externalDivergence for positive mask and positive denominator, and records
the consumed thermalStep. Calls include roofed-cell explicit temperature
and moisture deltas, captured phase changes and wall heat transfer.

For an idealized closed uniform cell set with an exact solve and no
other source, the summed identity in [chapter 02](02-pressure-operator.md)
gives a first-order response `delta_s = Pabs*deltaT/Tref`, with an
additional `100*deltaHpa` term when applicable.
This is consistent with a linearized constant-volume ideal-gas thermal
pressure response. It is not an exact finite-increment EOS for arbitrary
inhomogeneous fields.

Do not assume every temperature change is routed through this ledger.
Advection, scalar correction, diffusion, API writes and postprocessing
require a separate source/call-site audit.

Sources:
[thermal/vapor ledger](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs#L535-L625),
[explicit source calls](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L278-L299),
[moisture and divergence sources](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L383-L429),
[pre-project thermal expansion](https://github.com/FennexFox/Atmosphere_Overhaul/blob/8cf4e0a51135a073114ad859d6751949a60caac5/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs#L506-L566).

## 2. Adiabatic adjustment after storing pressure

**Implemented.** `StoreCompressiblePressure` clamps the newly solved gauge
pressure and estimates a relative mass-like change (the local variable is
named massChange):

```text
Pold = Pamb + s_old
mchange = (s_new - s_old - Pref*thermalStep - SourceRisePa)/Pold
ratio = clamp(1+mchange, 0.5, 2)
weight = clamp(Pold/Pref, 0, 1)
exponent = 0.4*max(0, CompressibleAdiabaticFactor)
deltaT = T_K * (ratio^(exponent*weight) - 1)
```

Cells below 1000 Pa old absolute pressure and tiny changes are skipped;
temperature is clamped. The source-rise term uses the per-component
volume ledger for sealed components, not every transport flux.

The 0.4 exponent resembles gamma-1 for ideal diatomic gas. That is a
possible mathematical interpretation, not a claim about upstream intent
or a complete adiabatic equation. `mchange` is not a directly measured
mass difference. Cooling/heating error can arise if pressure residual or
ledger error is interpreted as compressive/expansive response.

`ConserveAdiabaticHeat` conditionally cancels the weighted net adiabatic
temperature delta in sealed components. It compares sums of absolute
pressure before and after subtracting heat/source terms, and proceeds
only if their difference is within a relative 1e-5 threshold.
Weights are approximately `Pabs/T_K` after adjustment.
This is a scoped correction, not a total energy balance in joules.

Source: [store and adiabatic correction](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs#L362-L474).

## 3. Existing scalar transport budget correction

**Implemented.** `BeginScalarConservation` records for closed non-sky
air-mover components, with positive-mask cells:

```text
Q_air = sum_i max(1, Pamb + StoredPressureAt(i)) / max(1, T_i+273.15)
Q_vapor = sum_i max(0, Moisture_i)
Q_mist  = sum_i max(0, Mist_i)
Q_oxygen = sum_i (Oxygen_i + fractionalResidual_i)
```

After semi-Lagrangian scalar advection, `EndScalarConservation` recomputes
the sums. It scales Kelvin by `Q_air_after/Q_air_before` if necessary,
vapor/mist by before/after ratios when positive, and oxygen similarly
(subject to enabled flag, quantization and clipping).

**Derived.** At fixed pressure and absent floors/clips/roundoff, uniform
Kelvin scaling by k scales sum(P/T) by 1/k. Thus the implemented rescaling
restores the particular Q_air proxy in that scoped advection stage.
It neither conserves actual dry-air mass by definition (no vapor subtraction,
per-cell physical volume or gas constant) nor establishes total energy
conservation. Subsequent diffusion, phase change, projection, leakage,
transport and boundary operations lie outside this before/after pair.

Source: [scalar budget implementation](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Transport.cs#L69-L155),
[advection order](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L206-L241).
The transport file is byte-identical to the pre-project ancestor.

## 4. Phase change and wall exchange

`AtmosphereThermodynamicKernel.Advance` uses a Magnus-type vapor capacity,
evaporation driven by humidity deficit/wind/pressure/water mask, mist
evaporation and condensation, latent temperature changes limited by a
per-step budget, rain removal and outdoor dissipation. The kernel exchanges
numerical vapor/mist quantities directly; this is not yet a verified SI water
mass or latent energy model.
[Kernel](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/AtmosphereThermodynamicKernel.cs#L20-L107).

`ApplyWallLeakage` occurs after projection. It applies pairwise opposite
temperature changes and records roofed-cell thermal expansion for a
subsequent projection. Air exchange is computed from stored pressure
difference and conductance; opposite pressure-equivalent entries accumulate
in wallLeakVolume, consumed by AddWallLeakSources on a later projection.
Vapor and oxygen state adjustments occur in the leakage stage itself.
The staged ledger matters for any cycle-end conservation diagnostic.
An atmospheric component labeled sealed is not necessarily impermeable to
these exchanges.
[Wall exchange](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.WallLeak.cs#L24-L81).

## 5. Reinterpretation of the Phase 3 Pilot

Evidence: `ao-performance-Pilot-20261206-163456-266.zip`; source/build
identity in README; prepared C save SHA-256
`66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D`.
The nonducted A/B/corridor comprises 144+144+9 cells.
Initial temperature 21 C, weighted mean gauge pressure 0 Pa.
500 completed cycles; actual elapsed game ticks differ across runs.

| Solver | 500-cycle weighted mean gauge Pa | bounds on arithmetic mean temperature (C) |
| --- | ---: | --- |
| Legacy | -2305.0503 | 12.871–13.392 |
| RHS Only | -49.8564 | 14.859–15.519 |
| Coupled Coarse | -49.8086 | 14.864–15.525 |

These values were recomputed from the original trajectory CSV rows.
Temperature bounds use cell-count-weighted regional extrema; they are not
observed mean temperatures. The Pilot Default scenario did not export
cellwise thermo ledgers or per-cycle ambient pressures.

As a *conditional illustration*, assume common constant ambient
90883.65 Pa (from earlier C evidence, not independently observed in the
Pilot), equal cell volumes, and define Q=sum(Pabs/T_K).
For each region with positive absolute pressure, bounds on Q use
`N*(Pamb+meanGauge)/Tmax_K <= Q <= N*(Pamb+meanGauge)/Tmin_K`.
Summing these bounds and dividing by the initial Q gives:

| Solver | Conditional Q change bounds |
| --- | --- |
| Legacy | +0.052% to +0.234% |
| RHS Only | +1.843% to +2.076% |
| Coupled Coarse | +1.841% to +2.075% |

The Legacy cooling response is broadly consistent with the implemented
thermal source relationship; the experimental paths underrespond relative
to this reference. Because the signed residual can alter the regional
pressure/source balance, missing deflation is a concrete hypothesis with
an algebraic mechanism. Neither these bounds nor the earlier dry ideal-gas
proxy establish actual mass nonconservation. Wall exchanges, moisture,
ambient drift, actual geometry volumes and source histories are unresolved.
Do not claim that Legacy is physically exact or that restoring deflation
alone establishes conservation.

## 6. Verification needs (proposed, not implemented)

Use a frozen closed-cell operator test before a live fixture. Prescribe
uniform thermal ledger, zero velocity, no boundary flow and compare the
signed residual identity with the expected pressure response; separately
exercise the same Q_air invariant around scalar advection.
Then add real sources/leaks individually. Record stage-resolved ambient
pressure, stored pressure, Kelvin, ledger, residual sum and all explicit
boundary/device exchanges. Check both current-state and pending ledgers.
Do not introduce a physical mass/energy PASS threshold until their
definitions, units and model scope are verified.
