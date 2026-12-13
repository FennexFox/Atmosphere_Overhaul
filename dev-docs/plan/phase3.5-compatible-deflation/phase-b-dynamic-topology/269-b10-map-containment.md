# B10-0150 — actual bounded map containment

## Question and budget

[136](136-b10-ordinary-fault-probe.md) exercised a different worker
and graph. [260](260-b10-bounded-map.md) synchronized the FullFan
receiver without a fault. [267](267-b10-endpoint-owner.md)'s managed
receiver cannot establish the real packed transfer or handle ownership.
Use the 260 first cycle as nominal. Do not repeat its 40 samples.

Under 0099, authorize two serial isolated 1.7.5028 rev893 launches,
one per boundary, same bounded Release DLL and 260 base SHA. First
AfterQueue, then AfterDrain only after the first is accounted for.
Normal six-tick target, no hold, no pacing, no save, 200/200 Pa,
zero warmup, target 40 but exactly one attempted 24-sweep cycle per
launch, seven windows, six callbacks, zero completed cycles. Estimate
1–2 min per client from 260 and 268, timeout 180 s. Use isolated
RunRegression.ps1 -Fixture B -FixtureBase BASE -Solver RhsOnly
-B10BoundedPowered -B10Delivery -B10MapOwner -B10MapFault AfterQueue
-FanSchedule '0:100' -GrillePort outside -GrilleSchedule '0:1,10:0,30:1'
-Measure 40 -CloseOnCompletion. Change only the fault for AfterDrain.

Require 136's ordinary quarantine, paused settled tasks, retained first
failure and unchanged launch and synchronization counters. Observe the
same graph, step, amount array, packed cells, requests and outstanding
gives before the actual save-entry guard and after one quarantined tick
entry. Join to 260's first four port payloads. The worker fault must
retain one pending step and no tracer writes. The collector fault must
retain the installed amount and accepted writes with an empty queue.
No observer may synchronize a failed cycle. Stop on first discrepancy,
missing fault, unexpected exception, completion or identity mismatch.
No retry, fallback, unpause or clearing the latch. No credit for full
save cancellation, fault rollback, recovery or gameplay timing.

## Result

d2c4520, MVID da5e9476-41e3-4c22-a733-de268f4201a3, SHA256
EDF8B75B72B82F2231CB671F68AC9EAE553410E0E86BCF79BECB233974CDCD1E.
Default and opt-in Release builds passed with six and five warnings.
Run inspect_b10_map_fault.py ROOT NOMINAL --mvid MVID --sha256 SHA,
using 20261214_024843_625_8d201bcb498a4fc58dc15c9a16ea1e7a from 260.

- AfterQueue 20261214_041152_978_da480f50aa9a415396be94df25786081. Worker fault at the
  original publication boundary. Tick 42 observation, one exact step
  pending, prior amount reference, neither packed change nor tracer
  transfer. The tracer is seeded only on drain.
- AfterDrain 20261214_041244_315_c6e55555254a4df69144b4a743407fda. Tick 43 observation,
  worker succeeded and collector failed. Empty queue, installed amount,
  packed smoke 95/255/0/1 with five taken and one given. Outstanding
  gives 3.504949083 and .495022086 and fractional take request
  .682069789 matched the first nominal drain. Aggregate node observation
  302.730918757832 repeats chain samples. Do not sum it as distinct
  gas stock.

Both matched the four nominal port pressures, flows and .200000003
single-substep interval. Both retained the first fault, paused and
rejected the save guard. Tick 6 launch, sync -1 and zero completions.
The observed step identity, four packed words, tracer receipts, handles
and clocks were unchanged through one quarantined tick entry. Both
receipts passed independent review. No claim about arbitrary species,
mid-drain exceptions, whole-cycle restoration or Scribe cancellation.
Python discovery ran 1,170 with two skips. Retired the isolated
selector and fault observation at this boundary. Retain d2c4520
for attribution and the standalone inspector for reanalysis.
