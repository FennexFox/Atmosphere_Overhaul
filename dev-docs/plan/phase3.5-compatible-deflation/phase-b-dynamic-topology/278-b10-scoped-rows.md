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
