# B10-0077 — Nominal R10 frozen regional comparison

**Pass for three represented operators.** The C-v1 nominal 200/200 Pa paced archive from [87](87-b07b-selected-accounting.md) includes the sweep weights, aggregate membership, history terms and terminal fields. The 0025 direct terminal export lacks sweep weights. Use the complete paced inputs to check the [68](68-b06-r10-affine-candidate.md) numerical and regional limits independently of the high-seed [187](187-b10-immediate-r01-native.md) runs.

For each selected solve start at its archived pn. Require zero changes at all six archived updates and replay the source-linked SOR24 control on fixed rows. All 57,992 active rows use the represented operator. The complete stored pressure and both flow values matched the original terminal exactly on all three controls. Adding one solver unit to the archived first terminal pressure at cell 2578 caused the expected control rejection. The unmodified 0044 open-passive 20 Pa solve 1 also passed the original managed comparison with the new runner.

Check exact 35-cell duct, 163-cell independent and 297-cell A/B/corridor memberships and reconstruct the 13 aggregates from the represented topology. Keep the 2000 Pa / 20 Q working guards and compare the terminal magnitude with the 6 Q Record ceiling. The Immediate path used WorkingOnly, one factor, 36 Krylov steps, 50 full products, 43 grid solves, 86 projection products and seven guarded sweeps per input. All nine coarse trials at sweeps 2/4/7 passed the stored energy guard. No trial was discarded.

| Solve | Pressure error RMS / max Pa | Scaled residual RMS / max Pa | Flow error Q | Peak terminal Q |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 2.0523e-7 / 8.4985e-6 | 1.7142e-7 / 6.0661e-6 | 2.1416e-8 | 1.5012 |
| 20 | 1.9997e-6 / 6.3929e-5 | 8.4664e-7 / 3.3760e-5 | 3.6045e-9 | 0.074700 |
| 40 | 1.9936e-6 / 7.8758e-5 | 1.6367e-6 / 6.3831e-5 | 2.7337e-10 | 0.072141 |

Face-form residuals use the original regional arithmetic in solver units. Values per cell group are RMS / maximum absolute / signed sum. A, B and corridor use their separate limits from 68. Duct room values are diagnostic.

| Solve | Duct room | A | B | Corridor |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 4.444e-7 / 8.978e-7 / −4.138e-6 | 4.368e-7 / 1.045e-6 / −1.194e-5 | 8.145e-7 / 2.170e-6 / +2.133e-5 | 9.526e-8 / 2.239e-7 / +4.163e-7 |
| 20 | 1.900e-8 / 4.566e-8 / −1.730e-7 | 3.731e-6 / 9.721e-6 / +1.223e-4 | 3.617e-6 / 9.287e-6 / +1.215e-4 | 1.014e-6 / 1.892e-6 / +7.225e-6 |
| 40 | 1.441e-8 / 3.179e-8 / −8.702e-8 | 6.561e-6 / 1.853e-5 / +2.410e-4 | 7.676e-6 / 1.819e-5 / +2.409e-4 | 2.018e-6 / 3.565e-6 / +1.248e-5 |

Each replay resets to its own historical input. No Choke callback evolves the operator and no new flow is published. This isolates the numerical contribution under the recorded forcing. Live Immediate support construction, changes in subsequent sources, matched trajectory and accepted transport remain outside this comparison. The existing paced R10 disposition stands. Ordinary nominal Immediate is outside the regression schedule selector. No admission or physical screen changes follow.

## Reproduction

Base b6b43e2 plus the test-only change, SDK 10.0.404 Release, B10NoCoarseSchedule.Tests.dll SHA-256 EC203C6BE9AA2D3D057A39BF00A96EC782C95E5F5B04235AFDF3FD45ECF348B2. Archive SHA-256 3d1bd0359a4d242184b4c6de15326c877e653f23aa8c923e3a488994828be8c1, run 20261209_164001_617_475e4edf5d1444659c0b62a981896431. No Native launches. Allocation and timing remain covered only by the separate cost studies.

~~~powershell
dotnet build Tests/B10NoCoarseSchedule -c Release
$env:OPENBLAS_NUM_THREADS=1
python -B Tests/RuntimeRegression/audit_b10_nominal_regional.py (Get-Item "$HOME/Downloads/AO-phase35-b07b-0005-*.zip").FullName
~~~

## Next comparison

The [integrated check](172-b10-duct-mixing-and-remaining-gates.md) needs a continuous trajectory with matched clocks. PreTickV1 holds game ticks with a separate cycle fence. OrdinaryDirect bypasses that fence and Immediate requires pacing off. Simply permitting both switches leaves collection ownership ambiguous. An ordinary 200 Pa replay alone cannot supply the six-tick control.

Proposed after R01 disposition. Run one isolated C-v1 200/200 Pa Immediate arm against [87](87-b07b-selected-accounting.md). Keep one owner for Record, Finish, gas drain and collection. Limit tick holds to the test harness. Verify six-tick launches and source inputs, retain 1/20/40 references, guards, thermal and flow readbacks, compare regional trajectories and stop on clock or guard failure. Budget 40 cycles, 240 producer ticks and 280 guarded sweeps. Allow roughly one minute of Native time per arm from 87 and 187, excluding build and setup.

If matched high-pressure response is required, add 4000/200 Pa against [110](110-b09-high-pressure-checkpoint.md). That control injected smoke. Match the isolated tracer timing and check actual transfers or explicitly flag unmatched input. Combined budget is two launches, 80 cycles and 560 sweeps. Preserve existing mixed-clock results and all physical failures either way.
