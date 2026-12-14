# B10-0202 — unheld paired layout service

## Budget under 0099 and interpretation under 0197

[303](303-b10-choke-checks.md) changed the exact Choke validation
path after [302](302-b10-ordinary-pair.md). Does it materially change
post-start service without a hold on either workload? Use one isolated
RW1.7 Release opt-in 4b3be4e, same clocks and export policy as 302.

Before launch, ao202/map.py paired span fill and reverse map comparison
against the original on the 303 manufactured case. Six warmups and 16
alternating pairs, identical pressure digest and flows. Seven timed
classifications per fixture Run, median 1.467 vs .996 ms, paired saving
.452 ms. Only 9/16 faster end to end. Stop the support experiment here.
Leave the original scalar guards in place.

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

## Result — both launches spent

MVID a39a10cc-d43c-4035-87a9-4ae84615b2f6, SHA256
cfc60e59e71b0d7b2b35e487ef3284174ba541d72b9d3cbc181c24a18ba1c78e.
Same inspectors and grouping as 302. One incoming missed slot in
each post-start group. Keep it in source ticks and exclude it from
subsequent adjacent gaps. Costs include instrumentation.

| Workers 7 onward | Independent v5 | B v4 |
| --- | ---: | ---: |
| Source / represented ticks | 1038 / 864 | 210 / 204 |
| Missed slots after these workers | 28 | 0 |
| Worker P50 / P95 ms | 57.29 / 156.63 | 59.61 / 81.52 |
| Median worker MB | 19.62 | 19.43 |
| Managed heap GB sampled | 1.82–3.87 | 2.90–3.72 |
| TPS | 59.79 | 60.16 |
| Age / sync gap P95 ticks | 22 / 13 | 12 / 7 |
| Main frames, P95 / max ms | 3803, 7.80 / 83.41 | 787, 5.13 / 15.34 |

* 20261214_081744_684_fbd6fea54ab3448890dbc889453a1875. Full v5
  1152/900 ticks, 42 missed. Launch/sync 156/171, 240/250, 348/355,
  432/443. Stopped at cycle 132. All 600 flow joins, 13 references
  and powered receipts passed. Max .002505 Pa, .00001992 Q and net
  queue below 7.26e−15 per cycle. No observed damage. 18.241–21.149 °C,
  .06867 m/s, 1.81525 Q. Disjoint ended −782.017 Pa mean, above the
  500 Pa diagnostic in magnitude. Bathroom −640.243 Pa including
  −661.824 thermal, +38.447 wall, negligible velocity, −16.871 estimated
  diagonal, +.00420 unassigned. Keep the two rooms distinct.
* 20261214_081912_475_8363a49ab2824f869fae815c69f184a5. Full B v4
  312/240 ticks, 12 missed. Requests 66/186 launched 72/186, observed
  86/191. All 15 open insideB flows negative, magnitude .328 → .411
  → .037 Q. Room B mean −13.168 to +.333 Pa across opening. No growing
  reversal or damage. 200 Pa, 1.492 Q, .06473 m/s, 20.012–21.145 °C.
  Timing only. Worker six still spent 146.78 ms outside pressure.

The 12 post-start v5 export workers preceded 12 misses. The other
132 preceded 16, as in 302. Their median fell to 55.17 ms while P95
rose to 122.55 ms. Different inputs, launch histories and process
noise preclude attributing this change to the guard alone. Even those
132 include worker-side source audit I/O. Remove that and reference
exports for a timing control. Preserve the ordinary inspector and all
prior dispositions. B remains open.
