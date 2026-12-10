# B10-0038 — staged no-coarse evidence recovery and scope checkpoint

Status: 0038 exporter repair build/tests and archive replay PASS; actual repaired exporter runtime NOT RUN. 0037 structural completion; staged numerical and physical HOLD. No new Native run. See [163](163-b10-gate-reconciliation.md) for the current gate reconciliation and next decision. Read [161](161-b10-staged-balanced-intercept.md), [157](157-b10-no-coarse-schedule-screen.md), [155](155-b10-independent-dispatch-checkpoint.md), [matrix](../02-regression-matrix.md).

## 0037 evidence

`AO-phase35-b10-0037-20261210T233515Z-8b9ce251.zip`, SHA256 `ef1fd30ada6f185905dafdb530f86e5b9cda1bab830eb49123235df9e5e6af59`; CRC, 85 manifest entries, 24 normalized postimages verified. Reported 1004 Python tests (1002 pass, 2 skip), nine managed suites, RW17 build/deploy PASS. DLL `CEC7176A6FFEDD8CA23CEE65A683C6C3E0FB419461328D2AF7802C747C694A22`, MVID `52322137-3287-45cd-abde-4ff4a2df0a81`. One Native run, 40 cycles, 960 sweeps, all actual schedule receipts staged, 40/40 no duct/joint coarse, queue/drain nominal. 52.929 s Native, 108.797 s inclusive. Historical report FAIL: post-run `verify_schedule` rejected missing `run.json` b10Schedule. Launcher has requested schedule, synchronized samples and selected Record receipts have actual schedule. Do not edit original archive or report.

Independent passive sparse reconstruction (same represented float32 diagonals, double reference) and base no-coarse validator checks on all three selected records:

| Solve | RMS Pa | Max Pa | RMS residual Pa | Max residual Pa | flow error Q | Screen |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | 0.450419374 | 7.359847118 | 0.018337533 | 0.411872096 | 0.045685530 | PASS |
| 20 | 1.282759318 | 29.577725998 | 0.040052564 | 1.704113746 | 0.003321920 | FAIL |
| 40 | 9.079896791 | 254.814558326 | 0.284006908 | 9.844199771 | 0.071790084 | FAIL |

All selected transitions: 4/8/12/16/20 no change, 23 Relaxation (1->2); F0 balanced and nonzero on 20/40. Max sampled gauge 1297.790527 Pa, wind 28.957884 m/s, temperature 6.790942–29.585138 C, max absolute grille flow 0.584164 Q. Not a matched trajectory comparison with 0030: each reference uses its own terminal operator. All three flow screens pass, but later residuals fail, solve 40 fails four pressure/residual screens. No staged qualification; original 200 Pa FAIL and 20 Pa ExistingMap first-solve HOLD retained.

## Export repair and archive replay

`FinishRegression` clears `b10StagedNoCoarse` in `B07bClearPreparedPacing` before exporting `run.json`. Snapshot the option on `RegressionRun` at arm, use that snapshot for trace setup and export. Strict live validator unchanged. External archive replay is pinned to exact 0037 bytes; checks manifest coverage, postimages, launch/build identity, actual 40 receipts, original base structural validator and selected transition checks. Missing run field explicitly recorded as a historical export defect; never synthesize it or accept missing fields in future runs. No solver/physics/admission/policy edits. No new game simulation, no commit/push. Full Python and managed suites, one RW17 build/deploy; no claim of runtime export repair confirmation without a future staged run.

## Disposition / next decision

Do not use the staged schedule in general or production. No new omega/seed search and no repetition of R10OpenPassive merely to acquire a PASS. Reassess whether a narrowly scoped numerical improvement is necessary for original B acceptance rather than tuning one fixture. ExistingMap remains default; staged explicit regression-only. Review remaining B obligations (generalized R01, selected source/flow accounting, integrated A/B, production admission and performance) against original regression matrix, including whether already bounded evidence covers each gate or a specific missing experiment remains. Full SI mass/energy ledger and physical model changes remain D, not silently waived B requirements. Physical HOLD, D NOT RUN, Phase 4 BLOCKED, Legacy default. Before further algorithm changes, record owner decision on numerical HOLD vs dedicated convergence work; no scope expansion by repeated experiments.
