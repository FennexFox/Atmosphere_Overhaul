# Playtest Alpha plan

Milestones from Alpha to replacing Legacy, and the work left before testers
are invited. Keep each change independently reviewable. The original upstream sequence ends at Stage 3.
Stages 4 to 6 are fork work. Finished rows are in
[fork-setup.md](archive/alpha/fork-setup.md).

## Milestones

**Recovery is reserve code.** Owner decision, 2026-12-23. The
[corrected Legacy](ducts.md#legacy-room-correction) is the solver of this fork
and of the upstream proposal. Recovery stays in the fork, off by default, only
in case the corrected Legacy turns out to be inadequate.

- Do not add features to Recovery, optimise it or extend its support. Keep it
  building, its tests passing and its saves loading.
- Fix a Recovery fault only if it also affects players who leave it off, or
  if it breaks a save.
- New AO devices and events need to work in Legacy only.
- Bring Recovery back only by a new owner decision, on a fault seen in play
  that a small addition to Legacy cannot fix. Try
  [those additions](ducts.md#solver-cost) first.

This replaces the direction of 2026-12-21 to replace Legacy. M3 and M4 below are
parked, and the text about them is kept for that case.


| Milestone | Depends on | Done when | Can ship |
| --- | --- | --- | --- |
| M1 Playtest Alpha | Stages 4 and 5, the limits removal and its event comparison (done), Stage 6 | The [minimum exit](#verification-and-stage-6-exit) passes on one identified build | To invited testers, when the owner decides distribution |
| M2 Stable release beside Legacy | M1 feedback triaged by severity and affected play scenarios | The [broader qualification](#verification-and-stage-6-exit) passes and all release blockers are fixed. Legacy may still run above 1x and after a handoff | As a fork release or upstream PRs, each an owner decision. Does not wait for M3 or M4 |
| M3 Replace Legacy (parked) | M2, every building and event supported, an answer for a full queue | The [replacement conditions](#replacing-legacy-m3-parked) hold | Parked |
| M4 Real time above 1x (parked) | The owner selects target speeds and workloads from measured headroom and estimated cost | For each selected speed, matched runs sustain the required throughput without growing backlog and meet the agreed response delay target | Parked. The corrected Legacy already runs at every speed |

Order of work: play with the corrected Legacy, fix what that play shows, then M2.
Stage 6 collects baseline measurements on the existing play path. M1 can
ship independently of the M4 diagnostic build, speed automation and benchmarks.

Use the [archived roadmap](https://github.com/FennexFox/Atmosphere_Overhaul/blob/archive/phase35-trial-final/dev-docs/plan/README.md)
for open work as it becomes relevant. Phase 3.5-D covers transfer accounting
and regressions for M2 and M3. Phase 4 covers sustained performance for M3
and M4. Apply Phase 5 verification and upstream preparation to the release
being proposed (M2 or M3). These references do not reopen entire phases.

Open for M2: the channel. Upstream review resumes in
January at the earliest, so the first M2 release is likely a fork release.

**Scope rule.** Phase 3.5-B overgrew on replaying delayed history in full and
on separate save management. Reuse what is verified. Add complexity only
when it names the play problem it solves.

**Starting assumptions.** From the owner's review of Phase 3.5 and this plan.
Revisit only on contrary evidence.

- Recovery already has play value without full catch-up. In
  [record 325](https://github.com/FennexFox/Atmosphere_Overhaul/blob/archive/phase35-trial-final/dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/325-b10-stopped-service.md) adjacent reversals fell from 12
  to 0 and the room B minimum rose from 13.705 to 20.609 °C. The forcing
  histories differed, so it isolates no single cause. More exactness does not
  buy proportional play value.
- Changing the solver is not the next lever. PCG42 saved a 2.2% median over
  GMRES36 with overlapping ranges ([record 181](https://github.com/FennexFox/Atmosphere_Overhaul/blob/archive/phase35-trial-final/dev-docs/plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/181-b10-predictor-integration.md)).
  Measure the whole execution path first.
  Contrary evidence since 2026-12-23: the corrected Legacy stops the
  oscillation at a fraction of the cost ([solver cost](ducts.md#solver-cost)).
- The Legacy handoff is a useful safety net with its own complexity and
  defects. Before refining it further, compare that cost with raising
  Recovery's own throughput and stability. The most common handoff is a full
  queue at 1x, so throughput work serves M3 and M4 alike.
- Joins up to 2,194 Pa, the beam case and the
  [event comparison](archive/alpha/stage-5.md#events-without-limits-against-legacy)
  ran without quarantine, but they do not show general convergence without
  the limits. Stage 6 keeps watching for it through the residual log below.

## Stage 4 - remaining AO buildings

| Step and scope | Implementation available in develop | Missing work and decisive check |
| --- | --- | --- |
| 4A implemented RoofVentCowl | CompRoofCowl, DuctNetwork sky branches, DeviceCommands and v4 history | Check cowl intake in Native. Several cowls, a hidden-grid cowl and storm wind are [checked](archive/alpha/stage-6.md#m2-checks-moved-from-m1). |
| 4B implemented VentilationShaft | Shaft state sealed per cut and saved with queued cuts | Check a real power grid, several shafts and servicing in Native. The abseiling raid and its smoke are [checked](archive/alpha/stage-6.md#m2-checks-moved-from-m1). |
| 4C implemented Turbojet | Jet steps sealed per cut and saved with queued cuts, rates solved with the pressure field | Check blocked lanes, real fuel hauling and power, jets beside a small sealed duct room, smoke and other gases in Native. |
| 4D implemented HeatedFloorMat | Ground heat from mats and fires sealed per cut and saved with queued cuts | Check a real power grid and room air near the mat target during a backlog in Native. Several mats, shallow water and a long backlog are [checked](archive/alpha/stage-6.md#m2-checks-moved-from-m1). |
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
AOE2 to AOE8 pending cut readers when adding device kinds.

The archive-only `Simulation/LocalAtmosphereEngine.B05RealJet.cs` assumes
two open grilles, eight nodes and a fixed footprint. Extract negative cases
from `Tests/RuntimeRegression/inspect_b05_jet_rollback.py`, timing questions
from `inspect_b07b_jet_paced.py` and mixing checks from `audit_b10_jet_mixing.py`
and `audit_b10_jet_exterior.py`. Keep trial flags and harnesses archived.
B08 duct-fan controls do not establish standalone fan support.

## Stage 5 - events and external interfaces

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

Implemented. Recovery computes every beam itself, also one on a closed duct
room. See the [current rules](ducts.md#orbital-beams) and the
[record](archive/alpha/stage-5.md#stage-5c-orbital-beam).

### 5D - Gravship hull air

Implemented. Recovery takes the hull air itself and keeps the map. See the
[current rules](ducts.md#gravship-landings) and the
[record](archive/alpha/stage-5.md#stage-5d-gravship-hull-air).

### 5E - External air movers and step listeners

Implemented: Recovery computes both, [limits](devices.md#air-movers-and-step-listeners-of-other-mods),
[record](archive/alpha/stage-5.md#stage-5e-air-movers-and-step-listeners).

## After Stage 5 - pressure and flow limits

Owner decisions, 2026-12-20 and 2026-12-21. Done before Stage 6, so that
Stage 6 qualifies the final rules.

- Done: the 2,000 Pa envelope, every flow limit, the jet and event relief and
  the warm-ups are removed. The [remaining checks](ducts.md#solver-checks) are
  listed with their gaps.
- Done: the join quarantine above about 1,500 Pa was the lagged grille loss.
  The owner approved [refining the loss](ducts.md#grille-loss) within each
  step; joins up to 2,194 Pa now fall smoothly. This also changes Legacy.
- Done: Recovery also computes a [beam on a duct room](ducts.md#orbital-beams),
  without Legacy. The one-cut flow sample at the strike is a known limitation
  that Legacy shares.
- Done: explosions, a tornado and an indoor jet ran on the build without
  limits, against Legacy, with no quarantine
  ([record](archive/alpha/stage-5.md#events-without-limits-against-legacy)).

## Verification and Stage 6 exit

- For each row, use existing source-linked tests first. Extend
  `Tests/ElapsedTime/Sources` (BoundedWind, OrderedInputs, OxygenSave, PendingSave),
  `MapAdmission`, `VentMap` and `Transfer` (Migration, VentHistoryCases, QueueCases,
  RecoverySaveCases, ExitCases) selectively. Keep negative controls.
- Check activation, normal operation, power/state changes, removal, destruction
  and save/reload with pending work. Compare equal inputs separately from
  matched elapsed play. Track source ticks, stored pressure, signed flow,
  cooling, wind, damage, actual gas delivery and remote cells. Reject before
  mutation. Never retry a partially applied interval with Legacy.
- Rebuild the [compatibility DLLs](devices.md#compatibility-dlls) for installed
  mods before testing. The tracked DBH DLL predates the reload fix.
- Minimum exit for M1, on one identified RW1.7 build with Tiia as it is and
  Tiia with every AO building added (see [Stage 6](#stage-6-work)): usable
  1x play, all AO buildings available within
  the supported domain, no sustained original oscillation, and no
  unexplained loss, duplication, quarantine or broken save. Report queue
  growth, TPS, frame tails, worker cost and fallback duration where
  measurable. Faster speeds retain Legacy.
- Broader qualification, moved to M2 so it does not hold back testers:
  mixed buildings, power loss, combat, edits, reload and 1x/fast/1x
  transitions across several colonies. Alpha reports may cover part of it.
- For M2, block release on unexplained loss or duplication, quarantine,
  unsafe saves, sustained oscillation or other failures that prevent ordinary
  play in the supported domain. Document minor defects and narrow compatibility
  limits that can safely ship. Reproducibility helps investigation.
- Summarise per-cut solve residuals and sample outliers. Keep this
  diagnostic only. The reporting threshold comes from the
  [S6-2 baseline](archive/alpha/stage-6.md#reporting-threshold).
- Ask testers for build ID, map/save copy, DLC/mod list, settings, tick and
  speed, last action, expected and observed behavior, Recovery status and log.
  Triage reports by impact before planning fixes. Distribution,
  upstream submission and release require separate decisions.

## Stage 6 work

Owner decisions, 2026-12-21. Each unit is one PR from develop. Code and docs
are written in the cloud; builds and game runs need Windows.

| Unit | Scope | Done when |
| --- | --- | --- |
| S6-0 docs | This plan, stale text removed, M1 and M2 scope split | Merged |
| S6-1 summary line | Every 2,500 ticks per map (trials can shorten the window), off by default (Dev mode setting): cuts, cut time mean, p95 and max, deepest queue, handoffs by cause with ticks under Legacy, share of ticks under Recovery, residual max and p95. Changes no refusal or handoff | Unit tests pass, a 3-minute Tiia trial logs the line, cut time with it on stays within run-to-run spread |
| S6-1b size limits | No grille count limit at placement. A duct map above 128 grilles and cowls, or above the duct-room budget (384 coarse groups, 16,384 cells), hands over to Legacy instead of stopping. Measured on synthetic rooms first ([ducts.md](ducts.md#size-limits)) | Unit tests pass; Tiia runs as before |
| S6-2 baseline | Rerun the event comparison scripts and a quiet Tiia run with S6-1 | Residual distribution, cut time and the reporting threshold recorded in the Stage 6 archive |
| S6-3 Alpha build | Build ID (git hash) in the startup log and settings, rebuilt compatibility DLLs, name and description marked Fork Alpha with the one-way save warning, a speed handoff notice once per game | One identifiable build; the rebuilt DBH DLL passes three loads in one process |
| S6-4 M1 game checks | (a) Tiia at 1x for 60,000 ticks (b) Tiia_Full: each AO building built by pawns, power and state changes, removal or destruction, save and reload with pending cuts (c) 1x to 3x to 1x three times (d) worker cores limited to approximate a slower PC | M1 minimum exit holds; the five measurements, Recovery share and the PC specification recorded |
| S6-5 tester guide | [ALPHA_TESTING.md](../ALPHA_TESTING.md): install, known limits (Legacy above 1x, one-way saves), report form including the summary line | One page, reviewed by the owner |
| S6-6 M1 verdict | Compare S6-4 with the M1 minimum exit, move the rest to M2 | Stage 6 archive and README status updated |

Order: S6-0 and S6-1, then S6-2, S6-3, S6-4, S6-5 and S6-6. Without S6-1
there is nothing to measure in S6-2 and S6-4.

- **Tiia_Full.** A copy of `AO_Trial_Tiia` where the owner adds, by pawn
  construction, wall grilles with hidden ducts, two roof cowls, each
  standalone fan, a humidifier and a dehumidifier, the compressor and PSA
  units with tanks, a gas release spot, the Odyssey oxygen pump, a heated
  floor mat, a ventilation shaft and a turbojet in a large or open room.
  It replaces a new colony for M1.
- **M1 building scope.** Per building: build, power or state change, removal
  or destruction, save and reload with pending cuts. Storm wind, the
  abseiling raid, map edges, shallow water, mats under a long backlog and a
  wall grille opened late under a large pressure difference moved to M2
  and [passed](archive/alpha/stage-6.md#m2-checks-moved-from-m1) on the M1 build.
  Combat is covered by the explosion checks; the shaft raid
  ran with the M2 checks, other raids stay in M2.
- **Timing risk.** Quiet Tiia cuts average 64 to 80 ms against a 1x budget
  of 100 ms per six-tick cut, but a save load or the first bomb runs at 118 to
  188 ms and one bomb run reached a queue of 45 of 48
  ([S6-2](archive/alpha/stage-6.md#s6-2-baseline)). A slower PC may fill the
  queue at 1x, so S6-4 records the PC and runs (d).
- **Speed changes.** Every speed above 1x hands the map to Legacy, and
  re-entry follows 60 ticks after the return to 1x (owner decision
  2026-12-21: Legacy cooled Tiia's small ducted rooms during the old
  2,500-tick wait, [S6-3](archive/alpha/stage-6.md#s6-3-alpha-build)). Other
  causes keep the hour, also when one holds the map after a speed handoff. Its handoff and re-entry messages show once per game.
- **Package.** Keep the upstream packageId, so testers replace AO rather
  than run both. The Alpha is to go out as a GitHub pre-release on the
  fork, but only the owner uses it until the original author agrees, since
  the repository has no licence (owner decisions 2026-12-23). Until then the M1 feedback
  comes from the owner's own play. M4 waits until that play shows a need.

## Accelerated play measurements (M4, parked)

Record deferred or infeasible speeds separately. Only verified speeds count
as achieved. Set the workload and response delay target before qualification.

- Measure performance for M4 on the same saves, Recovery next to Legacy:
  required and achieved simulation throughput at each speed, main-thread and
  worker cost, queue growth rate and the in-game response delay, the first
  900 ticks after a load against steady state, and TPS and frame tails.
  Separate RimWorld's own TPS ceiling from an AO shortfall, for example with
  Duct Recovery off and with AO disabled. Recovery hands speeds above 1x to
  Legacy in [RecoveryFallback](../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.RecoveryFallback.cs),
  so measure them with a diagnostic build that keeps Recovery running and
  keep that switch out of releases. TrialAutorun only covers 1x today and
  needs speed support for this. Report the speedup each speed needs and
  where the time goes. Do not judge feasibility from current numbers alone.

## Replacing Legacy (M3, parked)

Owner decision, 2026-12-20. Recovery does not have to keep up at every game
speed to replace Legacy. Alpha still uses Legacy above 1x. The table is the
minimum for M3, not the performance goal. M4 aims for real time at faster
speeds where the measurements show it is feasible.

| Condition | Requirement |
| --- | --- |
| 1x | For supported workloads, steady-state throughput keeps pace with the game. Temporary backlog after loads or events drains back to baseline without a Legacy handoff. |
| 2x and faster | No worse than Legacy under matched play. Falling behind may only delay the response. Mass and heat stay accounted for, with no sustained oscillation and no quarantine. |
| Backlog | Bounded. Saving, loading and switching solver are safe at any point. |

Falling behind delays the effect of doors, heaters and coolers, and lets
thermostats act on old temperatures. Measure that delay next to Legacy. Do not
catch up by dropping inputs or by taking larger steps that have not been
checked. Today a full queue hands the map to Legacy, so a replacement needs
another answer for a full queue. Missing building and event support above
still has to land first.
