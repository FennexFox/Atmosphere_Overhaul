# B10-0243 — unheld recovery through commanded changes

## Decision

Can the fixed 6-tick path from [330](330-b10-normal-service.md)
recover on independent v5 and on B v4 through the original vent
commands? [324](324-b10-powered-service.md) and
[325](325-b10-stopped-service.md) lacked ordered recovery. Under
0099, 0237 and 0242 keep the established unheld Normal clock and
measure from the first due boundary. Leave the amount observer
B10RecoveryAmounts out of timing builds. Keep worker safety checks.
The two vent transitions also verify all surviving active cells on
the main thread. Include this audit cost in reported frame totals
and keep them separate from production timing.

Check one admitted endpoint closure and its reopening by command
ordinal. For the stopped arm keep requests at real ticks 66 and 186.
Independent review caught a chronology error in applying a new vent
to an older queued cut. Apply at the first free launch for the
requested six-tick input end, after all older receipts, never on a
cut ending earlier. Also report the historical first physical launch
test explicitly. Preserve a miss on that measure. Ordinary controls
still require the original launch. Preserve distinct request, service
and publication times. No superseded commands, wait or speed limit.

Refuse a changing cell with any queued or incoming amount, a source,
a duct port or an uncollected worker. Require the same graph, balances,
hardware and every surviving active cell's mask, pressure, temperature,
vapor, mist, oxygen, residual, leak and expansion. Record both sides
of the reset and the signed 227 diagnostics. Rebind surviving raw
offers to the verified generation and edited wall table. No physical
redistribution, species payment or general topology credit.
Keep 264 FAIL and pressure HOLD. RW1.7 default, isolated and separate
amount builds, linked 323 sources, 32 regression groups, map admission
and 1,278 Python tests with two skips passed.

## Native budget

At most three serial clients on one isolated 0104 Release DLL with
B10NormalRecovery, no solver trace, 200/200 Pa, Normal, no gate.
Use 24 pairs in seven windows and six refreshes per bounded step,
.2 s at each update. No repeats for noise.

1. Pinned BIndependent v5 EndpointFan as 324. 150 updates, fan
   0/100/0% at completed 0/8/40, insideA close/open at 16/32.
   Expect 70–120 s, timeout 240 s. Check 600 port joins.
2. B v4 StoppedFan as 325, 40 updates, edges above. Expect
   1–2 min, timeout 180 s. Check 160 port joins and reset receipts.
3. Only after intact stopped receipts, same-build B v4 Legacy
   40-step control for the matched elapsed comparison, unchanged
   commands and pressure settings. Expect 1–2 min, timeout 180 s.

Stop the affected path on eligibility, input, clock, accuracy, safety,
owner or command failure. Check archived rows before spending more.
Keep chronological stops and scope limits explicit. Verify each
completed arm with audit_b10_recovery_service.py and use
audit_b10_elapsed_vent.py for matched elapsed observations.

## Results — 0243 closed

d75496f, 1.7.5028 rev893, MVID edcef3cc-da3e-40ff-bab4-78d8024eb4a9,
SHA256 4618EE57C5C9544B8AA86BCC008D87CFF2DA9491DFA283F9C50875668FE6B2FB.
The amount observer was absent. The docs-only f18c864 HEAD change
prevented Legacy launch at preflight. Ran its unchanged launcher
from a local checkout of the exact build revision.

| Arm | Isolated root | Outcome |
| --- | --- | --- |
| EndpointFan | 20261214_123113_206_59874674c67646b2a06ee48dd86483c6 | Abort 304, launcher 1 |
| StoppedFan | 20261214_123420_301_43e3794c8a7948c0825fb94ed568a8fa | 40 receipts, launcher 0 |
| Legacy | 20261214_123549_621_10b7577a9e5f479aa300d1494f2d6003 | 40 receipts, launcher 0 |

**Independent failure.** 49 committed through 294, sync 298. The
worker for 300 completed. Collection encountered dirty map data and
refused refresh with the claimed cut and duct batch still pending.
No replay, no safety or completion credit. Verified the terminal
quarantine, path, start, root and MVID before closing the failed
isolated client. No hook origin in archive. Independent review
confirmed that building, terrain, roof and door hooks are wider
than the fixture census. Do not infer a harmless notification.

**Vent chronology.** Requests at 66/186. First physical launches
71/186 both missed. Serviced on ends 66/186 at ticks 135/235 and
observed 144/242. 12/9 queued at edits. Both resets preserved 59,001
active survivors and gas balances. Cell 7345 signed weights
+4.48115549/−4.48474922, weighted temperature +93.93703/−92.79545,
vapor +12.06672/−12.11028, oxygen +94.10427/−94.17973, mist zero.
At close the inactive side retained leak −1.3147742e−9 and expansion
−3.257076e−5. No redistribution credit for subsequent clearing.
These are diagnostic weights, not physical conservation.

Both auditors above joined 160 port publications and 235 matched
ticks with one shared launch/source slot. During common serviced
and published opening (144–185), Legacy insideB Q ranged −22.453
to +27.120 with four adjacent reversals and 13.849 °C minimum.
Bounded Q ranged −.33164 to −.02267 with zero reversals and
20.619 °C minimum. No observed bounded structural loss. This shorter
overlap cannot replace [325](325-b10-stopped-service.md).

59.365 TPS overall. Main work P95 12.029 ms, max 63.646, one over
50 ms. Audited transitions included. 240 represented, 276 observed,
280 elapsed. Six cuts queued and four partial ticks. The 34 steps
after six gained 27 ticks (204 represented vs 177 between launches)
but did not clear the earlier deficit. No 0237 recovery pass. No
repeat to seek lower latency.
