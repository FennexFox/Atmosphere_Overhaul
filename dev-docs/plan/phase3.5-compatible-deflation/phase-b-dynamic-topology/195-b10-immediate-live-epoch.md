# B10-0065 — Controlled live B06 epoch change

**PASS for the live changing projection through Record.** One real C v1 preparation in isolated RW1.7, no gradient or Finish, zero completed cycles. The post-Record stop and quarantine are intentional. The cold Immediate control stays at epoch 1 in [184](184-b10-immediate.md). This test establishes behavior after onset. It establishes neither natural onset nor the physical correctness of either branch.

## Binding and results

The regression adapter reconstructs [0009](134-b10-common-live-affine-operator.md) through the first four guarded SOR sweeps and one live Choke call. No initialization pressure or flow is published. Check the fixed operator/support, omega and post-update state hashes before entering Immediate. The seven candidate windows use the shared affine solver and live Native callbacks with no archived updates. Extra vector capture is confined to the diagnostic path.

The independent inspector matched the initial checkpoint (SHA256 6d491b8907bed21aa2050bf73bf5ea716890810c4165e84d254d58431df1c315), checked each projected input, guarded sweep, Choke replay, row changes, affine flows, direct references, terminal probe and Record. All six actual updates changed atmospheric coefficients (mask 1). Epochs and cumulative factor builds advanced 1 through 7. The solver drops the factor on change. Detached stale-use controls in 184 remain applicable. Coarse corrections at 2/4/7 all applied. Total 36 Krylov steps, 50 products, 43 grid solves, 86 projection products and 7 guarded sweeps. No cost claim from this instrumented stop.

Terminal unscaled residual RMS/max 0.012597/0.374227 Pa on 57,992 rows and discarded probe 0.002557 passed the original 0.30/5.5 Pa and 0.02 screens. Independent final pressure error RMS/max 10.3001/146.8552 Pa and max flow error 1.311e-6 Q are separate observations. Preserve this distinction for physical review.

## Reproduction

Base f377224 plus this change. Two isolated launches including one rejected adapter, each budgeted one projection and 1–2 minutes. Same prepared C base as [187](187-b10-immediate-r01-native.md), original 1/1600 Pa settings. Local isolated-regression roots below.

- 20261213_152802_125_f9f011bea9074a9080bb884eff64a53b, DLL SHA256 96D6CF769CF27B305F933BA049A66F438AFEE2B45036D3BAC993AC8C96927C51. The aggregate adapter rejected the original whole-enclosure basis before Record and restored owned state. Preserve the rejection. The corrected adapter retains B06 enclosure validation through the shared affine kernel. No change to ordinary aggregate eligibility.
- 20261213_152951_480_f396315330d94467b5ae07a298f3cb94, DLL SHA256 24627DF617B4BB967DE729848C02A583AF9AB77A45981B6ADC8D0D29AFBCB0D3, MVID 2296ce70-8340-4d9d-8781-2b4a82558c51. RW1.7 1.7.5028 rev893 Release with B10ImmediateIntegration=true. Default Release also built. DynamicGuardedSolve, DynamicOperatorEpoch, AffinePortLayout, B10NoCoarseSchedule changed-epoch and cold/resumed replay passed. RuntimeRegression ran 1013 tests, two skips, no failures.

~~~powershell
$archive=(Get-Item ~/Downloads/AO-phase35-b10-0009-*.zip).FullName
./Tests/RuntimeRegression/RunRegression.ps1 -GameDir $game -BuildManifest $manifest -FixtureBase $base -Fixture C -Solver RhsOnly -Measure 1 -DuctPressurePa 1 -LobePressureDifferencePa 1600 -B06Projection -B10ImmediateGmres -B06CheckpointArchive $archive -CloseOnCompletion
python Tests/RuntimeRegression/inspect_b06_immediate.py $root $archive --output "$root/summary.json"
~~~
