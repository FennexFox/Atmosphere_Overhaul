# B10-0046 — Pressure-dependent epochs and nonlinear branch check

**Research only. Production selection deferred.** The pinned B06 case from [174](174-b10-changed-epoch-replay.md) admits two stationary pressure fields under the existing rounded update. Both give the same terminal flow. Even an accurate linear solve alone cannot decide which pressure history to preserve. See [177](177-b10-managed-cost.md) for separate controlled timings.

## Experiment and scope

The [driver](../../../../Tests/RuntimeRegression/audit_b10_changed_epoch.py) verifies the archive SHA-256, manifest, observation and original six transitions. The [source-linked runner](../../../../Tests/B10NoCoarseSchedule/ChangedEpochReplay.cs) hands each accepted float32 pressure to the independent choke implementation. Each arm starts from the same original state. Keep velocity, temperature, enclosure and geometry fixed, carry the arm's own cache, signed RHS, multipliers and represented coefficients, and solve each window independently for comparison. SOR24 exactly reproduced every pressure and the next represented arrays. The seventh probe is discarded.

The [compiled component check](../../../../Tests/B10NoCoarseSchedule/ChokeOracle.cs) created a separate engine per arm from the local RW1.7 DLL SHA-256 `87f6b1bd1574937347926d2e7d8863c170f2d5d1ab58fd637f76faebe92fedcd`. BeginChoke, ApplySkyChoke and seven UpdateChoke calls matched the reported change and all seven arrays byte for byte (X/Z, beta, RHS and three multiplier arrays) at all 21 boundaries. This verifies the law on the supplied states. No game launch, adapter transaction, Record or transport was exercised.

The immediate arm distributes 36 grid IC(0)-GMRES iterations as 6/6/6/6/6/3/3 with one guarded sweep per window. The predictor arm keeps the original four SOR sweeps before the first update, then runs six Krylov iterations and one guarded sweep in each remaining window. Both use coarse balancing only when supplied. Counts use completed restart checkpoints. The original 8/16/24 labels identify coarse opportunities. Neither candidate performs 24 SOR sweeps.

| Arm | Changes / builds / stale rejections | Unscaled row RMS / max Pa | Pressure error RMS / max Pa | Max flow error Q | Final probe |
| --- | --- | --- | --- | --- | --- |
| SOR24 | 6 / 0 / 0 | .053473 / 3.15987 | 14.858 / 212.253 | 1.654e-6 | .001157 |
| Immediate G36 + 7 | 0 / 1 / 0 | .001727 / .04855 | .393 / 5.727 | 3.237e-6 | 0 |
| Predictor G36 + 10 | 6 / 6 / 5 | .011284 / .46308 | 9.531 / 136.131 | 6.656e-8 | .017217 |

Each error uses the arm's own last represented rows and the original affine flow law. All three applied every scheduled coarse correction and cleared the existing B06 projection screens (.30 / 5.5 Pa and .02 probe). Maxima over accepted boundaries were 801.29, 795.13 and 800.001 Pa and .078421, .007745 and .078421 Q respectively. Existing guarded checks remain active. The predictor's six relative changes were .955480, .745929, .160222, .007694, .067778 and .010753. Only the first matched the historical path. Its terminal probe has little margin. On forced historical updates the immediate arm still skips a correction, as recorded in [177](177-b10-managed-cost.md). That stress test does not describe its own feedback trajectory.

## Why a smaller residual cannot settle selection

At X face 5842 the first historical SOR4 absolute downstream/upstream ratio was approximately .888834. A direct solve before the first refresh gives .985818. These straddle the existing .9 transition. Starting from each final state **before** the discarded probe, solve each sparse system to scaled residual below 1e-8 Pa, store float32 pressure and repeat the unchanged update until the entire state including cache is identical, at most 24 diagnostic iterations. Also start from the original cold input. This diagnostic is outside all candidate budgets.

- Cold and immediate reached the same pressure bytes with X multiplier 1 in two and one probes respectively. The first cold probe initializes the cache with zero coefficient change.
- SOR24 and predictor each reached the same other pressure bytes after 14 probes, minimum X multiplier .013387366. The first direct continuation changes were .273207 and .208505 despite the small probes on the approximate fields.
- The two stored fields differ on 297 cells by up to **460.810 Pa** at cell 5842. Both direct flows are ±.0075868208 Q. The plateau is local to these frozen inputs. There is no demonstrated uniqueness, physical preference or equivalence of later transport.

At the archived changing face, the signed direction is unchanged. The existing RecordChokedJets expression `k * openFace * abs(phi)` gives terminal magnitudes .435424 (SOR24), .951225 (immediate) and .416867 (predictor). At stationarity it gives .919353 on the cold branch and .396845 on the choked branch, a factor of 2.32. Only the latter qualifies for a choked jet entry under this mask. This is a projected face quantity. Accepted transfer and the downstream wind response were not observed. The first immediate ratio .923508 already lies above the transition.

Retain a single generalized grid IC-GMRES research implementation with optional sparse balancing. The first four sweeps supply a useful changing-epoch control. Matching the historical branch by construction does not establish that it is physically preferable. Equally, the immediate arm's lower pressure error cannot authorize changing a material local pressure history. Reject automatic adoption of either schedule. Preserve SOR24 as the reference. The sparse implementation also reproduced dense pressure and flow bits on all eight eligible managed cases among the 14 managed comparisons (one, two and four ports), with six no-coarse comparisons unchanged in scope.

Before requesting production selection, check the accepted effect of the measured local flux difference under the existing physical contract, and measure bounded scratch reuse and end-to-end callback cost. A projection-only live check needs separate honest work receipts and the same guard, lease and quarantine behavior. Preserve the original 24-sweep validator. A new tolerance, branch policy or production algorithm requires owner approval. This single two-port update witness does not qualify arbitrary dynamic layouts.

## Reproduce

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
dotnet build Tests/B10NoCoarseSchedule -c Release
$zip = (Get-Item ~/Downloads/AO-phase35-b10-0009-*.zip).FullName
python Tests/RuntimeRegression/audit_b10_changed_epoch.py $zip "$env:TEMP/ao46-ref.json" --fixture "$env:TEMP/ao-b10-changed-fixture.json" --compare-feedback "$env:TEMP/ao46-feedback.json" --engine (Resolve-Path '1.7/Assemblies/AtmosphereOverhaul.dll').Path 'C:/Program Files (x86)/Steam/steamapps/common/RimWorld'
python Tests/RuntimeRegression/audit_b10_general_convergence.py "$HOME/Downloads" "$env:TEMP/ao46-general.json" --managed
```

Omit both engine arguments and the flag for independent replay only. Check the reported DLL identity before comparing component runs. The archive identifies the original Native evidence independently of this local binary.
