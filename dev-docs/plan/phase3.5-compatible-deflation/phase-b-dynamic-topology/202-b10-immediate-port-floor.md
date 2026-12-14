# B10-0072 — Immediate Normal VentCycle port store

The owner approved a bounded application of the [FanLong unchanged-store rule](90-b08-paced-fanlong-admission.md) to [201](201-b10-completed-mist.md). The original 0071 Normal quarantine remains a failed control. No change to energy sign, row tolerance, physical screens, Q, default solver or live recovery.

## Guard and ownership

Only an explicit -B10PortFloor request on the Normal C1 stopped-fan B v4 VentCycle probe sets the new Immediate trace option. Require the ordinary closed passive working seed, 250×250 grid, compact cells 2346/2355/4846/7346, one connected component, open ports and existing 2000 Pa / 40 Q working limits. Retain 4 Q Record. Split, detached, open-boundary and extended-block paths receive no new authority.

The existing GuardedPortBlock kernel checks the trial envelope and requires every singleton row's pre/trial residual to fit that row's binary32 storage floor. Only then can it retain the entire previous port block, with exactly zero stored change. Immediate checks the retained values and energy before Record. The seven-bit mask records discarded proposals by window, low bit first. Later coarse corrections still have their own guards. No retry of any cycle.

## Source-linked verification

Run dotnet run --project Tests/AffinePortLayout -c Release. ImmediateStoreWitness.cs reconstructs the generation 35 window 4 sweep from the pinned 0071 failure CSV. The 250×32 synthetic stencil uses stationary neighbor rows and a single Jacobi smoothing pass to reproduce the post-smoothing block operands. The test checks the full port rows, neighbors, pre/trial stores and energy interval against the Native witness. Its scales are representative. It does not reconstruct the complete SOR, GMRES or map history.

Strict mode reproduced the positive interval [1.0660524800883186e−19, 1.0660806559289203e−19]. The enabled kernel discarded that proposal, retained pressure and flow exactly, and left the caller untouched. Material mixed-scale residual rejection passed. The admission predicate accepted the 250×250 descriptor and rejected a split component, closed port, changed cell and detached seed.

## One fresh Native load

Source 0b9b504 plus this change. RW1.7.5028 rev893, Release B10ImmediateIntegration=true, MVID baf623d7-a246-492b-b5e1-e9bd5235c18f, DLL SHA-256 3C718E0397B5459C0EB6E3095C36934077FBAC319E21CD52A153BA0E9F9C508C. Default Release also built. RuntimeRegression ran 1,024 tests with two skips and no failures.

One isolated 1–2 minute launch budgeted with [201](201-b10-completed-mist.md) Normal C1 arguments plus -B10PortFloor, zero warmup, 40 cycles. Root 20261213_164703_199_ffc9d484f27f45daa2f7cc03054e7545. Use inspect_b10_speed.load_arm(Path(root)) to verify the single receipt. No cross-build pairing.

- Completed 40 synchronizations, 1,440 GMRES steps, 280 guarded sweeps, 40 factor builds, 2,000 full products, 1,720 grid solves and 3,440 projection products. All 160 exact, Record and synchronized port flows agreed. Queue drained with no pending gas.
- **No Native port discard occurred.** All 40 masks were zero. Eleven independent coarse skips occurred. The original failure was clock-sensitive and the fresh trajectory differed. The managed replay demonstrates the discard. This launch establishes opt-in execution and ordinary completion only. No rerun to seek a hit.
- 60.06 TPS, 3.46 Hz, median 17 ticks between synchronizations. Eleven mist checks, no mist lock wait, median/max view age 8/16 ticks. B06 screen PASS with 232.41 Pa peak absolute gauge, 0.1354 m/s maximum wind, 19.257–21.145 °C and 1.492 Q maximum absolute flow. No new sparse-reference or broader physical claim.

Keep this opt-in limited to the tested scope. Preserve the Fast and Superfast physical failures. Resume game-time consistency analysis using the captured launch and synchronization clocks.
