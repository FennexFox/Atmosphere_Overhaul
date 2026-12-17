# Duct oscillation and playability review

**2026-12-13 · RW1.7 · reviewed at `d6600b2` against upstream `ecb798d`**

**Put the original failure and the cost of preventing it back in the same decision.**
The investigation found a reproducible failure and several ways to suppress it in controlled runs. The [default game](../../../1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.CoupledDucts.cs) still takes the affected path. No build has demonstrated a safe, responsive fix on representative complex colonies.

**Management assessment.** Diagnosis and failure containment are well managed. Delivery is substantially off course. The sequence from missed launches to a global tick hold, event batching and partial saves made a proposed scheduling strategy the main project before a playable repair had been selected. The offline work exposed real risks. Its results let us stop that expansion now.

The [handoff](01-progress-and-handoff.md) sets priorities. The [owner decisions](03-decisions-and-backlog.md#owner-decisions) and [matrix](02-regression-matrix.md) still govern permission and acceptance. This review changes work order within B. It grants no new trial, supported domain, release or waiver.

**Later outcome.** [351](phase-b-dynamic-topology/351-b10-normal-candidate.md)
reports the bounded Normal pair that followed this dated diagnosis.
Use the [current disposition](01-progress-and-handoff.md) for scope and
remaining limits.

## What the player experiences

The [original report](../phase2-native-duct-pressure/03-experiment-history.md#problem-and-reference-experiments) describes violent reversals, damage and cooling even with the fan stopped. The B v4 control connects rooms to the outside through one 42-node network and four grilles. Opening an ordinary interior vent joins two rooms across a narrow connection. The duct graph stays fixed. This isolates a real failure mode on a 250 × 250 map. Map dimensions alone say little about network complexity.

I rechecked the [same-build VentCycle pair](phase-b-dynamic-topology/196-b10-matched-vent-cost.md#receipts). The fan stayed off, the vent opened for solves 11–30 and closed again for 31–40.

| Observed during the open interval | Legacy | Immediate GMRES |
| --- | ---: | ---: |
| B grille sign changes across 19 adjacent samples | 14 | 0 |
| Peak absolute B grille flow, standard m³/s | 27.100 | 0.574 |
| Peak absolute regional gauge pressure, Pa | 2,903.81 | 126.70 |
| Lowest regional temperature, °C | 13.32 | 19.40 |
| Peak sampled room wind, m/s | 3.166 | 0.146 |

The Legacy sequence included +25.90 then −21.45 m³/s and later +27.10 then −13.97. The synchronized flow is observable in game state. Actual species delivery and wall damage need their own evidence. The 40 cycles took 276 and 730 game ticks respectively. This is a comparison by event order. Unequal forcing histories prevent a same-time thermal verdict. A decaying reversal after a change can be legitimate. All three [controlled R01 histories](phase-b-dynamic-topology/187-b10-immediate-r01-native.md) reversed sign repeatedly yet ended with last-five peak pressure differences below 0.29% of the first terminal magnitude. This observation defines no new tolerance.

## Why correcting the flow record alone is unsafe

The [aggregate solve](../../../1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Enclosures.cs) already couples duct ports. The following enclosure shift includes duct flow in its residual but divides by atmospheric weight alone. [DuctsCoarseEnclosures](../../../1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Ducts.cs) records the earlier state. Applying the shift refreshes working flow, while [FinishStep](../../../1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs) uses the recorded flow and port pressures. The two errors interact.

In the [stopped-fan controls](phase-b-dynamic-topology/72-b06-b-vent-controls.md#0008-result-review), enclosure-stage amplification occurred in **117/120** open corrections and **0/120** closed. Comparing the entire correction to its input gives 74/120 and 0/120. These counts answer different questions. At the first material open event, solve 2 sweep 8, the projected residual norm rose from 0.00879 to 0.12389.

Holding each Legacy aggregate result fixed, I replayed three choices for the second shift. Entries below are flows evaluated at the resulting stored port pressures in standard m³/s.

| Frozen diagnostic | Legacy shift | Omit second shift | Solve coupled enclosure system |
| --- | ---: | ---: | ---: |
| Open, B port, solve 2 sweep 8 | −1.040 | +0.007 | −0.066 |
| Open, B port, solve 19 sweep 24 | −160.665 | +17.552 | +1.455 |
| Open, largest magnitude over 120 corrections and all ports | 160.665 | 27.870 | 11.050 |

At solve 19 the actual recorded and synchronized B flow was **+17.552**. Re-recording the unchanged final pressure would give **−160.665** on that input. Simply dropping the shift also leaves large excursions. The coupled alternative changes the local result substantially, yet it inherits Legacy's incoming state at every sample. No alternative here advanced a trajectory, checked every cell, applied transport or established the only cause of instability.

## Which assumptions survived review

| Assumption | Disposition and consequence |
| --- | --- |
| A smaller residual or calmer graph is enough | Reject. [74](phase-b-dynamic-topology/74-b06-b-vent-aggregate.md) found 119.67 Pa local error at opening despite cancellation in the room sum. Resolving the two rooms and vent separately reduced it to 0.0111 Pa. Keep independent cell, regional, flow and actual-store checks. |
| A port fix covers every map | Reject. With no eligible coarse support, [155](phase-b-dynamic-topology/155-b10-independent-dispatch-checkpoint.md) attributed about 0.918 standard m³/s of flow error to nonport rows. [162](phase-b-dynamic-topology/162-b10-staged-native-checkpoint.md) failed late despite passing the first solve. A second enclosure shift cannot act where there is no such support. |
| Return to the early fast solver or use Legacy as truth | Reject. [213](phase-b-dynamic-topology/213-b10-integrated-scope.md) found a 284 Pa unrelated-room difference despite close duct flow. Preserve unducted regions and unchanged inactive dispatch. Keep the pressure law, actual coefficient changes, exact final recording and selected source/transport checks. Separate inherited thermal limits from regressions. |
| The best qualified numerical method must be the shipping method | Reconsider after a cost comparison. Immediate 36/7 has the broadest evidence and remains the sole approved candidate. [Shorter schedules](phase-b-dynamic-topology/223-b10-work-budget.md) failed existing controls. Its [build](../../../1.7/Source/AtmosphereOverhaul.csproj) still links a test kernel and its [dispatch](../../../1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Compressible.cs) requires regression state. |
| Cost can wait until after correctness | Keep Phase 4 optimization gated. Check feasibility alongside B because completion time changes [thermal forcing and response](phase-b-dynamic-topology/203-b10-vent-clocks.md). No assumption that guard removal, fewer iterations or a different interval is safe. |
| A global tick hold and a new save protocol are prerequisites | Conditional. They follow from a proposed overload strategy. Keep original-cell gas liabilities, reset accounting and save safety. Resume partial-interval design only if the chosen execution path owns such state or a separate defect requires it. |

The [default interval](../../../1.6/Source/AtmosphereOverhaul/AtmosphereOverhaulSettings.cs) is six ticks. The [XML](../../../1.7/Defs/AtmosphereTuning.xml) value 30 is the [scaling base](../../../1.6/Source/AtmosphereOverhaul/Simulation/AtmosphereTuningManager.cs). At 60 TPS, six ticks give about 100 ms for a whole update. In the VentCycle pair the worker solve alone took 4.09 vs 232.42 ms median. The later [structural trial](phase-b-dynamic-topology/224-b10-structural-trial.md) used a different FanRamp workload, starting at six and continuing at twelve. Its timing arm averaged 185.35 ms through synchronization across 38 ordinary samples. It showed **59.35 TPS but 474 nominal ticks for 570 source ticks**, with seven late launches in 39 gaps. Legacy also slipped, at 474/486. Cold twelve [failed entry](phase-b-dynamic-topology/220-b10-full-map-capacity.md). [Waiting estimates](phase-b-dynamic-topology/225-b10-deadline-feasibility.md) depend on unproven safe overlap. None measures sustained play or frame tails.

## Work order after challenge

1. **Recommended owner decision.** Allow one detached comparison of a narrow repair against the approved reference. Keep the native aggregate resolution and packed sweep semantics where valid. Recompute the residual on the stored aggregate result, include the duct response in the remaining enclosure correction and publish exact flow once at the accepted pressure. Avoid duplicate corrections. Keep the [refined SOR24](phase-b-dynamic-topology/74-b06-b-vent-aggregate.md) control and Immediate (36 GMRES steps and seven guarded sweeps). This tests whether a smaller change can keep the accuracy at materially lower whole-path cost. It does not replace decision 0052.
2. **Bound the comparison.** No game launches. Reuse the two 74 histories, solves 1/10/11/30/31/40. The twelve selected records contain all 62,500 entries of `pn`, fixed ω of 1.65 and one operator epoch per solve. First reproduce the control on its own frozen rows and verify support, guard and flow identity. Advance successive sweeps and corrections from each captured start without resetting to Legacy at each correction. This tests individual solves. It cannot establish adaptive relaxation, changing coefficients or continuity across game cycles.

   Preserve the [original limits](phase-b-dynamic-topology/73-b06-b-vent-affine.md) and refined partition, working and Record checks. Compare cell, regional and flow errors to independent references. Use matched inputs for timing, include guards and allocations, and distinguish measured kernel time from estimated setup, transport and collection cost. [Guarded SOR24](phase-b-dynamic-topology/177-b10-managed-cost.md) already cost 84–96 ms detached on another input. Stop at a failed control, unsupported reconstruction, material regression or no credible margin inside the six-tick Normal example. Leave inconclusive estimates open. No parameter search.

3. **Challenge any survivor.** Check R10 unrelated regions, R09 inactive dispatch, R01, stiff R14-C, changing Choke, powered edits and the no-coarse failure inputs before proposing wider use. Disqualify a general solution if it leaves a required failure untouched. If only a narrow repair survives, present that limit and the cost of broader coverage for explicit review. No implicit domain cut, solver switch or recovery claim. If it fails, retain Immediate and require a quantified route to lower whole-step cost or an explicit gameplay trade-off before more scheduling work.
4. **Prove playability on one build before scaling evidence.** Under [0099](03-decisions-and-backlog.md#b10-0099-owner-delegation--2026-12-13), verify the target symptom on B v4 with actual elapsed-tick commands, then an independent complex layout with branches, multiple connected rooms, nonducted rooms and ordinary powered edits. Keep the historical AO_Test save excluded. Include idle, opening, sustained forcing, shutdown and recovery. Test unaffected saves, pause, reload and edit boundaries, actual damage, temperature and accepted gas alongside sign and magnitude histories. Compare direct numerical references under fixed inputs and player-visible response under ordinary clocks separately. Measure update age, covered time, sustained Normal TPS, P95 frame time, stalls and memory against [provisional goals](phase-b-dynamic-topology/199-b10-speed-goals.md). [0231](03-decisions-and-backlog.md#b10-0231-owner-decision--2026-12-14) assigns accelerated performance to Phase 4. Under [0263](03-decisions-and-backlog.md#b10-0263-owner-decision--2026-12-14), require cadence and player response to recover without persistent lag, material input loss or duplicated delivery. Report elapsed coverage without requiring exact replay of every interval. Preserve prior backlog across reporting windows. Further delay reduction then belongs in Phase 4. Faster-speed support policy stays open. A short fixture pass cannot close this step.

**Review outcome.** Continuing straight to overload handling would leave the six-tick cost unresolved. A Record-only edit exposes the amplified pressure response. Restoring the early coupled path loses unrelated-room accuracy. A second review narrowed the comparison to retain aggregate resolution and expose known failures before wider use. The remaining uncertainty is whether the smaller repair can sustain accuracy at lower cost.

**Work discipline.** Across 157 commits since the upstream base, 68,135 of 85,908 added lines are in tests and development documents. These counts measure the size of a review. They cannot estimate effort or waste. Keep one active decision in the handoff. Budget evidence by which decision it can change. Limit an eventual upstream diff to the runtime fix, its safety boundaries and maintainable regressions. Separate temporary probes before admission. Retain the [B and D obligations](02-regression-matrix.md), Legacy default, pre-mutation rejection, failure containment and independent release review.

## Archived comparison inputs

The proposed comparison uses the two [B06-0010 histories](phase-b-dynamic-topology/74-b06-b-vent-aggregate.md#0010-reviewed-result).
The Legacy matrices from 72 isolate one shift. They cannot supply the full
solve inputs. The synchronized samples from 196 describe the symptom and
cadence. Their timings do not transfer to a new implementation.

**Read-only control check.** Run from the repository root with Python,
NumPy and SciPy if the controls need verification. The raw run directories
are external to Git. Use the local evidence root below or set `$runs` to
the directory containing the original run folders from the verified
archive identified in 74. Missing inputs mean the comparison is blocked
on evidence. Do not substitute other runs or launch the game to fill a gap.

~~~powershell
$runs = Join-Path $env:LOCALAPPDATA 'AO-DuctDiagnostics/isolated-regression'
$controls = [ordered]@{
    OpenAggregate  = '20261209_112431_300_3608d8c1da8946f6b25776f9b9bedada'
    CycleAggregate = '20261209_112534_560_d3ec7e14d9b94ab6bb75561aa465698f'
}
foreach ($arm in $controls.Keys) {
    $root = Join-Path $runs $controls[$arm]
    $launch = Get-Content -LiteralPath (Join-Path $root 'launcher.json') -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json
    if ($launch.assemblyMvid -ne '442012ce-1594-41da-aa40-c9eabe054225' -or
        $launch.assemblySha256 -ne 'D4967738172920ECA5AC199FDE6097F5CE9BF9768AFF8A7F172226083B7C9CD9') {
        throw "Unexpected control build for $arm"
    }
    $json = python -B Tests/RuntimeRegression/inspect_b06_vent_candidate.py $root $arm
    if ($LASTEXITCODE -ne 0) { throw "Inspector failed for $arm" }
    $report = ($json -join [Environment]::NewLine) | ConvertFrom-Json -ErrorAction Stop
    if ($report.allScreensPass -ne $true -or $report.recordedAndQueued -ne 40 -or
        ($report.references.solve -join ',') -ne '1,10,11,30,31,40') {
        throw "Unexpected control result for $arm"
    }
    $report | Select-Object arm, cycles, recordedAndQueued, allScreensPass
}
~~~

Each arm should have 40 completed cycles and six selected references.
The [inspector](../../../Tests/RuntimeRegression/inspect_b06_vent_candidate.py)
checks the pinned B v4 save, topology, refined groups, references and
flow joins. Full fields exist only in the selected
`result/b06-vent-record-NNNN.json` files. Use their own `pn`, `omega`,
coefficients, `packedY`, `f0` and `coarseGroups`. Keep terminal pressure and
recorded flow as control outputs. Passing these checks validates the
archives only. See the [live decision](01-progress-and-handoff.md#current-decision)
before starting any new work.

**First uncertainty after approval.** Can the archived starts reproduce
the refined SOR24 result and all required guard inputs? The
[powered replay](../../../Tests/RuntimeRegression/audit_b10_powered.py)
shows how to unpack the port response. The source-linked
[GridReplay](../../../Tests/B10NoCoarseSchedule/GridReplay.cs)
(`--grid-replay`) compares `RunAffine` terminal pressure and flow with
the archive before `RunImmediate`. Its existing comparison selectors are
for B04 and R10. No same-start B06 adapter has been verified. Preserve
the actual B06 partition and input identity. Stop on a missing guard
input or mismatched control. Do not relabel a B06 record as B04.

Apply the [B06 reference limits](phase-b-dynamic-topology/73-b06-b-vent-affine.md)
and both original and refined projected checks to the frozen solves.
The archive's wind, temperature and recovery observations belong to its
original history. Twelve isolated solves cannot verify those outcomes,
actual `Record` and transport, or gameplay timing for a new path.

## Reproduction notes

Documentation change and read-only evidence analysis on `feat/phase35-production-admission`. Existing generated files and the local RuntimeRegression README edit were excluded. No new build or game launch. Git counts use `git rev-list --count ecb798d..d6600b2` and `git diff --shortstat ecb798d d6600b2` with and without `-- Tests dev-docs`.

- RW1.7.5028 rev893, B v4 save SHA-256 prefix `989309E065A88DE3`. For [72](phase-b-dynamic-topology/72-b06-b-vent-controls.md), runs `20261209_104600`, `105216`, `104648` share revision `4a7f277` and DLL MVID `42f8da0b-dfd3-42b1-b64d-8b42ba4a1601`. Open Legacy matrix trace SHA-256 `78a2818f0cfc3e81f560b8f30aacdf245c9ec12f6e34211eab750344cc0ea4c0`. Validate mode, MVID, run and 40 solves with [inspect_matrix_trace](../../../Tests/RuntimeRegression/inspect_matrix_trace.py). Compare Record at solve end against synchronized flows by cycle and cell.
- Match the three projected groups one-to-one to Legacy enclosures by port membership, cell count and atmospheric weight. Let `r` be their stage residuals and `C` the trace's coupled matrix. Scatter `shiftUnits`, zero or `solve(C,r)` to the ports, zero outside. Reproduce [store order](../../../1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Enclosures.cs) with binary32 additions of the rounded aggregate then enclosure shifts to the input pressure. Evaluate `(F0 + Y p) / fPerQ`. All 240 Legacy corrections reproduced stored port values exactly and exact flows within 1e-10 Q. On open states the largest norm of the discrepancy between `r − C shift` and observed post-shift residual was 5.77e-7 solver units. Only the ports were re-stored for alternative shifts.
- Re-ran the archived inspectors for [74](phase-b-dynamic-topology/74-b06-b-vent-aggregate.md) (`112431`, `112534`), [187](phase-b-dynamic-topology/187-b10-immediate-r01-native.md), [191](phase-b-dynamic-topology/191-b10-immediate-vent.md), [196](phase-b-dynamic-topology/196-b10-matched-vent-cost.md) cost and [224](phase-b-dynamic-topology/224-b10-structural-trial.md) full and timing capacity. In 196 filter `flows.csv` to `insideB`, count adjacent products below zero within solves 11–30, and take extrema over all `trajectory.csv` regions in that interval. Other experiment results above are historical.
