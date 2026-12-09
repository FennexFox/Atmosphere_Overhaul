# B05c-0010 — bounded real Jet affine trial

## Scope and disposition
0009 real-building Legacy control completed 40/40, 36 pumps sharing 14 inlet cells. 20/40 cycles had positive accepted volume; scaled and accepted sums both 1.689946 cell-volumes. The alternating rate is an observation, not a proven cause. 0008 independent reference 6/6 accepted. No repeated Legacy run. 0010 is ONE candidate run, 40 cycles, no warmup, unchanged actual building/Def/power (0.001), C v1, SOR24. Production remains off; pins, different inlet footprints, other owners, higher output and arbitrary multi-jet networks remain unapproved.

## Candidate
`v4-jet` reuses the represented 36-cell block, 24 sweeps, six update boundaries and existing joint basis. All pump rates are detached until Record; every Rate is checkpointed. Same exact shared inlet footprint and distinct external outlets required. Assemble the actual local principal block using the existing represented diagonal, affine Y/F0 and held external neighbours. Existing small Cholesky machinery gives free weighted inlet a0 and positive compliance R; no pressure write. For total extraction Q, a=a0-RQ. Each outlet is held at the current iterate while the clipped loaded rate and availability cap are evaluated. Bisection of Q=sum(q_i(a)) on [0,sum(requested)] (48 steps) proposes rates. This is a bounded local splitting proposal, not a claim of global nonlinear convergence. Reconstruct float32 effective RHS in pump order from choke base RHS; no duplicate source writes. Existing guards remain. Terminal per-pump law defect <=1e-6 and exact represented RHS required; then Record uses those rates; transport uses ordinary pump objects. Actual outlet feedback is lagged across windows, so the terminal test may fail. No automatic tolerance increase or sweep expansion.

## Evidence and acceptance
Record/Finish and actual Jet rows all 40; rate histories 7 per pump; final loaded inlet/outlet, law and RHS at 1/20/40. Independent sparse reference solves the full represented linear operator against the base RHS and every signed source column, then solves the coupled clipped law (including availability), checking its equation residual. This is NOT the local frozen-outlet update. Reuse R12 pressure/residual/duct-flow limits (6.7 Pa,165 Pa,.017 Pa,.65 Pa,.1 Q), per-pump reference rate error <=2e-5, terminal law <=1e-6, trajectory 800 Pa/8 m/s/17..25 C/2.5 Q. Provisional scoped gates inherited from R12, not evidence of general gameplay safety. A completed structural run alone does not approve the candidate. No new physical equations, no full transport conservation claim. Native reject evidence and prefix retained. Actual rollback fault trials and changing atmospheric coefficients remain OPEN.

## Execution estimate and cadence debt
One run x 40 cycles; reference 0008 active source runs ~25 ticks/cycle, observed variable intervals; 0009 Legacy Jet is not a matched affine timing run. Expected elapsed game ticks roughly 1000–1600, not a hard gate. Existing actual run times include initialization and evidence. Indicative Native end-to-end 60–100 s, total script 2–4 min (host-dependent). Use similar task class for estimates, no extra timing experiments. Record actual timing; cadence mismatches restrict physical comparison. Phase 4 must measure both update cadence and throughput, not merely MSPT; see 64 and progress. No commit until B05c logical closure.

Terminal-law rejection additionally exports `b05-jet-terminal-rejected-*` with detached pressure, represented arrays and proposed rate history; live pump rates stay zero, so this is not a Record. Shared-inlet compliance has a source-linked manufactured three-cell case; independent reference tests exercise overlapping sinks and the availability cap.

## 0010 outcome / 0011 read-only diagnostic increment

0010 archive SHA256 `4c9c81d0be16fd237e0e2a5b8b89519ef33d937bf49eb33d79b0f85e5b75e7da`; outer 75/75, inner 77/77, exact 36/36 normalized post blobs. DLL SHA256 `88606711D32D8D25A74C269FE98F4F780C34AC45A9E8F1817C996772EE27936A`, MVID `ef7411fb-1ddd-42a4-89cf-2391369bff6d`. Managed/Python/build/deploy PASS in local logs. 26 Record/queue pairs and 624 frames, 25 complete Jet receipts (900 source rows). At cycle 26, after synchronization tick 741, `CaptureFixtureRealJet` threw `Unexpected real jet command/owner.` Existing combined guard does not identify which predicate. No solver reject observed. Terminal max defect 1.59701e-8; epochs [6,7 x25]. Two available full row samples (1/20) independently PASS, maximum duct-flow error 9.923e-6 Q, pump error 5.962e-10. Missing 40 is NOT RUN.

Physical HOLD: candidate peak gauge 347.966 Pa, wind 6.942 m/s, Tmin 5.101 C, Tmax 21.056 C, grille peak 4.964 Q. The frozen 17 C lower and 2.5 Q upper screens fail (first cycles 5 and 2). Legacy control also exceeds these screens (13.382 C / 4.751 Q); it was collected, not accepted as physical quality. At similar completion ticks ~295/296, candidate Tmin 12.538 vs Legacy 13.382 C; neither matched source history nor matched numerical steps. Candidate 25 recorded transport cycles: 3.047868 cell-volumes, 682 command ticks/outlet; Legacy 40: 1.689946, 292. Median completion gap 27 (9–54) vs 6 (2–31) ticks. Cadence confounds trajectory; do not infer causation or increase rate/thermal limits. Source rate coupling is not the immediate target of change.

Inspection defect: native duct Pa/unit = float32((acceleration*1.2f*1f)/dt); nozzle Pa/unit = float32(1/float32(dt/(acceleration*1.2f*1f))). Actual 12.0 vs 12.000000953674316. Independent check now reconstructs both using actual window acceleration and record dt rather than requiring equality. No numerical or quality tolerance changed. Corrected prefix check passes 25/25 transport identities.

0011 scope extension is instrumentation only: one repeat of the same 0.1% actual v4-jet C fixture, 40 target cycles; no new Legacy run, no increased sweep budget, no changed rate law, no modified physical/cadence settings. Add per-solve read-only 35-cell temperatures at duct preparation (after provisional and jet preparation), before/after FinishDucts transport, node temperatures, actual grille Q, incoming source temperature and outgoing transported temperature content, plus synchronized cell temperature/moisture/gauge including the last completed solve before owner rejection. The compound owner guard remains intact; report which condition failed, including actual power and foreign registrations. `b05-jet-thermal-*` is diagnostic, not a heat-conservation ledger. Do not suppress a failure or claim acceptance based on successful evidence capture. Thermal attribution can separate duct transport from the preceding stages but not uniquely identify all upstream heat terms. Evidence must distinguish truncated prefixes. No automatic commit. Actual source/transport defect remediation needs a separate measured finding; physical cadence and production optimization remain open. Retire these isolated diagnostics at closure/final upstream review.

## 0011 pre-launch failure / 0011a resume

0011 evidence `AO-phase35-b05c-0011-20261208T231456Z-62f402ce.zip`, SHA256
`22440a44cce922b48e41f248bcff67c520c287d960678331a103f4ee26a8c919`: outer manifest 55/55 and 36/36
normalized post blobs match. Patch applied, no commit, same HEAD; no
managed/Python/build/Native execution (0/1). The sole new status path is
`LocalAtmosphereEngine.Ducts.cs`, correctly present in `patch_changes` and
`post` but omitted from `changes`. This is a launch-plan bookkeeping error,
not a numerical, owner or thermal result.

0011a starts from the verified 0011 postimage; it must not reverse or reapply
0011. The corrected expected non-generated change set is the exact union of
`before_changes` and `patch_changes` (23 paths), with existing generated
build roots enumerated separately. Check all 36 post blobs and 27 pinned
blobs and empty staging; only this documentation record changes. Re-run the
original four managed projects and Python discovery, RW17 build/deploy,
then ONE unchanged R12Jet v4-jet SOR24 trial (40 target cycles). Preserve
partial evidence and original guards. No extra Legacy run, changed numerical
settings, tolerance, thermal physics or automated commit. Native estimate
60–100 s; whole script 2–4 min, about 1000–1500 game ticks if completed.
B05c remains HOLD pending independent review; do not infer the 0010 abort
or cooling cause from the 0011 pre-launch failure.


## 0011a reviewed result / 0012 bounded real-pump rollback

0011a evidence `AO-phase35-b05c-0011a-20261208T232432Z-c36b2122.zip`,
SHA256 `a6b7646aeb7e0608f581698f55fe355fd1761df29a0dffb4584b4eb1cb48517e`.
Outer 85/85 and inner 144/144 manifest payloads, 36/36 submitted normalized
source blobs verified. Local managed four projects, Python 650 tests (648
passed, 2 skipped), RW17 build/deploy PASS; DLL SHA256
`9A8EB1B1342D3A1F8E8DB9F75D199584C75E360F76A8D534A289500A331591AB`, MVID
`8dc3c43a-eb74-45df-b2a8-e93362b4bb54` (reported assembly identity, not DLL
bytes). 40/40 actual cycles, 40 Record/queue pairs, 960 frames and 1440 pump
transport rows; no owner abort, original 0010 abort predicate remains unknown.
Independent sparse reference recomputed from the submitted full arrays at
1/20/40: RMS pressure 5.126/5.097/2.410 Pa, max 74.677/74.257/35.110 Pa;
all unchanged numerical gates PASS. Max terminal rate law defect
1.59701e-8 over all 40, epochs [6, 7 x39]. RHS updates are NOT proof of actual
nontrivial atmospheric coefficient changes. 40 positive multi-source cycles,
36 pumps, scaled and accepted volume 4.833824 cell-volumes each. Main-thread
receipt checks are not a full gas or energy conservation proof.

Physical HOLD unchanged: gauge 488.637 Pa, wind 6.94160 m/s, temperature
5.08166..21.05648 C, max grille 4.96427 Q. Flow and Tmin fail the frozen
2.5 Q / 17 C screens. Direct reference itself predicts peak grille Q of
2.99237 and 3.15539 on samples 20/40: more SOR sweeps cannot remove these
represented flows. Diagnostic 40/40 thermal records and 41 synchronized
35-cell sets; maximum same-cell after-Finish vs synchronized discrepancy
9.48e-7 C (CSV precision). The coldest cell is interior grille 2578, at
cycle 24 (5.08166 C); cycle 40 room mean 17.2861 C, min 5.35703 C. On
cell 2578, sums of stage-local changes over 40 solves: prepared-to-before-
Finish -0.279912 C, Finish -63.029384 C, all other stages net +47.666326 C;
net -15.642970 C from seed 21 C. These are scalar changes, not heat ledger
terms. In cycles 2..40 the interior grille accepts exterior air; outside
source approaches 5.074 C despite ambient setting 7.05883 C. Existing
FinishDucts/DuctSpread supplies this colder air to the grille first. No
specific thermal-equation defect established; the exterior temperature
history cannot be uniquely attributed with these receipts. No thermal clamp,
forced mixing, rate-law change, sweep expansion, or gate relaxation.

0011a actual elapsed tick median 27 (6..54 launch elapsed), end tick 1075;
1066 command ticks/outlet, versus Legacy 292, 4.833824 vs 1.689946 accepted
volumes. Actual Jet demand integrates command ticks while pressure/duct dt
is configured .2; the asynchronous cadence and tracing overhead are not
controlled. Legacy also fails the same physical screens. Matched physical
comparison and throughput are unresolved; not a candidate numerical failure
or proof that cooling is harmless. No additional thermal repeat now.

0012 advances the pre-existing rollback obligation in 64 while physical HOLD
remains independent. Two isolated v4-jet trials, same exact prepared C v1
fixture and normal 0.1% building, RhsOnly carrier/SOR24, Profile Off, 0 warmup,
40 nominal target (required by existing admission); each must abort at solve 1
with zero completed measured cycles. Only explicit `B05_JET_FAULT` (launcher
`-B05JetFault AfterUpdate|AfterRecord`) is admitted by the R12Jet fixture and
B05 guard. Existing B04 fault guard remains distinct. Reuse AfterUpdate at
first update and AfterRecord after MarkDynamicRecorded before publication.
Require detached positive proposals and zero live rates at AfterUpdate;
AfterRecord must observe positive published-to-live Rate equal to the final
proposal, then restore all 36 rates bitwise to initial +0. Native checkpoint
must restore existing owned pressure/Record and coefficients, fixed pump
inputs, same object membership, retire lease/receipt and publish no Record,
queue or transport. Preserve exact expected exception, stage and update
counts (1/6); no general game-step rollback claim. Read-only vectors in the
rejection report and independent checker prove rate mutation/restoration,
not raw full pressure rollback outside existing checkpoint. Reject any
unexpected abort/completion or missing evidence. No automatic retry/commit.

Execution basis: 0011a native total 66.396 s including ~31 s load; 102.423 s
whole script. Two first-solve fault arms (4 and 24 sweeps respectively),
zero completed cycles, each ~35–50 s including load, indicative whole
script 2–4 min; actual game ticks likely tens, not a hard gate. Run the
same four managed projects and Python discovery, build/deploy once, both
faults with one DLL. Reuse existing independent 0011a reference; no new
normal trajectory, no Legacy repeat. Local compilation and Native faults
NOT RUN. At closure retire fault/thermal fixture-only instrumentation as
appropriate, run affected sentinels and review documents. Actual nontrivial
face/beta epoch gate remains OPEN, B06 and production dispatch not approved.

## 0012 build failure / 0012a resume

0012 evidence SHA256 `538f85e71345e67f503ea5dcab19b2233805052704bd8497462bafc5ee1300a1`; 74/ 74 manifest entries and 38/38 submitted postimage blobs independently verified. All four managed projects passed; Python 658 total (656 passed, 2 skipped). RW17 failed with CS0136 at LocalAtmosphereEngine.B04Affine.cs:419: the new rejection-report lambda parameter `k` shadows the enclosing float parameter `k`. No successful build/deploy or Native launch; 0/2 rollback arms, not an observed rollback failure. 0012a renames only the diagnostic lambda parameter to `rateIndex`, no arithmetic or gate changes. Resume from exact 0012 postimage; retain 0011a and 0012 evidence, rerun the same managed/Python/build checks and both original first-solve faults. No normal trajectory, no automatic retry/commit. Physical HOLD, actual coefficient epoch OPEN and rollback NOT RUN until new evidence.


## 0012a reviewed rollback / 0013 epoch evidence control

0012a archive SHA256 `03c1a2f50b3979b754922c01f031101cc2c07daf19391fe5b62ddb643fc7a3e6`.
Outer 93/93 and nested 50/50 entries verified; normalized postimages 38/38,
27 fixed pin receipts and 36 build-source receipts agree with the plan.
Local managed 4/4, Python 658 total (656 passed, 2 skipped); RW17 build/deploy
zero errors, five existing warnings. Reported assembly SHA256
`43e8779387b6649c15c14b3175777e03ea1d849906d2b3f1ed493b00899d20a7`, MVID
`f94a47a3-7c2d-4dcb-af52-6e813e722bc3`. DLL/save bytes not supplied.
Independent inspection of both nested runs: expected AfterUpdate (one update,
two proposals, live rates zero) and AfterRecord (six updates, seven proposals,
max live rate .0036355135962367058, matches terminal proposal) both PASS.
36 pump rates restored bitwise to +0 in each; exact membership/order checked
in raw receipts; other owned state, fixed inputs, lease/receipt checks rely on
Native self-checks. Both zero completed cycles and no published Record/queue
or transport. End game ticks 36/55; Native wall times 48.465/49.615 seconds,
total 131.788 seconds. This is post-setup owned rollback, not full game/transport
rollback. Physical HOLD, owner abort cause and cadence comparison unchanged.

### Remaining actual atmospheric coefficient gate

0011a 40 Records report 239 epoch renewals, but historical triples contain no
change-kind mask or before/after window arrays. Selected solves 1/20/40 have
zero X/Z differences from vent basis at terminal. Native UpdateChoke source
(`LocalAtmosphereEngine.Choke.cs`, pinned blob
`595413a68348ef2bab7eb14412b9dc5c9235ad29`) requires low/high <= .9 for new
choke activation (or recovery of an existing subunit factor). At 90883.6484375
Pa ambient and +/-2000 Pa hard gauge bound, low/high >= .9569353695; actual
max frame gauge was 488.636673 Pa. A new choke from unit factors cannot be
triggered by such a pressure pair within those bounds. This is a feasibility
screen, not proof all historical X/Z/beta updates were unchanged, nor a rule
for recovery of previously nonunit factors. Do not increase the hard cap to
force a nominal choke or count a rate/RHS update as coefficient coverage.
Historical B03b 0024 did observe six X changes at 2000 Pa ambient, 1 Pa duct
seed, 1600 Pa lobe difference on C v1, projection only. It used the older
passive Native adapter and is not current affine proof. Use that already
reviewed physical setup as the starting point for a separate B06 protocol,
with actual affine response/support checks, exact guards and a predeclared
projection-before-transport stop. Do not enable it here, combine incompatible
B03b flags, manufacture coefficient overrides, or authorize transport.

### 0013 evidence-only increment and sentinel

Record the existing DynamicOperatorEpoch transition Change mask at all six
boundaries on B05 Record only (0 no-op, 1 atmosphere, 2 RHS, 3 both). On existing
selected solves 1/20/40 only, record actual before/after X, Z, beta, effective
RHS and base RHS via changed-cell triples and full-array SHA256 on canonical
little-endian float32 (signed zeros equal, as in the epoch contract). Capture
base RHS before DynamicApplyChoke and compare after existing source update;
no callback writes, pressure/evaluator calls or extra sweeps added. Verify
reconstructed arrays backwards from the terminal full fields, including both
boundary digests, exact delta order, masks, epochs and all frame epoch labels.
Unselected solves have tracker mask evidence only. Historical evidence without
these fields must not satisfy the new coverage gate. This does not independently
replay the choke law or certify intermediate factor/pressure/reference quality;
B06 must separately establish those on the actual changed coefficient case.

Run ONE nominal R12Inlet (the 0008 accepted positive manufactured pressure-only
arm), exact existing C v1/SOR24/200/200 Pa/40 cycles, no warmup. No new actual
Jet or Legacy repeat; no fault repeats. Existing reference and trajectory
screens unchanged; require independent reference 3/3 and physical screens,
all 40 tracker records and 18 selected boundary receipts, at least one
independently witnessed RHS-only renewal, no reported atmospheric changes and
no base RHS changes in selected samples. This is a negative control for the
coefficient claim, not actual nontrivial coefficient acceptance. Unexpected
outcomes HOLD. Existing structural inspector and new separate receipt reader
both required. 14 synthetic Python cases pass in the reconstructed tree;
new RW17 build and Native receipt test NOT RUN. Next plan exact B06 physical
projection trial using predeclared limits; retire isolated observations at final
integration review. No numerical/physical changes, no auto commit or push.

Timing: one 40-cycle active pressure-only run, 0008 class ~25 ticks/cycle;
indicative 900–1500 elapsed ticks, Native 60–100 s, script 2–3 min; selected
receipt cost and host variation may shift cadence. 0012a first-solve fault
wall time is not an active-trajectory estimate. No extra timing experiment.

**0013 reviewed / B06-0001:** nominal RHS control PASS (126 RHS-only, 114 no-op, no atmospheric tracker masks; 18 independent row receipts). Actual atmospheric coefficient coverage OPEN. Jet trajectory HOLD unchanged. See [66](66-b06-affine-coefficient-projection.md). No new Native trial in preflight.

**B06-0002 follow-up:** actual atmospheric X coefficient coverage is now accepted for the shared passive affine path only; see [66](66-b06-affine-coefficient-projection.md). This does not close the actual Jet thermal/flow HOLD, nor establish simultaneous real-jet/choke coefficient coverage.
