# B10-0211 — unheld faster service after packed flows

## Decision and budget under 0099 and 0197

In [309](309-b10-deferred-reference.md), project measured Normal
launch-to-sync spans for workers 7 onward onto a nominal 33.3 ms slot.
Only 0/34 vent, 0/144 independent and 8/344 FanLong fit. None fit
16.7 ms. That is a warning only. [256](256-b10-accelerated-vent.md)
predates packed scratch and the new Choke check. Measure current
service and physical exposure without holds before drawing conclusions.

One isolated opt-in RW1.7 Release build at c91297b. Four serial B v4
launches maximum, Fast then Superfast, Legacy then bounded timing-only
at each speed. Same stopped fan VentCycle as 256. No elapsed command
mode at these speeds. Open after 10 updates, close after 30. Both
200 Pa, six ticks, .2 s, zero warmup advances, 40 updates × 24 sweep
pairs, seven windows and six callbacks per bounded update. Expect
1–2 minutes per run from 256, 180 s timeout. No veto. Keep full and
worker 7 onward receipts including incoming gaps. Check DLL and speed,
work, clock, source and represented ticks, update age, frame tails,
wind, signed flow, temperature, allocations and safety. Stop on
failure of any required control, identity, execution or safety check.
No repeat for noise. Preserve the actual clock, do not infer a matched
elapsed comparison, supported speed policy or new numerical credit.

## Result — four launches spent

Isolated ao35-interior-0211-01, MVID 5ac75611-ceef-4941-af01-381a3bb9ca60,
SHA256 2a4f2579b811b13c567b3b495ce071635ee46ae719bab093d98b45bde91244d6.
In column order under isolated-regression:

- 20261214_085423_460_23fbc876a1dc45058605fa569397fc4c
- 20261214_085508_069_e5fc321635c6423cb958e45fbda7ce2a
- 20261214_085555_745_56e62559636e41b4a48cac5b7b438f47
- 20261214_085640_503_f85135f1764e4293a68dfab9116e405c

audit_b10_frame_clock.py --speed Fast or Superfast for all four.
inspect_b10_interior_vent.py --bounded --require-timing --timing-only
--require-stages with the matching speed and DLL for the two bounded
arms. Original B06 screen passed on both. New terminal checks NOT RUN.
No bounded worker body ended by the first due attempt at either speed.

| Measure | Fast Legacy | Fast bounded | Superfast Legacy | Superfast bounded |
| --- | ---: | ---: | ---: | ---: |
| All source / represented ticks | 420 / 240 | 732 / 240 | 708 / 240 | 1140 / 240 |
| All missed slots | 30 | 82 | 78 | 150 |
| All TPS / sync Hz | 176.34 / 16.91 | 169.58 / 9.19 | 332.10 / 18.76 | 314.00 / 10.80 |
| All main work P95 / max ms | 10.09 / 73.42 | 10.65 / 167.43 | 33.46 / 90.30 | 26.18 / 239.02 |
| 7–40 source / represented ticks | 240 / 204 | 576 / 204 | 408 / 204 | 864 / 204 |
| Incoming / subsequent missed slots | 1 / 5 | 2 / 60 | 3 / 31 | 3 / 107 |
| 7–40 TPS / sync Hz | 179.51 / 26.42 | 177.31 / 10.58 | 356.39 / 31.07 | 356.79 / 13.96 |
| Prior age / sync gap P95 ticks | 18 / 11 | 45 / 26 | 29 / 19 | 56 / 37 |
| 7–40 main work P95 / max ms | 8.45 / 17.87 | 9.34 / 77.01 | 26.18 / 35.07 | 19.41 / 54.39 |
| 7–40 frames over 50 ms | 0 | 1 | 0 | 1 |
| Open insideB Q | −27.519 to +28.687 | −.549 to −.058 | −17.506 to +29.206 | −.767 to −.075 |
| Open adjacent sign changes | 13 | 0 | 11 | 0 |
| Open B minimum °C | 12.618 | 19.832 | 11.239 | 19.159 |
| Open B peak wind m/s | 2.766 | .0844 | 2.670 | .1182 |

Use after_startup for the split, sync count divided by first launch
to last synchronization for Hz and inspect_b10_speed.observations
at publications 11–30 for the open rows. These are different elapsed
exposures. Only [309](309-b10-deferred-reference.md) compares common
Normal ticks here. Whole histories retain startup. Even with one-time
load latency set aside, faster game progress hides recurring shortfalls.
Keep [199](199-b10-speed-goals.md) provisional.

## Cost bound

Bounded workers 7–40, nearest-rank P50/P95 ms Fast 69.91/110.80,
Superfast 55.74/70.12. Median worker allocation 19.43 MB in both
(7.37 assembly, 11.98 affine), sampled heap 1.98–3.74 and 2.01–3.68 GB.
Compact diagnostic checks and timings remain. No terminal exports.
No production timing claim.

Subtract nested spans per worker from worker_stages, counting the
remainder alone against 1000 × 6 / requested TPS. Removing all exterior
work would still leave zero fits at either speed. Removing the entire
affine transaction leaves 25/34 Fast and 11/34 Superfast fits, before
collection or other launch costs. These counterfactuals retain measured
outside work and ignore interactions. They do not predict optimized TPS.
The 41.36 / 37.31 ms median affine spans include 19.50 / 17.79 ms
outside the six named inner spans (ordinary medians). Separate repeated
validation and construction from indispensable physics before changing
the numerical scheme. No clock, support or admission decision.
