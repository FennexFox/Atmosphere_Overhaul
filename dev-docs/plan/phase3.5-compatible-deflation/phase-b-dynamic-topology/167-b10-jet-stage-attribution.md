# B10-0043 — selected Jet stage attribution

The room minimum of **5.9011 °C** occurred at the inside duct grille (78,10) at cycle 40. The historical B10-0025 minimum was 6.0255 °C at the same cell and cycle. Duct transport directly cooled that grille. The coldest actual Jet inlet-footprint cell reached 14.1018 °C, primarily through provisional scalar evolution. Jet transport warmed the exhaust and made zero temperature change in the 35 room cells. These are stage observations for one Native Jet arm. Physical HOLD and the selected-accounting gate remain open. See [166](166-b10-selected-source-stage-ledger.md), [164](164-b10-owner-approved-convergence-and-gate-plan.md), and [163](163-b10-gate-reconciliation.md).

## Isolated follow-up: both Jet ports and DuctSpread targets

A later isolated run `20261211_112837_990_304c1ec4cfa241bf9397542dc1d55f66` repeated the 1.7 C-v1 R12Jet arm at 40 cycles. `inspect_jet_stages.py inspect` passed with disposition `JET_SELECTED_STAGE_OBSERVATIONS_PHYSICAL_HOLD`: 215,600 rows (245 selected cells × 22 stages × 40 cycles), 1,440 grouped source records, and 56 actual touched cells. The synchronized room minimum was **5.7071724 °C** at cycle 40, cell 2578 = (78,10), the inside duct grille. In that cycle it was 7.0779133 °C after projection/Jet transport and 5.7071724 °C after duct transport. This remains selected stage attribution, not a physical or candidate pass. This second isolated Native run added direct duct temperature receipts. Its clocks differ from the first observation.

The run identity was checked against the AO_DevTools `build-success.json`: game `1.7.5028 rev893`, fixture C, `R12Jet`, `RhsOnly`, profile Off, 40 measurements, 24 pressure iterations; DLL SHA-256 `0D82B048D46393AEDE5E4C2AC3413BCBD7631DDE929528762A7CCA8EFF3A2757`, MVID `1619302f-8e09-4470-827f-d9b42069220e`. Both AO_DevTools source snapshots for the edited observer files are byte-identical to the current worktree files.

An independent receipt audit covered all 80 `b10-jet-duct-temperature.csv` rows: one row for each of two ports on each of 40 cycles. Port 0 is cell 2578 and recorded 39 inward flows and 1 outward; port 1 is cell 2585 and recorded 39 outward flows and 1 inward. For every row, the captured `sourceTempC` exactly matched `portBeforeTempC`. The recorded `targetTempC` exactly matched the branch passed to `DuctSpread`: for inward flow, `outTemperatureContent / (abs(flow) × dt)`; for outward flow, `enclosureMeanTempC`. `proposedContent` matched the corresponding source equation exactly. The observed `acceptedContent` differed from `proposedContent` by at most `3.33e-6` native content units. This audit makes the source-versus-target difference explicit: across the receipts, target minus local source temperature ranged from −8.7086 to +3.0084 °C; the port 0 mean was −4.6400 °C and port 1 mean was +0.0752 °C. The check validates the recorded formulas and joins only; it is not a whole-room conservation proof.

At cycle 40 the measured outdoor port source was **5.3285942 °C**. The inlet target reconstructed from the duct output was 5.3285942 °C, below the configured 7.0588303 °C ambient. The enclosure mean was 17.950142 °C. With Q = −2.434088 and dt = 0.2, the incoming volume times the target-minus-mean difference proposed −6.1443911 native content units. The actual accepted change was −6.1443918. In every cycle exactly one room cell changed temperature during duct spread, always the grille. Weighting all 35 observed temperature changes by DuctCellAmount, as in [170](170-b10-r10-content.md), reproduced accepted content exactly in all 40 cycles. See the 0044 bundle's audit/jet_content.py. The local outdoor source ranged from 5.0682 to 17.7495 °C. The mechanism explains how the grille fell below the ambient setting. The exterior cell's own cooling history and the physical validity of concentrating an enclosure-based transfer into that cell remain open.

## Follow-up artifact hashes

The archive is preserved in Downloads as `AO-phase35-b10-0043-jet-followup-20261211T022837Z-304c1ec4.zip`. Its ZIP CRC and all 50 payload hashes were verified after creation.

| Artifact | SHA-256 | Recorded result |
| --- | --- | --- |
| Follow-up ZIP | `61f505f9abf86c1286f5440217a274e10c8e859780b1940c749a03259c38e01c` | 50 payloads; CRC and payload manifest verified. Contains the raw run output, manifests, matching source snapshots, inspector, and reports. |
| AO_DevTools `build-success.json` | `058801dc63df966d4f4655b6ab83b62523438f87085c26a45a7c0e76aba046e1` | Assembly SHA and MVID match the run. |
| Native `build-manifest.json` | `e1ba7677a7c448114976338e51a1616ea7cb96542cf1d32170a3d7012b54a624` | Packaged with the exact build identity. |
| Jet stage report | `841ba66deb4838f3b54007a2d41c01d670c9ebef472d8657b5e80016e2cd48cb` | 215,600 selected stage rows; `JET_SELECTED_STAGE_OBSERVATIONS_PHYSICAL_HOLD`. |
| Duct temperature receipt audit | `a595179d6ef4b4ba7e2c5ea9bbb64c4409fa423205f0d5f1aeedb56ca09b488c` | 80 port receipts and both branch formulas checked. |
| `AtmosphereMapComponent.Regression.cs` | `4df9324f75f0984114eda6e2e4d7f07853aba2609a1265e43b6da772f2fefe2f` | Worktree and AO_DevTools source snapshot match. |
| `LocalAtmosphereEngine.Ducts.cs` | `ac6010486e916d256780af80ae9729e6cd1b4036284e33c1ab7f509e44d6ea22` | Worktree and AO_DevTools source snapshot match. |

Extract the ZIP to `$evidence` and rerun the offline checks from a repository checkout:

```powershell
python "$evidence/tools/inspect_jet_stages.py" inspect "$evidence/native" . "$evidence/build/build-success.json" "$evidence/reports/jet-stage-report.json"
python "$evidence/tools/audit_duct_receipts.py" "$evidence/native" "$evidence/build/build-success.json" "$evidence/reports/duct-temperature-audit.json"
```

## Artifact identity

| Artifact | SHA-256 | Recorded result |
| --- | --- | --- |
| `AO-phase35-b10-0042-20261211T015644Z-cea8b615.zip` | `f54583768949c4858eb4b8bb37db15d8751bc647ca30a95658a7f9722df4a547` | Verified ZIP CRC and 69 payload hashes. Exact replay of the archived R10 result yielded 278,880 stage rows and 4,251 wall joins. No new R10 launch. |
| `AO-phase35-b10-0043-20261211T021628Z-ae1bbb2c.zip` | `5a482bd7c2928121148fc1372b4d37f433059e6b9291b40b0a236990e80a1563` | Verified ZIP CRC and 10 payload hashes. Preflight stopped after 3.118 s on the dirty regression-matrix blob mismatch (`b166427b…` expected, `32225482…` observed). Patch unapplied, tests and Native NOT RUN. |
| `AO-B10-0043.zip` | `98b1c43c8c9745131dd71506676b419a2bfb2661fdff58829b0d141400b607e2` | Proposal. Reused the observer edits in five source files and the inspectors against the exact four-source 0042 checkpoint `f57fb84`. |
| `AO-phase35-b10-0043-local-20261211T022248Z-2fd5e31e.zip` | `8d0eeca32bbf930c9009f1768b4a737d704ad8578db2c30d3bea95cde0f43483` | Local run evidence. Verified ZIP CRC and all 35 payload hashes. Includes launcher, raw results, observer diff, build manifest, logs, inspectors and stage reports. |

## Stage and transport measurements

The table sums successive same-cell temperature changes over 40 cycles, then averages over the fixed cell set for each row. The outlet cells are a subset of the path. The grille is outside the 14-cell inlet footprint.

| Cell set | Applied temperature | Provisional | Local adiabatic + correction | Wall | Jet | Duct | Post-solve forcing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Inlet (74,10) | −0.7141 | +0.3066 | +0.0879 | −0.3250 | 0 | 0 | 0 |
| Actual inlet footprint (14) | −0.6878 | −0.4283 | +0.2314 | −0.7552 | 0 | 0 | 0 |
| Actual exhaust outlets (36) | +0.6417 | −0.8834 | +0.0065 | +0.0270 | +1.7476 | 0 | 0 |
| Actual exhaust path (42) | +0.7178 | −0.7653 | +0.0065 | +0.0232 | +1.5124 | 0 | 0 |
| Duct room (35) | −0.6502 | +0.0062 | +0.2943 | −0.9700 | 0 | −1.7068 | 0 |

- The grille cooled from 21.0000 to 5.9011 °C. Its summed increments were −59.7363 °C duct, +45.0360 °C provisional, −0.2278 °C local adiabatic and −0.1707 °C applied temperature. All other measured increments there were zero. In cycle 40 it went from 7.2794394 °C after provisional through 7.2791886 °C after local adiabatic to 5.9011197 °C after duct transport. The largest duct-stage drop was −1.84654 °C there in cycle 14. `flows.csv` identifies (78,10) as the inside port. Its recorded flow reversed in cycle 2, from +0.347488 to −4.763153, and stayed inward through cycle 40 (−2.434578). `LocalAtmosphereEngine.FinishDucts` uses the inward duct outlet scalar content to form the term passed to `DuctSpread`. The Jet receipt and stage deltas leave the duct node scalar history and the requested-versus-applied duct scalar content unmeasured.
- At the coldest actual inlet-footprint cell (77,10), the 21.0000 to 14.1018 °C trajectory decomposed into −6.2649 °C provisional, −0.5386 °C applied temperature and −0.0948 °C adiabatic. `AdvanceProvisional` includes scalar advection, conservation adjustments, diffusion and thermodynamics. This pass resolves their combined effect. The wall stage cooled the room by −0.9700 °C cumulative mean and reached a −0.26719 °C single-cell change, with zero change at the coldest grille.
- The 1,440 grouped Jet source records joined 1:1 to synchronized `jet-control.csv`. Across 36 sources per cycle, requested volume summed to 8.05742817, pump-scaled volume to 4.13292124 and accepted volume to 4.13292124 in native units. Scaled and accepted water each summed to 8.56271562. Maximum `scaledVolume - rate * dt * acceleration` absolute discrepancy was 4.69e-10. Source mix targets ranged from 20.2781 to 20.9815 °C. Every measured actual outlet warmed during `JetTransport.Advance` on every cycle (at least +0.02380 °C per cycle). The stage had zero measured room temperature or vapor change and no velocity or stored-pressure increments in either selected region. The Jet setup momentum is captured earlier. The receipt measures accepted volume and water, and its mix target has units of temperature.
- A binary32 reconstruction from the observed pressure storage inputs matched all selected local adiabatic temperature increments exactly in this run. `SourceRisePa` was zero throughout selected support. The largest local adiabatic cooling, −0.223930 °C, occurred at the inlet in cycle 1 (gauge +200.000 to +4.083 Pa, thermal proxy −5.717 Pa). At the grille in cycle 40 the gauge rose from −45.3823 to −45.1704 Pa with thermal proxy +0.43676 Pa, producing −0.000251 °C. Base RHS arithmetic differed by at most 1.47e-8 in native units. The RHS receipt covers the atmospheric base term. The nozzle affine equation uses the separate pump-rate witness.
- The post-solve forcing block produced zero temperature, vapor, stored-pressure, pending-thermal and velocity change on the selected support. Stored room temperature, vapor and pressure exactly matched 1,400 synchronized cycle readings. The synchronized file also contains the 35 initial cell readings. Same-cell intercycle temperature increments and pending-thermal gaps were zero. Applied temperature arrivals and actual ambient settings were observed. The batch of main-thread writes used to assemble them remains outside the observer. Atmospheric settings were 7.0588303 °C ambient, 0.84313726 ambient humidity and wind (3.0588226, 2.2352982) in native units.

## Reproduction

RimWorld 1.7.5028 rev893, Core, Harmony and the deployed AO development copy. AO source base `f57fb84c67bef8683dbf26b397fa1b16f8eeed6a` plus the archived observer diff, DLL SHA-256 `78952d7fa21023925ff4f6a485b8c616ce7354b797a3e24a0055e8eab4d1377a`, MVID `1b6ef7b4-1065-4d6e-b243-d51cabca59b6`. Fixture save SHA-256 `66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`. The exact launcher is in the evidence bundle. One Native launch ran 55.097 s and recorded 40/40 synchronized `CoupledRhsSor` solves, 24 sweeps each and 215,600 rows (245 cells × 22 stages × 40 cycles), covering the 56 cells touched by the actual Jet inlet, footprint, outlet and paths. Launches ran from game ticks 6 to 618, synchronization from 52 to 631, and elapsed cycles ranged from 6 to 48 game ticks with solver dt 0.2. The archived B10-0025 run ended at tick 612. Use each run’s actual clock. A matched-clock Legacy arm was outside this run.

From the repository root after extracting the local evidence bundle into `$evidence`:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ../AO_DevTools/BuildAndDeploy.ps1 -RepoRoot (Get-Location).Path
powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tests/RuntimeRegression/RunRegression.ps1 -FixtureBase $fixture -Fixture C -Scenario R12Jet -Solver RhsOnly -Profile Off -Warmup 0 -Measure 40 -DuctPressurePa 200 -LobePressureDifferencePa 200 -B10CycleFault OrdinaryDirectJet -BuildManifest $manifest -TimeoutSeconds 180 -CloseOnCompletion -CloseOnValidationFailure
python -m unittest discover -s Tests/RuntimeRegression -p 'test_*.py'
python "$evidence/test_jet_stages.py"
python "$evidence/inspect_jet_stages.py" prior $archive0042 f54583768949c4858eb4b8bb37db15d8751bc647ca30a95658a7f9722df4a547 . $replay
python "$evidence/inspect_jet_stages.py" inspect "$evidence/native" . "$evidence/build-manifest.json" "$replay/jet-stage-report.json"
python "$evidence/summarize_footprint.py" "$evidence/native" "$replay/footprint-report.json"
```

Use the C-v1 fixture base and build manifest paths in the archived launcher for the two live commands. Create `$replay` before running the replay commands. The runtime Python suite passed 1,002 with 2 skips. All six proposal inspector selftests and the exact 0042 replay passed. The 0043 stage replay disposition is `JET_SELECTED_STAGE_OBSERVATIONS_PHYSICAL_HOLD`. The nine managed suites reported in the 0042 archive were outside this local rerun. The observer runs under the existing authenticated OrdinaryDirectJet fixture arm and reads the existing stage and pump state into its own evidence files. D NOT RUN and Phase 4 BLOCKED.
