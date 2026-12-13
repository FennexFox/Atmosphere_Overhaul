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

## Observations

2b9acb1, isolated RW1.7 1.7.5028 rev893 Release, DLL SHA256
3D8AECC2C4F3E2B36E4A439CC6B56E229ECEFECF2318F5F29699BEFC02F7D4B9,
MVID c7bdae7f-c779-4dcd-a167-48864bddd165. Both managed variants, six
related suites, 28 regression groups and Python discovery (1,059 tests,
two skips) passed. Roots in launch order under isolated-regression:

- Full `20261213_234931_321_ded97ad78c60458884597064bb7531a2`
- Timing `20261213_235037_954_aca9d3f2be4d48fd8d640188e4c535bd`
- Timing with deadline veto `20261213_235138_103_dd94ce0560914a97b6361bb104cc8133`

| Normal | Full | Timing | Veto |
| --- | ---: | ---: | ---: |
| Source ticks vs 240 represented | 390 | 390 | 240 |
| Late starts of 39 | 19 | 18 | 0 |
| Open / close launch ticks | 156 / 294 | 162 / 306 | 66 / 186 |
| Progress TPS / sync Hz | 59.78 / 6.07 | 60.09 / 6.16 | 47.90 / 7.98 |
| SolveCompressible median ms on common 34 | 80.55 | 75.20 | 74.63 |
| Launch through sync median ms on common 34 | 100.46 | 100.91 | 99.87 |
| Open B grille peak magnitude Q | .45333 | .44693 | .33164 |

All arms passed the original B06 physical screen with zero adjacent open
B grille sign reversals. Six full exports passed the independent numerical
and projected group screens. Different elapsed forcing precludes a matched
gameplay comparison. Each arm had 40 builds, 960 corrections, 719,520 LDL
updates, 6,120,240 triangular visits and 1,000,320 lift applications. No
MIC steps. The ordinary timing arm spent 259/156/152/162/163 ms outside
SolveCompressible in the first five cycles. Faster pressure alone cannot
recover those starts. No general speedup claim from these short trials.

Fifteen held deadlines cost 1,015 ms over 61 veto attempts. First four
accounted for about 780 ms. TPS between starts 11 and 40 was 57.25.
Map update gap P95/max 6.89/26.12 ms in this arm only. No actual frame
CPU or sustained Legacy comparison. The hold is still experimental.

## Delegated judgment

Carry bounded interior forward for supported passive and powered development
checks. Retain Immediate as the integration control until coverage and cost
justify replacement. Decouple numerical selection from diagnostic traces
before expanding trials. Continue to investigate cold work, ownership at
edits and save boundaries. No adoption of scheduling or storage changes.
