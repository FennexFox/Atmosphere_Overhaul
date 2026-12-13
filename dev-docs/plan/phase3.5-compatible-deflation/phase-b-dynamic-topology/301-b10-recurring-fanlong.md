# B10-0198 — sustained ordinary powered service after load

## Question and budget

[264](264-b10-bounded-fanlong.md) predates the packed scratch path
in [299](299-b10-packed-scratch.md). The earlier thermal FAIL and
41 post-start misses need a current powered check. Use the 264 ordinary
command once on isolated RW1.7 1.7.5028 rev893 Release at 4e5f383.
Production sources unchanged from d660611. No row or outer-clock patch.

One Normal unheld B v4 FanLong launch. All grilles open, 200/200 Pa,
0/10/50/100/0% fan at offsets 0/50/100/150/250. Record all 350 cycles
from load, six-tick target, .2 s, 8,400 sweep pairs in 2,450 windows.
Expect around two minutes from 264, 300 s timeout. Stop on first guard,
identity, work or safety failure. No repeats. Apply 264's ten selected
references, joins, source, spin and original physical checks to the full
history. Preserve every miss. Report post-start 7–350 service, incoming
gap and selected export overlap separately per 0197. Full diagnostic
timing cannot establish ordinary product cost. If late misses persist
away from reference exports, isolate their cause before policy changes.

## Full evidence result — one launch spent

20261214_075926_840_aed9b4c5b2934379b3fe127d5d6e1353.
MVID e2aab8c7-50d3-4c6b-b7ab-074f784c6166, SHA256
854a56f8e7732375f7246ab56fa321c2e9994ebc6ca9f2221274e17c29067ade.
Run both inspectors as in 264. Python discovery passed 1,227 tests
with two skipped. Test the warm split against off-grid dispatch too.

* All 350 solves and 1,400 port joins verified. Ten independent stored
  and projected screens pass, errors at most .002505 Pa and .00001756 Q.
  Max net queued volume below 9.20e−15 per cycle. No pending gas at sync.
  No species payment inference. Fan reached exact stop at 343.
* Full history 2,232 source vs 2,100 represented, 22 missed slots.
  Original screen within bounds. Minimum 17.026884 °C at 350 in the
  bathroom, max 21.14474 °C, 1,184.385 Pa, .05693 m/s and 1.492 Q.
  Mean bathroom pressure change −1,084.377 Pa including −1,172.132
  thermal, +149.630 wall, negligible velocity and −61.892 estimated
  diagonal with +.01666 unassigned. Between-step mean temperature
  −3.7962 °C, projection −.000395 °C. Keep 264 FAIL and physical HOLD.
* 7–350 at 60.00 TPS. 2,118 vs 2,064 ticks including one incoming miss,
  then eight missed slots across 343 gaps. Prior age and sync gap P95
  12 and 8 ticks. Worker P50/P95/max 46.47/82.48/133.63 ms. Seven
  misses followed exports at 50/51/100/101/150/250/251 with three or
  four gen0 collections during pressure each. Other miss after 7 at
  102.63 ms. The 335 workers without selected exports had P50/P95
  46.05/74.12 ms. Frame, allocation and memory series unavailable.

Selection coincides with command changes. Do not attribute misses to
the exports or exempt any from the full history. Test the same commands
without reference serialization before changing the solver.

## 0199 — one isolated timing control

Under 0099, same one-launch budget, Normal unheld settings, commands,
350 cycles, 8,400 pairs, 2,450 windows, checks and stop rules as above.
Allow 300 s, expect about two minutes from 0198. Temporary a7c6fcd
Release plus only StagedFan SelectFanReference returning false. This
removes selected terminal capture and file output at their common
selector. The ordinary full inspector must still reject missing files.
No reference credit. Require no terminal files, exact probe DLL, all
work, command, port, clock, queue and physical checks. Report all
workers including former export positions. No replay for noise.
Retire the patch. Retain every post-start miss.

## 0199 result — one launch spent, selector patch retired

20261214_080246_823_e7c61a321a9b463bb926141bd909bd74, MVID
5ff29ecc-a8fe-4fc7-9b74-54707b0f901e, SHA256
0e43d3b52541f7da0acc05ce2c0191aefac82a348e193755f80d99077136c22c.
Local ao192/noexport199.patch SHA256
d193b50082c3878bfd4a9017e24d873c7e77f75398ea930129b6becb278524fc.
ao192/audit199.py verifies the identity, nominal drain, all tasks,
ports, fan history, signed trajectory, command response and absence
of terminal files. Full inspector rejects missing references as expected.
No new numerical credit. Keep source and port diagnostics in the scope.

* 2,196/2,100 ticks, 16 missed slots overall. After the first six,
  2,112/2,064 ticks, no incoming miss, eight later misses in 343 gaps.
  All 344 workers included. 60.004 TPS, P95 age 12 and sync gap 7 ticks.
  Prepared P50/P95/max 41.50/63.16/84.12 ms. Worker 54.58/83.02/140.79 ms.
* Misses followed 29, 45–47, 51, 62, 252 and 256. Seven task bodies
  exceeded 100 ms. At 29 the worker ended 84.65 ms after launch but
  synchronization took 100.93 ms. Exact due polling unavailable.
  At former export positions other than 51, ordinary launch gaps
  recovered. Variation elsewhere left the same count. No causal claim
  or evidence that export removal alone solves sustained service.
* Full screen within limits, 17.06056–21.14474 °C, 1,176.20 Pa,
  .05693 m/s and 1.492 Q. Fan stopped at 343. Max net queued volume
  below 1.22e−14 per cycle. Keep the physical HOLD and original failures.
