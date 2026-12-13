# B10-0106 — isolated due-tick veto

## Experiment only, delegated under 0099

[235](235-b10-interior-cost.md) confirmed misalignment without exports.
Non-pressure startup work alone crossed the nominal period. Try a bounded
clock prototype on the same one-map workload. No gameplay policy adoption.
Keep the default weather simulator as in 235. A competing pause or changed
owner invalidates this trial. No claim about a globally sealed world.

Use a disposable prepared B v4 process with only Harmony, Core and AO.
Only the separate RW1.7 B10IntervalTrial build and explicit launcher
request may arm this path. At L+5, before the tick due at L+6, inspect
worker status only. Never pump a producer, synchronously wait, collect or
drain in the veto. Permit ordinary collection after settlement on the next
real tick, with the existing task and duct queue ownership checks. The
actual next launch must be L+6. Count a downstream veto separately.
Pin both handles, including null, across attempts at the deadline. An
independent gas worker after early local collection must already have
been consumed at the next launch or abort. This is a proof restriction.

The first launch verifies the replay and save hooks. The isolated process
vetoes SaveGame through disposal. Do not use a real save, save and exit,
issue edits or change speed. Abort on an unexpected pause, graph or
engine change, off-grid tick, unconsumed handle, stale receipt, mismatched
dt, worker failure, 15 s hold or 16 s local watchdog. Ordinary failure
containment does not recover a cycle. The tests cover early collection,
repeated polling and settled rechecks, busy handles, cancellation, missing
or changed handles, failure and timeout. 28 managed groups passed, including
the null-handle negative after independent review. Preserve 0097/0098.

## Budget before launch

Use the [235](235-b10-interior-cost.md) pair with `-B10MicIntervalGate`
and the inspector's `--interval-gate`. One full reference and conditionally
one timing-only launch on the same identified build. Require all original
screens, exact six-tick intervals, current pressure dt, ordinary drain and
no late sync in the full arm before timing. Each Normal, 200/200 Pa, fan
off, vent open on launches 11–30, zero warmup, 40 × 24 sweeps, 240 callbacks,
61,440 inner steps maximum. At 235's 49–59 s including initialization allow
1–2 minutes each, timeout 180 s. Stop on any guard failure, identity drift,
incomplete evidence or failed physical or numerical screen. No retry.
Record held time, map-update spacing, service and actual game throughput.
Do not treat this as general pause, edit, save or performance acceptance.

## Result — alignment restored, cost remains

f862848, RW1.7.5028 rev893, SDK 10.0.404, five warnings and zero errors.
MVID 8fa00ec4-97f0-4836-9b29-79744da189a7, SHA256
315599276917260ED93366EBAA61B93C56131CEAAFB2652D69AF1FE59D8BE589.
Same 235 exclusions. The 28 managed groups and 1056 Python tests (two
skips) passed. Runs under the same isolated root as 234:

- Full `20261213_233028_643_fcce3a545ffc465bbe0acc85758b040d`
- Timing `20261213_233126_242_9edcbee2558943918fc5ed8fbb6e3cf3`

Both launched at 6,12,…,240 and drained by 246. 240 source ticks, 40
pressure steps of .2, 40 ordinary collections and 160 synchronized port
joins in each. All 39 subsequent gaps six ticks. No held recheck after
settlement. No debt left between launches. Retain the distinction between
source interval and actual accepted quantity. Both passed B06 physical
screens. The full arm passed six reference and group checks. Timing has
no terminal credit. Opening vent speed 5.812 m/s fell to .016 by 30.
No adjacent open-phase sign changes in either history. Peak B grille
magnitude .332 Q while open, room wind .076 m/s, sampled temperature
20.133 to 21.145 °C. Port histories first differed at cycle 13. Peak
between-arm terminal differences .001939 Pa and .00003323 Q. Do not
assume identical forcing or deterministic trajectory.

| Normal | Full | Timing |
| --- | ---: | ---: |
| Held deadlines / veto attempts | 22 / 92 | 22 / 70 |
| Total veto to first settlement, ms | 1531.68 | 1163.63 |
| MIC steps, zero caps | 37,187 | 37,212 |
| Elapsed seconds / TPS / synchronized Hz | 5.542 / 43.30 / 7.22 | 5.155 / 46.56 / 7.76 |
| TPS between launches 11 and 40 | 53.00 | 54.88 |
| Map update interval P95 / peak ms | 6.83 / 53.18 | 8.10 / 33.62 |

The timing arm spent about .75 s held on the first three deadlines alone.
The diagnostic map update gap is not a full game frame CPU measurement
or a paired Legacy comparison. Short-run progress is costly. No held
local collector or producer runs from this prefix. Weather simulation,
actual edits, multiple maps, paused input, save safety and high speeds
are **not** certified. Do not adopt this clock. Evaluate reducing the
24 repeated local solves while preserving the current guards and using
[233](233-b10-local-comparison.md)'s controls to bound fill before work.
