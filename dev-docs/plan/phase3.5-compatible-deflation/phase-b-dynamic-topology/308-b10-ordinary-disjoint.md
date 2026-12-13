# B10-0207/0208 — isolate the unrelated room on the ordinary clock

## 0207 cost stop under 0099

[307](307-b10-sustained-observers.md) had a 31.28 ms assembly sample
and 7.37 MB typical assembly allocations. Local ao207/map.py uses
the 250² manufactured Choke field from [303](303-b10-choke-checks.md)
with the actual three checkpoint builders. Compare cloning with
reusing private exact-size arrays in a single-thread disposable harness.
Twelve warmup pairs then 96 alternating pairs. Time only capture.
After each, detect signed zero pressure and changed RHS then restore
and check all three snapshots.

| Capture | Median / P95 / max ms | Bytes allocated | Extra retained bytes |
| --- | ---: | ---: | ---: |
| Original | 1.182 / 2.096 / 3.145 | 6077848 | 0 |
| Reuse | .347 / .571 / .770 | 14744 | 6062500 |

93/96 faster, paired median saving .767 ms. No reproduction of the
assembly spike. The private test omits build, publication and concurrent
ownership. Stop without adding retained per-map storage or lease risk.

## 0208 ordinary forcing check

[304](304-b10-ordinary-choke.md) exceeded 500 Pa on the independent
disjoint room. Its source file only covers the bathroom. [292](292-b10-independent-forcing.md)
only explains the held history. Observe the same five stages on both
rooms with ordinary EndpointFan. Use coast_clocks to require complete
ordinary due and frame receipts or the existing held receipts. No
change to solver, applicability or thresholds. Identical archived 304
bathroom report and 292 held disjoint balance reproduced. Python
discovery 1228, two skipped. Default and opt-in Release built.

One isolated RW1.7 opt-in Normal v5 EndpointFan as 304 arm 1, 200/200 Pa,
six ticks and .2 s, no hold, no warmup advances. 150 updates, 3600 sweep
pairs across 1050 windows, full after 8, close insideA after 16, reopen
after 32, stop after 40. Expect 70–120 s, timeout 240 s. Require
13 references, 600 flow joins and the 24 and 20 cell stage histories.
Check pressure contributions, unsampled terms, temperature, damage,
fan response and original screens. Stop on identity, work, coverage,
owner, guard or safety error. No repeat. Full diagnostics include
worker I/O and do not measure product cost.
