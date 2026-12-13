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
