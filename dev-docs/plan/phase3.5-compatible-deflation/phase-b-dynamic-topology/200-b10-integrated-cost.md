# B10-0070 — Integrated cost trial and game-time response

The owner approved one B trial under [199](199-b10-speed-goals.md). Retention requires material in-game TPS and response gains with numerical parity. Hold Q, updates, physical model, dispatch, checks, ownership and scheduler fixed. Stop after one prototype. No new threshold or production eligibility.

## Prototype and parity

Source 4b48bf2 plus this trial. The grid factor records contiguous active spans in row-major order for dot, axpy and both IC passes. Normalize directly into the next basis vector. Immediate consumes the detached published input without retaining another pair of output snapshots. Preserve independent snapshots for standalone callers and requested diagnostic captures. The single-owner epoch check validates live finite rows before comparison and clones full-grid rows only for a new lease. Signed zero still compares equal. Small metadata remains detached.

Use [197](197-b10-frozen-cost-attribution.md) on each revision with the original three pinned starts. Three warmups and nine measured pairs per seed. Median Immediate wall ms and sum of median per-thread allocation buckets in MiB (gross, not retained).

| Pa | Baseline ms | Trial ms | Baseline MiB | Trial MiB |
| ---: | ---: | ---: | ---: | ---: |
| 600 | 162.96 | 152.05 | 58.49 | 45.40 |
| 1600 | 161.24 | 154.08 | 58.49 | 45.40 |
| 4000 | 159.53 | 153.07 | 60.17 | 47.07 |

Both arms passed the sparse-reference controls and timed replays checked pressure/flow parity and input preservation. Separately compared the complete direct and preconditioned JSON objects before pressure removal in audit_b10_r01_entry.compare, excluding only ms and bytes. SHA-256 prefixes of the sorted-key JSON pair agreed across revisions (a6d3684e2dff, 2677c26c238b, 0c32719b6be3 in table order). DynamicGuardedSolve 15/15 and DynamicOperatorEpoch 6/6 passed. Replayed 0009 using [184](184-b10-immediate.md) with the trial DLL. Fixed changed-epoch comparison passed. Cold and resumed feedback passed original projection screens with 36 steps each, one and seven builds respectively, six stale transitions on resumed input.

## Six Native replays

Same B v4 save, order, settings and [commands](199-b10-speed-goals.md#matched-native-replay) as 0069. Six serial launches budgeted at 1–2 minutes each, 40 synchronizations apiece. RW1.7.5028 rev893 Release with B10ImmediateIntegration=true, MVID a7fd34b8-50ab-44ba-b930-90d6ea409ad9, DLL SHA-256 71AD0FDC92D82ED38E30E3F6CA2573CE5EDF5BE2D49219F5787848C7E6940943. Run prefixes below follow 20261213_ in isolated-regression.

The only added measurement times entry to engineLock in ApplyWaterMistPawnEffects on the map thread. Sum the waits through each synchronization and divide their total by full wall time. This includes acquisition overhead and any descheduling during entry. It excludes work inside the lock. The waits overlap worker time. Never add them to worker cost or equate their share with recoverable TPS. Earlier receipts have no wait counter.

| Speed, root | TPS | Hz | Median gap ticks / ms | Median solve ms | Mist calls / total ms / wall share | TPS loss vs paired Legacy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Normal Legacy 161009_947 | 59.96 | 8.63 | 6 / 100 | 3.6 | 4 / 57 / 1.23% | — |
| Normal Immediate 161056_686 | 56.56 | 3.43 | 17 / 284 | 217.4 | 11 / 1001 / 8.58% | 5.67% |
| Fast Legacy 161242_063 | 177.58 | 17.24 | 7 / 35 | 4.1 | 7 / 73 / 3.16% | — |
| Fast Immediate 161149_386 | 145.06 | 3.61 | 47 / 263 | 231.9 | 27 / 2666 / 24.04% | 18.31% |
| Superfast Legacy 161324_944 | 333.20 | 19.74 | 10 / 29 | 4.0 | 11 / 247 / 12.18% | — |
| Superfast Immediate 161408_362 | 235.94 | 3.95 | 60 / 233 | 214.0 | 40 / 4547 / 44.91% | 29.19% |

All samples confirmed requested speed at synchronization. First-to-last sync TPS pairs (Legacy / Immediate) were 59.69 / 56.29, 178.25 / 149.10 and 358.58 / 246.56. Faster-speed losses still exceed the tentative 10% band without startup. Against 199 the paired losses fell by 0.47, 3.32 and 3.66 percentage points. One short run per arm in each build cannot attribute those differences to the trial or establish sustained capacity, P95 frame cost, backlog or memory stability. The trial cut gross managed allocation by about 13.1 MiB per frozen solve. Native worker medians increased at two speeds.

## Game time and lock ownership

Immediate median gaps remain 17/47/60 ticks, identical to 199. At elapsed tick 90 the latest published duct-room gauge is again −26.15/+37.99/+37.99 Pa after 3/1/1 completed updates. First open / reclosed / final elapsed ticks are 212/534/665, 534/1363/1614 and 654/1854/2394. Over the first 322 common ticks aligned to opening, Fast / Superfast peak absolute deltas from Normal are 18.07 / 18.83 Pa in duct-room mean, 1.12 / 1.35 °C in bathroom minimum and 1.20 / 1.32 outside standard flow. Opening is cycle-driven. Different sample ages and forcing histories prevent attribution to integration error alone. No moisture or accepted-species equivalence claim.

All Legacy arms again failed the original B06 screen. Immediate Normal and Fast passed (minimum 19.30 and 17.67 °C). Superfast again failed only temperature at 16.3914 °C. Preserve the physical HOLD. No threshold or previous bounded result changes.

The worker owns engineLock across the local step. MapComponentTick attempts collection before the 60-tick mist pawn check. ApplyWaterMistPawnEffects acquires the same lock and reads the in-place mist snapshot and temporal patch before updating per-cell hysteresis and pawn memories. All 40 Superfast Immediate synchronizations landed at ticks 55 + 60k. Every corresponding interval included one acquisition taking 61.77–431.10 ms (median 102.93 ms, maximum after first 207.15 ms). This directly demonstrates recurring map-thread stalls. It does not establish that all other elapsed time is useful or that the worker alone caused every wait.

## Disposition and owner choice

Stop B. Prototype bbf1d83 preserves the measured code. Restore the three solver files to 4b48bf2 because game-time response did not improve. Retain only the opt-in measurement and inspector with backward-compatible absent timing. Legacy stays default. Phase 4 remains blocked.

A narrower C decision is justified before clock-sensitive qualification. The owner must choose which gameplay behavior may change.

1. **Prefer uninterrupted game ticks (recommended diagnostic first).** Trial a coherent, last-completed mist view at the existing pawn check, with temporal overrides and hysteresis intact. No unlocked reads of the mutable array. Keep Q, solver schedule, world physics and eligibility unchanged. Pawn effects can see older data. Faster ticks can increase atmosphere age even if wall cadence holds. Require publication/ownership tests and compare TPS, waits, update age, held response and actual effect inputs at matched game ticks. Stop if gains require unacceptable age. No automatic rollout.
2. **Prefer bounded game-time lag.** Explicitly pace progression at an agreed maximum age, preserving ownership and pending work. This trades fast-forward speed for freshness and may introduce stutter. At 3.95 Hz even perfectly regular updates at 333 TPS average about 84 ticks apart. A 60-tick bound would allow at most about 237 TPS at that throughput. These are illustrations, not limits.
3. **Limit supported conditions.** Keep high-speed activation outside the admitted domain until Phase 4 and finish independent checks. Preserve coverage obligations and pre-mutation selection. A speed change mid-solve cannot justify a retry or switching a partially mutated state. This defers fast-forward support and requires explicit transition policy.

A larger adaptive work or physical timestep change has no authorization. Revisit only if the selected response policy requires it. Do not treat reduced waiting alone as evidence of improved physical consistency.

Final verification: default and opt-in RW1.7 builds passed. RuntimeRegression ran 1,018 tests with two skips and no failures on both trial and restored solver. The updated inspector also accepted the six 0069 receipts without imputing wait time. The isolated development game was redeployed with the restored solver. No further Native launches.
