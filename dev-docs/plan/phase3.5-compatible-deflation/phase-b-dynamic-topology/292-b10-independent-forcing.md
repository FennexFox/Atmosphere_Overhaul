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
