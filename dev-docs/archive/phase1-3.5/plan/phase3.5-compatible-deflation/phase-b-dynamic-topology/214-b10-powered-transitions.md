# B10-0085 — Powered door and grille transitions

**Execution HOLD at R06.** The owner chose the ordinary powered target in [213](213-b10-integrated-scope.md). R05 completed. R06 stopped before Record at solve 19. The same guarded compact block handles R07, so the shared safety stop applies. No R07 launch, in-place retry, fallback or new floor permission.

## Native results

The exact B v4 requests use one connected 42-node graph, four floor grilles, 100% fan command, closed vent and 200/200 Pa. Command and actual spin, head and watts were checked separately. Use the existing ordinary omega map, without imposing the historical fixed SOR control. The 2000 Pa / 40 Q working and 4 Q Record limits remain strict. Keep the 500 Pa screen visible separately from the [source envelope](57-b04d-native-sor-review-and-joint-basis.md).

| Check | R05 exterior door | R06 inside A grille |
| --- | ---: | ---: |
| Synchronized solves | 40/40 | 18/40 |
| Independent references | 1, 10, 11, 30, 31, 40 | 1, 10, 11 |
| Max pressure error Pa | 0.003821 or less | 0.000039 or less |
| Max flow error Q | 0.000059 or less | 0.0000006 or less |
| Peak frame Pa / Q | 533.021805 / 1.864596 | 329.755508 / 1.275578 |
| Peak synchronized Q | 1.864594 | 1.274838 |
| Grille Record → Finish payload → sync joins | 160 | 72 |
| Median measured solve ms | 232.40 | 233.42 |
| Factors / Krylov steps / guarded sweeps | 40 / 1440 / 280 | 18 / 648 / 126 |
| Full products / grid solves / projections | 2000 / 1720 / 3440 | 900 / 774 / 1548 |

All reported references and projected groups passed. Each completed solve used a fresh preparation and stayed at epoch one. Registry and graph admitted the fan path. The queue witness reads the cloned payload before publication and the synchronized flows match it exactly. No species-mass claim. The R06 totals omit the failed partial solve. No new memory measurement. Reference work is separate from the timed solves.

- **R05.** The door opened at 11, removing the 35-cell room from the duct basis, and reclosed at 31, restoring it. All four grilles stayed open. Regional wind peaked at 0.41973 m/s, temperature ranged from 16.21048 to 21.16066 °C. Only the unported bathroom breached 500 Pa, cycles 36–40, minimum −533.02161 Pa. Retain physical HOLD. All other regions stayed within 280.814 Pa absolute.
- **R06.** The inside A grille closed at 11. Its intercept, packed row and column were zero at 11. All eight completed closed cycles had zero flow there. All three duct supports remained. Two coarse skips on the completed prefix are independent of the later strict port rejection. Reopening and reconvergence remain unverified.
- **Special exclusions.** The powered launcher rejected sky, open cowl, Jet, zero nozzle, floor opt-in and changed schedules. Managed preflight rejects mixed fan/cowl and fan/air-mover graphs even with closed grilles. Immediate rejects extended cells and certified extended backtracking before callbacks or writes. The ordinary control completes. These checks do not establish general gameplay preflight or recovery.

## Rejection and counterfactual

R06 at launch tick 390 failed on generation 19, window 5, sweep 1, epoch 1. The worker settled and the ordinary cycle was quarantined at tick 402 with 18 observed completions, no pending gas, blocked reentry and save entry. The launcher reported a direct trace completion mismatch. The actual worker exception was uncertified stored block energy.

The exact binary operands in b10-port-block-rejected-0019.csv yield positive energy **2.7422293422264186e−18** inside the recorded positive interval. Only the exterior port 2355 changed, by +9.313225746e−10 solver units (two binary32 spacings). This is a real uphill proposal. The maximum pre/trial residuals relative to the existing per-row storage floors were 5.307%, 3.568% and 3.212% on 2346, 2355 and 7346 respectively.

ImmediateStoreWitness.cs reproduces the strict interval with the actual 12 Pa/unit and 0.101325 F/Q conversions on synthetic stationary neighbours. The existing kernel-only discard retains the entire pressure and flow state exactly. The live eligibility test still rejects this compact layout. This establishes a possible local no-op, without demonstrating the rest of solve 19, future cycles or recovery.

## Sealed-room attribution

The [R08 balance](193-b10-immediate-r08-energy.md) was applied to the actual bathroom group by membership, including changed indices during R05. At 40 the R05 mean changed −6.62433 Pa. RHS supplied −6.50094 Pa, diagonal rounding −0.12338 Pa, and projected residual contributed less than 0.000017 Pa. The first crossing has no thermal split.

After the R05 flag, R06 added five stage observations at the 15 bathroom cells. Across 18 completed cycles (372 source ticks), the mean fell 229.747984 Pa. The thermal expansion input contributed −234.731331 Pa, wall source +5.924234 Pa, and net velocity divergence below 0.000001 Pa. The observed RHS was −228.807096 Pa in aggregate pressure units. Applying the same closed stencil between the three sampled matrices estimates −0.941115 Pa of diagonal rounding, leaving +0.000227 Pa unassigned. The inspector checks every thermal addition and RHS expression, stored pressure continuity and agreement at the three selected matrices. Solve 19 has no post-projection observation and is excluded. This explains the R06 prefix only. Do not transfer its thermal split to R05 or R08.

## Owner decision needed

The current approval excludes new store retention. The first two options keep the original positive-energy rejection unless the **whole proposal is discarded** and every active row meets the existing floor both before and after the trial. Keep all other checks and the 4 Q Record cap.

- **A — restrict retention to a single closed grille.** Require the verified full four-port connected graph, one 100% fan, exactly one inactive grille with zero affine row, column, intercept and flow, and three distinct separated active cells. Verify both full and compact membership, retained flow and energy. Keep all-open states strict. This covers the observed failure while minimizing the changed surface. Recommended for the next check.
- **B — include both three and four active ports.** Apply the same structural rule across closure and reopening, including R05. This removes the eligibility change when a grille opens, but also changes previously successful all-open powered states and requires another R05 check.
- **C — preserve strict rejection.** Keep the failed layout outside the usable domain and revisit powered support or the numerical scheme. An unchanged replay cannot remove the demonstrated failure.

If A is selected, use fresh isolated R06 then R07 launches only after source-linked eligibility, material-rejection and mapping tests. At most two launches, 80 cycles, 560 sweeps and 2880 Krylov steps, about 2–4 minutes. Under B include one R05 as well, up to the original three-arm budget. Stop on shared failure. No new high-pressure, detached, split, Jet or sky permission.

## Reproduction

8a2e91e plus this change. SDK 10.0.404, RW1.7.5028 rev893 Release with B10ImmediateIntegration=true, isolated game and [191](191-b10-immediate-vent.md) preparation. The default and opt-in builds each reported five warnings and zero errors. Two launches of the approved maximum three, budget 40 cycles each at 1–2 minutes per launch. Approximate launcher-to-result file intervals 60 and 48 s respectively.

| Root under %LOCALAPPDATA%/AO-DuctDiagnostics/isolated-regression | MVID | DLL SHA-256 |
| --- | --- | --- |
| 20261213_181326_422_a021e1ec163f48efac6bf29de4bf4e83 | c0cde161-ab01-4eb9-9c3e-7a4356ebd531 | 947EB95A94A6D3B44BE1B49F3B6119FFAA2510B544FC17DCFC9BDFB97BFA8D54 |
| 20261213_181615_453_816197688cac4a98abbed6b2d2fb6fff | 49a3d337-f129-4230-8434-333bd8d294fe | 048B91937CA34724A4F8C8BA2641983EF5F75B24670ADB59A13A3D72081C5540 |

The second build adds the bathroom observer and launch clock, so these are independent ordinary histories. Both used RunRegression.ps1 -FixtureBase $base -Fixture B -Solver RhsOnly -B10ImmediateGmres -B10CycleFault OrdinaryDirectFan -Measure 40 -FanSchedule '0:100' -VentSchedule '0:0' -DuctSchedule '0:1' -GrillePort insideA -GameDir $game -BuildManifest $manifest -TimeoutSeconds 180 -CloseOnCompletion. R05 added -DoorSchedule '0:0,10:1,30:0' -GrilleSchedule '0:1'. R06 added -DoorSchedule '0:0' -GrilleSchedule '0:1,10:0,30:1'. These are historical commands.

~~~powershell
$d = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
foreach ($case in @(@('R05','181326'),@('R06','181615'))) {
    $root = (Get-Item "$d/20261213_$($case[1])*").FullName
    python -B Tests/RuntimeRegression/inspect_b10_immediate_powered.py $root $case[0] --output "$env:TEMP/$($case[0]).json"
    python -B Tests/RuntimeRegression/audit_b10_powered_bathroom.py $root
}
python -B Tests/RuntimeRegression/audit_b10_mist_store.py "$root/result/b10-port-block-rejected-0019.csv"
dotnet run --project Tests/AffinePortLayout -c Release
dotnet run --project Tests/RuntimeRegression -c Release
~~~

Both managed suites passed. Python RuntimeRegression discovery ran 1052 tests with two skips and no failures.
