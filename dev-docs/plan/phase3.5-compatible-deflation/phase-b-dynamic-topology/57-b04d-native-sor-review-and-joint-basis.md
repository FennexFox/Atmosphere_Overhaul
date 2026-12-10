# B04d Native SOR result and restricted A basis integration (0011)

> Historical B04 experiment record. Status, limits and commands below belong to their recorded trial, not the current next action. See [B04 closure and B05 entry](59-b04-closure-and-b05-handoff.md). Preserve all FAIL/HOLD/NOT RUN evidence.

Date 2026-12-08. Read [first trial and frozen limits](56-b04d-native-affine-first-trial.md),
[A technical summary](../phase-a-atmospheric-correction/22-a-technical-summary.md),
[master plan](../00-master-plan.md) and [B gate](../02-regression-matrix.md).

## 0010a actual result: execution PASS, numerical quality HOLD

Archive `AO-phase35-b04d-0010a-20261208T083604Z-37f5e5aa.zip`, SHA256
`80cc831e4a6010534c40b1785b866106f12ffa09addd8d99d4ae80042a816d36`; outer manifest 103/103, inner manifests
474/474, submitted source Git blobs 39/39, package patch/plan/checker/reference
byte-identical, no staged changes or new commit. HEAD
`1b68cd63b3cc05604f18223beb977214dd61d4ca`, DLL MVID
`1fbecefe-fd9a-493c-b42b-99a284d0b511`. Managed 93/93, Python 153/153,
RW17 build 0 errors/5 warnings. 200/200 completed cycles; 160 exact Record/queue
pairs and 40 R09 Legacy dispatch records. All pretrial physical screens PASS,
not final physical approval. Original code used v1 (duct-associated coarse only).

Independent sparse reference (original `audit_b04d_reference.py`, candidate mode)
24 selected terminal arrays, fixed 0010 limits. Reference result 17/24 PASS.
All 24 residual and flow limits pass. Peak values by arm:

| Arm | RMS error Pa | max error Pa | RMS residual Pa | max residual Pa | flow error Q | PASS |
|---|---:|---:|---:|---:|---:|---:|
| R05 | 2.816364 | 81.089374 | .014125146 | .787014042 | 1.257370 | 6/6 |
| R06 | .707708 | 18.813885 | .000347812 | .014946611 | .000083781 | 2/6 |
| R07 | .664863 | 15.304898 | .000347812 | .014946611 | .000083781 | 6/6 |
| R08 | 1.277268 | 23.741183 | .000495884 | .014882533 | .000121892 | 3/6 |

The actual terminal operator is used, not the earlier control's operator.
`reference-0010a.json` SHA256 `57bd29f1af1bce0f774428cbfdd5104f2f467a25184a9772c21681e6314e5070` (external package).
No limit widening. Failed solves R06 10/11/30/40 and R08 11/30/31.
All seven have peak error in unported, unselected, algebraically isolated
uniform-alpha zero-beta components: six in a 15-cell component at (93,29),
one in a 163-cell component at (16,12). Peak port pressure error on these
seven is at most .003506 Pa. This is not a response-skew or topology lease defect.

Offline diagnostic `localization-0010a.json` SHA256 `58d4b6d42b3916e4b7367b6c5f503314e38fb26563496c2007e3c77602a2e2e4`:
for each selected terminal snapshot reconstruct B, solve independently, find
connected components of the effective nonzero atmospheric faces, exclude any
component with a port (including closed), selected support, nonzero boundary
face, nonuniform alpha, beta, or >4096 cells. Exactly two algebraically eligible
components, 178 total cells, in each snapshot. Hypothetical *one* constant
Galerkin shift `sum(r)/sum(B)` on each, cast to float32, leaves all port cells
untouched and makes all seven formerly failing snapshots meet the pressure
screens. It is an offline terminal correction on the existing snapshots, NOT
Native A eligibility (roof, physical, vent, and native enclosure partition not
available in v1), not a trajectory, and not permission to publish those fields.
This result motivates one bounded integration test rather than a new solver.

Physical metrics (regional max gauge / max wind / min temperature / max Q):
R05 298.021/3.7323/9.5653/1.7718; R06 399.032/.05343/18.2118/1.2748;
R07 354.438/.05343/18.4478/1.2748; R08 278.461/.08075/18.6702/2.6055;
R09 294.576/.57670/19.3266/0. R05 higher wind/lower minimum temperature than
matched CoupledCoarse SOR, still inside fixed screen; R06 pressure and R08
transport peak also warrant review. Legacy is not truth. No claim of physical
conservation. All selected reference snapshots have epoch 1; update schedule
coverage does not prove actual changing coefficients on these cases.

## 0011: bounded joint basis, not a new correction family

Restore convergence on nonducted regions, an original master-plan requirement.
Use existing `ClassifyAtmosphericSupports` with actual physical pre-vent,
post-vent pre-choke and effective faces, native enclosure and aggregate
partitions, grille/nozzle exclusions, uniform alpha, roof and zero beta.
Only explicit isolated active `B04_AFFINE=v2` uses this option. Append one
constant indicator per complete eligible A enclosure to the existing duct
coarse basis (disjoint, no duplicate DOF). Use existing GuardedPortBlock
Galerkin correction with the represented float32 diagonal and original Y/F0,
not the independent historical A correction or Legacy deflation. No extra
sweeps, no change to 8/16/24 coarse or 4/8/12/16/20/23 coefficient cadence,
no change to existing 16 group/4096 cell cap, skew/energy/residual guards,
pressure/flow screens or Record/Finish. Reject rather than truncate the basis.
Reclassify after each actual coefficient update and before Record; changes
within a solve reject. Refresh selection on each preparation. Record actual
joint coverage and additional group membership; selected terminal snapshots
include raw/vent/roof arrays, independently check effective closure, storage,
interior/roof, disjointness and connectivity. Full native aggregate partition
validity remains checked by the existing A classifier, not by Python.
No blanket claim that Phase A integrated acceptance is complete.

Native v1 SOR results retained; R09 v1 dispatch untouched and not rerun.
R06, R08 first, then R05/R07, same saved fixture and 40 cycles each, stop on
first harness/guard failure. Same 24 direct-reference screens and physical
screens apply. No new tolerance tuning. Reuse existing affine D02/D04
source-linked joint port + independent smoother group tests; run existing A
support/correction tests plus 4 additional checker tests. The offline
reference is required on returned terminal arrays before final verdict;
we do not require SciPy on the Windows game machine. WeightedJacobi23 and
Native fault injection stay pending, as do physical review, B04 closure,
B05/B06/D. No automatic commit/push, no production switch, no Phase 4 work.

This is an evidence-driven integration of an existing planned capability;
no new physics, new general non-symmetric solver or additional math proof
framework. If the new basis is ineligible or fails, inspect actual reasons;
do not relax A's exclusion rules or the previously frozen quality limits.

## 0011 actual result / 0012 bounded recovery

Archive `AO-phase35-b04d-0011-20261208T085450Z-f62b9168.zip`, SHA256
`34c8e39742f7308b921cc4186712531cb2a16c2d879d08cb395ef5e7a8fd50ee`.
Outer manifest 86/86, inner 56/56, source map 40/40 independently verified.
Managed 93/93 plus A 40/40 support and 22/22 correction, Python 157/157,
RW17 build 0 errors/5 warnings, MVID `8213ad5f-85fb-49fe-88a1-4a9a84645872`.
R06 stopped after 16 completed cycles: solve/generation 17, first failing
coarse energy certificate, `recordStarted=false`, `ownedRestored=true` in
Native rejection evidence. No Record or queue for solve 17. Other arms NOT RUN.
All 16 completed solves selected both A groups (163 and 15 cells).
Independent sparse reference on available selected terminal arrays 1/10/11:
max pressure error .023657/.038184/.039114 Pa; all five reference limits pass
on each. No complete R06 or joint B04 verdict. The failed trial's actual
stored delta/energy interval is not present; do not assert true ascent or
roundoff-only uncertainty from the exception alone.

0012 policy: the coarse correction is optional acceleration, not required
for exact terminal affine Record. On the explicit affine path only, if a
finite symmetric coarse trial has energy upper bound >0, observe its scratch
pressure/flow under the same hard envelopes, then discard the whole trial
and restore the pre-coarse pressure exactly; retain the successful fine/port
sweep. Emit an explicit skipped-energy bound, null accepted energy, and
verified unchanged row/shift/flow state. The scheduled coarse attempt is
still counted (8/16/24); a skip is NOT an accepted correction. No additional
sweeps, no relaxed energy threshold, no alternate Legacy solver, no changes
to raw-skew residual guard, passive C/B03b guard, or nonfinite/envelope/
operator/ownership failure behavior. Independent reference and physical
screens remain frozen; frequent skips or a quality failure require review.
This is a bounded local trial rejection, not acceptance of a failed solve.
The manufactured two-cell test demonstrates a true rounded ascent when one
cell crosses a float32 lattice boundary and the other stays at an even tie.
The actual failing Native trial is not reconstructed by this test.
Re-run four v2 SOR arms in original order; no repeated R09, no commit/push.
Native and new C# validation pending. WeightedJacobi23, injected rollback,
B05/B06/D and production promotion remain pending.

## 0012 actual result / 0013 targeted pressure-envelope observation

Archive `AO-phase35-b04d-0012-20261208T090604Z-3085f877.zip`, SHA256
`973ea47a2b4a593cae018e10ee637aab0e0c2529d45aa998749389e1fd32aa2d`. Outer manifest 86/86, inner 76/76, source map 40/40 verified.
Managed 94/94 plus A 40/40 support and 22/22 correction, Python 160/160,
RW17 build 0 errors/5 warnings, MVID `ce555b23-8e4a-4512-b567-6fa9e2436054`.
R06 completed 26 cycles with 26 Records and 26 queues, 78 coarse attempts
and zero reported energy skips. Solve 27 rejected before Record, owned state
restoration reported true: `coarse at sweep 4: pressure envelope cell=6842
Pa=508.9046173095703` (window-local sweep index). Other arms NOT RUN.
No claim that the energy skip itself resolved the earlier Native failure:
the 0012 run reported no skips and trajectories need not be bitwise equal.
Available selected full-row references 1/10/11 all meet the existing five
numerical limits, max pressure error .023657/.038128/.039036 Pa.
Bathroom mean gauge pressure (Pa) at 0/10/11/26: -100/-274.28/-292.25/-496.15.
Matched 0006 Legacy SOR at 26: -239.91 Pa; CoupledCoarse: -101.68 Pa;
0010a v1: -104.80 Pa. On the isolated 15-cell group, solve 10 mean pn
-256.09 Pa plus signed RHS/storage contribution -18.13 Pa yields the
observed -274.28 Pa (small represented diagonal roundoff remains).
The decrease is a real change in the represented equation, not evidence of
numerical divergence at the observed snapshots. A thermal source explanation
is plausible, not established for the rejected solve. Do not raise the 500 Pa
pressure screen merely to pass a failed candidate, disable thermal physics,
or discard an otherwise useful A correction to mask an underlying source.

0013: one R06 replay only, unchanged v2 SOR, fixture, guards and 40-cycle
schedule. Explicit `B04_ENVELOPE_DIAG=1` captures only a pressure-envelope
rejection prior to existing rollback: live coefficient arrays, original
prepared response, post-setup seed pressure and exact seed flow, stored
pressure, temperature, externalDivergence, thermalStep and enclosure IDs.
This is not the rejected scratch iterate. No new correction, solver mode,
acceptance limit, source physics, or fallback. Diagnostic failure cannot
prevent rollback. Preserve rejection and prefix Record/queue evidence.
A well-formed rejection snapshot is successful *diagnostic collection*, not
a passing candidate. If the replay completes instead, run the existing
joint checker; no B04 approval until independent review. Compare direct
reference at failure, closed-group signed RHS and thermal contribution;
if source-consistent, consider an independently justified fixture-specific
screen revision explicitly documented before any further candidate; if not,
fix the concrete defect. Do not expand into general physical accounting here.
Other R05/R07/R08, WeightedJacobi23, injected rollback, B05/B06/D remain pending.

## 0013 actual result / 0014 source-consistent pressure envelope

Archive `AO-phase35-b04d-0013-20261208T091859Z-7291e8dc.zip`, SHA256
`7ac82dd0ecb27f9c9c694091fb8a788160e2e5d26e233d46843e33850169f63b`.
Outer manifest 89/89, inner 75/75, normalized source blobs 40/40 verified.
Managed 94/94 plus A support 40/40 and correction 22/22; Python 160/160;
RW17 build 0 errors/5 warnings; MVID `2be331b5-1f8f-4fb0-bf3a-19d82bd2f59f`.
R06 completed 25 cycles; solve/generation 26 rejected before Record,
ownedRestored=true. Diagnostic collection successful, candidate HOLD.

Independent sparse reference (existing represented float32 diagonal and
native packed affine response, live coefficients at failure, not discarded
scratch): 58,047 active cells; maximum normalized residual 1.524e-13 Pa.
Cell 6842 rejected at abs 502.0048828125 Pa; reference at that cell
-502.00326027 Pa; full reference peak 502.01463625 Pa (cell 6844).
Reference maximum standard flow 0.09033095 Q. Enclosure 4 has 15 cells,
no mapped grille cells and zero effective crossing faces; beta=0 and uniform
alpha. Mean seed -492.22637 Pa, mean stored -492.22641 Pa, mean reference
-502.00523 Pa; signed RHS/storage contribution -9.662659 Pa, consumed
thermalStep * standardPa mean -10.331098 Pa, temperature mean 19.65352 C
(initial 21 C). Thermal ledger includes thermal/vapor volume contributions;
not a complete source-by-source or nonlinear physical conservation proof.
See package `review-0013.json` and original diagnostic archive.

Decision before 0014 candidate: the first-trial 500 Pa ceiling excluded a
valid solution of the represented equation. Use the **existing**
`GuardedPortBlock.MaxPa` (2000 Pa) hard ceiling only when both joint v2 and
explicit `B04_SOURCE_ENVELOPE=1` are requested in the already pinned active
B v4 R05/R06/R07/R08 fixture/window. This is a bounded change of an empirical
measurement stop screen, not physical approval or a new general solver cap.
The original source scale is 100000 Pa; the existing R06--08 17 C minimum
allows a 4 K decrease from 21 C, roughly 1360 Pa of thermal pressure scale
(100000*4/294), plus the 200 Pa seed scale, not a guaranteed trajectory bound.
Use the pre-existing ceiling rather than tune repeatedly to observed
candidate peaks. R05 uses the same joint fixture and cap but no new claim
about its open-boundary physics; report any >500 Pa excursions separately.
Keep 500 Pa for v1, prior v2 without the explicit request, and R09. Bind the
actual cap in each new Record and the checker; retain counts of frames and
trajectory rows exceeding the original 500 Pa. Never retrospectively pass
0012 or 0013. Existing general MaxPa, C/B03b, fine sweeps, all energy/residual
checks, flow bounds (40 scratch/4 transport), wind/temperature limits, A
eligibility, direct-reference error limits, and exact Record/queue ownership
remain unchanged. Do not raise 2000 Pa on a subsequent failure here. No
new thermal model or general physical ledger work; D retains its full
staged accounting obligation.

0014: four active SOR24 arms, R06/R08/R05/R07, identical B save and commands.
Stop on first guard/harness failure, preserve evidence; no R09 repeat,
no auto commit/push. All 24 terminal reference screens and trajectory review
required before SOR quality approval. WeightedJacobi23, injected rollback,
B05/B06/D remain pending. The two previously rejected trials remain HOLD.

## 0014 actual result / 0015 fixed SOR relaxation trial

0014 archive `AO-phase35-b04d-0014-20261208T103315Z-5788f7a7.zip`, SHA256
`4ae59c57a6eb4c0b80c32e0bb1b1ed3ff3f2b729b0a63e2de29b104e33808886`.
104/104 outer, 412/412 inner, 40/40 normalized source blobs. Managed 94/94
plus A support 40/40/correction 22/22, Python 165/165; RW17 build 0 errors/5
warnings; MVID `974ddd02-53a0-4263-9a91-cda70bf2e4f9`. Four active SOR24
arms completed 160/160 cycles; exact Record/Finish queue identity checks
and physical screens independently re-run PASS. 3840 frames, 480 coarse
attempts, zero recorded energy skips, final coefficient epoch 1 throughout.
1292 frame observations over original 500 Pa, peak 712.393 Pa, peak
working flow 26.491 Q. No full physical accounting or new dynamic-epoch
transition evidence. Prior 0010a R09 Legacy evidence retained.

The independent sparse reference (unchanged pretrial limits) is 23/24 PASS.
R06/R07/R08 maximum cell errors 0.039114/0.031184/0.039104 Pa respectively.
R05 solve 11 fails max cell 85.932689 Pa (>85) and max flow error 1.350419 Q
(>1.3); RMS 2.886318 Pa and both residual metrics PASS. All other samples
PASS. R05 worst cell 2598 (98,10); pressure -97.73910 vs reference -11.80641
Pa; inside port error -83.64264 Pa, outside -0.24311 Pa. The error extends
through the newly open component and the duct-coupled sealed ports, not an
isolated A support. Do not relax reference thresholds or add an open group
under the B04 A-support rules. Native SOR quality remains HOLD.

0015 offline comparison on these same 24 frozen final linearizations:
seed `pn` with inactive/boundary zero; native float32 diagonal and red/black
stores; small symmetric port/combined Galerkin preconditioner; exact raw
operator residual; same group membership; 24 sweeps and 8/16/24 corrections.
All original pressure arrays reproduced bitwise (including zero signs).
Existing alternative post-smoothing cadence 4/12/20 still 23/24. A trial of
existing upstream fixed omega setting 1.65 (binary32 1.6499999761581421),
without changing cadence, passes all 24: R05 solve 11 max error 69.907814 Pa,
flow error 1.103726 Q, RMS 2.350938 Pa, scaled residual RMS .01883791 Pa,
max .96278375 Pa. 1.65 is an empirical, bounded calibration, not an optimum
or universal relaxation policy; do not raise it or relax limits to pass a
subsequent candidate. WeightedJacobi23 (2/3, 8/16/23) on the same SOR-derived
frozen inputs passes 9/24; this is a numerical screen, not a Native Weighted
trajectory or final disposition. The alternative replay uses double sparse
residual/dense small solve, not all Native interval/evaluator guards. All
coefficients were no-op epochs in these samples. Package retains
`reference-0014.json`, `review-0014.json`, `replay-0014.py` and
`replay-0014.json` for reproduction (numpy/scipy offline only).

Decision: first test the existing fixed relaxation option rather than
introduce a new coarse support, more sweeps, or a general algorithm. Explicit
`B04_FIXED_OMEGA=1.65` is admitted only in the pinned joint active B-v4
source-envelope scope. It supplies the existing EnsureSorOmegaMap fixedOmega
argument, no global settings mutation and no change to default/B03b/C/Legacy.
Record actual fixed omega and check the full omega map on selected samples.
Maintain all 0014 bounds, exact response/Record/queue, 6 updates and 3 coarse
attempts. R05 first, then R06/R07/R08 because the fixed map affects all four;
40 cycles each, same fixture/schedules, stop first guard/harness failure.
Independently recompute all 24 fixed reference snapshots after execution;
no automatic approval, commit or push. R09 v1 not repeated. If this bounded
trial does not meet gates, review evidence rather than iterative blind
omega tuning. Weighted Native qualification is still pending: do not extend
the powered fixture dispatch merely to run a poor candidate without review;
retain existing managed/passive support and report HOLD, not PASS. Native
injected rollback and remaining B05/B06/D obligations remain pending.


## 0015 actual result / 0016 Native rejection and rollback

0015 archive `AO-phase35-b04d-0015-20261208T105121Z-922ffc94.zip`, SHA256
`29673ae17e4ede3d9dc1c3dceb4fd267db024cbb766e057fa76f4150562590ef`. Outer manifest 108/108, four inner run manifests 412/412,
40/40 normalized source blobs. Managed 94/94, Phase A 40 support and 22
correction assertions, Python 168/168, RW17 build/deploy reported PASS.
DLL MVID `297badfc-b1d4-4c63-a547-984dcb31ffbe`, SHA256
`045996032DAF5F235DD7AF1D8186CF13D24BC741A7FFC287272464040733C27C`.
All four active SOR24 fixed-omega arms completed 160/160; independent rerun
of the existing candidate checker passes all four. 3840 frames, 480 coarse
attempts, no energy skips, 1388 frame observations over original 500 Pa;
max sampled pressure 686.540 Pa and flow 28.409 Q. Epoch 1 throughout.
R09 remains the earlier v1 dispatch evidence, not a new 0015 run.

Independent sparse reference at the same 24 selected final linearizations
passes all unchanged pretrial criteria (reference-0015.json). Maximum RMS
pressure / max-cell pressure / max flow error:
R05 2.402280 / 71.434488 Pa / 1.127825 Q;
R06 .001822 / .050972 Pa / .000007248 Q;
R07 .001527 / .042733 Pa / .000007248 Q;
R08 .001308 / .036633 Pa / .000014061 Q.
R05 max normalized residual .983794 Pa (limit 1); RMS .019249 Pa (limit .02).
Trajectory screens (max gauge Pa / max wind m/s / min temp C / max Q):
R05 649.011 / 2.82531 / 12.2419 / 1.95898;
R06 686.527 / .052182 / 18.1217 / 1.27484;
R07 648.245 / .052182 / 18.3574 / 1.27484;
R08 680.151 / .086979 / 18.2178 / 2.82579.
These support bounded SOR24 numerical/trajectory-screen acceptance, NOT
physical conservation, arbitrary-map safety or production promotion. No
further omega search or threshold change. The fixed omega is only an
explicit development trial option; B05/B06/D and Phase 4 remain open.

0016: deliberately reject the first solve of the same R06 fixture after the
actual first coefficient update or after the actual Record and receipt
issuance. Use existing DynamicGuardedSolve.AfterUpdate injection and the
existing post-setup checkpoints, not a separate solver or production
recovery policy. `B04_FAULT` is admitted only for explicit v2 fixed165
source-envelope R06, no conflicting diagnostic, first ordinal. Fault
runs retain the exact 40-cycle request but must abort at 0 completed cycles.
Check expected reached stage, one/six completed updates, actual recorded
and receipt state before recovery, coefficient and pressure/Record
checkpoint equality, fixed inputs, retired lease, no published Record or
pending B04 handoff, zero completed solves and one failed solve, and no
Record/queue files. This proves scoped post-setup checkpoint recovery only;
no claim about entire game-step rollback or actual gas ledger conservation.
Use the unmodified isolated launcher and its expected validation failure;
run separately so the user can close the isolated client between aborts.
No automatic commit/push; both fault reports must be reviewed before
closure. A failure is not a successful normal candidate run.

Powered WeightedJacobi23 remains HOLD/NOT RUN (0014 frozen screen 9/24).
Keep existing managed/passive support. Do not tune another algorithm solely
for parity without review; a powered qualification or explicit scope
agreement is still required before declaring the entire B04 phase closed.


## 0016 reviewed rollback / 0017 scoped commit

Both first-solve faults pass the independent rejection checker. See
[58 — bounded SOR24 acceptance and handoff](58-b04d-sor-acceptance-and-handoff.md) for exact archive
identities, limitations, retained replay commands and remaining owner
scope decision. SOR logical unit is accepted; B04 remains open.
