# B10-0165/0166 — bounded row lifetime

## Decision under 0099

[276](276-b10-electrical.md) spent 27.23 MB per warm worker with
39 held deadlines. The six coefficient refreshes cloned X, Z, beta,
RHS and pressure before copying the rows back into the detached solve.
Let only the synchronous bounded owner borrow those rows. Preserve a
private mutable pressure for Choke, bytewise live checks, observer
snapshots, exact row sizes, both lease checks and all epoch rebuilds.
No pool or cross-solve reuse. Keep the detached path for capture and
proof writers. Reject conflicting owners.

Managed Release at 250×250 changing X six times matched all seven
windows for stored pressure, flow, endpoint residuals and energy bounds,
seven factors and work. Three injected failures preserved caller X.
The payload avoided is 30 × 250,000 B. The initial test incorrectly
expected the **whole** allocation delta to be at least the exact payload.
It measured 7,498,016 and 7,490,912 B. Report the whole delta and check
for a reduction separately (33,648,368 to 26,150,688 B). Passive and
powered RHS changes, retained callbacks, conflicting owners, third
refresh fault, signed zero and short live row rejection passed. Updated
two obsolete bridge source assertions. Release default / opt-in builds
0 errors and 6 / 5 warnings.

## Native budget

The old [273](273-b10-held-edits.md) runs cannot check this ownership
change or attribute its allocation. Repeat its **second** pair once
on one isolated RW1.7 rev893 DLL. No new Legacy arm. Same map owner
and experimental deadline veto, Normal, 6 ticks, .2 s, 200/200 Pa,
zero warmup, 24 sweeps in seven windows. No other game client.

1. Independent v5 EndpointFan, 150 updates / 900 ticks. Full at 8,
   grille close/reopen 16/32, stop 40. 70–120 s from 273, timeout
   240 s. Check 600 joins, 13 selected references, sources and recovery.
2. Only on success, B v4 StoppedFan elapsed vent edits at 66/186,
   40 updates / 240 ticks. 1–2 min from 273, timeout 180 s. Check
   signed vent response, temperature, wind, damage and publication.

Stop on build, edit, support, task, reference, cadence, safety or
receipt mismatch. Retain 15 s watchdog. Compare worker allocation
and observed tails after the same exclusions as 273. No unchanged
repeat or policy adoption.

## Both clients spent

6c06ff3, MVID 5ed3b24e-5a33-49db-812f-d5da7011c45b, SHA256
4A1B2E0B48D579B2252963AA24507C7A99CB471DE349E26987B033D8E895D53E.
RuntimeRegression 31 groups, NativeDuctPreparation both variants,
DynamicGuardedSolve, DynamicNativeTransaction, DynamicOperatorEpoch
and AffinePortLayout both variants passed. Python discovery 1195,
two skipped. Independent review identified the short-row hazard,
now covered before any copy.

| Held Normal | v5 | B v4 |
| --- | ---: | ---: |
| Source / represented ticks | 900 / 900 | 240 / 240 |
| P95 sync gap / prior age ticks | 7 / 12 | 7 / 12 |
| Held deadlines / vetoes | 34 / 148 | 15 / 58 |
| Sum / longest hold ms | 2775 / 465 | 960 / 378 |
| Worker median MB after five, 273 → here | 27.28 → 19.78 | 27.06 → 19.56 |
| Worker median ms after five, 273 → here | 78.41 → 80.32 | 86.85 → 88.97 |
| Sampled heap GB after five | 1.64–3.22 | 2.47–3.31 |
| TPS, 273 → here | 50.51 → 50.46 | 48.41 → 48.32 |
| Main work P95 / max ms | 5.13 / 204.42 | 5.57 / 23.66 |
| Frames over 100 ms | 2 / 4021 | 0 / 1113 |

- 20261214_052158_517_631d45018ae442beb19eb9a8ea328cdc. EndpointFan stopped at 132,
  150/150, 600 joins, 13 references within .002505 Pa / .00001992 Q,
  no pending gas. Peak 1.81525 Q, .06867 m/s, 18.651–21.149 °C.
  All 899 tracked ticks retained 188 buildings, 42,980 HP and 271 roofs.
  Keep the 662.063 Pa diagnostic. Bathroom mean −548.840 Pa includes
  thermal −562.199, wall +27.129, estimated diagonal −13.774 and
  +.00355 remainder. Source histories differ slightly from 273.
- 20261214_052329_319_13aea2bc0ac04e1bb3a3adc2e42bc24a. StoppedFan, 40/40,
  elapsed commands served 66/186, published 72/192. Two initial
  insideB reversals before opening. All twenty open values negative,
  −.33164 to −.02267 Q. B min 20.494 °C through tick 240. Screen
  passed, 1.492 Q, 20.133–21.145 °C, peak regional .07565 m/s.
  The separate vent cell reached 5.81218 m/s as in 273. No tracked
  building, door, HP or roof changes.

Retain the scoped path for the reproducible allocation reduction.
Neither arm demonstrates a throughput improvement. Deadlines still
needed service, and these trajectories are not identical-input
cost trials. Keep timing, save adoption and long-term play open.
