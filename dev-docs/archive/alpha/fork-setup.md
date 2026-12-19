# Fork setup and baseline

Finished record, moved verbatim from the former dev-docs/README.md on 2026-12-20.
"Above" and "below" refer to that page. Next steps written here are historical.
Current rules and limits are in [alpha-plan.md](../../alpha-plan.md).

## Baseline coverage and reuse audit

Compared develop `b88aa70` with [archive 3799027](https://github.com/FennexFox/Atmosphere_Overhaul/tree/3799027c5ddc3d13b507646a1e7eb750652c1e4f).
Local Debug obj changes were excluded. RW1.7 Defs and Patches
match. The shared code is under `1.6/Source/AtmosphereOverhaul` with RW17.
The archived [TR-0008 inventory checks](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/Tests/RuntimeRegression/test_tr0008_unsupported_devices.py)
passed 3/3 against this checkout (names, placement hook/message, pending
construction order). This was a static audit with zero game launches.
Replace the fixed count of 16 with explicit reviewed sets as coverage grows.

RW1.7 defines 23 AO buildings, 22 with a designation category. Names below
omit `AO_`. The extra building is ArchotechWindProducer. The baseline split was

- **3 in Stage 1** - VentDuct, FloorVentGrille, DuctFan on the common grid.
  Keep existing limits, including 16 grilles, no edge ports and 1,024 nodes.
  Check vanilla vents, coolers, heaters, fuelled generators and DBH radiators
  as controls when their input paths change.
- **4 without a direct atmosphere input** - DopplerWeatherRadar, RainCollector,
  WaterFetchSpot and Irrigator. Smoke-test coexistence, including water use.
- **16 explicitly blocked** - ten in Stage 2, two in Stage 3 and four in Stage 4.
  [UnsupportedDevices](../../../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.UnsupportedDevices.cs)
  also checks CompGasPump by type. Check standing devices, pending blueprints,
  frames, first placement, installation and reinstallation separately.

## Completed plan rows

The [archived trial index](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/plan/phase3.5-compatible-deflation/trial-readiness.md)
lists TR-0009 through TR-0014 as planned.

| Step and scope | Implementation available in develop | Missing work and decisive check |
| --- | --- | --- |
| 2A implemented / TR-0009 IndustrialBlower, HouseholdFan, WindUpFan, ArchotechWindProducer | CompSingleFieldFan, SourceWindCommands, IntervalOffers and PendingOffers | Verify direction, multiple slots, target blending, power, winding and overlapping fans. No stale source after removal or load. |
| 2B implemented / TR-0010 WallFan | Same fan plus AirVent and mask updates | Isolate the two existing indicator errors (G-0021b). Switch the opening and wind together across a wall, including power loss and removal. |
| 2C (implemented) / TR-0011 Humidifier, Dehumidifier | HumidityDevices, mist release, moisture and heat deltas | Check water supply, condensation heat, full storage and DBH water patches. Track accepted spray, blocked losses and actual vapor removal separately. |
| 2D (implemented) / TR-0012 AirCompressor, PsaSeparationUnit, GasReleaseSpot | GasTanks, signed point volumes, ordered oxygen operations and temperature-aware release | Exercise extraction and release in the same cell, PSA composition, cooling, tank destruction, empty/full tanks and reload. Compare actual receiver changes with tank inventory. |
| 2E (implemented) conditional pump coverage | GasPump and the OxygenPumpOwn patch | Check Odyssey OxygenPump, DBH and the alternate VanillaGravshipExpanded load path separately. Keep unknown CompGasPump implementations guarded until verified. |
| 3A implemented / TR-0013 WallVentGrille | VentDucts, separate Port and Duct fields, RecoveryVent, RecoveryVentHistory | Preserve distinct room and duct cells through rotation, receiver selection, edits and checkpoint restore. Use the verified Tiia backup. Original opening failed. Scratch initialization passed on Tiia and was adopted. |
| 3B implemented / TR-0014 HiddenVentDuct and hidden grille/fan modes | Existing grid selection, DuctNetwork.BoundedMigration and BoundedCheckpoint | Key by cell and layer across graph, commands, history and saves. Test coincident common/hidden runs, detach/reconnect and no cross-layer delivery. |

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
   explicit settings and provides a separate [trial runner](../../../Tests/TrialAutorun/README.md).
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
