# B10-0126 — service at higher game speeds

## Delegated budget under 0099

[199](199-b10-speed-goals.md) measured Immediate. [247](247-b10-frame-clock.md)
covered Normal only. Neither establishes how the new bounded worker and
isolated deadline veto behave with more ticks due per frame. This checks
speed sensitivity before a timing policy decision. It grants no new
speed support, production scheduling, save behavior or default change.

Use the same B v4 SHA, isolated RW1.7 1.7.5028 rev893, flags, three arms,
200 Pa, stopped fan and launch-indexed VentCycle as 247. One DLL, fresh
process per arm. Add `-SpeedProbe Fast` then `-SpeedProbe Superfast`.
At each speed, one Legacy baseline, one ordinary bounded timing replay
and only if the latter misses a launch, one isolated veto replay.
At most six serial launches. Each uses zero warmup and 40 synchronized
cycles × 24 sweeps. Six callbacks per bounded cycle. Budget 1–2 min
each from 199 and 247, timeout 180 s each. Preserve 236 watchdogs,
no save, no other world edits. Stop on first speed, receipt, isolation,
work, safety or execution error. Do not extend a failing arm for tuning.

Compare actual speed at launch, due attempts and synchronization, source
vs represented ticks, timely starts, update age, throughput, TPS, frame
tails and stalls, memory and allocations where captured. Check pressure,
signed flow and cooling. No new numerical reference credit for timing
probes. Launch-relative edits and differing elapsed ticks do not give a
matched gameplay comparison. Keep 199 goals provisional.

## All six launches spent

8767cbe, MVID ea37f5be-1f79-4fc8-8c40-f03a5faad6b1, SHA-256
6E2A9E1396133B752A33E6431B61919248E30E899172108F84396C582EB92541.
Default and opt-in builds passed. Inspectors changed during the batch.
The first Fast candidate's progress inspector incorrectly required
Normal despite Fast at every measurement. Fixed it to require the
explicit speed throughout, added a negative test and rechecked the
original archive before proceeding. No repeat. RuntimeRegression
1,116 tests, two skips. Historical 247 missed counts reproduced.

Run `audit_b10_frame_clock.py ROOT --speed SPEED --output REPORT` on
each, plus 241's `inspect_b10_interior_vent.py` timing command with
`--speed SPEED` for bounded and `--interval-gate` when held. First
launch to last synchronization, 240 nominal ticks in each arm. Age
and gap P95 in game ticks. Frame work in ms. Worker median after five.

| Speed / solver | Source / missed slots | TPS / Hz | Age / gap | Frame P95 / max | >50 / >100 ms | Worker ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fast Legacy | 510 / 45 | 176.23 / 13.79 | 61 / 34 | 13.58 / 69.88 | 1 / 0 | — |
| Fast bounded | 840 / 100 | 160.62 / 7.49 | 55 / 31 | 10.52 / 191.18 | 9 / 3 | 98.56 |
| Fast held | 240 / 0 | 52.36 / 8.73 | 12 / 6 | 5.55 / 40.82 | 0 / 0 | 83.25 |
| Superfast Legacy | 648 / 68 | 326.14 / 20.16 | 115 / 60 | 20.49 / 114.19 | 4 / 1 | — |
| Superfast bounded | 1302 / 177 | 275.67 / 8.42 | 115 / 60 | 44.07 / 289.76 | 19 / 2 | 87.05 |
| Superfast held | 240 / 0 | 54.47 / 9.08 | 12 / 6 | 5.75 / 28.36 | 0 / 0 | 86.81 |

Run IDs in table order under isolated-regression:

- `20261214_020738_227_190f220c335a44488d54e424e2617e0f`
- `20261214_020833_713_1f360cda290d46ff98dd29acdbb60b4d`
- `20261214_020950_093_5074783b7a6d4f2e80385d3a7e70fcb9`
- `20261214_021036_817_b6d54aef678c4bbb83c21ae9a7cb45ae`
- `20261214_021121_028_c9a13c3de38348cd9f9ced8d6d189363`
- `20261214_021207_737_07b322ed76c948709ed69c23a3d27fed`

All actual synchronized speed readbacks agreed. Neither ordinary
bounded arm completed a worker by its first due attempt in any of 40
cycles. Both missed all 39 subsequent starts. Mist lock acquisition
took 927 and 1,613 ms (17% and 34% of measurement time). Removing
that stall alone would still leave the worker late. The holds made
583 and 1,343 veto attempts. Ordinary to held TPS losses are material.
Versus Legacy the held arms lost 70% and 83%. Bounded worker allocations
after five were 27.04–27.06 MB median, sampled managed heaps including
the game 1.68–3.05 GB. Short windows provide no sustained memory verdict.

Use `inspect_b10_speed.observations` with arm tick 1 then actual sync
ticks. Across cycles 11–30 each Legacy run flipped insideB 13 times
with peak magnitudes 28.565/29.163 Q and minimum B temperatures
12.205/10.297 °C. All four bounded histories stayed negative and passed
the original B06 physical screen. Ordinary peaks .590/.767 Q and B
minima 19.631/18.890 °C, held .332 Q and 20.606 °C at both speeds.
No equal-elapsed comparison here. No terminal sparse reference exports.

**Delegated decision.** Retain the held path as a diagnostic control.
It preserves the six-tick relationship and cannot deliver requested
higher speeds on this workload. Do not adopt a speed cap or trade away
represented time. Check safe pause and collection independently before
considering any clock policy.
