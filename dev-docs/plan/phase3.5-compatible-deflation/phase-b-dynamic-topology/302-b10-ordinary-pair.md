# B10-0200 — unheld paired layout service

## Budget under 0099 and interpretation under 0197

[294](294-b10-branch-checkpoint-delivery.md) paired a held binary.
[267](267-b10-endpoint-owner.md) predates the packed response.
[299](299-b10-packed-scratch.md) lacks an ordinary independent map
on its build. Test both unheld on one RW1.7 1.7.5028 rev893 opt-in
Release, 99889d7 without experimental patches. No default change.

Two serial isolated Normal launches at most. 200/200 Pa, six-tick
target, .2 s, 24 pairs in seven windows per update, six live callbacks.
No warmup advances on game state. Record from startup. Report complete
results, then the same descriptive worker 7 onward split on both for
comparison. Verify cold behavior independently on the second layout.
Do not move the split to conceal misses. Keep every edit and its delay.

1. [267](267-b10-endpoint-owner.md) BIndependent v5 EndpointFan unheld,
   150 cycles, full at 8, insideA closed 16 and open 32, stop 40.
   70–120 s from 267, 240 s timeout. Check 600 port joins, 13 references,
   source and trajectory, independent room, damage and shutdown.
2. After valid work and safety receipts, [299](299-b10-packed-scratch.md)
   arm 1 unheld B v4 elapsed vent, stopped fan, commands 66/186, 40 cycles.
   Expect 1–2 minutes from 0194, 180 s timeout. Check signed pressure,
   reversal, cooling, damage, service, frames and allocation. No reference
   credit on timing-only. No new paired Legacy comparison.

Stop on identity, work, command, safety or numerical error. No repeat for
noise. Separate observed timing with exports from ordinary product cost.
The layouts and clocks have different command histories.

## Results — both launches spent

Same MVID b833c853-9ac0-420d-af90-b81850836cb3 and SHA256
e28b3283208b27e5eaceb50da714659727721ef796f2dee91262019b6054fb7c.
No hold. Python discovery 1,227 tests, two skipped. afterStartup on
the unheld owner inspection reuses the elapsed vent frame summary.
First six outside pressure ms v5 219/154/139/33/30/39 and v4
218/165/147/149/151/55. The split does not establish uniform warmup.
One incoming missed slot each. All post-start misses found local busy
on first due. Stage allocations cover the observed worker thread.

| Workers 7 onward | Independent v5 | B v4 |
| --- | ---: | ---: |
| Source / represented ticks including incoming gap | 1044 / 864 | 210 / 204 |
| Later missed slots / observed adjacent gaps | 29 / 143 | 0 / 33 |
| Worker P50 / P95 ms including observers | 70.84 / 151.82 | 59.38 / 76.84 |
| Median worker allocation MB | 19.62 | 19.44 |
| Sampled managed heap GB | 1.92–3.64 | 1.89–3.65 |
| TPS | 60.02 | 60.00 |
| Prior result age / sync gap P95 ticks | 23 / 12 | 11 / 7 |
| Completed main frames | 3889 | 786 |
| Main work P95 / max ms | 7.36 / 31.78 | 4.75 / 20.25 |

### Independent

20261214_080633_305_4cb8387dc0794e5bb3371b28a28037a1.
inspect_b10_coast.py and audit_b10_coast_sources.py with --map-owner.
150 updates, 1,134/900 ticks overall, 39 misses. Launch/sync ticks
132/145 full fan, 204/215 grille closed, 324/336 reopened, 414/427
fan off. Zero spin at 132 **cycles**. All 600 joins and 13 selected
independent checks pass, max .002505 Pa and .00001992 Q. Max net queued
below 7.52e−15 per cycle. No species payment inference. No damage or
roof changes in 1,136 observed ticks, 188 buildings, 42,980 HP, 271 roofs.

18.272–21.149 °C, .06867 m/s and 1.81525 Q. Disjoint room ended
at −773.378 Pa mean. Retain the 500 Pa diagnostic. The bathroom mean
change −633.876 Pa includes −654.771 thermal, +37.456 wall, negligible
velocity, −16.566 estimated diagonal and +.00440 unassigned. Do not
impute those terms to the unrelated room. See [292](292-b10-independent-forcing.md)
for the held disjoint accounting only.

Twelve post-start export workers had median Record 93.28 ms and
77.89 MB allocated. They preceded 13 missed slots. The other 132 had
median Record .68 ms and 19.62 MB allocated. They preceded 16 misses,
including after cycle 106. Worker P50/P95 69.17/108.56 ms in this
second group. Among its workers preceding misses, median worker
106.03 ms, affine 74.13 ms, of which 42.34 ms outside the six inner
timing buckets. Do not assume that remainder is disposable checking.

### Original symptom

20261214_080807_174_6a633e1e5b534a518f8972e21e17f355.
audit_b10_elapsed_vent.load with bounded=True, physical_screen,
service margin and worker stages. 318/240 ticks overall, 13 missed
slots. Requests at 66/186 reached launch 72/186 and sync 86/190.
All 14 open insideB observations negative. Magnitude rose from .328
to .411 Q then fell to .039 Q by the last open observation. B mean
−13.168 Pa at opening, +5.728 two updates later and −.100 before
closure. No growing reversal. 200 Pa peak, 1.492 Q, .06473 m/s and
20.002–21.145 °C. No observed damage, 131 buildings, 30,480 HP and
189 roofs. Timing-only, no independent reference export.

Keep B open. The short vent success does not settle independent service,
cross-load accounting or the physical HOLD. Frame clocks, data collection
and command drivers remain on these arms.
