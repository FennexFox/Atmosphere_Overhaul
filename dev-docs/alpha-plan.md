# Playtest Alpha plan

Work left before testers are invited. Take Stage 4 in table order and keep each
change independently reviewable. The original upstream sequence ends at Stage 3.
Stages 4 to 6 are fork work. Finished rows are in
[fork-setup.md](archive/alpha/fork-setup.md).

## Stage 4 - remaining AO buildings

| Step and scope | Implementation available in develop | Missing work and decisive check |
| --- | --- | --- |
| 4A implemented RoofVentCowl | CompRoofCowl, DuctNetwork sky branches, DeviceCommands and v4 history | Check intake, several cowls, hidden-grid cowls and storm wind in Native. |
| 4B implemented VentilationShaft | Shaft state sealed per cut and saved with queued cuts | Check a real power grid, several shafts, map edges, smoke, servicing and the abseiling raid in Native. |
| 4C implemented Turbojet | Jet steps sealed per cut and saved with queued cuts, rates solved with the pressure field | Check blocked lanes, real fuel hauling and power, jets beside a small sealed duct room, smoke and other gases in Native. |
| 4D HeatedFloorMat | HeatedFloorMat, AddGroundTemperatureDelta and AtmosphereGroundEnergyKernel | IntervalInputs rejects ground deltas. Carry the ground channel through queued work and restore. Compare ground and air heat with power off/on. |
| 4E source API boundary | AtmosphereInterface, SourceInputs, IntervalInputs and IntervalOffers | Separate target wind and buffered velocity impulses from continuous direct wind and pressure rates. Check AddWindImpulse and AddPressureDelta independently. Require a real caller before extending unused channels. |

HeatedFloorMat is the only AO building still blocked
in [UnsupportedDevices](../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.UnsupportedDevices.cs).

**Reuse limits.** The [reuse audit](archive/alpha/fork-setup.md#baseline-coverage-and-reuse-audit)
compared develop at `b88aa70` with the archived trial. Since then, the fork
has changed CompSingleFieldFan, HumidityDevices, GasTanks, GasPump and
JetTransport. Use the current device and transport code on develop.
Trace GeneralDuct through
BoundedMap, GeneralActiveHardware, NormalRecovery, RecoveryVent and RecoveryLoad.
A candidate classification alone cannot admit hardware. GeneralBoundedHardware
checks unique nodes per grid, distinct room ports, floor or cardinal wall
geometry. Each cowl must match its own grille by id, grid and key.
Preserve the v1 to v4 history readers and the
AOE2 to AOE6 pending cut readers when adding device kinds.

The archive-only `Simulation/LocalAtmosphereEngine.B05RealJet.cs` assumes
two open grilles, eight nodes and a fixed footprint. Extract negative cases
from `Tests/RuntimeRegression/inspect_b05_jet_rollback.py`, timing questions
from `inspect_b07b_jet_paced.py` and mixing checks from `audit_b10_jet_mixing.py`
and `audit_b10_jet_exterior.py`. Keep trial flags and harnesses archived.
B08 duct-fan controls do not establish standalone fan support.

## Stage 5 - events and external interfaces

[RecoveryFallback](../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.RecoveryFallback.cs)
currently drains queued work before Legacy takes over. Ordinary re-entry
requires 2,500 quiet ticks. Retain this control until each replacement passes.
A successful handoff counts as fallback coverage only.

| Priority | Reuse and remaining work |
| --- | --- |
| 5A Explosion, required directly | ExplosionPatches and ExplosionAtmosphereResolver match the archive. Reuse profiles and LocalAtmosphereEngine.ExplosionPressure. Capture impulse, pressure residue and affected cells once at the event tick. Check isolated and chained blasts, wall/duct destruction, backlog and save during the hold. |
| 5B Tornado | LocalForcings tracks moving vortex owners. Replay the path over represented ticks, including movement, destruction and expiry. |
| 5C Orbital beam | LocalForcings records start, center and duration. Check partial intervals, overlap, heat and termination across reload. |
| 5D Gravship hull air | Vacuum and pendingShipAir own delayed application. Check capture and restore on map transitions, including gas, heat and oxygen. |
| 5E External air movers and step listeners | AtmosphereInterface.AirMovers, LocalAtmosphereEngine.AirMovers and AtmosphereGasManager.AirMovers remain available. Verify pending and completed transfers, callback order and unregister. Persistent listeners can prevent re-entry. Document unsupported integrations. |

**Early safety check before combat trials.** [TR-0008c](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/plan/phase3.5-compatible-deflation/03-decisions-and-backlog.md)
reported loss of held explosion inputs on reload. Fixed for blast inputs on
2026-12-20, see [the record](archive/alpha/stage-5.md). For 5B-5E, test safe
handoff and re-entry after the cause clears if direct support is deferred. Record the
remaining limits for the owner before inviting testers.

## Verification and Stage 6 exit

- For each row, use existing source-linked tests first. Extend
  `Tests/ElapsedTime/Sources` (BoundedWind, OrderedInputs, OxygenSave, PendingSave),
  `MapAdmission`, `VentMap` and `Transfer` (Migration, VentHistoryCases, QueueCases,
  RecoverySaveCases, ExitCases) selectively. Keep negative controls. Use an
  isolated candidate for in-game tests before lifting each placement block.
- Check activation, normal operation, power/state changes, removal, destruction
  and save/reload with pending work. Compare equal inputs separately from
  matched elapsed play. Track source ticks, stored pressure, signed flow,
  cooling, wind, damage, actual gas delivery and remote cells. Reject before
  mutation. Never retry a partially applied interval with Legacy.
- Rebuild the [compatibility DLLs](devices.md#compatibility-dlls) for installed
  mods before testing. The tracked DBH DLL predates the reload fix.
- Qualify one identified RW1.7 build on new and existing colonies, original
  duct symptoms, mixed buildings, power loss, combat, edits, reload and
  1x/fast/1x transitions. Require usable 1x play, all AO buildings available
  within the supported domain, no sustained original oscillation, unexplained
  loss, duplication, quarantine or broken save. Report queue growth, TPS,
  frame tails, worker cost and fallback duration where measurable. Faster
  speeds retain Legacy. The current TrialAutorun only covers 1x.
- Ask testers for build ID, map/save copy, DLC/mod list, settings, tick and
  speed, last action, expected and observed behavior, Recovery status and log.
  Triage reproducible failures before resuming formal phases. Distribution,
  upstream submission and release require separate decisions.

## Replacing Legacy (after Alpha)

Owner decision, 2026-12-20. Recovery does not have to keep up at every game
speed to replace Legacy. Alpha still uses Legacy above 1x.

| Condition | Requirement |
| --- | --- |
| 1x | The simulation always keeps up with the game. |
| 2x and faster | No worse than Legacy under matched play. Falling behind may only delay the response. Mass and heat stay accounted for, with no sustained oscillation and no quarantine. |
| Backlog | Bounded. Saving, loading and switching solver are safe at any point. |

Falling behind delays the effect of doors, heaters and coolers, and lets
thermostats act on old temperatures. Measure that delay next to Legacy. Do not
catch up by dropping inputs or by taking larger steps that have not been
checked. Today a full queue hands the map to Legacy, so a replacement needs
another answer for a full queue. Missing building and event support above
still has to land first.
