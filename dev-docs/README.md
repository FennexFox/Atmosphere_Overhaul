# Fork development notes

Start with the [contribution guide](../CONTRIBUTING.md). Keep new research notes on
develop. Record the tested revision, scenario, result, limitations and next decision.
Include the evidence needed to review a submitted change in its PR.

## Playtest Alpha - active fork goal (2026-12-17)

Build on [Stage 1 / PR #10](https://github.com/h7lu/Atmosphere_Overhaul/pull/10)
to let players build an ordinary RW1.7 colony, fight, save and report problems
without abandoning Duct Recovery to use AO buildings. Collect feedback before
resuming Phase 3.5D, 4 or 5. Their acceptance criteria remain open. Alpha is a
fork milestone. Keep the submitted branch stable and the fork default out of it.

**Owner decision before enabling Stage 2A: when should a wall or door
suppress a fan command?** On `feature/recovery-standalone-fans` from
`f907cc6`, the RW1.7 inventory passed 3/3 and ElapsedTime Sources with
installed Scribe passed (47 PASS lines). In the two-slot managed fixture,
one blocked cell refused the whole six-tick cut without advancing either
cursor. With both cells open, removal and a pending-queue round trip
preserved both commands (target 4, blend 0.5, result 3.9375 each, no replay).
No production changes or Native runs. All four fans remain blocked.

CompSingleFieldFan registers every in-bounds slot. IntervalInputs rejects
blocked source cells. RecoveryVent pins live sources and queued rates/wind
during mask edits, so simply removing the placement guard risks a fault.
Recommend checking openness at application as Legacy does, for pure fan
target wind only. A delayed command could then reach a newly opened cell.
Alternatively require openness at both observation and application, which
drops that command. Preserve all other receiver, mixed-rate and resource
checks. Do not extend admission before the owner chooses.

After that decision, test both door transitions with a queued cut, including
zero heat/water rate entries, partial saves, overlapping edits and map edges.
Check whether fan spawn refresh mutates restored handles before the saved
cursor is validated. The queue test does not cover game load ordering.
Only after managed checks pass, use one supervised 1x session on a disposable
mixed fan/duct map (3,600 ticks, about 60 s at 60 TPS plus load, timeout 900 s).
Compare off/on/off, source ticks, affected and remote cells, grille flow and
Recovery ownership. Stop on missing samples, duplicate delivery, unexplained
handoff, fault or quarantine. Keep the block if inconclusive.

### Coverage and reuse audit

Compared develop `b88aa70` with [archive 3799027](https://github.com/FennexFox/Atmosphere_Overhaul/tree/3799027c5ddc3d13b507646a1e7eb750652c1e4f).
Local Debug obj changes were excluded. RW1.7 Defs and Patches
match. The shared code is under `1.6/Source/AtmosphereOverhaul` with RW17.
The archived [TR-0008 inventory checks](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/Tests/RuntimeRegression/test_tr0008_unsupported_devices.py)
passed 3/3 against this checkout (names, placement hook/message, pending
construction order). This was a static audit with zero game launches.
Replace the fixed count of 16 with explicit reviewed sets as coverage grows.

RW1.7 defines 23 AO buildings, 22 with a designation category. Names below
omit `AO_`. The extra building is ArchotechWindProducer. The current split is

- **3 in Stage 1** - VentDuct, FloorVentGrille, DuctFan on the common grid.
  Keep existing limits, including 16 grilles, no edge ports and 1,024 nodes.
  Check vanilla vents, coolers, heaters, fuelled generators and DBH radiators
  as controls when their input paths change.
- **4 without a direct atmosphere input** - DopplerWeatherRadar, RainCollector,
  WaterFetchSpot and Irrigator. Smoke-test coexistence, including water use.
- **16 explicitly blocked** - ten in Stage 2, two in Stage 3 and four in Stage 4.
  [UnsupportedDevices](../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.UnsupportedDevices.cs)
  also checks CompGasPump by type. Check standing devices, pending blueprints,
  frames, first placement, installation and reinstallation separately.

The [archived trial index](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/plan/phase3.5-compatible-deflation/trial-readiness.md)
lists TR-0009 through TR-0014 as planned. Use the following order and keep each
change independently reviewable. The original upstream sequence ends at Stage 3.
Stages 4-6 below are fork work. All additions are pending runtime evidence.

| Step and scope | Implementation available in develop | Missing work and decisive check |
| --- | --- | --- |
| 2A / TR-0009 IndustrialBlower, HouseholdFan, WindUpFan, ArchotechWindProducer | CompSingleFieldFan, SourceWindCommands, IntervalOffers and PendingOffers | Verify direction, multiple slots, target blending, power, winding and overlapping fans. No stale source after removal or load. |
| 2B / TR-0010 WallFan | Same fan plus AirVent and mask updates | Isolate the two existing indicator errors (G-0021b). Switch the opening and wind together across a wall, including power loss and removal. |
| 2C / TR-0011 Humidifier, Dehumidifier | HumidityDevices, mist release, moisture and heat deltas | Check water supply, condensation heat, full storage and DBH water patches. Reconcile consumed water with accepted changes. |
| 2D / TR-0012 AirCompressor, PsaSeparationUnit, GasReleaseSpot | GasTanks, signed point volumes, ordered oxygen operations and temperature-aware release | Exercise extraction and release in the same cell, PSA composition, cooling, tank destruction, empty/full tanks and reload. Compare actual receiver changes with tank inventory. |
| 2E conditional pump coverage | GasPump and the OxygenPumpOwn patch | Check Odyssey OxygenPump, DBH and the alternate VanillaGravshipExpanded load path separately. Keep unknown CompGasPump implementations guarded until verified. |
| 3A / TR-0013 WallVentGrille | VentDucts, separate Port and Duct fields, RecoveryVent, RecoveryVentHistory | Preserve distinct room and duct cells through rotation, receiver selection, edits and checkpoint restore. Use a copy of original Tiia with seven wall grilles, verify the fixture first. |
| 3B / TR-0014 HiddenVentDuct and hidden grille/fan modes | Existing grid selection, DuctNetwork.BoundedMigration and BoundedCheckpoint | Key by cell and layer across graph, commands, history and saves. Test coincident common/hidden runs, detach/reconnect and no cross-layer delivery. |
| 4A RoofVentCowl | DuctNetwork sky branches and NativeDuctPreparation sky candidate check | General hardware and RecoveryVent exclude cowls. Bind the correct port and outdoor state, verify both flow signs, roof edits and accepted exchange. |
| 4B VentilationShaft | VentShaft, VentShaftOpening and LocalAtmosphereEngine.Shafts | Capture shaft state and endpoints per interval. Test obstruction, closure, removal and receiver balance. |
| 4C Turbojet | CompPairedJet, AirMoverTransport, JetTransport, NozzleJetRates and gas transfer | Distinguish owned jets from external movers. Verify fuel, inlet/outlet footprints, blocked lanes, multiple jets and cancellation without double pumping. |
| 4D HeatedFloorMat | HeatedFloorMat, AddGroundTemperatureDelta and AtmosphereGroundEnergyKernel | IntervalInputs rejects ground deltas. Carry the ground channel through queued work and restore. Compare ground and air heat with power off/on. |
| 4E source API boundary | AtmosphereInterface, SourceInputs, IntervalInputs and IntervalOffers | Separate target wind and buffered velocity impulses from continuous direct wind and pressure rates. Check AddWindImpulse and AddPressureDelta independently. Require a real caller before extending unused channels. |

**Reuse limits.** CompSingleFieldFan, HumidityDevices, GasTanks, GasPump,
VentShaft, VentShaftOpening, HeatedFloorMat, JetTransport and AirMoverTransport
match the archive byte for byte. Use these in place. Recovery scheduling,
migration and save code have changed or moved. Trace GeneralDuct through
BoundedMap, GeneralActiveHardware, NormalRecovery, RecoveryVent and RecoveryLoad.
A candidate classification alone cannot admit hardware. GeneralBoundedHardware
currently requires unique node cells, common/device layers, floor ports,
visible fans and no sky branches. NormalRecovery excludes shafts and jets.
Before Stage 3 changes a save representation, prove an old checkpoint round
trip or bring a versioning and migration proposal to the owner.

The archive-only `Simulation/LocalAtmosphereEngine.B05RealJet.cs` assumes
two open grilles, eight nodes and a fixed footprint. Extract negative cases
from `Tests/RuntimeRegression/inspect_b05_jet_rollback.py`, timing questions
from `inspect_b07b_jet_paced.py` and mixing checks from `audit_b10_jet_mixing.py`
and `audit_b10_jet_exterior.py`. Keep trial flags and harnesses archived.
B08 duct-fan controls do not establish standalone fan support.

### Stage 5 - events and external interfaces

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
reported loss of held explosion inputs on reload. The current hold is in live
buffers. Reproduce with a disposable save against uninterrupted execution
before relying on it. Treat loss or replay as an Alpha blocker. For 5B-5E, test safe
handoff and re-entry after the cause clears if direct support is deferred. Record the
remaining limits for the owner before inviting testers.

### Verification and Stage 6 exit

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

## Upstream dependencies (parked)

**RimWorld 1.6 support and package layout.**
[Upstream PR #5](https://github.com/h7lu/Atmosphere_Overhaul/pull/5)
is open at `33bfabd` and already proposes both the WebGPU move and a
1.7-only layout. Its first commit (`8cf4e0a`) separates the WebGPU move
if both versions must remain supported. Develop already loads WebGPU from
the mod root and still builds 1.7 from 1.6 sources.

The owner expects the upstream maintainer back in January 2027. Plan
independent fork work in the meantime. Recheck both PRs on feedback or
at the end of January. Silence during the absence is expected.

Keep the split layout until upstream merges a layout change. Then compare
the merged tree with develop, checking project and test paths, version
metadata, conditional Compat loading and native library lookup before
porting. If upstream declines or the proposal is still open at that review, return
any fork-only change to the owner. Reassess if
[PR #10](https://github.com/h7lu/Atmosphere_Overhaul/pull/10) closes or
changes substantially. It remains open at `1831b72`.

## Fork setup and PR #7 evidence

[Fork PR #7](https://github.com/FennexFox/Atmosphere_Overhaul/pull/7) merged
at `7d4a5ff`. The maintenance refactor and its verification are complete.
Only this index and `.graphifyignore` changed between the sampled build and
merge. If cut or worker parity becomes necessary, check external measurement
first and stop before adding production instrumentation.

1. Stage 1 provides the source baseline at `1831b72`. Keep PR #10 review
   changes on stage1/duct-recovery and bring accepted fixes back through
   upstream-ready. Exclude fork default commit `c8931bd` from submissions.
2. Fork setup (steps 3 and 4) enables Recovery for missing settings, preserves
   explicit settings and provides a separate [trial runner](../Tests/TrialAutorun/README.md).
   Legacy remains the path above 1x. Leave historical build flags archived.
3. **Step 5 complete on refactor/duct-maintenance.** From develop at
   `21d8f98`, split the map component (`480e6dd`) and local engine (`115addc`),
   isolated diagnostic readers (`49a60a2`), folded the always-direct request
   (`b6d9f69`) and keyed the notices (`261546d`). No layout or save changes.
4. **Step 6 verification, 2026-12-17.** RW1.7 Release built at baseline, after
   each step and on repeat. All 12 managed results matched throughout.
   AffinePortLayout 79 and NativeDuctPreparation 17 (case-insensitive
   pass lines, including group summaries), CoupledPressure 3 groups,
   GuardedPortBlock 29, DynamicGuardedSolve 15, DuctPreparationIdentity 8,
   DynamicOperatorEpoch 6, DynamicNativeTransaction 4, AtmosphericSupport
   51 assertions, ElapsedTime Sources 46, MapAdmission 14 and Transfer 43.
   Sources and Transfer used the game Scribe assemblies.

The final stage-1 smoke log has no room or grille samples. For a matched
comparison, we ran the same external sampler on `21d8f98` and `261546d` with
copies of AO_Trial_Tiia. Both loaded WebGPU/FP32 from root `Native/WebGpu`
and restored Recovery at tick 5,212,987 with no pending cuts.

Both 1x runs advanced from 5,212,988 to 5,216,588 without Recovery faults or
quarantine. All 12 observation ticks matched (252 room and 84 grille
samples, identical keys and room cell counts). Using parity.py, the maximum
difference in mean pressure outside the freezer was 4.5 Pa (guide ~45 Pa).
Freezer pressure min/mean/max went from -324/661/1,457 to -219/475/1,386 Pa,
inside the historical -1,155 to 1,608 Pa span. The largest individual
differences were 1,273 Pa and 4.1 °C in the freezer, and 0.933 Q at a grille.
Neither run recorded cut counts or worker timings, so the historical
590-cut and performance checks remain unverified. Both logs contained the
same 22 startup error lines, including two existing AO_WallFan indicator errors. No new error lines appeared. Local evidence is under
`AO_DevTools/artifacts/duct-maintenance-261546d`.

## Historical research

Use the [Phase 1-3.5 research index](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/README.md)
on `archive/phase35-trial-final` for historical decisions, evidence and
scripts. All 450 archived Markdown files matched that revision by relative
path and Git blob ID before removal from develop. Historical instructions
apply only to that checkout.
