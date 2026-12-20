# Devices

Decisions and limits in force for AO devices under Duct Recovery on develop.
Evidence is in [Stage 2](archive/alpha/stage-2.md). Accepted losses and the
conservation work they leave open are in [conservation.md](conservation.md).

## Fans

- The blocked-cell mask is read when a pure fan target wind is applied, not
  when it is queued. Other owners and mixed rates keep their receiver guards.
- Not checked: real power grids, pawn construction, map edges, performance
  and how quickly a reversal settles.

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
- Open: an in-process reload of the condensate trial saves quarantined in all
  four attempts (4 Q terminal flow screen). A fresh process loaded one of
  them. Cause unknown, also seen before the condensate change.
- Open: `TemporalPatchManager.TryGetMist` returns zero without a blast patch,
  so coolers collect no mist in ordinary play. This predates the fork.
- Before deployment, check DBH Lite and DBH absent in game and build DCH with
  its external assemblies. Outdoor collection is deferred.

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
- Not checked: a real power grid, several shafts in game, map edges, smoke,
  servicing and the abseiling raid. Evidence is in
  [Stage 4](archive/alpha/stage-4.md#stage-4b-ventilation-shaft).

## Oxygen pump

- Only the AO-owned, normal-ticking Odyssey OxygenPump is covered. Keep other
  CompGasPump implementations blocked. Check the Vanilla Gravship Expanded
  bridge and already installed third-party pumps before widening this.
- Hauling and real power are not checked.
