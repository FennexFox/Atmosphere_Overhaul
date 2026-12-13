# B10-0203 — ordinary independent timing without observer I/O

Under 0099 and 0197, [304](304-b10-ordinary-choke.md) cannot isolate
service from worker writes. One isolated RW1.7 opt-in Release on
285c325 with disposable ao192/lean203.patch SHA256
c64be4e007fae48371f32ee15e5e434d436711e6990f9a731b236c5cd7c0fdb3.
Independent review and root source check found source-stage appends
on every worker. Disable these and Coast reference exports, defer
registry/graph and sync CSV writes, omit periodic progress. Retain
stage stamps, allocation and raw field observations, compact work
and flow receipts, map commands, damage tracking and all real guards.

One unheld Normal v5 EndpointFan launch as 304. 200/200 Pa, six ticks,
.2 s, 150 updates from startup, seven windows, six callbacks and
24 sweep pairs per update. Full fan after 8, close insideA after 16,
reopen after 32, stop after 40. Expect 70–120 s, timeout 240 s.
Check all work, 300 admissions, 600 port joins, drained queue, edit
and fan response, damage, frame clock, source/represented time and
misses after worker six. Stop on identity, coverage, work, guard or
safety mismatch. No tuning or repeat. No new numerical reference,
source attribution or species delivery credit. Retire the patch.

## Result — launch spent, patch retired

20261214_082151_586_602438a1e3144408818e27515fa275bb, MVID
a961b77d-a14f-4020-85b3-f1cb3566f02a, SHA256
2a2519fd415a4b493ada05aff997b61187ab65d194c5717d92b0ea39725a9697.
The ordinary inspector rejected missing references. Local ao192/audit203.py
requires that rejection, the probe identity, zero terminal files, only
the bathroom header and no disjoint stage file. Reuse coast inspection
with an empty export set and explicit NOT_RUN_TIMING_ONLY. No changes
to ordinary inspectors. All 300 admissions, 150 synchronized cycles,
600 port joins and drain checks passed. Peak net queued below 3.73e−15.
Fan launch/sync 144/152, close 204/208, reopen 300/304, stop 348/354.
Zero spin at cycle 132. No damage or roof changes. 18.484–21.149 °C,
.06867 m/s, 1.81525 Q, 712.674 Pa magnitude. Keep the independent
500 Pa diagnostic and previous HOLD.

* Overall 1002/900 ticks, 17 misses. Workers 7–150 at 60.00 TPS,
  900/864 ticks including two incoming slots. Four further misses after
  7, 8, 9 and 10. First due found local busy and task end followed by
  33.7, 30.6, 20.7 and 35.8 ms respectively. No gen0 collections
  recorded during those solves. Keep the four, including fan start.
* In this fixed split, worker P50/P95/max 48.56/81.15/133.52 ms.
  Median worker allocation 19.51 MB, sampled managed heap 1.83–3.69 GB.
  P95 prior age 12 ticks, sync gap 7. Main work P95/max 4.98/15.56 ms
  on 3489 frames. These are observed costs with retained probes.
* Time outside pressure fell from 142–152 ms at 2–6 to 69–72 ms at
  7–10 and 15 ms at 11. Diffusion fell from 21.7–22.4 ms at 7–10 to
  3.5 ms at 11. Across 11–150 no subsequent miss, worker P95 73.84 ms,
  max 89.61 ms. This describes a transition, not a new warmup rule
  or proof of compilation. Different clocks and inputs preclude
  assigning the improvement over 304 to a specific recording cost.

The ordinary clock can sustain the later part of this workload with
full edits and recovery. Do not add a hold or spend more launches on
startup. [301](301-b10-recurring-fanlong.md) still has later misses.
Carry the low-I/O separation into the eventual common build. Address
the outstanding publication failure boundary independently.
