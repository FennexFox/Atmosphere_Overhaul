# B10-0084 — Integrated A/B evidence and the first supported domain

**Scope decision pending.** The [matrix](../02-regression-matrix.md#b--dynamic-and-excluded-conditions) still applies. The question is which paths the sole candidate must support together. No automatic fallback, activation, physics change or acceptance waiver follows.

## Matched C v1 atmospheric controls

Reused [209](209-b10-passive-store.md) and the pinned [87](87-b07b-selected-accounting.md) archive. All three passed the nominal screens. Same initial observations, 40 six-tick cycles, 240 producer ticks, matching launch, synchronization and gas clocks. All settings at use matched. Retain the cycle-one pre-refresh humidity header difference. Only 12/480 source and 3/120 applied-input digests agreed per pair, all at launch one. Subsequent histories evolved independently.

| Maximum absolute difference from Immediate | Legacy | CoupledCoarse |
| --- | ---: | ---: |
| Duct room mean gauge Pa | 0.411515 | 0.018618 |
| A mean gauge Pa | 1.373497 | 280.535654 |
| B mean gauge Pa | 1.369757 | 284.215557 |
| Corridor mean gauge Pa | 1.374830 | 282.106969 |
| Port Q | 0.005204 | 0.000278 |

At cycle 40 room B reached −287.567628 Pa with Immediate, −286.197872 with Legacy and −3.352071 with CoupledCoarse. Close duct flow alone misses the unrelated-room discrepancy. [207](207-b10-nominal-regional.md) and 209 supply independent fixed-input and regional checks. This gives a bounded nominal comparison, without claiming universal Legacy agreement or identical forcing.

## Powered door and grilles, stopped-fan split

Rechecked all four original [0015](59-b04-closure-and-b05-handoff.md) B v4 runs with the B04 inspector. The new driver pins the raw run IDs and MVID, loads actual packed components, compacts only zero-response closed grilles and preserves the duct and independent atmospheric groups. Each solve starts at archived Pn on frozen rows with the original omega. The managed SOR24 control must exactly reproduce **both** archived terminal pressure and recorded port flows before Immediate runs. A perturbed R06 solve 11 recorded flow was rejected. The original fan command is 100% for R05–07 and zero for R08.

All 24 controls and Immediate sparse comparisons passed at solves 1/10/11/30/31/40. Maxima across each set of six follow. Use the original B04 per-arm limits for all five errors.

| Arm | Pressure RMS / max Pa | Scaled residual RMS / max Pa | Flow error Q | Peak working Pa / Q | Terminal max Q |
| --- | ---: | ---: | ---: | ---: | ---: |
| R05 door | .0003243 / .0097692 | 3.060e-6 / .00017255 | .00015172 | 649.012 / 2.05791 | 2.05790 |
| R06 inside grille | 3.529e-6 / .00014794 | 2.923e-6 / .00011535 | 1.026e-6 | 686.527 / 1.27562 | 1.27484 |
| R07 outside grille | 2.699e-6 / .00015135 | 2.324e-6 / .00010880 | 4.142e-6 | 648.246 / 1.27562 | 1.27484 |
| R08 split | 3.102e-6 / .00022030 | 2.347e-6 / .00013005 | 3.011e-7 | 680.152 / 2.82587 | 2.82581 |

Each Immediate replay used one factor, 36 steps, 50 full products, 43 grid solves, 86 projections and seven guarded sweeps. All working states stayed inside 2000 Pa / 40 Q and terminals below 4 Q. Coarse slots 2/4/7, no energy skips. Residual guard on all seven sweeps for R05 30/31, R06 and R07 40, R08 10/30/40. No new allocation measurement. All six updates stayed at epoch one on the archived solves. These independent replays cannot exercise a live rebuild, altered fan history or Immediate publication. [195](195-b10-immediate-live-epoch.md) separately witnesses actual within-solve updates through Record.

## Remaining dependencies

- **Ordinary paths.** Keep [R01 credit](../03-decisions-and-backlog.md#owner-decisions), nominal and R02 results, [paced R03/R04](90-b08-paced-fanlong-admission.md), [191](191-b10-immediate-vent.md) stopped-fan vent changes and [193](193-b10-immediate-r08-energy.md) split/rejoin credit within scope. Preserve the bathroom thermal FAIL, original energy HOLD and no-repeat decision. Reuse [151](151-b10-ordinary-selected-accounting.md) inactive R09 while dispatch is unchanged. Recheck before changing selection.
- **Special paths.** [211](211-b10-open-passive.md) has no cowl. It cannot replace R11Sky or R11Open. Preserve [63](63-b05b-open-implicit-block.md), [150](150-b10-inactive-selection-and-accounting-gap.md), manufactured nozzle endpoint and zero-request exclusions and [212](212-b10-jet-exterior.md) actual Jet. The open cowl uses an extra enclosure block. The actual Jet uses a separate nonlinear pump law and certified extended backtracking. DynamicGuardedSolve.RunImmediate rejects extra cells and that backtracking. A dispatcher change alone cannot qualify either. Sky and zero-rate nozzle exclusions still require explicit checks even at zero requested rate.
- **Shared obligations.** Preserve A support, matched source/flow and transient gates. Identify excluded whole-map combinations before mutation, with no alternate solver after mutation. [126](126-production-admission-recovery-contract.md) recovery, regression-code separation and resource budgets remain ahead of any activation. Solver work, allocation and game-time cadence remain separate issues. Do not spend the Phase 4 budget here.

## Owner alternatives

1. **Passive first.** Restrict the initial target to verified passive and stopped-fan cases. Lowest implementation cost, but powering a fan could move an otherwise supported map out of scope. Historical powered results would remain comparison evidence only.
2. **Recommended ordinary powered domain.** Include conventional powered fan, door and grille changes in the integration target. Keep special boundaries excluded from this first target with explicit rejection tests. Verify the three missing powered live paths before granting any credit. Do not generalize fan count, speed, closed ports or graph changes beyond the evidence.
3. **Include special boundaries now.** Cover mixed maps with sky/open cowls and nozzle/Jet interactions in this same candidate before limiting the domain. This requires an extended-block and nonlinear update design, additional rollback and transport verification and review of the Jet flags. It avoids a narrower first target at substantially higher integration cost.

For option 2 use the original B v4 preparation from 191. Check exact requests and preflight negatives first. At most three isolated Immediate launches, one per R05–07 at 100% fan, 200/200 Pa, events after 10 and 30, 40 cycles each. Budget 840 guarded sweeps and 4320 Krylov steps total, about 3–6 minutes from 191. Keep strict 2000 Pa / 40 Q working and 4 Q Record, no new floor permission. Verify fresh supports, closed-port identity, selected references, actual Record through synchronized flow and original trajectory screens. Stop on a shared safety failure. No R08 repeat. No choice alone closes Phase B.

## Reproduction

Source 5e00e2c plus this tests-only change, SDK 10.0.404. Managed build clean. Original 207 nominal frozen comparisons still pass. RuntimeRegression ran 1045 tests with two skips. No new Native run here. The scripts identify raw inputs, per-solve hashes and archive pins.

~~~powershell
$d = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
$a = (Get-Item ~/Downloads/AO-phase35-b07b-0005-*.zip).FullName
dotnet build Tests/B10NoCoarseSchedule -c Release
python -B Tests/RuntimeRegression/audit_b10_nominal_regional.py $a
python -B Tests/RuntimeRegression/audit_b10_nominal_controls.py (Get-Item "$d/20261213_173916*").FullName $a
python -B Tests/RuntimeRegression/audit_b10_powered.py $d
~~~
