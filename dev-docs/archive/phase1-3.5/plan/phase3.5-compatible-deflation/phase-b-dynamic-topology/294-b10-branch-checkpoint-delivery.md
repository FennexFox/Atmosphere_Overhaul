# B10-0185 — independent branch with pending smoke across load

[266](266-b10-branch-checkpoint.md) handled an empty ledger.
[293](293-b10-branch-delivery.md) stopped without saving. Under 0099
exercise 0098 on this branched hardware. Preserve the empty control and
the straight-through checkpoint cases. Do not withdraw, re-seed, edit,
release or transfer anything to a replacement device.

Independent review found that the interval veto would also reject the
staged terminal write. Keep the veto except for the exact paused call
after regression ownership ends. Before teardown bind the original graph,
map, grid and all four packed words. Recheck at the queued attempt,
preserving the independent single-use and publication guards. Do not
rely on Harmony prefix order. Failure must not signal successful save.

## Budget

At most three serial isolated 1.7.5028 rev893 clients on one Release
DLL, fresh disposable copies. No change to gameplay, clock or save
policy. Normal six-tick target, 0.2 s and 24 paired sweeps per update,
seven windows and six callbacks, no warmup. Stop on the first failed
ownership, ledger, clock, guard, numerical, edit, safety or receipt
check. Inspect existing bytes for audit failures. No unchanged retry.

1. Pinned [293](293-b10-branch-delivery.md) v5 held command plus
   -B10SaveCoast. 150 cycles, 900 ticks, 3,600 sweeps. Require all
   delivery and source checks, 13 references, shutdown and a single
   staged write. 15 s hold watchdog. Estimate 90–150 s from 266 and
   293 including audits, timeout 240 s. Inspect with --delivery-checkpoint
   in place of --delivery, and in the coast checkpoint audit.
2. After verified capture only, -Fixture BIndependent -B10RestoreCoast
   -B10Delivery -CheckpointRun CAPTURE. Require identical paused tick,
   bytes, devices, four packed ports, balances, take requests, node and
   flow history. No fixture initializer. One ordinary unheld trace-free
   update on the next eligible multiple of six, within 120 ticks.
   Check the queued gas, reconstructed mixer, accepted reads and
   recollected balances. Estimate 70–120 s from 266, timeout 210 s.
   Measure the cross-load launch gap separately. This settled checkpoint
   does not implement a partial clock or promise uninterrupted service.
3. After restore only, [292](292-b10-independent-forcing.md) held B v4
   elapsed vent, 40 × 24, 240 ticks. The save guard on this build also
   protects this arm. Require the two original elapsed requests and
   signed response, timing and damage checks. Estimate 1–2 minutes
   from 292, timeout 180 s. No new numerical credit from timing mode.

## Protected capture and first drain

593ab75 Release, MVID 3ed73eec-d5a1-49d4-b460-054f45ab0644, SHA256
BC0BE89B61153D43D008D6C19BD6B4B8D04FEAE9F6D3FEFD35592B60910A9130.
The offline test and restore marker check were tightened outside
the DLL. The guarded checkpoint and delivery audits passed.

- Capture `20261214_064443_467_a05aad50820b493dbb448a23f199bb37`.
  150/150, 600 joins, 13 references within .002505 Pa / .00001992 Q.
  171 taken, 169 given, 17 saturated opportunities. Spin zero from
  132. Peak 1.81525 Q and .06867 m/s, 18.651–21.149 °C. As in 292,
  retain 662.064 Pa diagnostic, unexplained stage remainder +.00324 Pa
  disjoint, +.00371 Pa bathroom. No structural loss over 899 ticks.
  900 source / 900 represented, sync age 4–6, 44 holds totaling
  2390.56 ms. 51.12 TPS, main P95/max 5.15/54.99 ms. Post-five median
  worker 80.29 ms / 19.91 MB, heap 1.67–2.92 GB. Median collect .239 ms.
- Saved at tick 906, hash
  A74789AE34A5746C7D47621F0006153DBD2E0040EE14F86EF9DA66A4258DECC3.
  Restore `20261214_064626_657_fdbf2fdb8749430f99980e4333bc65a4`. Outside
  receiver gated before release. Offline verified all four paused words
  (150,117,54,32), all 65 nodes, device and passive chain history,
  take requests and original balances (.32229620, .83263697,
  .69200552, .15294822). By drain the words were 39,31,15,7.
  Do not charge intervening grid changes to that drain. One substep,
  Q −.057309, +.125241, −.043442, −.024490. Exactly zero whole
  takes and gives as predicted. New offers .000051748, 0, .000039227,
  .000022114 retained with prior debt. No queued step left. No whole
  repayment credit here. See 286 for that distinct case.
- Last launch 900, save and pause 906, ordinary launch 912, sync 942.
  The update represents six of twelve launch-to-launch ticks, then
  finishes 24 ticks past the next deadline. Settled state survived.
  Continuous timing and save compatibility remain open.


## Same DLL elapsed vent

Third and last client `20261214_064737_497_4682f71d785d4cd9a8bf45df7c217318`.
New receiver preflight work in the source tree was outside the deployed
DLL. audit_b10_elapsed_vent.py ROOT --interval-gate passed. Ticks 66
and 186 serviced immediately, visible 72 and 192. Two earlier damped
insideB reversals, zero while open, −.33164 to −.02267 Q. Open B cell
extrema −5.451 to +4.343 Pa. B minimum 20.494 °C (.506 °C cooling),
peak wind .04788 m/s. All tracked structures intact over 239 ticks.
240 source / 240 represented, sync age 5–6. 12 holds totaling 1132 ms,
46.87 TPS, main P95/max 5.62/28.61 ms, median collection .038 ms.
Post-five worker median 79.82 ms / 19.56 MB and heap 1.68–3.27 GB.
Timing controls only. Both layouts required the isolated deadline
prototype. Neither demonstrates unheld playability. Python discovery
ran 1,222 with two skips. All three launch allowances spent.
