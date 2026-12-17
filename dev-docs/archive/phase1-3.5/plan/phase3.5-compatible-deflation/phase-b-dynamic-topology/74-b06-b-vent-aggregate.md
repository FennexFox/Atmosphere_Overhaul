# B06-0010 — bounded vent aggregate refinement

Read [73](73-b06-b-vent-affine.md), [71](71-b06-aggregate-assembly-contract.md),
[59](59-b04-closure-and-b05-handoff.md), and the [master plan](../00-master-plan.md).

## 0009 reviewed evidence

Archive `AO-phase35-b06-0009-20261209T020934Z-084a7872.zip`, SHA256 `68cfca2f35c6e7da7e82f959f9da1389c5f0c91f1e17b62c4ef2015f49ffadbe`. Outer 157/157, inner
431/431, source blobs 63/63 verified; submitted managed suites PASS, Python
734 PASS/2 skipped; RW17 build/deploy PASS, DLL MVID `48cf3e76-d976-437f-8dc8-4bf8d5ecbdd4`.
All 5 arms 200/200 cycles, 160 exact affine Record/queue pairs; 24 actual
represented direct references independently recomputed, matching submitted
metrics. All four trajectory screens and all selected original duct-group
projected screens pass. Closed and FanRamp 12/12 reference samples PASS.
Open solve 1 and Cycle solve 11 fail the frozen reference gate (other 10/12
samples PASS). Max pressure error 20.16319 / 119.66909 Pa; max normalized
residual .02617616 / .15552468 Pa, flow error .07106948 / .42021465 Q.
Retain OPEN/CYCLE HOLD. Native 303.724 s, total 345.36 s. No repeat of passed
Closed/FanRamp/control merely to reproduce them. 0008 legacy defect is not
observed in 0009 affine Open (peak Q 1.42461 vs legacy 27.870; exact Record).
Not a physical or general stability verdict.

Both failed rows peak at cell 7092 (bathroom). Cycle 11 represented residual
sums for bath/ported room/vent +.09902398/-.09903835/.0000143726 nearly
cancel in one 31-cell indicator. Frozen terminal-row diagnostic (external
`review-0009.json`): same represented operator and completed pressure,
24 **additional offline** red-black/port sweeps and corrections at 8/16/24.
Current basis max error 18.57257/110.23866 Pa; splitting the 31-cell support
by existing native aggregate rule (15,15,1) gives .000029927/.001144215 Pa.
Corresponding max flow error .000000159846/.000000480044 Q. This is not
Native replay, actual coefficient evolution, exact interval proof or
transport evidence; one immediate correction alone may raise local residual.

## 0010 trial (NOT RUN)

Explicit `B06VentAffine OpenAggregate` and `CycleAggregate` requests use
same `v3-b06-vent` isolated family but distinct `b06-vent-v2-aggregate`
Record/queue identity. Original four arms and inspector remain replayable.
Same B v4 bytes, schedules, SOR24, omega, pressure/flow limits and reference/
trajectory screens from 73. Refine **only** the admitted open third duct
support using actual `aggregateOf`, ranges and membership under current
lease. No new eligibility predicate, no Legacy enclosure stage, no extra
correction, no changes to Y/F0 or physical transport. Original support and
port mapping remain separate evidence. Open basis 6 disjoint groups
(35+35+15+15+1+163 = 264 cells); closed unchanged 5 groups/263 cells. Reuse
`BuildAggregateBasis` complete partition/cap guards, check membership at
all update boundaries and before Record. Reject incomplete/stale partition;
no truncation or fallback. Preserve 16 group/4096 cell cap. Actual refined
membership and per-correction group counts exported. Independent reader
checks exact fixture partition, full coverage, selected topology via existing
native aggregate rule and each refined group's terminal projected residual
with the existing 1e-4 solver-units limit; original three duct projected
sums remain mandatory. No tolerance widening.

Two independent 40-cycle runs, OpenAggregate and CycleAggregate. 80
Record/queue pairs, 1920 frames, 240 corrections, 480 update boundaries,
12 selected sparse references. Build/tests once. Native ~60–100 s per
arm (0009 61.524/63.053 s; 1009/1035 ticks), expected total ~3–4 min.
Stop on structural/launcher failure; preserve well-formed quality HOLD
and continue independent arms. No automatic retry/commit/push. R01,
longer R03/R04, affine temporal, deferred powered Jacobi, general aggregate
policy, integrated A/B and D, R10/Jet physical HOLD remain OPEN.

## 0010 reviewed result

Archive `AO-phase35-b06-0010-20261209T022357Z-8f6b8331.zip`, SHA256 `ed1a33af153fce3f06cb0a79937c649fed71d2cf8205daecc16c9ca26260b55f`; outer 128/128, inner
204/204, source blobs 64/64 independently verified. Submitted four managed
projects PASS, Python 736 PASS/2 skipped; build/deploy PASS. DLL MVID
`442012ce-1594-41da-aa40-c9eabe054225`, SHA256 `D4967738172920ECA5AC199FDE6097F5CE9BF9768AFF8A7F172226083B7C9CD9`.
80/80 completed cycles, 80 exact Record/queue flow pairs, 80 actual coarse
partitions, 1920 sweep frames, 240 coarse attempts with no skips, epoch 1
throughout. Twelve sparse references and original/refined projected sums
recomputed independently and match submitted values. Full common inspector
not independently rerun here. Open solve 1 max error .004234684 Pa;
Cycle solve 11 max error .011055717 Pa, both formerly failing. Max error
across all six samples .036559559/.034750489 Pa, maximum flow error
.00000452650/.00000508640 Q. All frozen reference and physical screens PASS:
max gauge 200/256.63852 Pa, wind .062074/.159842 m/s, min temp
18.69569/18.72715 C, max Q 1.416134/1.491954. Native 60.003/59.414 s,
1005/970 elapsed ticks, total 159.177 s. Accept bounded aggregate refinement;
no universal convergence, mass/energy or production verdict. Preserve
0009 failures and 0005 R10 thermal HOLD, 0011a Jet HOLD. No generic cap policy
or integrated A/B closure yet. Next [75](75-b06-remaining-controls.md).
