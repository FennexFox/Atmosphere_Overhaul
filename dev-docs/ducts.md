# Ducts, grilles and saves

Decisions and limits in force for Duct Recovery on develop. Evidence is in
[Stage 3](archive/alpha/stage-3.md), [Stage 4](archive/alpha/stage-4.md) and
[Stage 5](archive/alpha/stage-5.md).

## Open questions

**Joining rooms about 1,500 Pa or more apart.** Smaller differences are
solved: the join [warm-up](#warm-up) passed in game with the new room at -305
and 795 Pa. At 1,495 Pa and above it still quarantines, because flow falls
to 4 or 5 Q and then rises again. Nothing between 795 and 1,495 Pa was tried.

- Expected: flow follows the pressure difference, roughly its square root, and
  falls smoothly as the rooms equalize. A small, quickly damped swing from
  inertia is possible.
- Observed: flow fell to a sixth while the room stayed near 650 Pa, then rose
  ([series](archive/alpha/stage-4.md#joining-rooms-at-different-pressures-2026-12-20)).
  The 795 Pa run shows the same shape (21.0, 5.2, 1.7, 3.0, 1.7 Q), but its
  rise stayed under the 4 Q screen.
- Cause, confirmed in game on 2026-12-21 (record in
  [Stage 5](archive/alpha/stage-5.md#joining-rooms-at-1495-pa-grille-trace)):
  the grille law in `DuctNetwork.PrepareStep` linearizes its quadratic loss
  around the mean of the last two flows. The new grille started at the
  `MinSpeed` floor (loss 6.4) and passed 33.7 Q. The next cut took its loss
  from that flow (79.4), so it carried 5.5 Q across about 600 Pa, where the
  steady law gives about 13 Q. The third cut gave 3.9 Q, and the fourth rose
  to 8.7 Q as the mean fell, past the 4 Q screen. This damped oscillation
  of the time stepping is shared with Legacy.
- Next: the owner chose to remove the limits that refuse it
  ([plan](alpha-plan.md#after-stage-5---pressure-and-flow-limits)).

**Wall grille opened late.** The fixed-response Transfer probe at 1,900 Pa
gave 223.29 Q on the wall layout and 198.48 Q on the floor control.
The initial diagnostic failed because it assumed both crossed 200 Q.
The test now checks their opposite sides of the ceiling and retains
the 10 and 4,199 Pa controls. Only the warm-up path adjusts the wall
guess. The join warm-up now covers the limits of a late opening, but not
this guess. The game checks of it used a floor grille, so a late wall
grille opening under a large pressure difference remains unverified.

**Fallback at 1x.** A restored backlog can fill the 48-cut queue and hand
control to Legacy at normal speed. Larger signed flows were sampled under
Legacy, but not at matched forcing. Keep the fallback as designed and treat
it as an unresolved playability risk.

**Roof cowls.** Intake, several cowls, hidden-grid cowls and storm wind have
not been checked in game.

## Placement

**Placement checks.** Recovery reserves the 16 grille slots across
floor and wall grilles, including disconnected devices, blueprints and
frames. Refuse edge ports before placement. Check pending construction
again before activation. Ordinary Legacy placement remains unrestricted
by this guard. A temporary Legacy handoff protects placement while
Recovery is enabled. After explicit disable, the saved re-entry marker
alone cannot restrict placement. Active drains and restores stay guarded. Run
`python Tests/RecoveryDevices/grille_placement.py` for the source-linked
placement and activation checks. This does not exercise the game UI.

Roof cowls count as grilles for the 16-slot and edge limits.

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

## Warm-up

The wall grille scratch guess applies only during the existing warm-up and
only to the starting pressure. Storage, equations, screens and failure
handling are unchanged. A later device edit does not get this help.

**Joining rooms.** When two open terminals first share a duct network (new or
opened grille or cowl, or a joining pipe), the flow warm-ups run again. The
joining cut may rise to the 40 Q working limit, or 200 Q while the entry flow
is above 40 Q. Later cuts must fall, and the 4 Q screen must return within ten
cuts. A save made during a warm-up continues it on load. The 2,000 Pa
envelope does not change. Evidence is in [Stage 4](archive/alpha/stage-4.md).

## Explosions

- Recovery computes explosions. Blast heat uses the temperature channel. The
  next cut takes blast wind and the pressure that the acoustic wave leaves.
  Pressure lands before the solve and wind after it, as in Legacy. A cell
  that is blocked by then drops its share, also as in Legacy.
- A blast during a pending handoff waits for Legacy.
- From the blast cut on, the 2,000 Pa envelope is suspended and the flow limit
  is 2,000 Q until flow is back under 200 Q, then 200 Q. Finite checks stay.
  The ordinary limits return after 100 cuts in a row within them. Cuts with
  every grille shut count for neither, but 600 of them end the 2,000 Q limit.
  After 600 cuts outside the ordinary limits the map goes to Legacy. While a
  jet runs, only flow above 200 Q counts towards them. Saves keep this progress.
- Hot rooms cool more slowly than in Legacy, where reversing duct flow removes
  the heat. A save keeps air temperature only up to 120 C, with either solver.

## Tornadoes

- Recovery computes tornadoes. Each cut stores the position and strength of
  every tornado at its end tick, so a late cut follows the real path. The
  cut applies it after the solve for its six ticks, with the Legacy law.
  Legacy samples once per launch, about every 30 ticks.
- While a tornado exists anywhere on the map, the 2,000 Pa envelope is
  suspended and the flow limit is 200 Q, as beside a running jet. Afterwards
  the limits return by the rule for [explosions](#explosions).
- Recovery does not start during a tornado. After a handoff, the calm wait
  begins when it is gone.

## Orbital beams

- Recovery computes orbital power beams. Each cut stores the position and age
  of every beam that burns at its end tick, and applies it for its six ticks
  with the Legacy law. The last one to five ticks of a beam can be dropped.
- The opening blast follows the rule for [explosions](#explosions). While a
  beam burns the limits are those of a [tornado](#tornadoes), and afterwards
  they return in the same way. Recovery does not start during a beam.
- A beam within 17 cells of a closed room with a grille hands the map to
  Legacy, with its blast. It brings the room to 3,000 C at once, and the flow
  passes 2,000 Q, which would quarantine the map. If an edit closes such a
  room while cuts wait, those cuts leave the beam out until Legacy takes over.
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
- The limits then follow the rule for [explosions](#explosions).
- A landing is not a placement, so the 16-slot check cannot block it. A map that
  ends up above 16 grilles and cowls, or 1,024 ducts or fans, goes to Legacy as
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
- Still refused: holds for unsupported inputs.
