# 04 — Ground, roof and wall thermal exchange

Status: source-derived first pass; not a full energy or heat-flux validation.
Read with [thermodynamics](05-thermodynamics.md), [execution order](03-execution-order.md)
and [boundary geometry](07-boundary-geometry.md).

## 1. Ground/roof kernel (Implemented)

`AtmosphereGroundEnergyKernel.Advance` updates ground temperature and returns
air-temperature and moisture increments, not energy in joules. `ApplyGroundEnergy`
skips blocked cells, disabled heating and nonpositive time step. It writes the
new ground temperature immediately and accumulates the air/moisture increments
in caller-owned source arrays. The primary map path applies these arrays before
`AdvanceProvisional`; `ApplyTemperatureDeltas`/`ApplyMoistureDeltas` journal
thermal expansion/vapor volume in roofed cells in compressible mode. This is
not a simultaneous solve of ground, air and pressure.

Let t be the configured simulation step, Tg ground Celsius temperature, Ta air
temperature, Te ambient temperature, Ts sky radiative temperature, S effective
solar input, s canopy shade clamped to [0,1], Ag ground albedo, kg ground thermal
rate. Define Sc = 0 if roofed, otherwise S(1-s).

Unroofed, nonfixed ground:

    N = Sc(1-Ag) - kr(Tg-Ts) - ko(Tg-Te)
    delta_g = N kg t

With a valid enabled skin anchor, compute a target Te plus the configured
skin excess; a positive excess is scaled by the bounded local absorbed-sun
share (when S > .02). The change is blended with a bounded pull toward this
target, not an additional independent flux. Ground is clamped to material
limits. Fixed ground is reset to its prescribed temperature instead.

The floor/air exchange then branches:

    roofed && nonfixed:
      k = min(.5, RoofedFloorExchangePerTick * 30 * t)
      q = k(Tg-Ta)
      delta_a = q
      Tg_new = clamp(Tg - q/max(1, FloorHeatCapacityRatio))
    otherwise:
      delta_a = (Tg-Ta) GroundAirConductionRate t

The unroofed or fixed-ground branch has no reciprocal floor temperature
decrement for this conduction term. The model is therefore not an isolated
two-body energy exchange in that branch. The ground field is a reservoir
subject to external forcing and bounds.

Roofed air receives another term

    delta_a += [Sc(1-Ar) RoofAirHeatingRate
                -(Ta-Te) RoofAirCouplingRate] krf t

where Ar and krf are roof albedo and thermal rate. Note that Sc is identically
zero on this branch. **Derived:** direct solar roof heating in this particular
kernel vanishes regardless of roof albedo and RoofAirHeatingRate. This is a
source-level finding, not proof that no other roof-related heating path exists.
The generated Burst ground-kernel source has the same `cellSun` and
`absorbed` expressions (lines 28,67). This corroborates the source-level
finding for both kernels, not execution of a deployed binary. Do not change
it without checking author intent and other sources.

If roof thermal rate <=0 and Ta>15 C, an additional relaxation toward 15 C is
applied, with fraction min(.5, 5e-5 * 30 * t). It is one-sided: it does not
warm air below 15 C. Thick rock is assigned zero roof thermal rate; orbit maps
also set nonnatural roof rates to zero in the mask builder. This makes the
branch relevant beyond thick rock; actual vacuum-map behavior needs separate
verification.

Plant transpiration adds max(0,transpirationRate) * clamp01(S/MaxSolarPower)*t
when the caller supplies a moisture array and solar activity is positive.
It subtracts that amount times LatentHeatPerUnit from air temperature.
This is a tuned scalar heat equivalent, not a computed enthalpy flux.
Unlike the humidity kernel's phase-change latent budget, this ground kernel
does not impose that budget on this term.

## 2. Scoped invariants (Derived)

For an isolated roofed nonfixed floor exchange with no clamp, no roof forcing
or transpiration, define C=max(1,FloorHeatCapacityRatio). Then

    Ta_new + C Tg_new = Ta + C Tg
    (Tg-Ta)_new = [1-k(1+1/C)](Tg-Ta)

For 0<=k<=.5 and C>=1 the temperature difference does not reverse sign,
and its magnitude cannot increase. The configured ratio is 30 in the pinned
1.7 tuning XML (runtime scaling and overrides must still be recorded).
These are invariants of the scalar exchange, not proof of energy conservation
in a compressible mixture; actual thermal capacity would depend on mass and
composition. Clamps, fixed ground, roof loss, skin anchors and solar terms
must be explicit sources/sinks in a budget.

The material table chooses coefficients by terrain properties/defName and
optional extension. Fixed and capped modes set bounds. Examples of
(albedo,thermal rate): water (.06,.03), ice (.55,.40), snow (.80,.20),
sand (.30,.95), marsh/mud (.10,.20), fertile terrain (.18,.70), fallback
(.20,.45). Roof rock baseline albedo .20; constructed .30; thick rock .10;
thin/constructed thermal rate .015; thick rock zero. These are model
coefficients, not measured physical conductivity or specific heat.

## 3. Wall heat and air leakage (Implemented)

`WallLeakBuilder` enumerates positive-axis pairs of open cells separated by
one to three blocked building cells. Natural rock, missing buildings and
map edges terminate a candidate. For each intervening building,

    r = max(1,HP)/300   (or 10 if HP is not used)
    R_air += r / airFactor
    R_heat += r / heatFactor

A nonpositive factor makes that resistance infinite. Effective pair
conductances are inverse summed resistances, or zero for absent/infinite
resistance. Door factors multiply air factor by 5 * (1.5 common / .8 powered)
and heat factor by 1.5. The actual extension properties and current HP matter.
This is separate from the ordinary open-face graph.

For elapsed game ticks n, pair endpoints a,b, heat coefficient gh:

    kh = min(.25, gh * 1.7e-4 * n)
    dT = kh(Tb-Ta)
    Ta += dT; Tb -= dT

Thermal expansion is noted before the temperature mutation, separately for
roofed endpoints. The unweighted two-cell temperature sum is unchanged by
this pair exchange; a mass-weighted temperature/energy sum generally is not.

In compressible mode with stored pressure, air coefficient ga:

    ka = min(.25, ga * 8e-5 * n)
    w = ka(Pstored_a-Pstored_b)
    ledger_a -= w/Pref; ledger_b += w/Pref
    share = min(1,abs(w)/Pref)

where Pref=100000 Pa. Vapor is immediately moved from upstream to downstream
by `vapor[from]*share`. Oxygen is blended at the receiver by
`(O2_from-O2_to)*share` through AddOxygenPercent; the donor is not decremented
by this operation. Mist and an advected enthalpy transfer are not present in
this method. Oxygen percentage is not itself an extensive mass variable.

The pressure ledger is consumed by `AddWallLeakSources` on a subsequent
projection, by adding v/(t*a*mask) to externalDivergence (a is pressure
acceleration scale). Entries are cleared; blocked cells/nonpositive
denominator can suppress application. In the normal primary map path
wall leakage runs AFTER projection and BEFORE duct completion. The vapor
and temperature state can therefore already have changed while the
associated pressure source remains pending. Do not diagnose a one-stage
mismatch as a complete-cycle loss without accounting for the pending ledger.

Pairwise signed ledger sum is zero before filtering. This does not imply
zero exchange through the boundary of a selected component; walls can
connect different pressure components. A geometrically sealed component
is not necessarily impermeable over a full simulation cycle.

## 4. Phase 3.5 implications

- Measure the raw floor/air increments, material clamps, roof loss and
  transpiration before applying them; distinguish ground reservoir from air.
- Preserve signed pending wall-leak and thermal ledgers across observation
  boundaries. Match physical elapsed ticks when comparing modes.
- A pressure-only manufactured closed region must disable wall leakage
  or explicitly account for it. A thermally closed reference also needs
  controlled ground, roof, phase change and external forcing.
- The Pilot's cooling supports the deflation/convergence hypothesis, but
  wall exchange and thermal reservoirs make an exact closed adiabatic
  ideal-gas interpretation unjustified without stage-level observations.
- No production tuning changes are proposed here.

## Sources

Pinned Phase 3 revision:
- [Ground kernel](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/AtmosphereGroundEnergyKernel.cs#L5-L89)
- [Generated ground kernel](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/Burst/AtmosphereGroundEnergyKernel.generated.cs#L21-L85)
- [Ground materials and roof coefficients](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/GroundMaterialTable.cs)
- [Source accumulation](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L278-L363)
- [Wall pair construction](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/WallLeakBuilder.cs)
- [Wall leak application and consumption](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.WallLeak.cs#L17-L79)
- [Primary map ordering](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L2374-L2425)
- [1.7 tuning](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.7/Defs/AtmosphereTuning.xml)

Generated backend parity, actual tuning scaling and complete external source
inventory are still open.
