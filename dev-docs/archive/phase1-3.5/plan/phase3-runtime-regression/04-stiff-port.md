# R14-C — Isolated passive duct impedance probe

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

R14-A/B runtime evidence: B v4, MVID e00e3240-4a44-4799-b1f8-c61640bbfeea,
40 solves each for Legacy and CoupledCoarse, fan 0 and 100 percent. All
160 solves used Jacobi with 23 sweeps and each trace contained corrections
at 8, 16, 23; 240 coupled corrections accepted. Maximum measured port
stiffness 0.0445005 (fan off), 0.0434956 (fan on). This is not a stiff-port
stress test. Preserve observed bathroom pressure drift separately for Phase 3.5.

R14-C uses a manufactured passive network, not a realistic duct material or
normal gameplay setting. Scale the grille and chain resistance and inertia
by 1/divisor BEFORE native assembly, throttle prediction, factorisation,
Y/F0 generation and recording. Do not independently multiply Y or F0.
The normal factorisation, choke caps, room resistance prediction, final
recording, and transport remain in place. The real stiffness may therefore
not scale exactly with the divisor. The knob is instance-local to a verified
isolated prepared replay, reset on fixture cleanup, not scribed; ordinary
networks have divisor 1. No sky, active fan, nozzle or topology change is
intended. The actual divisor is recorded in each matrix correction.

Use a prepared B v4 root (or B2 v2), both pressure seeds 1 Pa, stopped fan,
23 Jacobi sweeps, one measured cycle only. Start with divisor 1, then 64,
128, 256, 512, 1024 only if lower probes do not produce unsafe response. Run both
solvers from the same prepared save at each level. Inspect each pair before
escalation. Stop on an abort, nonfinite evidence or large pressure/flow/wind;
never use a normal save. The existing guards are post-cycle, not an absolute
within-solve safety bound. A failed run is evidence, not a pass. Keep partial
logs. Do not increase iteration budget or relax acceptance gates to hide a
failure. A divisor is NOT a target kappa. Measured Y_ii/d > 9 tests the
scalar Jacobi counterexample regime only, not unconditional full-map
stability or instability. Report actual stiffness and physical response;
the above-9 regime remains NOT RUN if stopped earlier. A reproducible
stability failure at lower stiffness is sufficient to reject unconditional
stability and close this investigation increment as FAIL, not PASS. Longer
windows require separate review. No production numerical algorithm change intended.

```powershell
$since = Get-Date
$divisor = 1 # historical procedure; escalation stopped at 128
foreach ($solver in @('Legacy','CoupledCoarse')) {
    .\Tests\RuntimeRegression\RunRegression.ps1 -FixtureBase $fixtureB -Solver $solver -FanSchedule '0:0' -JacobiSweeps 23 -StiffnessDivisor $divisor -DuctPressurePa 1 -LobePressureDifferencePa 1 -MatrixTrace -Measure 1 -CloseOnCompletion
}
.\Tests\RuntimeRegression\ExportRegression.ps1 -Solver All -Since ($since.ToString('s')) -AllRuns
```

R13 remains separate. TemporalPatchDomain uses its own pressure projection,
not a second LocalAtmosphereEngine. Do not weaken temporal guards here.

## Runtime closure — 2026-12-06

Matched one-cycle B v4 probes, 23 Jacobi sweeps, fan 0%, seeds 1 Pa,
base revision `0e926acf151ab4868d0208ded32b5821bd9d1b7d` (staged changes),
assembly MVID `e920af24-feaa-4c77-bb44-acd51349382f`,
assembly SHA256 `563876A288237B0377579B83E6A0B24A404F993A41D84CC39243D68B1B2F2329`,
base save SHA256 `989309E065A88DE36D89A9541A23462A1734E7A93EC55BCCB15A4DA510A037DD`.
RimWorld 1.7.5028 rev893; Profile Off, no warmup, interval 6 ticks.
Archives: `ao-regression-All-20261206-153928-633.zip` (1,64) and
`ao-regression-All-20261206-154356-648.zip` (128). All 138 listed files
match size and SHA256; all six probes complete with no trace errors.
Independent stiffness checks pass; launcher validator exit codes not recorded.

| Divisor | max Y_ii/d | max eigenvalue of D^-1/2 Y D^-1/2 | peak pre-correction exact flow L/C (std m3/s) | final recorded flow L/C (std m3/s) |
|---|---:|---:|---:|---:|
| 1 | 0.0445005 | 0.0583575 | 0.15135 / 0.15197 | 0.01069 / 0.01062 |
| 64 | 2.848033 | 3.734880 | 3.56494 / 9.79280 | 0.00930 / 0.00459 |
| 128 | 5.696066 | 7.469760 | 4.58137 / 5476.72624 | 0.00266 / 0.90171 |

At divisor 128, Legacy pre-correction peak exact flow at sweeps 8/16/23
is 4.58137 / 1.91778 / 0.83427; coupled is 248.96065 / 1240.06292 /
5476.72624. Coupled post-correction peaks 0.05496 / 0.29016 / 0.90171.
All three corrections accepted, final projected residual L2 4.88348e-7,
final recording gap zero, but final group cell RMS residuals 11.28536,
10.36258, 42.83779. Maximum final regional wind 32.95665 m/s vs Legacy
0.03160 m/s; max absolute gauge pressure including cycle zero 381.13440
Pa vs Legacy 1.79222 Pa. B mean gauge pressure -245.43518 Pa from -0.5 Pa.
Peak exact flow is a frozen affine evaluation, not actual transported flow;
only three correction boundaries are sampled. The normalized port matrix
is symmetric in these traces, not the full iteration operator.

Verdict: R14-A/B PASS for tested B v4 23-sweep runs; R14-C numerical
stability FAIL at divisor 128 despite evidence consistency. Divisor 64
shows adverse pre-correction growth but does not alone establish divergence.
No claim of asymptotic divergence or physical mass/energy conservation.
Stop higher live probes: the final wind guard did not abort the 128 case,
and there is no intra-sweep bound. Scalar kappa > 9 case, B2 and longer
windows remain NOT RUN. Do not weaken gates or change the reference solver
to conceal this result. Phase 3.5 should compare local implicit coupling and
adaptive relaxation, with per-sweep residual/flow guards, full local residuals
and matched reference runs; keep original baseline. Investigate broader
operator stability rather than treating 9 as a universal threshold.
