# B10-0108 — bounded direct under the game clock

## Budget before launch under 0099

Does [237](237-b10-bounded-interior.md)'s smaller cost restore B v4 source
coverage under the original clock? The backend changed since
[235](235-b10-interior-cost.md). Prior stored trajectories and deadlines
cannot answer. Preserve the unresolved accounting and timing limits.

On one freshly identified isolated RW1.7 Release with the 237 switches plus
B10IntervalTrial, run serially at most three times. Budget 1–2 minutes
each from 235/236, timeout 180 s each. Use the [234](234-b10-interior-runtime.md)
200/200 Pa pinned VentCycle replay, replacing -B10InteriorMic with
-B10BoundedVent. Normal, fan stopped, open at 10 and close at 30, zero
warmup, 40 synchronized cycles each, interval six, 24 sweeps each
(960 per launch). No batching, policy adoption or persistence changes.

1. Unmodified clock with six terminal captures for independent references.
2. If delayed, remove the exports with -B10MicTimingOnly to isolate service
   time. Retain source, guard, method, timing and synchronization receipts.
3. Only if source gaps persist without exports, compare -B10MicTimingOnly
   -B10MicIntervalGate with the [236](236-b10-interval-trial.md) prototype.
   No reference credit from either timing-only arm.

Inspect with inspect_b10_interior_vent.py --bounded --require-timing,
the manifest SHA256/MVID and corresponding --timing-only and --interval-gate
flags. Stop for any identity, execution, guard, physical or numerical
failure and inspect the prefix. Stop the comparison if later measurements
cannot change the decision. Use launch gaps and source ticks alongside
the pressure interval, TPS, service times, map update tails and work.
For n grid rows and m distinct ports count 2×stored factor entries minus n
triangular visits per solve including the m setup lifts per new factor,
and mn lift applications per correction. These counts exclude dense and
full-map work.
