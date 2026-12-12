# B10 — Archived changing-operator replay with coarse support

The B06 projection run supplies seven real pressure and operator boundaries with six atmospheric coefficient changes. It complements the fixed-operator Krylov trials in [168](168-b10-fixed-operator-convergence.md), whose selected Native solves all retained one operator within each solve.

## Archived control

The [B10-0009 archive](134-b10-common-live-affine-operator.md) is `AO-phase35-b10-0009-20261210T061509Z-624ebe48.zip`, SHA-256 `163b7c55b1a9bb7318aafbe69e4ace3ee2268cb6bb9026e106f5178fbfc9159f`. Its run `20261210_151743_162_4f44cef7857f47beb90892612a95d9f2` contains `result/b06-choke-0001.bin`, `result/b06-windows-0001.json` and `result/b06-record-0001.json`. The independent [projection inspector](../../../../Tests/RuntimeRegression/inspect_b06_projection.py) replays the binary choke law, matches the represented rows and verifies the original Record and projection stop.

The changed operator modifies X face 5842 at boundaries 4, 8, 12, 16, 20 and 23, from 1 initially to 0.00946750 before sweep 24. Beta, Z and RHS are constant on those transitions. The support has groups of 35, 163 and 297 cells. The source-linked SOR24 control uses the original pressure seed, omega map, 2000 Pa pressure limit and 0.1 Q working flow limit. It reproduces all seven archived pressure fields and exact affine flows and applies the archived coarse corrections at 8, 16 and 24. The original projection completed zero cycles and stopped after Record before transport.

## Replay scope

The [detached test](../../../../Tests/B10NoCoarseSchedule/ChangedEpochReplay.cs) carries its own rounded pressure and affine flow into each next window and adopts the actual archived coefficients at each boundary. Its products and factors use the current epoch. A shortened schedule keeps one guarded SOR sweep in each window, retaining the block guard and scheduled coarse guard on the candidate pressure. Reusing archived coefficient states measures response to the measured transitions. A Native candidate would need to call the original choke law with the candidate’s own boundary pressure and could generate different coefficients.

The [independent reference](../../../../Tests/RuntimeRegression/audit_b10_changed_epoch.py) assembles all seven represented matrices and requires a maximum diagonal-scaled sparse direct residual below 1e−8 Pa. Original SOR24 at epoch 7 had 14.8582 Pa RMS and 212.253 Pa maximum pressure error, 0.0179406 Pa RMS and 1.57970 Pa maximum diagonal-scaled residual, and 1.65413e−6 Q maximum flow error. The original B06 gate used an unscaled equation residual and the terminal choke probe. The original run passed those screens.

## Native integration boundaries

Any new schedule needs the original six pressure-dependent refresh callbacks, including the final refresh before the final guarded window. Each callback takes the accepted rounded pressure, runs the existing choke and source logic, and installs the refreshed represented operands. A changed lease retires any factor or basis that depends on changed rows. Keep eligible coarse support and scheduled coarse certification where used, together with the actual pressure/flow envelopes and port energy or residual check. A different schedule needs distinct work accounting for Krylov iterations, refreshes, guarded sweeps and coarse corrections. A complete SOR replacement also needs a separately qualified substitute for the current guarded port and coarse steps.

Keep the prepared response, topology and terminal flow validation at the accepted epoch. Record requires exact full-flow reevaluation and its separate transport limit and authority. Finish consumes the matching receipt before mutating network and transported fields. Rejection after a live callback uses the existing ownership checkpoint. Solve-local rollback retires the lease and restores owned state. A same-cycle retry requires an independently proved full state restoration. See [126](126-production-admission-recovery-contract.md).

## Reproduction

```powershell
$archive = "$env:USERPROFILE/Downloads/AO-phase35-b10-0009-20261210T061509Z-624ebe48.zip"
$fixture = "$env:TEMP/ao-b10-changed-fixture.json"
$result = "$env:TEMP/ao-b10-changed-managed.json"
$report = "$env:TEMP/ao-b10-changed-reference.json"
python Tests/RuntimeRegression/audit_b10_changed_epoch.py $archive $report --fixture $fixture
dotnet run --project Tests/B10NoCoarseSchedule -c Release -- --changed-epoch $fixture $result
python Tests/RuntimeRegression/audit_b10_changed_epoch.py $archive $report --managed-result $result --feedback-output "$env:TEMP/ao-b10-feedback.json"
```

## Measured terminal results

All fixed-history arms reached the three scheduled coarse opportunities. Each windowed arm rebuilt seven factors and rejected six stale leases before correction. The starter used one factor and rejected its first stale reuse. The last-window direct reference uses the represented operator of that window.

| Work on the recorded sequence | Pressure RMS / max Pa | Scaled residual RMS / max Pa | Max flow error Q |
| --- | --- | --- | --- |
| Historical SOR24 | 14.8582 / 212.253 | .017941 / 1.57970 | 1.654e−6 |
| Grid G36 before SOR24 | 28.1962 / 401.997 | .015615 / .56580 | 9.752e−7 |
| Grid G17 + seven guarded sweeps | 15.8166 / 225.536 | .005544 / .11722 | 1.166e−6 |
| Grid G36 + seven guarded sweeps | 11.2930 / 161.000 | .004098 / .11387 | 6.503e−6 |
| Balanced G17 + seven guarded sweeps | 15.8159 / 225.527 | .005542 / .11725 | 6.571e−8 |
| Balanced G36 + seven guarded sweeps | 11.2475 / 160.354 | .004081 / .11306 | 1.188e−7 |

The one-time starter worsened pressure error despite improving residual. G17 spent 3/3/3/3/3/1/1 iterations across the original opportunities, G36 spent 6/6/6/6/6/3/3. Only the longer window budget improved both pressure measures here. Seven guarded sweeps use the original SOR, port and scheduled coarse guards. Boundary labels refer to the original observations.

**Pressure-dependent replay.** Each accepted binary32 pressure from balanced G36 + seven sweeps goes to the existing independent choke implementation. It uses archived velocity, temperature, enclosure, base geometry and reset state and carries forward candidate multipliers, cache, RHS and faces. The same inspector checks this law against every original Native update first. All six candidate refreshes and the unapplied terminal probe reported zero change. A single lease and factor sufficed. Terminal unscaled row RMS/max were 0.001727/0.04855 Pa and direct-reference pressure RMS/max were 0.3931/5.7275 Pa with 3.237e−6 Q flow error. The first window still had 630.38 Pa maximum direct error. The historical trajectory did choke and has a different final reference problem. A new solver can change the nonlinear branch even with the same update law. The feedback case leaves candidate-induced nontrivial epoch coverage open. The forced sequence tests stale rejection separately. Both replays stop before transport.

## Decision for Native qualification

The stored-energy guard skipped scheduled corrections at 8 and 16 in the forced balanced G17 arm and at 8 in the forced balanced G36 arm. These violate the original B06 no-skip screen when applied to that sequence. The archived affine SOR24 control had zero skips. The candidate-pressure replay had no skips and cleared the original residual and terminal probe screens, but did not trigger the required actual coefficient transition. The evidence therefore supports a single preconditioning design for further review and leaves the work schedule unqualified. No new game run was made. Repeating the same live stimulus would not establish changing-epoch coverage from these results. A limited projection-only Native check is justified once a candidate-driven changing state is identified and the seven-window schedule has explicit counters and lease/guard integration. Verify the candidate's own refresh, true row probe and coarse decisions before considering any transport launch. Keep the current failure and quarantine semantics.
