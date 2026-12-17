# State variables and units

Scope: local engine, first pass. **Implemented** unless marked otherwise.

## Grid and fields

`LocalAtmosphereEngine` allocates `Width * Height` entries, row-major (`x + z*Width`).
`AtmosphereField` holds Read, Write and Snapshot arrays; swapping is an update
mechanism, publishing copies current values for readers. A field being published
does not imply it is the same mathematical variable throughout the step.

| Field | Meaning / representation | Caution |
| --- | --- | --- |
| VelocityX, VelocityZ | cell-indexed horizontal velocity components, treated as speed in m/s by game code | not a separately stored conservative face flux |
| StoredPressurePa | compressible gauge pressure relative to local ambient, Pa | persisted state; not the projection unknown |
| Pressure.Read/Write | projection unknown during solve; baseline-normalized pressure afterwards | conversion depends on stage |
| Temperature | Celsius, Kelvin conversion adds 273.15 | not energy density |
| Moisture | vapor quantity on a partial-pressure-like scale (hPa in NoteVaporVolume) | not a verified water mass density |
| Mist | model mist quantity, numerically exchanged with vapor | physical mass conversion unresolved |
| RelativeHumidity | ratio, derived/clamped | not independently conserved |
| Oxygen | byte percentage plus fractional residual in relevant transport routines | not oxygen mass |
| GroundTemperature | separate per-cell temperature state | heat capacity/units audit pending |
| ObstacleMask | air eligibility/weight; nonpositive cells excluded | not yet established as a physical volume fraction |
| RoofMask | roof threshold > 0.5 for several paths | distinct from map-edge connection |
| FaceOpenX/Z | shared directional connection weights on adjacent cell interfaces | can be modified by vents/choke |
| externalDivergence | source field for projection | reset by ApplyDivergenceDeltas; not a direct SI mass flux |
| thermalExpansion, thermalStep | accumulated equivalent thermal/vapor source and consumed step ledger | not an energy ledger in joules |

Sources:
[engine fields and constructor](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L18-L173),
[field buffers](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/AtmosphereField.cs#L1-L47),
[oxygen/scalar budget](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Transport.cs#L69-L155),
[thermal source](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs#L563-L625).

## Three pressure representations

Let `Pamb` be AmbientSurfacePressurePa, `s` be StoredPressurePa,
`Pref = 100000 Pa` (AtmosphereColorUtility.StandardPressurePascals),
`Kdisplay = 1000 Pa` per display unit, `dt = max(1e-4, settings.TimeStep)`,
`a = max(0, PressureAccelerationScale)`, `rho0 = 1.2`, `L = 1`.

1. Physical proxy: `Pabs = Pamb + s`. `StoredPressureAt` returns stored
   pressure in compressible mode, or the noncompressible sealed + oddity
   state otherwise. `Pamb` is a map property; the engine's default initializer
   101325 Pa is not the reference pressure nor necessarily the actual map ambient.
2. Projection: `c = dt / max(1e-4, a*rho0*L)`, `pn = c*s_old`.
   At final storage, `s_new = clamp(p*a*rho0*L/dt, -Pamb, 19*max(Pamb,Pref))`
   for active cells. The two conversions are inverses only off the numerical
   floor and clamp branches. Map-edge projection pressure is zero.
3. Publication: compressible `Pressure.Read` becomes
   `(max(0,Pamb+s_new)-Pref)/Kdisplay` in `ApplyThermodynamicPressureBaseline`.
   The noncompressible branch instead adds its dynamic and sealed/oddity
   pressure and, for roofed cells, a temperature-ratio baseline.
   `PressurePascalsFromSolver` in the color utility decodes representation 3,
   not representation 2 despite its name.

Do not feed published pressure into a matrix residual or treat projection units
as Pa. Do not add the temperature-ratio baseline to compressible stored pressure
a second time. A diagnostic should record representation and stage, reference
and ambient pressure, actual dt/a, and whether clipping occurred.

Sources:
[reference and display conversion](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereColorUtility.cs#L7-L10),
[decode](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereColorUtility.cs#L183-L208),
[projection scaling](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs#L188-L218),
[stored pressure](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs#L362-L411),
[published baseline](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L1434-L1480).

## Geometry and connectivity are not interchangeable

- Air-mover components: connectivity labels with distinct map-edge/open and
  sky flags. `IsSealedComponent` requires neither. A sealed component can
  still exchange through explicit devices and wall leakage.
- Enclosures: connected roofed air and selected unroofed hole cells (at
  least two roofed neighbors through open faces), with boundary face lists.
  An enclosure need not be a fully sealed air-mover component.
- Aggregates: subdivision inside an enclosure. A passage cell with open
  opposite faces and closed perpendicular faces is separated into a singleton.
- Duct network components: graph of devices/duct nodes, not the same
  topology as either atmospheric partition.
- Coupled coarse basis: selected eligible atmospheric groups, not all
  enclosures or aggregates.

Use stable cell indices and geometry, not regenerated integer labels, when
comparing across replays. Do not infer a physical volume or complete isolation
from the label 'enclosure'.

Sources:
[sealed component predicate](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.AirMovers.cs#L34-L54),
[enclosure construction](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Enclosures.cs#L23-L104),
[aggregate construction](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Enclosures.cs#L131-L211).

**Open:** exact face/mask construction and volume interpretation; scribing
and quantization for each field; global/local coupling, noncompressible
source accounting, temporal snapshots, complete duct conversion and gas units.
