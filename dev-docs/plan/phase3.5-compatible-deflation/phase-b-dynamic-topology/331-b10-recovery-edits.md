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
