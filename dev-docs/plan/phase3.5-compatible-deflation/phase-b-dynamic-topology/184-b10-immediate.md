# B10-0052 · Immediate GMRES

2026-12-13, base f69d4fb and this source diff. Existing generated changes and the RuntimeRegression README edit excluded. [Owner decision](../03-decisions-and-backlog.md#owner-decisions) replaces only the Predictor schedule. See [176](176-b10-feedback-branches.md) and [178](178-b10-branch-effects.md). A local jet triggered by the initial SOR4 transient could be a numerical artifact. Neither stationary branch establishes physical truth. Phase D owns that question. No change to Choke, eligibility, physics, or production selection.

## Affected checks

Immediate applies 6/6/6/6/6/3/3 Krylov steps from the first window, with one guarded sweep per window. Six coefficient updates follow sweeps 1 through 6. Eligible coarse actions follow 2, 4 and 7. Keep 24 reference slots. [181](181-b10-predictor-integration.md) through [183](183-b10-native-predictor.md) remain historical at f69d4fb. Only offline comparison code retains Predictor.

Release AffinePortLayout and B10NoCoarseSchedule --changed-epoch passed. The six pinned 0044 managed comparisons (audit_b10_general_convergence.compare with managed=True) matched the distributed reference. For 0009 use the [178](178-b10-branch-effects.md) environment with audit_b10_changed_epoch.py ARCHIVE OUTPUT --immediate-pair PAIR --engine DLL GAME --effects. The compiled engine and independent binary32 replay agree on each update, including a disposable seventh probe. Compare seven guarded pressure and flow outputs and coarse decisions with the independent schedule. The fixed archived coefficient replay also verifies fault rejection.

| 0009 start | Factor builds | Stale rejections in control | Terminal RMS / max Pa | Final probe change | Local jet m/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original | 1 | 0 | .001727 / .04855 | 0 | absent |
| First archived post-Choke checkpoint | 7 | 6 | .01260 / .37423 | .002557 | 82.27 |

The inherited expectation of six changes failed on the cold branch. It correctly retains one factor. The second control restores the archived pressure, flow and operator after the first update, reproducing it with the compiled law. Only Immediate pressures drive all subsequent changes. Each control passed the original projection screens with 50 full products, 43 grid solves, 86 projection products and no coarse skips. This is detached dynamic evidence. A live changing map remains open.

## Isolated Native receipts

RW1.7 1.7.5028 rev893, Release B10ImmediateIntegration=true, DLL SHA256 8c0efc0ee36375c53bb4875e27f52c9cc32008c845a39ea04172cc700a48d0e3. Use the [183](183-b10-native-predictor.md) fixture and launcher arguments replacing the retired switch with -B10ImmediateGmres. Under %LOCALAPPDATA%/AO-DuctDiagnostics/isolated-regression the 20261213 runs are identified by prefix below. Startup dominates the roughly one-minute launches. No solve-only time or memory claim.

- 070426_586, 40 cycles. PASS_BOUNDED_NO_COARSE via inspect_b10_no_coarse.py. 40 factor builds, 1440 Krylov steps, 2000 full products, 1720 grid solves, zero projection products, 280 sweeps. Max pressure errors at solves 1/20/40 were 4.38796/.49516/.07644 Pa and flow errors .00007361/.00023746/.00000209 Q. Recorded and observed flows matched. All collections drained.
- 070522_957 and 070629_908, -B10ImmediateFault AfterUpdate and AfterRecord. Both stopped on the first cycle. inspect_b10_immediate_fault.py verified the original worker exception, distinct Record flags, restored checkpoints, abandoned lease and receipt, no pending gas, zero completed steps and blocked save entry and reentry. The first hidden client required a separate normal window close after validation. These are solve-local restoration and quarantine only. No retry, whole-cycle rollback or recovery claim.

Physical quality remains HOLD. Accepted content requires separate observations.
