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
| 4D implemented HeatedFloorMat | Ground heat from mats and fires sealed per cut and saved with queued cuts | Check a real power grid, several mats, shallow water and mats under a long backlog in Native. |
| 4E implemented source API boundary | Wind impulses and target wind stay in Recovery. Pressure changes and sources of direct wind, pressure, mist or ground heat go to Legacy | No caller exists in this repository. Extend a channel only when a real one appears. |

Every AO building is supported. Only gas pumps without the AO-owned patch are
blocked in [UnsupportedDevices](../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.UnsupportedDevices.cs).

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

**Claude Code handoff.** Source audit of fork develop `4cb5ff6` for RW1.7.
No new game results. Stage 4, 5A and 5B are implemented. Continue
with 5C. For 5C through 5E, if direct support is deferred, verify safe
handoff and return and report remaining limits to the owner before Alpha.
Keep admission unchanged until a replacement passes.

### Shared game protocol

- Check the current revision and run relevant managed cases listed below.
  The [RW1.7 project](../1.7/Source/AtmosphereOverhaul.csproj) uses
  [shared sources](../1.6/Source/AtmosphereOverhaul/RimWorld).
- Use a disposable colony with two duct-connected rooms and a remote control
  room. Confirm GeneralDuct Recovery active at 1x before each trigger. Keep
  a no-event baseline and repeat from the same pre-event copy in Legacy at
  1x. Record actual event ticks, positions and damage. If inputs differ,
  compare identical inputs offline before attributing differences to Recovery.
- Repeat with observed queue debt at 1x. Save separately while pending and
  compare a fresh-process reload with uninterrupted play at equal represented
  ticks. Trace event, observed, committed and synchronized ticks, queue depth,
  solver, cause, first and last effect. Use isolated diagnostics for hidden
  state. Mark missed windows or unavailable integrations unverified.
- [RecoveryFallback](../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.RecoveryFallback.cs)
  drains prior cuts before a settled exit. The 600-tick guard measures lack
  of progress. For fallback verify actual Legacy application, clear the cause,
  then watch through 2,500 quiet ticks, next eligible boundary and warm-up.
  Confirm actual re-entry. Direct support requires Recovery throughout the
  event. Separate unrelated backlog exits from event-driven handoffs.
- Stop on reproducible loss, duplication, quarantine or unsafe save. Preserve
  the copy and log. A refusal leaves save coverage open. Record build, settings,
  timings, cell observations and limits in the [Stage 5 record](archive/alpha/stage-5.md).

### 5A - Explosion

Implemented. Recovery computes explosions itself. See the
[current rules](ducts.md#explosions) and the
[record](archive/alpha/stage-5.md#stage-5a-explosions).

### 5B - Tornado

Implemented. Recovery computes tornadoes itself. See the
[current rules](ducts.md#tornadoes) and the
[record](archive/alpha/stage-5.md#stage-5b-tornadoes).

### 5C - Orbital beam

**Recovery input.** Keep each PowerBeam owner, center, start, duration
(minimum 60 ticks), radii, heat and updraft parameters. Count only active
ticks in each cut. Preserve the 60-tick onset and two-tick oxygen burn
boundaries in Simulation/LocalForcing. The opening blast
now waits for Legacy with the beam. Count it once.

**Current blocker.** The StartStrike patch calls `StartBeam`, which queues
a bomb effect and registers the beam. PrepareLocalForcings drops expired
sources and supplies zero beams during Recovery. Current age alone cannot
recover earlier partial intervals. Only the beam causes a fallback. Verify its
registration after reload.

**Game test.** Fire an orbital power beam targeter outdoors near a duct room.
Sample the center, burn edge and outside cells. Span onset and end inside cuts,
then overlap two strikes with staggered starts. Compare ground and air heat,
oxygen, wind and pressure across onset. Reload during a strike. Check remaining
duration, no repeated opening blast and no extra burn after expiry. Separate
ongoing fires from beam heating.

### 5D - Gravship hull air

**Recovery input.** Follow Patches/VacuumPatches from construction to placement.
Pair sealed interior means (pressure, temperature, vapor, oxygen) with the
destination map and translated foundation cells. Apply once after room rebuild
using landing pressure relaxation for sealed cells and ambient conditions for
exposed components. Track other gases separately. ShipAir carries no per-species
inventory.

**Current blocker.** AtmosphereMapComponent.Vacuum defers seeding in
`pendingShipAir` until engine initialization or Legacy takeover. The list
is unsaved. In `CaptureRecoverySnapshot` a pending seed blocks saving at
six or more ticks since `recovery.Observed`. Earlier saves may silently lose
it. Measure from the last observation, independently of landing time.

**Game test.** With Odyssey, launch a ship with a sealed cabin distinct from
ambient and an open section. Land on a map already running Recovery. Log
departure means, destination cells, ambient pressure and the Dev Mode
`Gravship air seeded` count. Inspect actual cell values immediately after
seeding. Repeat with a breach and a vacuum transition where available.
While pending, try saves at offsets 1–5 and 6+ from the last observation.
Reload accepted copies and verify exactly one seed. Check refusal leaves
the previous save usable. Engine initialization alone misses the handoff.

### 5E - External air movers and step listeners

**Recovery input.** Preserve map, spawned owner and key, inlet, outlet,
settings and elapsed active time through expiry or unregister. Separate
registered movers, captured commands, completed transfers and accepted gas.
Preserve map, tick and elapsed arguments of StepPreparing and StepApplied
across launch and synchronization.

**Current blocker.** `ExternalAirMovers` checks registered and pending
non-jet movers. AO turbojets are exempt. Either static listener also triggers
fallback and can keep maps out of Recovery indefinitely. Check
`PartialPauseMoversAbsent` in RecoverySave. Legacy pending-mover serialization
alone cannot qualify a Recovery hold.

**Game test.** Use an isolated compatibility mod calling
`AtmosphereInterface.RegisterAirMover` with open ports, a return path and
tracer gas at the inlet. Run a finite lifetime ending mid-cut, then an
indefinite mover (-1) followed by `UnregisterAirMovers`. Repeat with a blocked
port and owner despawn. Compare source debit, destination receipt, heat and
oxygen with completed work across save attempts and reload. Test listeners
alone, then with a mover. Compare callback order per map against Legacy,
including elapsed ticks and the last in-flight step. Keep one listener
subscribed through the quiet period, then detach all and verify re-entry.
Name the tested integration and list untested or unsupported combinations.

## After Stage 5 - pressure and flow limits

Owner decision, 2026-12-20. Do this after 5C to 5E and before Stage 6, so
that Stage 6 qualifies the final rules. Decide whether to relax or remove the
2,000 Pa envelope and the flow limits. An accepted cut may carry 6 Q, or 4 Q
and more with fans by their rating. During the solve 20 Q or 40 Q is allowed,
and 200 Q is the most that a warm-up, a jet or a tornado may use.

- A cut beyond them quarantines the map. They guard against a solver failure,
  so first show what else would catch a wrong result. Finite checks stay.
- Merge the separate exceptions for jets, [explosions](ducts.md#explosions)
  and [tornadoes](ducts.md#tornadoes) into one rule, or remove them.
- Include the quarantine when [rooms about 1,500 Pa or more apart](ducts.md#open-questions)
  join. Another rule stops it: flow must fall on every cut after the join. Find
  its cause first. New limits alone do not fix it.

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
