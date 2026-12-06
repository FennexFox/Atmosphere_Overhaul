# Air movers, jets, shafts and forcing — implemented model

Status: fourth source analysis increment. Scope: local transport and
forcing call paths, not a complete inventory of every gameplay producer.
Revision `ad440484a65bb01577c8d0015dbc2543251298dd`; see [provenance](README.md).
Notation: `dt` = settings.TimeStep, `a` = PressureAccelerationScale,
`P0` = AmbientSurfacePressurePa, `Pref` = 100000 Pa. The symbol `v`
denotes the device's cell-volume convention, not universally an SI volume.

## Ordinary air mover (unconditioned exhaust)

**Implemented.** The map component first requires both ports to be open
and a return path. For positive request `Qreq` and maximum head `H > 0`:

```
Q = Qreq * max(0, 1 - max(0, Pout - Pin)/H)
v_req = min(1000, Q * elapsedTicks * fraction / AirColumnHeightMetres)
v = v_req * min(1, 0.5/max(inletDemand,outletDemand))
```

The pressure difference is 1000 times the difference of the published
pressure samples, not the current projection unknown. If H <= 0, the
request is not reduced by this head formula. Demand is the sum of
requested volumes at both endpoints. With a fixed command set the total
accepted incident volume at a port is at most 0.5 per call. This is a
limiter on the command's volume units, not a proof of mass conservation.

The engine adds an inlet/outlet signed divergence pair:
`externalDivergence[inlet] -= v/(dt*a*mask[inlet])` and
`externalDivergence[outlet] += v/(dt*a*mask[outlet])`.
The masked source sum cancels for the two ports; this is a source-level
identity, not a statement about their realized pressure response.
Momentum impulses are accumulated, and outlet scalar targets are
volume-weighted inlet samples. Mixing uses

```
f(v) = 1 - exp(-max(0,v))
x_out' = x_out + f(v) * (x_in - x_out)
```

Temperature, vapor, mist and oxygen are mixed. There is no corresponding
subtraction of these scalar fields at the inlet in this routine.
Oxygen uses a separate outlet rounding carry. RH is recalculated.
The patch manager receives the outlet scalar state, if a domain exists.
Registered gases are queued separately (see below).

**Derived.** For a fixed donor, two successive mixes with v1 and v2
equal one mix with v1+v2 in exact arithmetic. This property need not hold
for changing donor, demand limiter, geometry, quantization or pressure.
The scalar rule is a well-mixed receiver replacement law, not a conservative
two-cell mass/enthalpy transfer without further accounting for air movement.

Sources:
[AirMoverTransport.cs](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/AirMoverTransport.cs#L6-L34),
[map ordinary movers](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.AirMovers.cs#L235-L302),
[volume sources](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.AirMovers.cs#L491-L516).

## Conditioned exhaust: pressure-coupled nozzle and JetTransport

**Implemented.** The map prepares requests before projection and completes
scalar transport after projection. This supplements, rather than replaces,
the [nozzle pressure-edge audit](08-nozzle-and-choke.md).

1. Validate ports, classify return path and endpoints (Solve, Sky, Sealed).
   A shared return path leaves both Solve; otherwise non-edge-connected
   endpoints become Sky or Sealed based on sky connectivity.
2. Convert requested volume per tick to a cell-volume request using elapsed
   ticks and configured air-column height; cap at 1000 before compressible
   scaling. In compressible mode multiply by `max(0,(P0+stored[inlet])/Pref)`.
   Convert head to pressure-solve units; use configured exhaust temperature
   floor, oxygen and water source. The water conversion uses R_v=461.5 and
   100 Pa/hPa, with the configured column height.
3. Group equal endpoint/direction requests, combine scalar targets by
   volume, limit shared demand with 256, require an open axial path.
4. Add nozzle pump with requested rate `v/(dt*a)`, inlet footprint, head
   and endpoint pin flags. In compressible mode set
   `SweptPerPa = Requested/max(1,P0+stored[inlet])`.
   Apply momentum based on the requested volume before the solve.
5. After projection scale volume and water by
   `fraction=clamp01(Rate/Requested)` and speed by `sqrt(fraction)`.
   Advance JetTransport with `applyMomentumAndVolume=false`; do not apply
   the same nozzle momentum/source a second time.
6. Report accepted volume, update sealed room offset, save accepted
   fraction for the next step, enqueue registered gas purge and path
   exchange, and hand touched scalar states to the temporal domain.

The sealed-end path is not the same as the ordinary divergence pair.
Pinned pressure is based on `SealedComponentMean / displayScale`.
Before projection, the preceding accepted fraction drives an inlet/outlet
local zero-sum pattern (port source and distributed opposite source)
inside a sealed component. After transport the code changes
`SealedPressurePa` by `± (P0+sealedMean)*accepted/cellCount`, clamped per
cell. The compressible solver uses `StoredPressurePa` instead for its
storage term. The actual interaction of the two stores must be tested;
do not equate the sealed offset with compressible stored pressure or assume
a pressure-consistent transfer solely from the nozzle rate.

**Implemented.** JetTransport builds a cardinal axial path, stopping at
closed faces, invalid ports or map edges. Its requested path length is
`min(128,max(2,ceil(speed*dt)+2))`. The substep count is
`min(512,max(1,ceil(max(2*speed*dt,2*maxDemand))))`.
Each substep applies the same port demand limiter as ordinary movers;
then the outlet is mixed, water is added and adjacent path cells exchange:

```
e = min(0.5,speed*dt/substeps)
delta = e*(x_a-x_b)
x_a' = x_a-delta; x_b' = x_b+delta
```

The path is traversed in reverse order, and pair exchanges for registered
gas are accumulated as `e_acc' = (1-(1-2*e_acc)*(1-2*e))/2`.
Oxygen is rounded at the end (no exact fractional pair-sum guarantee).
The conditioned source may replace the incoming gas composition; this is
not an ordinary passive advection step.

**Derived.** Each exact scalar pair exchange preserves x_a+x_b and
multiplies their contrast by (1-2e). Repeated exchanges of one pair yield
the above accumulated coefficient. Combining exchanges on different pairs
or interleaving outlet injection generally does not commute. A single
combined exchange per pair need not reproduce the entire interleaved
transport. The substep cap and volume limiter are not a proof of stability
of the preceding pressure solve. The accepted transported volume may
differ from the volume implied by the final pump rate.

**Open.** Measure requested, pressure-solved and accepted volumes separately;
record actual momentum and sealed-end offsets, inlet footprint, and
pre/post transport state. R12's manufactured nozzle-edge overlap is not
a full conditioned-exhaust device test.

Sources:
[jet preparation](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.AirMovers.cs#L354-L459),
[completion and sealed offsets](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.AirMovers.cs#L467-L554),
[JetTransport](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/JetTransport.cs#L28-L136),
[endpoint classification and patterns](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.AirMovers.cs#L465-L547),
[sealed storage](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.AirMovers.cs#L39-L79).

## Registered gas handoff and point sources

Registered gases are separate from the built-in oxygen/vapor/mist fields.
`QueueAirMoverTransfers` captures `CellVolumes * ReadGasDensity(inlet)`
and can defer application until the scheduled gas task completes.
Normal transfer limits the amount by donor availability and receiver
capacity, with byte-backed rounding/carry. The exchange branch uses a
signed pair difference (integer magnitude for vanilla bridge). The purge
branch instead removes inlet gas and sets the outlet gas to zero: it is
an explicit sink, not a conservative transfer. Thus a generic gas budget
must distinguish transfer, purge, quantization and delayed records.

Point-volume commands are aggregated per index. In compressible mode
`AddPointVolume` scales the cell-volume request by
`max(1000,P0+StoredPressureAt(i))/Pref` and writes the divergence and
source-volume ledger. In noncompressible mode it uses open/sky source
or a sealed-pressure increment plus a capped zero-sum local pattern.
`MixReleasedGasCore` independently distributes scalar mixing over a
face-connected BFS, with budget `v*N/(N+v)` in a sealed component of
N cells and at most unit fraction per visited cell; it queues oxygen
deltas and weighted temperature targets. This is not an SI molar ledger.

Sources:
[gas transfer queue and application](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Gases/AtmosphereGasManager.AirMovers.cs),
[released gas and point-volume requests](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.AirMovers.cs#L100-L189),
[point-volume source](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.AirMovers.cs#L519-L547).

## Vent shaft: distributed source and ambient reservoir

**Implemented.** A shaft has a 4x4 footprint and a two-cell surrounding
field. Powered shaft sources are open mouth cells along the axial jets;
sinks are selected open diagonal corner cells. For each source/sink pair
the engine adds `rate = speed * fraction * ShaftSourceScale/(a * n_sinks)`,
where speed is capped and dt cancels. The total masked divergence is zero
over the pairs. This is not a duct pressure network or an ambient mass
flux calculation.

After projection `ApplyShafts` additionally relaxes stored gauge pressure:

```
r = elapsedTicks / 30
Pstored' = Pstored * (1-0.5)^r
w30 = min(0.3, 0.04 + 0.2*sqrt(max(0,T-Tambient)/20))  # passive
w30 = 0.6                                             # powered nonjet
w = 1-(1-w30)^r
```

Powered axial jet cells instead receive full ambient scalar replacement
(w=1) and a wind target (ShaftWindBlend defaults to 1).
The pressure relaxation applies to the surrounding unblocked cells,
including the powered case. `BlendCellTowardAmbient` interpolates
temperature, vapor and oxygen, reduces mist, and recomputes RH.
This is a reservoir interaction, not closed-system conservation.

**Open.** The stored-pressure write is after pressure finalization and the
display-pressure baseline update, before publication in the ordinary map
step. The displayed `Pressure.Read` is not recomputed by this routine.
Record stored and display pressure separately and examine synchronization
before interpreting sampled pressure-flow or mass balance. Shaft exchange
must be treated as a source/sink independent of duct transport.

Sources:
[shaft volume and ambient forcing](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalForcing.cs#L195-L295),
[ambient blend](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Shafts.cs#L7-L22),
[map execution](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L2374-L2424).

## Other direct forcing and timing boundaries

`LocalForcing.BeforeStep` adds beam heat targets to pending temperature
deltas. `AfterSolve` can drive vortex velocity, air temperature and
stored gauge pressure toward prescribed fields (outdoor cells), or
overwrite beam core temperatures, ground temperatures and oxygen and
drive inflow/pressure deficits. These are explicit phenomenological
forcing terms, not results of the duct solve. Their application after
projection is another reason not to interpret a published snapshot as
the immediate solution of the pressure equation.

Sources: [beam and vortex forcing](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalForcing.cs#L87-L194).

## Validation requirements

- Ordinary mover: fixed-donor mix, shared endpoint demand, head limit,
  paired divergence source and gas transfer/purge with accounting.
- Jet: actual pump rate vs accepted volume, repeated exchange ordering,
  speed and momentum timing, pin units, sealed offset vs stored pressure,
  external water/oxygen and gas source/sink.
- Shaft: paired source sum vs ambient exchange and post-projection
  pressure writes; compare same elapsed ticks.
- Explicitly record stage, geometry, state representation, requested and
  realized amount, pending ledgers, physical sources/sinks and clipping.
- Full gameplay producer inventory (plants, buildings, external APIs,
  global forcing and gas workers) remains a separate audit; no model
  changes are authorized by these observations.
