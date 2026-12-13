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

## B v1 budget and entry contract (0130)

The archived correction from 190 is a regression-only entry, not a
relaxation of WorkingOnly. On solve one require the pinned three-room
hash 82DC17A332FDEFC785F0BE09B3E6D1426C1325719671126A0389CF4F4BFBE385,
three exact 35-cell groups, four distinct open ports, one component,
zero offset, 2000 Pa/200 Q detached inspection and a genuine raw
WorkingOnly rejection. Use one Immediate factor, six Krylov steps
and one stored projection on the detached copy. Recheck flow and
2000 Pa/20 Q on that store before any exterior sweep. Count all
projection work separately. Continue with 24 pairs, seven windows,
six callbacks. No inherited seed permission on subsequent cycles.
The isolated entry never supplies an ordinary map policy.

AffinePortLayout Release passed with and without B10BoundedDispatchTest.
New controls include 40 Q ordinary rejection, 201 Q detached rejection,
invalid topology and policy, first store, full continuation and injected
late rejection with original caller arrays unchanged. Both RW1.7 builds
passed, launcher checks three valid and ten invalid.

One new isolated B v1 launch with 189's B preparation, same B2 command
above except -Fixture B. Normal unheld, six-tick request, zero warmup,
100 cycles, 24 pairs each plus the single seed projection. Expect 1–2 min
from 190 and 0129, timeout 180 s. Same Record limits, four independent
terminals, cold launch and stop conditions as B2. No floor, retry,
reduced seed, special clock or permission to accept high starts outside
this replay.

## B v1 outcome

7c5bf4e, MVID 49bb8be4-a0cf-482a-8685-ad758f4310d3, SHA-256
73D40462DDA8AEC77AB58A8C6786C43D2F3DCA405E77B953B758B39C3339638E.
Run 20261214_023605_836_281d6ab5d76a419fba44a9cb40827af3.
Same --bounded inspector. Independent entry review plus a managed
evaluator disagreement stopped before continuation with inputs intact.

Raw 23.50424018 Q. The single detached factor took six Krylov steps,
eight full products, seven grid solves and fourteen projection products.
First store 19.274121 Pa / 1.51417497 Q. Maximum later raw 2.08748413 Q.
100 bounded builds (269 rows, 2,981 nonzeros), 2,400 pairs, 700 windows,
600 callbacks, epoch one, no MIC or floor. 400/400 port joins match,
peak 1.513794 Q. Three exact rooms and the auxiliary group match.
1/20/40/100 max errors .00015810 Pa / .000016316 Q and maximum joint
projected residual 6.906e−7. Final room means −1.60647, −1.59385,
−1.56916 Pa. 798 source ticks versus 600 represented, sync at 807,
24/99 late gaps, worker median 86.02 ms, launch to sync P95 199.15 ms,
59.06 TPS. As on B2, the clock includes selected snapshot overhead.

Retain the changed-path passive numerical and synchronized-flow evidence
for both pinned replays. The original ordinary rejection stands.
No general seed exception, matched elapsed history, nonzero delivery,
physical approval or playable cadence follows from these runs.
