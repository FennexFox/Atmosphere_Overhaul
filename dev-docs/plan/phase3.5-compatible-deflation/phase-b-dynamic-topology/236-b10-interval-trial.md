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
