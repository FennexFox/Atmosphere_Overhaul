# B10-0182 — sealed room forcing and journal integration

[278](278-b10-scoped-rows.md) measured a large pressure excursion
in an unconnected v5 room. Across 242 (both arms), 253, 266 capture,
267, 273 held, 276 and 278 the disjoint 24-cell mean fell monotonically
over 980 updates. Rechecked 90 captured terminals with
`validate_disjoint_support`, actual stencil and signed row sums.
No duct port, open boundary face or beta term. Worst absolute signed
mean residual contribution 0.0000194 Pa. In 253 cycle 150 the change
was −3.275284 Pa with −3.099283 RHS, −0.176006 represented diagonal
effect and −0.00000489 residual subtracted. At 900 source ticks,
273 and 278 differed by at most .00414 Pa by ordinal, 276 and 278
by .404 Pa despite changed power. Neither establishes equal forcing.
Existing five-stage exports omitted this room. Retain the 500 Pa
diagnostic, no threshold transfer.

## Budget under 0099

The new [journal](290-b10-drain-journal.md) affects the collector
on both layouts. Use one isolated RW1.7 1.7.5028 rev893 Release DLL,
at most two serial clients, existing Normal deadline prototype,
six ticks, .2 s, 200/200 Pa, no warmup, 24 pairs, seven windows,
six callbacks per update. 15 s watchdog. No clock or save adoption.

1. [273](273-b10-held-edits.md) EndpointFan held v5 command, 150
   updates, 900 ticks, 70–120 s from 278, timeout 240 s. Full at
   slot 8, insideA shut/reopen 16/32, stop at 40. Verify 600 joins,
   13 independent terminals, shutdown and measured damage. Check
   both bathroom and disjoint sources with audit_b10_coast_sources.py
   ROOT --map-owner --interval-gate, adding --disjoint for the latter.
   Require all 18,000 extra stage records and the existing stored
   balance joins. Preserve diagnostic remainder on unsampled rows.
2. Only on success, 273 held B v4 StoppedFan elapsed vent command,
   40 updates, 240 ticks, request 66/186. Estimate 1–2 min from 278,
   timeout 180 s. Require actual edits, signed pressure and flow,
   thermal, wind, damage and publication. Timing-only on this arm.

Stop on any identity, support, command, collector, safety, reference,
clock or unexplained response mismatch. Record actual held cost and
instrumentation. No unchanged repeat or new empirical policy.

## Both clients spent

245e585, MVID 10e166f1-9006-4f7a-9dbc-d19e0ec457a9, SHA256
54283695CB32237DA1906EAD419DD6D1D01F51D8D1CF1957575753C05B6B1F6E.
Both Release builds and 22 focused coast tests passed.

| Held Normal | v5 | B v4 |
| --- | ---: | ---: |
| Source / represented ticks | 900 / 900 | 240 / 240 |
| Sync gap / prior launch age P95 ticks | 7 / 12 | 7 / 12 |
| Held deadlines / observed total ms | 33 / 2682 | 14 / 1027 |
| Worker after five median ms / MB | 80.62 / 19.91 | 87.39 / 19.56 |
| Sampled heap GB after five | 1.65–2.96 | 1.68–3.22 |
| Collection timer median / max ms | .035 / 8.31 | .039 / 6.12 |
| TPS | 50.45 | 47.79 |
| Main work P95 / max ms | 5.45 / 215.11 | 5.41 / 26.02 |
| Main frames over 100 ms | 1 / 4030 | 0 / 1134 |

- `20261214_062946_521_fc1e20fb56924808bdcaa16b164acba7`. 150/150, 600 joins,
  13 references within .002505 Pa / .00001992 Q. Spin zero from
  132. Peak 1.81525 Q, .06867 m/s, 18.651–21.149 °C. No loss to
  188 buildings, 42,980 HP or 271 roofs on 899 observed ticks.
  Disjoint pressure from zero to −662.05470 Pa. Thermal −670.82640,
  wall air +21.17956, negligible velocity, estimated diagonal
  −12.41119, remaining +.00333 Pa. Mean cooling 2.170876 °C
  between stage windows and .000142 °C through projection.
  Bathroom change −548.84241 Pa, thermal −562.20142, wall air
  +27.12938, estimated diagonal −13.77403, remainder +.00365.
  All five stages joined at 24 and 20 cells respectively over 150
  updates. The excursion follows thermal forcing. Keep the diagnostic
  and D questions of producer validity and lagged air exchange.
- `20261214_063108_287_c8394aee031141b4b5923886913b5683`. 40/40, open/close
  at 66/186, observed 72/192. Two reversals before opening and
  none while open, insideB −.33164 to −.02267 Q, B extrema
  −5.451 to +4.343 Pa while open, min 20.49385 °C through tick 240.
  Screen passed. Regional .07565 m/s, 20.1329–21.1448 °C.
  All 131 buildings, 30,480 HP and 189 roof cells unchanged over
  239 tracked ticks. No independent pressure credit on timing arm.

No nonzero tracer, service adoption or sustained throughput claim.
Keep [251](251-b10-elapsed-vent.md) as the earlier matched comparison.
