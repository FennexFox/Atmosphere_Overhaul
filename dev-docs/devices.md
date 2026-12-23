# Devices

Decisions and limits in force for AO devices under Duct Recovery on develop.
Evidence is in [Stage 2](archive/alpha/stage-2.md). Accepted losses and the
conservation work they leave open are in [conservation.md](conservation.md).

## Fans

- The blocked-cell mask is read when a pure fan target wind is applied, not
  when it is queued. Other owners and mixed rates keep their receiver guards.
- Fans facing the map edge from the first legal line ran in game
  ([M2 checks](archive/alpha/stage-6.md#m2-checks-moved-from-m1)).
- Not checked: real power grids, pawn construction, performance and how
  quickly a reversal settles.

## Humidifier and dehumidifier

- Accepted spray is charged. Shares for a cell blocked at application are
  discarded once, without refund or replay.
- Dehumidifiers are credited for accepted input, which can exceed the vapor
  actually removed.

## Cooler condensate

- With full DBH, condensate goes to the Sewage network at the device origin.
  Water that is not accepted drops near the cold outlet. DBH Lite, DCH and
  games without DBH use the drop path.
- Legacy saves keep the unpaid share in `aoCondensateCells`,
  `aoCondensateVapor` and `aoCondensateMist`. Recovery checkpoints carry it.
- Open: `TemporalPatchManager.TryGetMist` returns zero without a blast patch,
  so coolers collect no mist in ordinary play. This predates the fork.
- Before deployment, check DBH Lite and DBH absent in game and build DCH with
  its external assemblies. Outdoor collection is deferred.

## Compatibility DLLs

- The tracked DLLs under `1.7/Compat` are the original upload and lack later
  source fixes. Rebuild them for every test build and release. An old DBH DLL
  heats with 250 times the normal rate after a second load, which quarantines
  Recovery.
- `Build.ps1` in AO_DevTools rebuilds each one whose mod is installed and warns
  about the rest. DCH shares the DBH heat code and still needs a rebuild where
  Dubs Central Heating is installed.

## Gas devices

- Recovery leaves out blocked intakes before averaging and prorates credits
  by eligible share. A blocked outlet cannot debit a tank.
- If the receiver is blocked after acceptance, its volume and local mixing
  are discarded without reversing the device account.
- Native tank explosions are not checked.

## Ventilation shaft

- Each cut seals the open shafts and their fan speed. A shaft that is closed,
  loses power or is removed changes later cuts, not cuts already queued. Walls
  and the shaft's own footprint follow the ordinary map edit path.
- The exchange with outside air is the Legacy rule, unchanged. Smoke and other
  gases still leave on the game clock, as in Legacy, not with the cut.
- A save with an open shaft in its queued cuts uses the AOE5 format. Other
  queues keep AOE4. Builds before Stage 4B cannot restore Recovery on a map
  with a shaft. Keep a save from before the first shaft if you may go back.
- The abseiling raid ran in game with and without smoke, with saves during it
  ([M2 checks](archive/alpha/stage-6.md#m2-checks-moved-from-m1)).
- Not checked: a real power grid, several shafts in game and servicing.
  Evidence is in [Stage 4](archive/alpha/stage-4.md#stage-4b-ventilation-shaft).

## Turbojet

- Recovery computes the jet. Each cut seals what the installed jets moved.
- The jet head is far above any room pressure, so the jet is close to a fixed
  flow. Its rate is updated with the pressure in each of the seven solver
  windows, and the transported air uses the same rate as the last window.
- A jet needs no exception to the [solver checks](ducts.md#solver-checks).
- Placement is not restricted. A jet in a small closed room can drive it to
  tens of kPa, as its own head allows.
- A save with jet steps in its queued cuts uses the AOE6 format. Builds before
  Stage 4C cannot restore Recovery on a map with a turbojet.
- A jet at full power in a closed room uses up its oxygen, goes out and relights
  near the limit. Expect heat damage, roof collapse and explosions there. The
  room peak was 5,232 Pa in seven like runs and 7,968 Pa once, unexplained.
- A person sucked in costs the jet 30% of its hit points, an item 10% to 40%.
  Enough of them destroy it. This is upstream behavior.
- Not checked: blocked lanes, fuel hauling and real power in game, smoke and
  other gases through the jet, and a jet inside a ducted room. Evidence is in
  [Stage 4](archive/alpha/stage-4.md#stage-4c-turbojet).

## Air movers and step listeners of other mods

- Recovery computes an air mover that another mod registers. Each cut seals
  what every registered mover moved, as a Legacy launch does. A finite mover
  pays up to its end, an unregistered one up to the call, and a despawned
  owner leaves nothing, as in Legacy.
- A mover needs no exception to the [solver checks](ducts.md#solver-checks).
- StepPreparing runs when Recovery seals a cut, before its inputs are taken,
  with the cut's end tick and 6 elapsed ticks. StepApplied runs when that cut
  is paid, with the same tick. Both follow the game by the queue, about 8
  ticks at 1x. Legacy raises them at its launch and its synchronization.
- A queued cut with another mod's mover saves as AOE9. Builds before Stage 5E
  refuse it. A cut with more than 65,536 mover steps refuses the save, leaving
  the file unchanged, until that cut is paid.
- A listener that starts a handoff before an idle cut stops that cut. Legacy
  pays the interval. A handoff above the limits returns queued mover steps.
- Tested with one mover in a duct room, finite, indefinite and unregistered,
  with a save and load, and two listeners. Not checked: blocked ports, several
  mods at once and listeners that change devices. Evidence is in
  [Stage 5](archive/alpha/stage-5.md#stage-5e-air-movers-and-step-listeners).

## Heated floor mat and fires

- Both add heat to the ground. Each cut seals that heat and applies it before
  the ground exchange, as Legacy does, also on a blocked cell.
- The mat pays the whole gap to its target every 30 ticks. Under Recovery it
  subtracts ground heat that is still queued, so a backlog cannot pay the gap
  again. Its air heat is at most 0.09 C per 30 ticks and has no such check.
- Builds before Stage 4D quarantine Recovery soon after any fire starts on a
  map that Recovery owns, because they refuse ground heat.
- A queue with ground heat is saved as AOQ4 and an open cut as AOS8. Other
  saves keep their format. Builds before Stage 4D cannot restore these two.
- Five mats held their target under a 30-cut backlog. The game refuses a mat
  on shallow water, although the mod's own check allows it
  ([M2 checks](archive/alpha/stage-6.md#m2-checks-moved-from-m1)).
- Not checked: a real power grid, a room whose air nears the mat's target
  during a backlog, and a spreading fire. Evidence is in [Stage 4](archive/alpha/stage-4.md#stage-4d-heated-floor-mat).

## Oxygen pump

- Only the AO-owned, normal-ticking Odyssey OxygenPump is covered. Keep other
  CompGasPump implementations blocked. Check the Vanilla Gravship Expanded
  bridge and already installed third-party pumps before widening this.
- Hauling and real power are not checked.
