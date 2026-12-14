# B10-0156/0157 — deadline service during edits

## Decision and budget under 0099

[266](266-b10-branch-checkpoint.md) missed 21 slots on the original
symptom. [267](267-b10-endpoint-owner.md) missed 39 on the independent
branch. The held [264](264-b10-bounded-fanlong.md) run exercised neither
edit schedule. Does the existing isolated Normal deadline veto keep
the intended inputs and edit times on both layouts without growing
oscillation, unsafe publication or unacceptable stalls? Measure the
cost of waiting separately from main-thread work. No time policy,
speed restriction, save, probe injection or activation.

Use one isolated 1.7.5028 rev893 Release DLL with the 267 flags.
Two serial disposable launches at most. Normal, six ticks, .2 s,
zero warmup, 200/200 Pa, 24 sweeps in seven windows per update.
No other game client. Stop on any identity, edit, ownership, task,
numerical, clock or receipt discrepancy, including a missed slot or
duplicate service. Existing 15 s worker watchdog. No unchanged repeat.

1. Pinned [251](251-b10-elapsed-vent.md) B v4 candidate command plus
   -B10MapOwner -B10MicIntervalGate. 40 updates, 240 ticks, 1–2 min
   from 266, timeout 180 s. Require a settled stopped fan without
   momentum and four open grilles. Elapsed vent requests at 66/186
   must reach launches 11/31 once even with multiple attempts. Inspect
   signed insideB flow, B pressure, cooling, wind, HP and roofs.
   Timing-only arm. Retain prior matched Legacy evidence separately.
2. After validation, 267 independent v5 command plus -B10MicIntervalGate.
   EndpointFan, start 0, full at slot 8, insideA closed at 16 and
   reopened at 32, stop at 40. 150 updates, 900 ticks. Estimate
   70–120 s from 267, timeout 240 s. Require all 600 joins, 13
   selected independent references, spin recovery, source and damage
   checks. Retain prior physical flags and ideal-power limitation.

## First batch stopped at independent bootstrap

Release c485ada, MVID dabdb8d2-6bcf-4d8d-a1f3-112e85f20391, SHA256
4767A747AD4FB5340D4A465BEADB4176E8CC66050278B88BE01B3A1BB2B69948.
Managed admission, 31 runtime groups, both duct preparation variants,
opt-in and default Release passed.

- 20261214_043733_524_cb36effb9c57442c9639ba93a714b40b. 40/40 StoppedFan and
  240/240 ticks. Both commands on time, published 72/192, neither
  retried on its edit tick. All 20 open insideB flows negative,
  −.33164 to −.02267 Q. B range −5.451 to +4.344 Pa, min 20.606 °C.
  Original screen passed and no HP, door or roof change. 28 deadlines
  held over 95 vetoes, 1,586 ms total, longest 399 ms. 43.07 TPS,
  main work P95/max 6.42/26.83 ms, 1,230 frames. Worker median after
  five 105.02 ms and 27.06 MB. No new reference or Legacy pair.
- 20261214_043851_025_4dcb9e96fbf74ff3966c66de6d8e3a87. Bootstrap rejected
  B10_MIC_INTERVAL before any launch. The independent fixture guard
  still excluded every clock trial. Both clients spent. No pair.

## Corrected batch B10-0158/0159

Use one held coast predicate at bootstrap, arm and clock validation.
Independent review also identified legitimate same-tick retries after
a later prefix vetoes. Retain the pending command until serviced,
independent of which prefix vetoed. A detached extraction of the
actual C# checks passed both coast modes, eleven conflicting fields
and repeated local and downstream attempts on each edit. No change
to simulation, speed, guards or scope. Python 1,180 with two skips.

At most two new clients on the corrected binary. Run step 2 above
first, then step 1 only on success. Same fixtures, commands, sweeps,
clock, estimates, watchdogs and stop conditions. The first build
cannot provide a matched pair or test the corrected observer.
Use inspect_b10_coast.py and audit_b10_coast_sources.py with ROOT
--map-owner --interval-gate, and audit_b10_elapsed_vent.py ROOT
--interval-gate. Supply --output REPORT to the two trajectory tools.

## Corrected paired results

Both clients spent. Release d479174, MVID b9060b61-3f3f-46b5-a4a1-f68c2bdce15f,
SHA256 B39BDB1050A617E3BCF8E523A67D348614BC04497888C6897B67DFA219BD8CC0.
The same experimental veto kept the six-tick launch calendar. Neither
run had a settled recheck, and neither edit deadline required a veto.
Retrial at those exact deadlines has detached coverage only.

| Normal | Independent v5 | B v4 |
| --- | ---: | ---: |
| Updates / sweeps | 150 / 3600 | 40 / 960 |
| Source / represented ticks | 900 / 900 | 240 / 240 |
| Held deadlines / vetoes | 27 / 142 | 13 / 58 |
| Sum / longest hold ms | 2840 / 494 | 965 / 392 |
| P95 sync gap / prior age ticks | 7 / 12 | 7 / 12 |
| TPS | 50.51 | 48.41 |
| Main work P95 / max ms | 8.62 / 164.72 | 8.59 / 27.67 |
| Frames over 100 ms / total | 2 / 4080 | 0 / 1152 |
| Worker median after five ms / MB | 78.41 / 27.28 | 86.85 / 27.06 |
| Sampled heap after five GB | 1.65–3.24 | 1.69–3.37 |

- 20261214_044117_221_4c5fee4b51ab453e9e10c94c209f1a51. EndpointFan throughout,
  all 600 port joins, 13 selected references, worst .002505 Pa and
  .00001992 Q. Exact stop 132. Peak 1.81525 Q, .06867 m/s, range
  18.651–21.149 °C. The damage event file is byte-identical to 267.
  All 899 tracked ticks retain 188 buildings, 42,980 HP and 271 roofs.
  Keep 662.068 Pa diagnostic. Bathroom mean change −548.826 Pa from
  thermal −562.185, wall +27.129, negligible velocity, estimated
  diagonal −13.774 and +.00362 Pa remainder.
- 20261214_044306_690_9686c06f703f4fbda26fa67f3905641c. StoppedFan throughout.
  Edits 66/186, published 72/192. Twenty negative insideB flows,
  −.33164 to −.02267 Q. B cells during opening −5.451 to +4.344 Pa,
  min 20.606 °C. Whole run 1.492 Q, .07565 m/s, 20.133–21.145 °C,
  no HP, door or roof changes. Original short screen passed.

The cost is material. No sustained performance, real power loss,
general save, wall-clock parity or released clock claim. New Legacy
pairing is absent. Keep 251 as the historical matched comparison.
Deadline service is still a prototype pending owner choice.
