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
