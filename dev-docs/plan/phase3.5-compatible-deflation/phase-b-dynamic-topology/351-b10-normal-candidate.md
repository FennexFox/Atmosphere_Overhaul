# 351 · Normal candidate after the edit and save changes

## Decision and budget · 0265

Does the [350](350-b10-stock-connection.md) candidate still correct
the original symptom and recover useful Normal service on both maps?
The changes to the opening, edit, launch and stock save paths since
[338](338-b10-stopped-recovery.md) prevent treating its earlier pair
as this DLL. 350's injected smoke arm cannot establish unseeded behavior.
Use the 2783eb4 RW1.7 Release sources without the external observer.
Reuse unaffected references, delivery and guard checks. No tuning.

Under 0099 and 0263, at most three serial isolated launches. Reuse
338 inputs, settings and existing service observation. Unheld Normal,
200/200 Pa, 6 ticks / 0.2 s, 24 pairs, seven windows and six refreshes
per candidate update. No forced delay. Separate six startup steps from
warmed costs. Report observed costs including instrumentation.

1. B v4 StoppedFan, vent at 66/186. 150 steps through 900 represented
   ticks. Require actual edit order, payment and clearance.
2. With usable evidence run the same B v4 Legacy SOR24 baseline on
   this DLL, 40 steps, same requests. Compare common elapsed ticks.
3. BIndependent v5 EndpointFan 150 steps, fan 0/100/0 at 0/8/40,
   insideA close at 16 and reopen at 32. Audit command order, all
   flow joins, service recovery, thermal, pressure, wind and damage.

Estimate 70–120 s per arm from 338, timeout 240 s each (180 Legacy).
Stop the affected comparison on any eligibility, integrity, safety,
ownership or receipt failure. Preserve any missed deadlines or screens.
Keep 264 FAIL and the independent room pressure HOLD. No speed policy
or new performance gate. No repeat for timing noise.

## Result · all three launches spent

A manifest/HEAD mismatch stopped before launch. Only documentation
changed from 2783eb4 to 63b1829. Rebuilt at 63b1829 for all three
unseeded runs, RW1.7.5028 rev893, MVID caa472e9-bb03-4e1f-acc2-28bebe281358,
SHA256 F6448963A41EE205EF6FB6E3426E75FCEE3DEA7BD3E3B737E5D4D65EFCBFAC48.
The seeded 350 DLL has different identity. Neither build includes the
external observer in the candidate assembly. The only differences between those commits are documentation.

| Arm | Isolated run |
| --- | --- |
| Vent | 20261214_160348_836_608cc61c08c649cc8045e26a792b33cd |
| Legacy | 20261214_160503_846_f3deb0b19e904712b17114b108e075cd |
| Independent | 20261214_160605_622_5a58d756b05042a8a66f25f07e34224d |

Run `audit_b10_recovery_service.py ROOT` for each candidate and
`audit_b10_elapsed_vent.py LEGACY VENT --output REPORT` in
Tests/RuntimeRegression. The 235 matched game ticks (6–240) include
only one shared launch and source interval. Use independent references
for equal-input accuracy.

| Both published open, ticks 124–189 | Legacy | Candidate |
| --- | ---: | ---: |
| InsideB adjacent open reversals | 6 | 0 |
| Signed standard flow, m³/s | −22.079 to +27.073 | −.33164 to −.02267 |
| Room B gauge, Pa | −2702.36 to +904.77 | −5.45 to +4.34 |
| Room B minimum, °C | 13.903 | 20.619 |
| Room B maximum wind, m/s | 2.295 | .0479 |

For pressure and wind, use the latest synchronized B row at each
matched tick. Common serviced interval 115–185 also shows 8→0 reversals.
Candidate InsideB stayed negative from step seven through 150.
Whole vent screen within original limits. Open and close requested
at 66/186, served at 115/206 and visible at 124/210. Keep both first
physical launch misses and 58/24-tick response delays. Independent
fan on, close, reopen and fan off launched at 91/128/198/246 and
published at 97/132/201/249. All 1,200 queued to synchronized port
joins matched. No fan command discrepancy, observed HP or roof loss.

| Normal service | Vent | Independent |
| --- | ---: | ---: |
| Source / represented / synchronized tick | 900 / 900 / 903 | 900 / 900 / 902 |
| Late launches / peak pending including active | 38 / 10 | 27 / 8 |
| Final on-time launches / terminal queue | 97 / 0 | 86 / 0 |
| TPS after first six | 59.94 | 60.01 |
| Worker median / P95 ms | 43.93 / 80.64 | 41.44 / 72.98 |
| Worker median allocated MB | 15.91 | 15.97 |
| Capture median / P95 ms | .495 / 1.064 | .459 / .755 |
| Launch through receipt median / P95 ms | 50.21 / 95.25 | 50.09 / 90.26 |
| Main frame work P95 / max ms | 5.35 / 52.67 | 8.57 / 42.26 |
| Frames above 50 ms | 1 | 0 |
| Sync gap median / P95 / max ticks | 6 / 7 / 9 | 6 / 7 / 9 |
| Age at publication median / P95 / max ticks | 3 / 55 / 58 | 3 / 36 / 44 |

Warm statistics start at step seven and its first frame. Counters
and terminal receipts include startup. Legacy completed 40 steps at
278, 276 source vs 240 represented ticks. Timing includes service
instrumentation, with no independent peak RSS sample. Capture allocated
17.39/16.87 MB total over 150 steps. These are measured workloads.
No speed limit, zero-delay claim or throughput extrapolation.

Independent disjoint minimum −662.064 Pa and 18.651 °C, bathroom
−648.844 Pa and 18.903 °C. Vent bathroom −478.381 Pa and 19.015 °C.
Preserve [308](308-b10-ordinary-disjoint.md) physical HOLD and
[264](264-b10-bounded-fanlong.md) historical thermal FAIL. The
independent disjoint result matches the attributed trajectory in
[293](293-b10-branch-delivery.md) to the reported precision.

## Exceptional capacity · 0266

Neither run reached 24. [345](345-b10-live-vent-reload.md) peaked
at 17. Normal already collects ready work before recording more.
A second poll only helps if a worker finishes between the two reads.
Running the whole collection twice would tick gas workers twice.
Expanding the queue only delays saturation. Omitting a sample of
weather or shade frees no slot for an outstanding source batch.
Skipping reservation merges new producer activity with the prior
interval ([313](313-b10-ordered-inputs.md)). Dropping an existing
cut discards rates, points or device boundaries. Reassigning its
timestamp breaks the contiguous pending and open-tail checks used by
the current reader. General merging would require new rate, ordering,
clamp and save semantics. No economical safe omission identified.

Keep the existing last-resort containment. Sources filled all 24
slots and refused the next reservation without changing the queue,
rate cursors or pending heat, oxygen and points. Transfer linked
RequireOrdinarySaveEntry with installed Harmony and SafeSaver. An
injected quarantined owner failed before settlement and stock writing,
leaving the active file unchanged. These are separate linked controls,
not a live saturation success. No full-queue retry or new time policy.
A quarantined session cannot save new progress. Resolve this before
activation under 0266.

## Door review after the pair

A newly placed closed door can open before the old open cell is rebuilt.
Its initial closed state has never been applied. Use the dirty map
refresh for that first mismatch, retaining pending events at other
cells. On demolition, retire only commands for a missing ordinary
door at an empty cell and rebuild affected unlaunched wall tables.
A nonempty replacement cannot inherit a former recipient's commands.
No changes to the solver, pressure, timestep, transfers or save format.

VentMap linked the two guards, the existing command path, projected
mask and replacement refusal. Local RW1.7 Release builds for default,
interval, Recovery and amounts passed. Recovery build SHA256
56685CAFC515227AF9D9412F5C043FE80D36AAAE77B6791A2350E2D49DCAA27E.
Source and Transfer tests including installed Scribe, Harmony and
SafeSaver, both NativeDuctPreparation dispatches, MapAdmission, VentMap,
32/32 runtime groups and Python discovery (1290, two skipped) passed.

Independent review verified the change does not affect either reference
trajectory. Both original generic refresh logs are empty. The four
independent door changes at cells 33634 and 34634 were served at
222/426/618/822, without a dirty map boundary. The new-door and
demolition combination has linked coverage only. No further Native
launch on this delta. Keep the measured assembly identity above.
