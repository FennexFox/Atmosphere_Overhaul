# 07 — Geometry, walls, vents and local boundary conditions

Status: initial source audit. Not a complete global weather/temporal
boundary specification. Read [04](04-ground-and-wall-energy.md) and
[06](06-atmospheric-transport.md) for transport through different graphs.

## 1. Cell and face geometry

`MapObstacleMaskBuilder.Rebuild` constructs binary air/roof/water masks.
An edifice that is absent or not full-fill is passable; full-fill vents are
passable if open; building extension `airPassable` can override; a door
requires `Open && ExchangeVacuum` unless an earlier condition already admits
it. Other full-fill buildings are blocked. Faces initially receive the
product of neighboring air masks. At the outer positive edge the
corresponding face weight is zero.

Open ordinary or wall-mounted vents can make a cell passable, force a roofed
mask and impose axial face orientation with transverse faces set to zero.
Damping mask is .001 for these cells. Other air cells use a tuned damping
factor from building air fill and vegetation; void terrain is specially
handled. This damping factor is not a volume fraction.

The builder preserves vent conductance by cell and orientation across
rebuilds, initializing new faces at .01. The pressure solve applies stored
conductance to nonzero axial faces before setup. After solving it predicts

    uface = .5(u_i+u_j) + h(p_i-p_j)
    g_next = 1 if |uface| <= speedLimit
             else max(1e-4,speedLimit/|uface|)

The end-of-cycle velocity clamp also limits the vent and axial adjacent
cell velocities and zeros the vent transverse component. This is a
lagged conductance and separate clamp, not an exact simultaneous
pressure/velocity constraint. Atmospheric choke can also modify faces
during Legacy pressure iterations; see [08c](08-nozzle-and-choke.md).

## 2. Different meanings of connectivity

Keep these separate in diagnostic schemas:

- Cell passability and face weights: local pressure stencil geometry.
- Air-mover components: flood fill on open faces, with edge/sky flags.
  `IsSealedComponent` requires neither map-edge nor sky flag.
- Legacy enclosure: roofed interior cells plus qualifying unroofed holes,
  with its own boundary faces. Aggregates split this enclosure further.
- Coupled coarse support: selected non-map-edge air-mover components with
  grille candidates, excluding nozzle-affected components. A sky beta term
  may exist in a selected group.
- Wall-leak pairs: cross blocked building cells without adding pressure
  stencil faces; signed sources applied later.
- Duct keys/components: separate hydraulic graph mapped to atmosphere by
  ports. Multiple ports may map to the same cell.
- Scalar/gas transport: some operators use only mask products or normalized
  mask weights; others use face weights (see [06](06-atmospheric-transport.md)).
- Temporal patch ownership: yet another support; not inferred from any of
  the above IDs.

Therefore "sealed", "not duct-connected", "not in the coupled basis" and
"conservative control volume" are not interchangeable. Excluded basis does
not imply absent duct response. A correction support Z is hydraulically
independent of ducts only if the relevant S^T Z response vanishes, or
equivalent conditions are proved for that operator. Structural IDs alone
do not establish full physical isolation.

## 3. Map-edge boundary rules (Implemented)

During the compressible pressure solve the outer row/column is set to
zero projection pressure; border and blocked cells receive zero alpha,
beta, prior p and rhs in setup. A roofed outer cell is not an ordinary
interior storage unknown.

`EnforceBoundaries` later:
- Sets normal boundary velocity to the corresponding ambient component at
  an open edge (passable and unroofed), otherwise zero; copies tangential
  velocity from the adjacent interior. Corners receive both ambient
  components only if open.
- Zeros pressure boundary entries before the display/baseline rewrite.
- Copies interior values to boundary for temperature, vapor, mist, relative
  humidity and ground temperature (corners from diagonal inner cells).
- Sets oxygen boundary to ambient.

The ordinary `ApplyOpenBoundarySponge` method is empty at the pinned
revision. Do not count its call as a damping effect. Separate ambient
nudging, damping, clamps and external forcings still exist.
The registered gas transport sets boundary density to zero, not a copy
or the ambient oxygen value.

Sky coupling is a beta diagonal term in the compressible operator for
unroofed cells, with separate sky choke processing. A roof hole and the
map edge are not the same boundary. The pressure baseline later rewrites
the pressure field for publication, so a displayed zero value is not
the Dirichlet projection variable.

## 4. Test implications

For a manufactured no-flux operator control, exclude outer boundary cells,
verify all cross-support face weights are zero, control beta, and inspect
nozzle and duct incidence. To make a *physical* closed-region test,
also exclude/account for wall leakage, scalar diffusion across zero faces,
thermal reservoirs, external sources and delayed transport. Use stage-specific
geometry stamps and stable coordinates instead of only component IDs.

Tests to add later: opening/closing a vent with adjacent transverse air,
edge-connected versus sky-only room, wall leakage with intact versus
damaged building, topology rebuild with pending ledgers, and clamp
versus final-pressure flow agreement. Existing R05–R12 are numerical
regression controls, not exhaustive geometry/transport proof.

## Sources (pinned)

- [Mask and vent construction](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/MapObstacleMaskBuilder.cs)
- [Vent conductance and velocity clamp](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Vents.cs#L19-L83)
- [Pressure setup and dispatch](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs#L188-L229)
- [Air mover connectivity](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.AirMovers.cs#L360-L465)
- [Enclosures and aggregates](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Enclosures.cs#L23-L211)
- [Coupled support selection](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.CoupledCoarse.cs#L39-L135)
- [Boundary enforcement](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L1643-L1720)
- [Empty sponge and scalar boundary copy](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L1782-L1810)
- [Pressure baseline](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L1436-L1482)
