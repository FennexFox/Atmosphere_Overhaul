# B10-0129 — bounded passive R02

## Decision and preflight

Under 0099 preserve [189](189-b10-immediate-r02-native.md) and
[190](190-b10-immediate-r02-entry.md). Neither ran the changed worker.
On archived cycles 1/20/40/100 for each layout, AO-DuctDiagnostics/
ao129-preflight used the 244 source-linked binary, archived Pn,
represented terminal rows, fixed omega 1.65 and frozen callbacks.
B2 peak raw 15.669493 Q reconstructed, B raw 23.504240 Q confirmed
and rejected on WorkingOnly. Only that first B input used the 243
detached Immediate projection. Worst errors against independent
sparse references across four snapshots per layout were .00038127 Pa
and .000011162 Q on B2, .00002275 Pa and .000000425 Q on B.
No archived omega, live Choke, Record or delivery credit.

## B2 budget

One isolated RW1.7 1.7.5028 rev893 launch. Use 189 B2 v1 preparation
EB3B805BE4F9889ACB9996D81194DCD68B35518E9B6D9DA9B2FBC0C2A67D158C,
replace -B10ImmediateGmres by -B10BoundedR02, add -TimeoutSeconds 180.
Default 200/200 Pa, Normal unheld six-tick request, no warmup, 100
cycles, 24 exterior pairs, seven windows and six callbacks per solve.
Expect 1–2 min based on 189 and 249. Require WorkingOnly throughout,
2000 Pa / 20 Q and 6 Q Record. No floor or tracer. Stop on guard,
membership, schedule, collection or reference failure. No retry.
Default and isolated builds, 31/31 managed regression groups and
launcher checks (two valid, ten invalid) passed before launch.
Three-room entry remains separate.

f26e5cf, 20261214_023045_876_49fd9d9bea8448c58af4279dc5481082
failed during bootstrap before any solve. The new replay check required
a direct fixture classifier restricted to C scenarios. Include the
exact passive R02 replay in that classifier, retaining the ordinary
dispatch, base hash, component, clock and conflict checks. One new
B2 launch with the same budget above after rebuilding, stop on failure.
Closed the failed disposable client after checking path and save root.

## B2 outcome

07e4d27, MVID ecbd8f55-ece4-4199-8547-ee6519a015b7, SHA-256
D0E773289FAA4B5B66CF91597DE745EDDBDD57DE6F3BE4B6895FC1105F2D86D4.
Run 20261214_023207_253_5841e07ed22141e48846737500f62afc,
`inspect_b10_immediate_r02.py ROOT --bounded`. 100/100 collected.
234 direct rows, 2,764 nonzeros, 100 builds, 2,400 pairs, 700 windows,
600 callbacks. Epoch one throughout, no floor, coarse or MIC.
All 300 exact/Record/synchronized flows agreed. Peak 2.118243 Q.
The three ports, two 35-cell rooms and disjoint 163-cell group match.
Max sampled errors .00250410 Pa and .000017169 Q. Joint projected
residual max 9.079e−7. Final ductRoom/A means −1.28752/−1.27466 Pa.
Historical frozen cycle 100 in the disjoint group already reached
+603.60 Pa in 189 and +579.38 Pa in 190 with matching sparse results.
Separate ported trajectory from whole-grid peaks. Physical HOLD.

774 source ticks versus 600 represented, sync at 783, 22/99 gaps late,
worker median 79.18 ms, launch to sync P95 150.10 ms, 60.04 TPS.
No nonzero species or cadence credit. Discovery ran 1,130 tests with
two skips. Retained historical results and bootstrap failure.
