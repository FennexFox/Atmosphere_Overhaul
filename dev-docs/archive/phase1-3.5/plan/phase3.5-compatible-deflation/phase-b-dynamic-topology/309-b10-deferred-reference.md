# B10-0209 — keep terminal references off the running clock

## Decision and limits

In [308](308-b10-ordinary-disjoint.md) all ten late slots after worker
six followed selected captures. [305](305-b10-ordinary-observers.md)
and [307](307-b10-sustained-observers.md) omitted references. Preserve
the exact observer and selection. On Coast and StagedFan only, copy the
large fields while the worker owns them. Capture compact JSON segments
in order, release the live references, join the selected tail at sync
and render to disk at the end of the run. The original serializer and
inspector remain authoritative. A hard crash before export can lose
the pending observations. No product or numerical policy uses them.

At 250², nine single-precision copies per selected sample retain
2.25 MB plus metadata. The 13 and 10 selections retain 29.25 and
22.5 MB of field data respectively until export. Charge the copies to
their actual workers. Source stages, compact reports, timing probes and
command drivers remain. No claim of pure product timing.

Local ao209/ref.csproj linked the new capture and original formatting
methods. Reassembled every 308 terminal file with all live fields
overwritten by NaN after capture. All 13 byte-identical. Both RW1.7
Release builds, 31 runtime groups and Python discovery (1228, two skips)
passed.

## Two serial isolated launches under 0099

One RW1.7 opt-in Release. Normal, unheld, six ticks, .2 s, 200/200 Pa,
24 pairs in seven windows per solve. No game warmup advances. Report
all samples including snapshots and the same 7 onward split. Compare
numerical, physical and service evidence separately.

1. As 308, v5 EndpointFan 150 cycles, full at 8, insideA close 16,
   reopen 32, fan off 40. Expect 70–120 s, timeout 240 s. Require
   13 independent references, both source audits, 600 port joins,
   response and damage. Check capture cost on all selected positions.
2. On intact work and evidence, B v4 FanLong as 301, 350 cycles,
   0/10/50/100/0% at 0/50/100/150/250. Expect about two minutes,
   timeout 300 s. Check ten independent references, 1400 port joins,
   thermal screen, shutdown and recovery.

Stop on identity, selection, numerical, ownership or safety mismatch.
Retain every miss, prior failure and physical HOLD. No repeat for noise.

## Result — both launches spent

cba6911, MVID 52829777-b900-4cc8-a016-9764e8c073ec and SHA256
cb469a66f97303be15212fbf3fa549956c6864d43bda99d293af04916d1949a6.
Count every selected worker. Prior inspector labels referring to live
exports mean the selected copies here. No snapshot exclusions below.

| Workers 7 onward | v5 EndpointFan | B v4 FanLong |
| --- | ---: | ---: |
| Source / represented ticks | 906 / 864 | 2076 / 2064 |
| Misses across adjacent gaps | 7 / 143 | 2 / 343 |
| TPS | 60.01 | 60.01 |
| Worker P50 / P95 / max ms | 60.96 / 95.29 / 118.18 | 42.85 / 73.14 / 113.20 |
| P95 prior age / sync gap ticks | 14 / 9 | 11 / 7 |

* 20261214_084531_923_711c476a6cb1442b9c7ead9085567090. 1020/900 ticks, 20 misses
  overall. Later misses followed 7, 9, 10, 11, 36, 67 and 69. Only 9
  had a selected copy. Selected median Record 1.11 ms vs 73.77 in 308,
  allocation 22.03 vs 78.01 MB. Other workers 19.74 MB. Managed heap
  samples 1.93–3.69 GB. 3191 main frames P95/max 8.96/20.50 ms.
  All 600 port joins and 13 references passed, max .002505 Pa and
  .00001992 Q. Net queue below 4.14e−15. Launch/sync 138/146, 204/210,
  300/305, 354/358. Zero spin at 132. No observed damage. 18.455–21.149 °C,
  .06867 m/s, 1.81525 Q. Disjoint −721.137 Pa, thermal −732.308,
  wall +25.813, estimated diagonal −14.645, unassigned +.00389.
  Bathroom change −593.699 Pa, unassigned +.00405. Keep the diagnostic.
* 20261214_084700_302_4c160eb8e7574442874a79988eed1e03. 2172/2100 ticks, 12 misses
  overall. Later misses followed 10 and 37, neither selected. 1400 joins,
  ten independent checks pass, max .002505 Pa and .00003705 Q. Net queue
  below 7.96e−15. Fan stopped at 343. Original screen inside limits,
  17.084–21.145 °C, 1171.061 Pa, .05693 m/s, 1.492 Q. Bathroom change
  −1071.059 Pa, thermal −1154.257, wall +143.827, estimated diagonal
  −60.646, unassigned +.01671. No frame or allocation series on this arm.

Both source audits and the full inspectors passed. Keep physical HOLD.
An independent review found the new export could mask an earlier abort
if rendering itself fails. Follow-up writes the failure receipt first
and records the deferred count before publishing run.json. Inspectors
use that marker to retain every selected cost. The two runs above
predate that marker. Verified future handling with their known counts
in memory only, retaining 150 and 350 workers. No archive edits.

## 0210 — original opening and elapsed control

[251](251-b10-elapsed-vent.md) predates the bounded changes. [304](304-b10-ordinary-choke.md)
lacks the Legacy pair. To join the original symptom and the independent
work on this exact DLL, two isolated Normal launches under 0099 on the
same cba6911 manifest. Follow-up reporting edits are outside this binary.
B v4, 200/200 Pa, stopped fan, requests at 66/186, six ticks and .2 s.
40 updates × 24 sweep pairs, no warmup advance, seven windows and six
callbacks for bounded. First Legacy with elapsed frame clock, then
ordinary bounded timing only on valid Legacy receipts. Expect 1–2 min
each from 251 and 304, timeout 180 s each. Stop on work, identity,
clock, command or safety mismatch. No holds, repeats or new reference
credit. Compare common ticks and signed history, commands, damage,
thermal, age and frame costs. Use full timing and the existing split.

## 0210 result — both launches spent

Same cba6911 DLL above. Legacy 20261214_085050_711_a113942d3b59433495dd059810cf02b5,
bounded 20261214_085145_979_3b490a2b48004777ba7cb8d9492a9cf8. audit_b10_elapsed_vent.py,
235 matched ticks 6–240, 16 shared launch slots with equal source
intervals. Same launch clock does not imply equal inputs. Both service
requests launched at 66/186. Observed Legacy at 69/188 and bounded
at 80/190. Evaluate the intersection of open command and published
state at 80–185. No tick hold or speed cap.

| Observation | Legacy | Bounded |
| --- | ---: | ---: |
| Adjacent insideB reversals over 106 common open ticks | 13 | 0 |
| Signed insideB range Q on that intersection | −22.454 to +27.120 | −.3924 to −.0352 |
| Room B worst pressure magnitude Pa through 240, seed included | 2719.53 | 100 |
| Room B minimum °C through 240 | 13.816 | 20.510 |
| Room B peak wind m/s through 240 | 2.6083 | .06168 |
| Updates published through 240 | 32 | 27 |
| Source / represented ticks on these publications | 234 / 192 | 234 / 162 |
| Full 40 source / represented ticks | 282 / 240 | 312 / 240 |
| All missed slots | 7 | 12 |
| 7 onward incoming / subsequent missed slots | 0 / 2 | 1 / 1 |
| 7 onward source / represented ticks | 216 / 204 | 216 / 204 |
| 7 onward TPS | 60.04 | 60.07 |
| 7 onward main work P95 / max ms | 5.276 / 13.03 | 5.621 / 20.20 |

No HP loss, building, door or roof change in either full observation.
The bounded 34 workers had P50/P95 55.51/81.50 ms, median worker
allocation 19.44 MB and sampled heap 1.92–3.66 GB. One missed slot
after worker 7. Post-start main work P95 was 6.5% higher on this short
pair. Retain [199](199-b10-speed-goals.md) as provisional. Timing-only
does not confer independent numerical credit. The original short
symptom is suppressed on the same binary as the two powered layouts.
Do not extrapolate to sustained damage, unmatched clocks or all speeds.
