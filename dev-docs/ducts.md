# Ducts, grilles and saves

Decisions and limits in force for Duct Recovery on develop. Evidence is in
[Stage 3](archive/alpha/stage-3.md), [Stage 4](archive/alpha/stage-4.md) and
[Stage 5](archive/alpha/stage-5.md).

## Open questions

**Open: joining rooms at different pressures.** In the same trial a plain
FloorVentGrille at (91, 213) quarantined Recovery on opening: 8.2 Q against
the 4 Q Record screen. A cowl there did the same. The warm-up covers fresh
activation, not a later device edit. Changing the screen needs an owner
decision.

**Late opening risk.** The fixed-response Transfer probe at 1,900 Pa
gave 223.29 Q on the wall layout and 198.48 Q on the floor control.
The initial diagnostic failed because it assumed both crossed 200 Q.
The test now checks their opposite sides of the ceiling and retains
the 10 and 4,199 Pa controls. Only the warm-up path adjusts the wall
guess. This probe does not reproduce a live opening after warm-up.
Keep working and final limits unchanged. A late opening under a large
pressure differential remains unverified.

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

## Saves

- History formats are v1 to v4. Keep every reader when adding device kinds.
  Maps without a cowl still write v2 or v3. A map with one writes v4.
- Builds before Stage 4A cannot read v4. They stop Recovery, pause and refuse
  to save, leaving the file unchanged. Keep a save from before the first cowl.
- Saves work while a Legacy handoff is pending, from six ticks after the last
  cut. Blast wind and pressure are saved. The moving acoustic wave is not.
- Still refused: holds for other mods' air movers, and gravship hull air from
  six ticks on. Hull air is not saved, so an earlier save can lose it.
