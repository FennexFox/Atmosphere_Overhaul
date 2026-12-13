# B10-0143 — independent stopped branch checkpoint

## Delegated test under 0099

[253](253-b10-powered-recovery.md) has no saved branch and
[262](262-b10-first-restored-step.md) restores a spinning straight-through
R07 fixture with outstanding gas. Determine whether one build can
both resume a settled independent branched graph with no payment
and preserve the original signed vent response. Keep the nonempty
R07 obligation separate. No production clock or persistence adoption.

The source-linked Scribe check uses 65 actual fixture nodes and
reorders the unseeded hardware on reconstruction. Require bitwise
next passive response and flow. Default and opt-in builds passed.
Keep the explicit capture, SHA, same binary, paused load, single
writer, original hardware and one-step constraints of 262.

Up to three isolated 1.7.5028 clients from one Release DLL with the
253 flags. Normal without holds, zero warmup, nominal six ticks,
200/200 Pa, 24 sweeps, seven windows and six live checks per solve.
Stop the batch on the first identity, guard, inventory, work, safety
or execution error. Retain receipts and inspect existing bytes on
tool discrepancies. No automatic repeat.

1. BIndependent v5 prepared save and 253 arguments plus -B10SaveCoast.
   150 cycles, 3,600 sweeps, 13 selected references, 600 ports,
   structural and source records. Save once while paused after the
   final drain. Check zero command, spin, concentrations, takes,
   gives and empty ledger, ordered hardware and two flow histories.
   Allow 1–2 min plus 20–40 s from 253, timeout 240 s.
2. Only after a verified capture, -B10RestoreCoast -Fixture BIndependent
   -CheckpointRun CAPTURE. Verify identical paused bytes and tick,
   no replay, injection, command change or artificial payment. Require
   exactly one trace-free ordinary 24-sweep solve on the first eligible
   multiple of six, sync within 120 ticks of load. Estimate 1–2 min
   from 262, timeout 180 s.
3. Only after both pass, use [254](254-b10-current-vent.md) B v4
   stopped fan, elapsed open/close at ticks 66/186, 40 timing-only
   updates, 960 sweeps. Measure publication delay, signed flow,
   pressure, temperature, wind, structural outcomes, cost and clocks.
   Reuse the earlier Legacy comparison only as history. Estimate
   1–2 min from 254, timeout 180 s.

## Native evidence

Release e33740e, MVID 7ddd3b74-a999-4acd-90f8-6cd1bdb0da7b, SHA256
B572050289F588635BCF3F53C9C3682050AFE464DE97015AEA26631F9252AB7E.
Only test-side synthetic receipt additions after build. Inspect with
audit_b10_coast_checkpoint.py CAPTURE RESTORE, inspect_b10_coast.py
and audit_b10_coast_sources.py on CAPTURE.

- Capture 20261214_034905_680_ab525e05d2684dbcbe3775913ef9d160. All 150 direct
  solves, 13 selected reference and projection checks and 600
  Record/queue/sync joins passed. Maximum errors .002505 Pa and
  .00001992 Q. Spin zero from 132. Peak 1.81525 Q, .06867 m/s,
  18.270–21.149 °C. No damage or structural changes to 188 buildings
  and 271 roof cells. Disjoint final mean −770.782 Pa, bathroom
  −731.441 Pa. Keep diagnostic 500 Pa exceedance. Bathroom change
  −652.765 thermal +37.575 delayed air −16.255 estimated diagonal,
  negligible velocity, +.00443 Pa remainder. No physical clearance.
- Source/represented 1128/900, 38 missed slots, 58.31 TPS, P95 age
  22 ticks, gap 13. Main work P95 5.256 ms, max 199.649 ms across
  4,321 frames. Worker after five median 76.37 ms and 27.24 MB
  including instrumentation. Heap 1.66–2.95 GB.
- Restore 20261214_035043_209_85d95a1df6c44941b27430540a5ab493. Saved at tick
  1135, SHA256 6C2BD8B5D444B62278C9C5BBF72AE5F5C0528694EA6BEBCDFEBF33CECEA344B9.
  All 65 hardware matches, 4,364 history bytes, last two flow rows,
  paused tick, fan 42719, spin and empty ledger verified. First launch
  1140, sync 1170, 24 sweeps, no observer, no payment, all four ports
  retained zero gas. Power and switch on with zero target. Passive
  outside flow +.08555 Q before save and +.12388 Q after one new step.
  Last pre-save launch 1128, so only six ticks counted over a twelve
  tick launch gap, as in 262. No continuous source or trajectory credit.

- B v4 20261214_035139_905_54a24042740f4768bc8ab73d67614d0d. Same DLL and settings,
  40 direct solves and 960 sweeps. Use 254's single-arm audit.
  Requests 66/186, service 72/186, publication 80/192.
  Open insideB −.41081 to −.03735 Q, no reversals. B gauge
  −13.398 to +7.398 Pa, minimum 20.598 °C. Whole run peak
  1.492 Q, .06473 m/s and range 19.875–21.145 °C. No HP, door,
  destruction or roof changes on 131 buildings and 189 roof cells.
  Source/represented 366/240, 21 missed slots, 60.04 TPS. P95
  prior age 35 ticks and sync gap 16. Main work P95 8.87 ms and
  max 34.05 ms across 1,403 frames. Worker after five median
  87.07 ms and 27.07 MB, heap 1.69–3.13 GB. No long-run credit.

## What the save did to the map

Run audit_b10_saved_pressure.py on each producer (266 and 262).
The ordinary ±303975 Pa Int16 field encodes all four original
v5 port pressures (+1.35836 to +1.40717 Pa) at code −1, decoded
−4.625 Pa. For 262 the spread changes from 293.819 to 296.875 Pa.
Replacing only these pressures in the frozen terminal affine response
after reproducing Record changes outside flow from +.08555 to
+.08332 Q (v5) and +.02162 to +.03497 Q (v4). This does not predict
the resumed solve. Duct history restoration cannot establish equal
map pressure or continuous forcing. No change to the inherited codec.
All three clients spent. No repeat or policy adoption.
