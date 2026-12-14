# B10-0081 — Open passive Immediate and the remaining R01 decision

## Strict open control

The ordinary C v1 R10OpenPassive 200/200 Pa case completed 40/40 cycles without a coarse basis. This fills the second Native seed for the general candidate after [185](185-b10-immediate-transport.md). Preserve the ExistingMap and staged failures and the separate specialized result in [168](168-b10-fixed-operator-convergence.md). Only the fault-free Immediate selected ledger can request the new replay. The failure dump now covers Immediate. The inspector rejects even a zero floor mask here. No solver, gameplay, Choke or acceptance changes.

| Solve | Pressure error RMS / max Pa | Residual RMS / max Pa | Flow error Q |
| ---: | ---: | ---: | ---: |
| 1 | 0.317560 / 4.210871 | 0.00072172 / 0.01616804 | 0.01019291 |
| 20 | 0.018477 / 0.370033 | 0.00002388 / 0.00071840 | 0.00014465 |
| 40 | 0.007329 / 0.146645 | 0.00000966 / 0.00029583 | 0.00010008 |

All three independent comparisons met the diagnostic B05 R11Open limits. All 80 Record pairs joined enqueue and synchronized flow. Selected thermal accounting and queue drain completed. Peak absolute gauge including initialization was 200 Pa, peak absolute flow 0.505976 Q and maximum wind 1.102629 m/s. Temperature ranged from 10.781813 °C (corridor, cycle 40) to 21.113977 °C. Reinspection of the 20/20 control also passed with minimum 10.859154 °C. Different source histories (798 vs 738 ticks) preclude matched physical inference. Physical HOLD on both, with no transfer of closed-room thresholds or general map admission.

## Reproduction

2026-12-13, e5146d8 plus this diff, SDK 10.0.404, RW1.7.5028 rev893 Release. Default and B10ImmediateIntegration builds succeeded. Immediate MVID 5ad02390-a87c-40e8-a1f9-14e00d6faefa, DLL SHA256 DBFEEACFE853AB04A7B78B79F95A7589E56D302E0E28F63914D16C207C1E292C. RuntimeRegression ran 1045 tests with two skips.

Use the prepared C base 20261206_100507_348_1a5ba157aa9843798781c81dd71a169d, isolated game and Immediate manifest. Run RunRegression.ps1 with -Fixture C -Solver RhsOnly -Scenario R10OpenPassive -FixtureBase $base -GameDir $game -BuildManifest $manifest -B10CycleFault OrdinaryDirect -B10ImmediateGmres -B10SelectedAccounting -Measure 40 -DuctPressurePa 200 -LobePressureDifferencePa 200 -CloseOnCompletion. One launch, expected about a minute from 185, observed 59.86 s. Totals were 280 sweeps, 40 factors, 1440 Krylov steps, 2000 full products, 1720 grid solves and zero projection products. No new memory measurement.

~~~powershell
$d = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
$root = "$d/20261213_174822_680_eff8792d6c344030b688acb41f5f95f4"
python -B Tests/RuntimeRegression/inspect_b10_no_coarse.py $root --output "$env:TEMP/ao81-174822.json"
~~~

## Owner choice pending — scope of generalized R01 credit

The [current decision](../03-decisions-and-backlog.md#physical-screen-dispositions) explains cycle zero only. [194](194-b10-r01-accounting.md) found bounded signed decay across 600/1600/4000 Pa with reversals. Last-five peaks were 0.2829%, 0.2830% and 0.1043% of the first terminal magnitude. These are observations, without a new tail threshold. [205](205-b10-r01-transport.md) and [206](206-b10-r01-continuity.md) verified delivery and continuity. At matched 4000 Pa [208](208-b10-matched-r10.md) found independent first peaks of 548.513576 Pa and 29.800436 Q. The two schedules both breach the nominal screens. [210](210-b10-wall-history.md) accounts for the observed minimum-temperature shift. Solver accuracy alone cannot bring these reference peaks within 500 Pa and 2 Q.

- **Recommended bounded credit.** Count the three controlled histories for the mandatory decay and selected execution question. Keep all post-start physical flags including the 17 °C floor open for Phase D, with high-pressure gameplay excluded. Preserve nominal R10 requirements. Proceed to integrated A/B review of existing path-specific evidence and exclusions.
- **Require physical disposition before decay credit.** Keep R01 open in B and establish an independent high-pressure physical envelope and time policy first. This brings physical-model work forward and may require changes to the model if nominal limits remain mandatory. Another unchanged solver replay cannot decide it.

Neither choice grants general topology support, closes integrated A/B, resolves speed-dependent clock drift or authorizes production. Reuse [172](172-b10-duct-mixing-and-remaining-gates.md) for unchanged paths. Retain the R08 thermal flag and earlier rejection. Review selected source/flow gaps on each changed path before closure. Keep recovery, resources and removal of regression dependencies ahead of activation.
