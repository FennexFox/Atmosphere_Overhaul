# B10-0086 — Powered Immediate stores through closure and reopening

**Bounded numerical and flow checks passed. Original physical screen HOLD on all three arms.** Preserve the [strict R06 rejection](214-b10-powered-transitions.md) and failed controls.

## Scope decision

The owner delegated A versus B according to incremental cost. Both need the full four-port identity, inactive affine zeros, compact mapping, retained-flow check and prior energy witness. B admits four as well as three active rows with the same checks. It adds one R05 launch (40 cycles, 280 sweeps, 1440 steps) to A's two. No extra factor, solver, per-window allocation or flow evaluation is required. Choose B.

Only the isolated 100% ordinary fan request selects this rule. Check one connected graph, four separated in-range floor ports, at most one closed, and three or four active rows after packing. Keep the full-response zero intercept, row, column and flow checks for the inactive port. Use the existing working seed and row floors on both states. Discard the entire uncertified proposal only at that floor, check the reobserved flow before coarse correction and retain material rejection. No tolerance, stopped-fan opt-in, Choke, time policy or default dispatch change. A failed solve still has no retry or fallback.

## Evidence

RW1.7 isolated Immediate build on f1f4b68c546930b9296f5a2884ae5777fc3b6d15 plus this changeset. MVID da59970b-80a9-4082-b722-f9f3517ae84a, SHA-256 C79DFCA90F3BA3807C872A670FC3498AD0EE5948C8CAC25723FDB42ABE60B7EA. B v4 save SHA-256 989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD. Fresh isolated runs in execution order, using [214](214-b10-powered-transitions.md) commands with this manifest and R07 using R06 with GrillePort outside. One launch each, no R08 repeat.

| Arm | Isolated run | Source ticks | Median solve ms | Peak working Pa / Q | Peak synced Q |
| --- | --- | ---: | ---: | ---: | ---: |
| R06 | 20261213_184303_790_219848b5a964438cafc8b51ab97a55b9 | 684 | 201.84 | 515.991 / 1.276 | 1.275 |
| R07 | 20261213_184409_787_5dfdc669d35c4fe591969d6d5d912f2c | 714 | 214.71 | 530.557 / 1.276 | 1.275 |
| R05 | 20261213_184510_462_69cedf915b2f43e4b992efe5c352c050 | 696 | 205.03 | 516.380 / 1.872 | 1.872 |

Each completed 40 fresh solves, 40 factors, 1440 Krylov steps, 2000 full products, 1720 grid solves, 3440 projections and 280 guarded sweeps. No fresh allocation measurement or speed comparison. Original limits of 2000 Pa / 40 Q working and 4 Q Record held. All 18 independent references at 1/10/11/30/31/40 and projected group checks passed. Maximum pressure and flow errors below 0.008925 Pa and 0.000137 Q. All 480 exact flows matched Record, cloned queue and synchronized flow. Maximum absolute per-cycle net queued volume below 6.5e−15 in standard-volume units using actual queue dt. This covers port transfer only, without a species or heat balance.

- R06 inside A and R07 outside had zero flow for all cycles 11–30, returning to four active ports at 31. All three duct supports remained. R05 dropped the 35-cell door room at 11 and restored it at 31.
- R06 discarded trials at 20 (windows 5–6), 25 (4, 6), 27 (4), 37 and 39 (4–7 each). R07 at 26 and 37 (6–7 each). R05 had none. Ten of 17 discarded windows occurred **after reopening**, where A would retain strict rejection. Different launch clocks preclude a same-state replay claim for solve 19. The source-linked strict witness remains the direct counterfactual.

## Original 500 Pa screen

Only the unported 15-cell bathroom crossed the pressure screen. Wind, temperature and grille flow remained within the original arm limits. The source observer checks all 40 cycles including the first crossing. Values below are mean pressure changes in Pa. Diagonal rounding between selected matrices is estimated using the sampled sealed stencil, as in 214.

| Arm | Flagged cycles | First thermal / wall / diagonal → stored | Total thermal / wall / diagonal → stored |
| --- | --- | --- | --- |
| R06 | 38–40 | −7.157 / +0.432 / −0.116 → −6.841 | −428.349 / +15.499 / −3.132 → −415.981 |
| R07 | 36–40 | −7.155 / +0.429 / −0.117 → −6.843 | −443.837 / +16.515 / −3.212 → −430.534 |
| R05 | 38–40 | −7.112 / +0.464 / −0.116 → −6.765 | −432.297 / +19.093 / −3.161 → −416.364 |

Absolute accumulated net velocity contribution below 0.000002 Pa, unassigned below 0.001 Pa per history and 0.00006 Pa at first crossing. The thermal input explains the excursion at the pressure equation. Its physical validity and game-time scaling remain open. Keep R08 separate.

## Recheck

~~~powershell
$d = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
foreach ($case in @(@('R06','184303'),@('R07','184409'),@('R05','184510'))) {
    $root = (Get-Item "$d/20261213_$($case[1])*").FullName
    python -B Tests/RuntimeRegression/inspect_b10_immediate_powered.py $root $case[0] --powered-floor --output "$env:TEMP/$($case[0]).json"
    python -B Tests/RuntimeRegression/audit_b10_powered_bathroom.py $root
}
~~~

The inspector flag requires mask receipts. The separate stopped-fan launcher flag remains forbidden. Default and integration builds each had five warnings and zero errors. Release runs passed for AffinePortLayout (including strict R06, packed order and negative layouts), GuardedPortBlock, DynamicGuardedSolve and RuntimeRegression. B10NoCoarseSchedule built. Python discovery ran 1053 tests with two skips. Historical strict R05 and the aborted R06 prefix retained their original dispositions.

## Decision boundary

Recommend accepting only the tested transition, numerical and flow evidence and retaining the bathroom physical HOLD for D. This would permit integration work within the measured scope while preserving all flags. Requiring the original physical screen before giving any transition credit would instead block this domain until thermal timing or the model is resolved. Repeating these runs would not settle that question. Neither choice grants variable-speed Immediate operation, general admission, recovery or production activation. Historical paced R03/R04 remains separate. The game samples CompDuctFan.EffectiveSpeed and DuctNetwork retains spin as the command changes. The isolated powered guard requires exactly 1, so partial commands and shutdown histories cannot inherit this result.
