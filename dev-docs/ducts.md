# Ducts, grilles and saves

Decisions and limits in force for Duct Recovery on develop. Evidence is in
[Stage 3](archive/alpha/stage-3.md), [Stage 4](archive/alpha/stage-4.md) and
[Stage 5](archive/alpha/stage-5.md).

## Open questions

**Fallback at 1x.** A restored backlog can fill the 48-cut queue and hand
control to Legacy at normal speed. The larger flows sampled there came
from the [uncorrected Legacy](#legacy-room-correction). Keep the fallback as designed.

**Roof cowls.** Two cowls, one on hidden ducts, ran and were removed in game on
Tiia_Full ([S6-4](archive/alpha/stage-6.md#s6-4-m1-game-checks)). Forced
storm wind up to 80 m/s caused no sustained oscillation and no handoff
([M2 checks](archive/alpha/stage-6.md#m2-checks-moved-from-m1)).
Intake was not looked at separately.

**Wall grille opened late.** Closed for M1's build: opened against 1,000 to
5,000 Pa in game, the flow peaked at 6 to 19.5 Q and settled in 25 to 70 ticks
([M2 checks](archive/alpha/stage-6.md#m2-checks-moved-from-m1)).
The starting guess that kept such a cut within the old working limit
stays removed.

## Placement

**Placement checks.** Grilles and cowls have no count limit. While Recovery
owns the ducts, refuse a grille or cowl on the map edge, and check pending
construction for edge grilles before activation. Ordinary Legacy placement
is unrestricted. A temporary Legacy handoff keeps the edge rule while
Recovery is enabled. After explicit disable, the saved re-entry marker alone
cannot restrict placement. Active drains and restores stay guarded. Run
`python Tests/RecoveryDevices/grille_placement.py` for the source-linked
placement and activation checks. This does not exercise the game UI.

## Size limits

Owner decision 2026-12-21: size is a handoff, not a placement block or a stop.
A map past any of these hands over to Legacy as soon as the running cut is
paid, and re-enters once it is back within them.

| Limit | Value | Why |
| --- | --- | --- |
| Grilles and cowls | 128 | Cut time, not certification |
| Ducts, fans | 1,024 each | Save history size |
| Closed-room coarse groups and cells | 384 and 16,384 | Cut time and memory (dense group matrix) |

Closed rooms count with or without a grille; one without a grille counts up to
4,096 cells. Joining two counted rooms adds nothing. Walling off new small
rooms does.

A queue of 48 waiting cuts still hands over to Legacy, whatever the size.

Synthetic measurement, 2026-12-21, cloud container, one sealed room with
ports on a stride-3 lattice and a complete duct graph, whole `RunAffine`
call on a 160 x 160 grid (`/tmp` bench, not kept). Every case certified and
ended with a max row residual near 3E-9 Pa:

| Room cells | 4-16 ports | 32-64 | 128 | 256 | 512 | 1,024 |
| --- | --- | --- | --- | --- | --- | --- |
| 900 | 19-32 ms | 17-23 ms | - | - | - | - |
| 3,600 | 55-77 ms | 62-65 ms | 84 ms | 177 ms | - | - |
| 10,000 | 103-109 ms | 109-130 ms | 167 ms | 259 ms | 972 ms | 3,258 ms |

Above about 16 to 32 ports in a large room the direct interior factor goes
over its work bound and the solve falls back to MIC; that costs little. Port
cost becomes visible at 128 and dominant past 256.

In the game, Tiia with added grilles kept up at 1x with 32 (78 to 80 ms a
cut) and 64 (86 to 97 ms), and fell behind repeatedly with 128 (113 to
147 ms), so on a large map the full-queue handoff acts before the size limit
([S6-2](archive/alpha/stage-6.md#many-grilles-without-the-load)). The
owner kept the limit at 128 (2026-12-22): this is one map on one PC, and the
full queue already covers a map that falls behind.

Coarse groups, 5 x 5 sealed rooms around a 900-cell room with 16 ports:
0 groups 24 ms, 95 groups 29 ms, 192 groups 33 ms, 384 groups 57 ms,
600 groups 114 ms. Tiia has 81 to 93 groups and
about 2,000 cells, changing as doors open.

## Common and hidden ducts

**Stage 3B settlement approved.** A fan or floor grille moving to a
grid that already has a pipe keeps its own contents. For Alpha, retire
the displaced pipe as a construction loss and initialize a newly exposed
pipe from the ordinary donor. No dormant storage or compensation. Revisit
this alongside strict isolation and the other conservation cases below.

- The owner approved carrying the internal gas of a surviving fan or floor
  grille with the device when it changes grid. A wall grille has no device
  volume, so only its connection changes.
- Two untagged old rows in one cell load as common first, hidden second,
  with a warning. Parallel edge flows that cannot be assigned are cleared.

## Solver checks

Owner decision, 2026-12-21. Recovery has no pressure envelope and no flow
limit on a duct map. The 2,000 Pa envelope, the 4 or 6 Q accepted-cut screen,
the 20 or 40 Q working limit, the 200 and 2,000 Q event limits, the jet and
event relief and the three warm-ups are gone. They were early execution
ceilings, not physics, and they refused the
[join oscillation](#grille-loss) that Legacy shows too.

These checks remain and reject a cut before anything is written:

- every pressure, flow and residual is finite;
- the combined operator is certified positive definite and the port response
  symmetric and passive, with bounded pivots;
- every stored port-block and coarse correction lowers the certified energy,
  or halves its local residual at the float floor, so a solve cannot diverge;
- the native flow evaluator agrees with the affine flows to 1e-12.

Choked flow is throttled, not capped. Before the solve, `PredictThrottles`
lowers a grille or chain that the stored pressures would drive past its choked
flow. After the solve, `FinishStep` records the solved flows as they are and
sets the throttles for the next step. A pressure change after preparation, as
in a beam strike, can therefore pass one large sample. Separately, gas transfer
takes no more than a donor holds. No check confirms that the fixed sweeps
converged, as in Legacy. Other solver owners keep their limits.

Saves from earlier builds may carry event relief progress. It is read and
ignored.

## Grille loss

Owner decision, 2026-12-21. Grilles, duct chains and roof cowls linearize
their quadratic loss around a flow. That flow used to be the mean of the last
two flows. A grille opening on a large pressure difference then started at the
`MinSpeed` floor, passed several times the steady flow, collapsed the next cut
and rebounded. Joins at 1,495 Pa and above quarantined on that rebound until
the [limits were removed](#solver-checks).

`DuctNetwork.RefineLosses` now predicts each step's flow from the stored port
pressures and moves the linearization flow to the geometric mean of the old
flow and the prediction, up to four passes, before the step is prepared. Fan
terms and throttles are unchanged. This changes Legacy too, because both use
`PrepareStep`.

- Joins at 1,495, 1,894 and 2,194 Pa in game: first cut 12.8, 14.9 and 16.3 Q
  (33.7, 39.0 and 42.4 Q before), then a steady fall with the room pressure,
  no rebound and no quarantine
  ([record](archive/alpha/stage-5.md#joining-rooms-without-limits-and-with-the-refined-loss)).
- A fresh floor grille at 1,495 Pa in the Transfer probe passes 13.6 Q in its
  first step; the steady quadratic flow is 14.4 Q and the old law gave 117 Q.
- Preparation of a 938-cell, 59-grille network went from 0.015 to 0.030 ms.
- Legacy on Tiia still swings by several thousand Pa and cools the duct room
  to about -26 C with the refined loss, as before it. The lagged loss is not
  the cause of the original Legacy symptom. [The next section](#legacy-room-correction)
  names it.

## Legacy room correction

Owner decision, 2026-12-23: this is the default solver, and Recovery is off
unless the player turns it on. With it off, a save made under Recovery loads
and hands its map over to Legacy; with it on, Recovery resumes. The handoff
keeps the air. As in every handoff, only gas still owed after a duct edit that
its cell cannot hold is logged and dropped.

The oscillation needs a duct room that an open vent or gap joins to another
room. With the vent closed it does not start. A grille outdoors makes it much
stronger.

After the sweeps, `DeflateEnclosures` shifts each whole room to balance it. It
subtracted the duct flow but divided by the storage and faces only, although a
shift also changes the duct flow. That overshot and reversed the flow at the
next correction. `SolveDuctEnclosures` now solves the duct rooms together with
the duct response `Ys`, and the flow is recorded from the final pressure.
Recovery does not use this path.

`Tests/LegacyDuctRooms` runs the real engine without Burst on a synthetic
250 x 250 map. No solver is the reference. The returned pressure goes back into
the balance that all solvers share. That shows solver error, not model error:

- Seven layouts, 40 steps each: no strong reversal. The old code fails on the
  open vent.
- Open vent, after the first six steps: the worst cell is off by 39.5 Pa with
  the old code, 0.04 Pa now and under 0.0001 Pa with Recovery.
- The remaining cell error sits beside an outdoor grille (0.41 Pa from a
  2,000 Pa start). More sweeps do not remove it, and moving the grille one cell
  does, which points at the red/black order: the duct flow reaches the grille
  cell after its neighbours are solved.
- Rooms balance as a whole within 0.0002 Pa. Recovery leaves 0.014 Pa there per
  step, so a sealed room without a duct rose from 60 to 60.558 Pa in 40 steps.
  Rounding is the likely cause. Not checked in game.
- A prototype with the same equations, 24 random layouts: the old Legacy kept
  oscillating in 4, the repaired one in none.
- Median pressure solve on the vent layout: 5.6 ms before, 5.1 ms after,
  46 ms with Recovery (4 cloud cores).
- Many separate ducted rooms on one network, whole pressure step before and
  after: no clear change up to 128 rooms (20 to 25 ms), 53 against 79 ms with
  256 and 198 against 349 ms with 512. The dense solve is cubic, as the duct
  response already was.

In game, on copies of Tiia, the sustained reversals and the cooling at 6x were
gone, at Legacy's solve time. Three of five preset limits were missed in places
([comparison](archive/alpha/stage-6.md#legacy-correction-game-comparison)).

Open: other colonies, vacuum, and the higher peak of one grille in an
explosion. An earlier offline attempt was rejected on a 0.04 Pa cell limit and never ran a trajectory.

## Solver cost

Why the corrected Legacy is the simple form of Recovery, and what was put off
(owner questions, 2026-12-23). Both solvers take the same six-tick step. In
game on Tiia the median solve is about 4 ms for Legacy, corrected or not, and
55 ms for Recovery.

**What Recovery needed to do.** The oscillation comes from one missing term:
how the duct flow answers a change of room pressure. Recovery puts it into a
solve of the room cells, ports and room groups together. The corrected Legacy
puts it into [one small system per duct network](#legacy-room-correction), with
one unknown per ducted room.

| | Legacy, corrected | Recovery |
| --- | --- | --- |
| Outdoor and other cells | Red/black sweeps, rows in parallel | Red/black sweeps, one thread with SIMD |
| Cells of ducted rooms | The same sweeps | Direct factor, or an iterative solve when it is too large |
| Duct response | In the room correction | In every port, room and group correction |
| Checks | None | [Energy, residual and flow checks](#solver-checks) after each correction |
| Lost by the simple form | Up to 0.7 Pa in a cell beside an outdoor grille, no refusal of a bad solve | - |

**No single part to speed up.** The last stage timing is from Tiia on
2026-12-16 ([TR-0002a](https://github.com/FennexFox/Atmosphere_Overhaul/blob/archive/phase35-trial-final/dev-docs/plan/phase3.5-compatible-deflation/03-decisions-and-backlog.md)):
about 75 ms per cut, of which the room interior took 7, the group factor 9 and
the outdoor sweeps 5.5. The code has changed since, so the shares may have too.

**Multicore, deferred.** [Backlog item 8](https://github.com/FennexFox/Atmosphere_Overhaul/blob/archive/phase35-trial-final/dev-docs/plan/phase3.5-compatible-deflation/03-decisions-and-backlog.md)
would run the outdoor sweeps, array copies and maxima in parallel. They took 15
to 18 ms of that cut, and the expected saving on 20 logical cores was 10 to
12 ms. That is an estimate, never built. It was not needed for the 100 ms budget
at 1x, and it would not reach the 33 ms of 3x. It stays deferred while Recovery
is off by default.

**Burst.** Not used on RimWorld 1.7: `BurstBackend.Initialize` returns to the
managed solver, so every 1.7 time here is without it. Recovery already uses .NET
SIMD in its outdoor sweeps and maxima. Whether Burst would add anything on 1.7
was not measured.

**If the corrected Legacy proves too coarse,** add to it instead of trimming
Recovery. Find the cause of the higher
[grille peak in an explosion](archive/alpha/stage-6.md#legacy-correction-game-comparison)
first. Two untested ideas: solve each grille cell and its neighbours once more
at the end, and add sweeps only while a flow is large. More sweeps alone did not
remove the error beside the outdoor grille.

## Explosions

- Recovery computes explosions. Blast heat uses the temperature channel. The
  next cut takes blast wind and the pressure that the acoustic wave leaves.
  Pressure lands before the solve and wind after it, as in Legacy. A cell
  that is blocked by then drops its share, also as in Legacy.
- A blast during a pending handoff waits for Legacy.
- Hot rooms cool more slowly than in Legacy, where reversing duct flow removes
  the heat. A save keeps air temperature only up to 120 C, with either solver.

## Tornadoes

- Recovery computes tornadoes. Each cut stores the position and strength of
  every tornado at its end tick, so a late cut follows the real path. The
  cut applies it after the solve for its six ticks, with the Legacy law.
  Legacy samples once per launch, about every 30 ticks.
- Recovery does not start during a tornado. After a handoff, the calm wait
  begins when it is gone.

## Orbital beams

- Recovery computes orbital power beams. Each cut stores the position and age
  of every beam that burns at its end tick, and applies it for its six ticks
  with the Legacy law. The last one to five ticks of a beam can be dropped.
- The opening blast runs like any [explosion](#explosions). Recovery does not
  start during a beam.
- Owner decision, 2026-12-21: a beam on a closed duct room stays in Recovery.
  It brings the room to 3,000 C within one cut, while that cut's losses were
  linearized at the cold pressure. The cut therefore passes one sample of
  about 7,000 Q, where the steady law gives about 120 Q; Legacy shows the same
  sample at 2,361 Q. Later flows are 30 Q or so, mass is conserved and the
  room peaks at 196 kPa against 667 kPa in Legacy
  ([record](archive/alpha/stage-5.md#beam-on-a-duct-room-without-the-handoff)).
  Refining the losses after the beam heat is applied would remove the sample;
  it is a known limitation, not scheduled.
- A load registers a burning beam again from the game's own start tick, with
  either solver. Its opening blast does not repeat. Legacy used to lose the
  rest of the beam on a load. Air above 120 C is still saved as 120 C, and
  ground above 150 C as 150 C.

## Gravship landings

- Recovery keeps the map when a gravship lands. The hull enters the masks like
  any other edit. Between the same two cuts each sealed cell takes the mean air
  of the ship at launch, with half of its pressure difference to the new map.
  Open deck takes ambient air. Legacy uses the same rule.
- Cuts that still wait at the landing run with the hull in place.
- A map that ends up past a [size limit](#size-limits) after a landing goes to Legacy as
  soon as the running cut is paid. Recovery cannot run the cuts that still
  wait, so their inputs return to the live buffers and Legacy pays the whole
  span. Their push of target wind is dropped, and Legacy samples shafts,
  tornadoes, beams and weather again instead of using the cuts' samples.
  Captured air mover steps return and run first.
  Legacy does not save live inputs, so a save before its first launch loses
  the returned ones. Recovery returns after the calm wait once the map is
  within the limits again.
- A save settles a waiting landing first, so it no longer loses the hull air or
  refuses. The air of a ship in flight is not saved, with either solver. After
  such a load it lands with 1 atm, 20 C and 21% oxygen.

## Rooms without a full roof

A duct room may lose some or all of its roof while Recovery runs. Its air is
then solved like outdoor air, without the extra check on sealed duct rooms.
Such a room used to quarantine Recovery, or refuse its start.

## Saves

**Saved air.** Reading a field before `FinalizeInit` armed the seeding for new
maps, so a reloaded Legacy save restarted room temperatures and stale-air
oxygen (up to 10.8 C in a cell on Tiia; also upstream). Restored air now
cancels it. A save without oxygen, or without pressure in vacuum, is still seeded.
Two losses remain in every save, also under Recovery: vapor is stored up to 20
only (humid Tiia held up to 25.3 and lost 9% of its total), and pressure is
rounded down by up to 9.3 Pa. Fixing them changes the save format.

- With DBH enabled, use a [rebuilt compatibility DLL](devices.md#compatibility-dlls).
  The tracked DLL caused quarantine on the second load in one process.
  The rebuilt DLL passed [three consecutive loads](archive/alpha/stage-4.md#second-load-in-one-process-2026-12-20).
- Duct graph history uses v1 to v4. Maps without a cowl still write v2 or v3.
  A map with a cowl writes v4.
- Queued environment inputs use a separate format (AOE2 to AOE9).
  AOE5 added [shaft state](devices.md#ventilation-shaft) and AOE6 added
  [jet steps](devices.md#turbojet). AOE7 added [tornadoes](#tornadoes) and
  AOE8 added [beams](#orbital-beams) and AOE9 the [movers of other
  mods](devices.md#air-movers-and-step-listeners-of-other-mods). Each is written only when a queued cut
  needs it, and older builds refuse it. Preserve all readers.
- Queued source inputs use AOQ1 to AOQ5 and the open cut up to AOS8. AOQ4 and
  AOS8 added [ground heat](devices.md#heated-floor-mat-and-fires). AOQ5 added
  [explosions](#explosions). An explosion that no cut has taken is saved beside
  them. Builds before Stage 5A refuse AOQ5, but can drop that separate part with
  only a log warning or none. Reopen such a save with the build that wrote it.
- Builds before Stage 4A cannot read v4. They stop Recovery, pause and refuse
  to save, leaving the file unchanged. Keep a save from before the first cowl.
- Saves work while a Legacy handoff is pending, from six ticks after the last
  cut. The moving acoustic wave of an explosion is never saved, as in Legacy.
- A save publishes waiting wall and duct edits first. If one of them exceeds
  the [size limits](#size-limits), Legacy takes the map before the file is
  written, because a load refuses a Recovery checkpoint above them.
- Still refused: holds for unsupported inputs.
