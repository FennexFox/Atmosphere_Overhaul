# B09-0001 — Integration audit entry

Status: 0001 documentation/inventory PASS; 0002 layout-only extraction verified (0002a/0002b). Integrated A/B
OPEN, generalized R01 OPEN, D NOT RUN, Phase 4 BLOCKED. Legacy default, RW17 primary.
Read [master](../00-master-plan.md), [matrix](../02-regression-matrix.md),
[80](80-b06-preclosure-audit.md), [81](81-b06-repository-audit-and-evidence-layout.md),
[92](92-b08-bounded-checkpoint.md), [91](91-b08-r01-admission-audit.md).

## Baseline and objective

Remote branch `feat/phase35-b04-dynamic-topology`, checkpoint
`525b14c12e871fcf1cdedbe7d0f3a7cea1cd34af` (`test: checkpoint paced fan controls
and bounded R01 admission`), parent `f7a32c094236d51e4b0d3598fd85d826726a2451`.
Remote commit and 92 verified; raw B08 checkpoint ZIP not independently
verified in B09. Local 0001 inventory and status reviewed below. Reuse reviewed evidence from 92 rather than
rerunning Native. The target remains same-operator enclosure/aggregate
convergence on duct-enabled engines without inconsistent final pressure/flow,
not a general physical model redesign. Preserve no-duct dispatch and existing
owner amendments, including exclusion of original AO_Test/exact 31-cell replay
and deferral of powered/dynamic WeightedJacobi23. Generalized R01 is mandatory.

## Initial gate reconciliation (not a matrix amendment)

| Obligation | Current interpretation / decision |
| --- | --- |
| A / R10 | Bounded numerical and regional PASS, matched R10 observations support restoration of uncoupled-region behavior; physical HOLD and integrated A OPEN. |
| B operator | Scoped SOR24, lifecycle, rollback and passive actual coefficient epoch verified; not all combinations certified. No new combination prerequisite without original gate rationale. |
| FanLong R03/R04 | 3 x 350 paced arms pass original screens; final bathroom mean pressure differs 54.008 Pa vs Legacy. Zero Native ordinary floor discards in 0002; managed recovery coverage is distinct. No automatic rerun. |
| R01 600 Pa | Seed 47.008479 Q scratch; 64 Q first solve then 39 x 20 Q; 40/40 cycles, three references PASS. First terminal 4.589122 Q below 6 Q Record cap but above 2 Q physical screen; 600 Pa seed above 500 Pa screen. Post-cycle max pressure 287.617 Pa. Physical HOLD, not general admission. |
| R01 1600/4000 Pa | 1600 historical Coarse terminal 12.31 Q, candidate NOT RUN; 4000 Pa conflicts with 2000 Pa hard pressure envelope. Do not increase caps or treat the historical seed values as independently immutable gates without owner review. |
| Actual Jet | Candidate numerical/terminal law PASS; physical HOLD. Legacy terminal rate law defect demonstrated; not a physical oracle. |
| General selection / rollback | Bounded group-cap and lifecycle evidence, arbitrary-map admission and safe fallback OPEN. Do not assume Legacy fallback is safe for known defect. |
| Accounting and cadence | Selected ledger and matched cadence are partial evidence, not full B source/flow accounting or D. No Phase 4 entry. |

R01 needs a model/admission decision before further expensive experiments:
separate initial scratch, terminal Record, actual accepted transport and physical
screens. The 600 Pa result does not justify higher limits. The 1600 and 4000 Pa
cases cannot be qualified by merely repeating a scratch-cap increase. Owner
approval is required for any change to coverage, tolerance, hard envelopes,
sequencing or production admission; retain all historical failures.

## Initial source audit and cleanup boundaries

The checkpoint modifies 30 paths relative to the parent (including six C# files,
launcher, readers/tests and documents). The shared 1.6/Source tree is still the
RW17 compile input. No relocation of common sources in this phase.

| Source / structure | Initial classification |
| --- | --- |
| Simulation/AffineDynamicSolve, AffinePortLayout, GuardedPortBlock, DynamicOperatorEpoch, DynamicStateCheckpoint, DuctPreparationIdentity | Reusable numerical and transaction core; retain. |
| Simulation/LocalAtmosphereEngine.B04Affine.cs | Bounded transaction plus fixture-policy branching. Lines 286–288 classify R01 variants, 464–482 handle capture/override, 553–587 terminal checks and admission-witness publication guard. Audit all callers and rollback before extraction. |
| Simulation/LocalAtmosphereEngine.B05Affine.cs | Fixture-specific protocol predicates and caps (lines 15–21, 45–54). v7/v8/v9 are regression policy, not generalized admission. Candidate for consolidation behind regression boundary, not deletion. |
| Simulation/LocalAtmosphereEngine.Compressible.cs | Lines 210–211 guard high-pressure trial against ordinary measured solve fallback. Verify normal dispatch and request authenticity before moving this check. |
| RimWorld/AtmosphereMapComponent.Regression.cs | PreTickV1/SelectedV1 admission and receipts, R01 exclusions (lines 180–196) and request flags (844–846). Keep pacing/accounting regression-only. |
| Regression/PhaseB/AffineEvidence, B07Timing and B03b/B06 helpers | Already partly separated; retain historical receipt formats, source pins and shared B06 dependencies. |
| Tests/RuntimeRegression | Phase-specific readers validate historical contracts; keep while evidence reproducibility depends on them. Classify shared validator logic separately from one-off orchestrators. No wholesale deletion. |

These are targeted reads at checkpoint HEAD, not a complete caller/semantic
proof. The scratch override in B04Affine is explicitly first-ordinal for v9;
terminal policy and no-publication checks exist. This does not yet prove all
normal dispatch paths are unreachable or rollback is complete. Preserve those
checks, do not generalize or remove them in this increment.

## B09 sequence and exit criteria

1. Capture tracked source/docs and local identity, use prior 81 inventory as
   baseline; distinguish generated files from checked-in source. Reconcile
   current-facing docs, preserving historic evidence and pins. 0001 updates
   the master current pointer, progress and Phase B README only.
2. Review call graph and owner/lifecycle of bounded protocols, evidence writers,
   common readers, dispatch/eligibility, rollback, caps and source pins. Classify
   retain / isolate / consolidate / retire; do not move code on file name alone.
3. Reconcile original matrix obligations with actual evidence; for HOLDs decide
   candidate defect vs inherited limitation vs attribution missing vs owner scope
   decision. No implicit waiver or D transfer.
4. Only then propose minimal source cleanup with affected source-linked tests,
   RW17 build/deploy and narrowly justified Native smoke if behavior or compiled
   layout changes. Verify final current docs and historical evidence replay.

0001 budget: zero Native launches, cycles and simulation ticks. Documentation
only. Run static patch/identity checks and targeted layout tests; optional
full existing test/build/deploy verification is not a new acceptance gate.
No runtime harness launch, no commit/push; capture evidence ZIP outside repo.

## B09-0001 reviewed / 0002 targeted layout audit

Archive `AO-phase35-b09-0001-20261209T120900Z-10889e6a.zip`: outer and
nested CRC PASS, 10/10 manifest entries, 736/736 included Git blob IDs,
1531 tracked leaf paths reconstruct the remote tree
`1386e63bdae32ae1fd9f7154a792859a02698e30`. Inventory contains 190 Markdown
files; compatibility and asset subtrees were not fully captured. Reported
400 generated dirty paths unchanged; four expected documentation changes
only, empty index, five layout checks PASS. 1.064 s runner; no managed/build
or Native execution. Evidence log's PowerShell NativeCommandError is the
unittest stderr wrapper, not a failed test (exit 0 and OK). The diff log
has console encoding substitution for some em dashes; exact postimages
are preserved in the nested archive.

### Static call and ownership review

- `SolveCompressible` selects affine only for B04/B05/B06 request predicates;
  ordinary selection remains coupled/Legacy. `SolveAffineNativeCore` calls
  B04/B05/B06 validation before taking the active diagnostic run and before
  applying any B08 scratch override. R09 returns the Legacy solve path without
  a new affine lease. R01 v7/v8 intentionally abort before publication;
  v9 permits 64Q only on ordinal 1, checks terminal 6Q, subsequently 20Q.
  Existing pressure, energy and ownership checks retained.
- `GuardedPortRequest` reads process environment. `StartCoupledDiagnostics`
  can also be called by `AtmosphereDebugActions` (not only the regression
  harness). Active diagnostics identity alone is not authentication of an
  isolated replay. B04/B05 also require exact request and marker, and
  RegressionAutoload checks actual save-data path, MVID, mod list and save
  hash; PreTickV1 additionally checks ReplayLoadReturned. Do not infer a
  universal authenticated admission guarantee from these separate checks.
  No demonstrated accidental ordinary execution; production eligibility
  and a distinct regression-owned authorization boundary remain OPEN.
- `B04Affine` owns transaction, pending network/ordinal/generation, Record
  and rollback; `B05Affine` contains geometry/boundary checks and source law.
  `B05RealJet` owns actual nozzle/rate-specific checks. Keep them until the
  remaining gates are decided. `AffineDynamicSolve`, `AffinePortLayout`,
  `GuardedPortBlock`, epoch/preparation/checkpoint helpers are reusable core.
- `Regression/PhaseB/AffineEvidence` and B07 timing remain compiled partials.
  B03b/B06 proof helpers and source pins must remain replayable. Python
  B08 transport composes the existing candidate and pacing readers; detached
  reader composes admission/frozen/reference readers. Retain schema-specific
  readers; no evidence of a benefit from merging them wholesale. Existing
  common dispatcher must continue to recognize v9. No new validator family.

### 0002 change and verification boundary

Move only request predicates, explicit fixture admission constants and
`B04Validate`, `B06ValidateVentRequest`, `B05Validate`, `B04Root`, `B04Field`
into `Regression/PhaseB/LocalAtmosphereEngine.AffineAdmission.cs`. Exact
member text, no renamed symbols, no changed caller or method body. Keep
`B04Need`, pending state, geometry checks, Record/rollback and all
transaction branch ordering in their previous owners. This is source layout,
not a compile-time exclusion, new authorization mechanism or generalized
admission. RW17 uses shared-tree glob. Extend existing ownership layout test;
verify exact source pre/postimages, full Python suite, the four existing
managed suites, RW17 build/deploy and manifest/DLL identity. No new Native
launch in 0002: pure partial-class relocation leaves all member bodies and
call sites identical; no new numerical evidence or native execution claim.
A later changed behavior/production admission requires its own justified
runtime tests; do not repeat FanLong/R01 only to requalify old evidence.

### Gate strategy (proposal, owner decision required)

- Keep the mandatory generalized R01 gate; 600 Pa bounded numeric/transport
  PASS, physical screen HOLD. The original R10 screen flags the imposed 600
  Pa seed and the first 4.589Q terminal grille flow; after first cycle the
  measured pressure is at most 287.617 Pa. A forced initial condition is
  not an unexplained solver-created excursion, but the original screen
  cannot be waived automatically. Define a pressure-decay/source-accounting
  acceptance contract independently of the R10 comfort/low-flow screen.
- 1600 Pa ordinary terminal ~12.31Q exceeds candidate 6Q; 4000 Pa is outside
  current 2000 Pa pressure envelope. Neither is an actual candidate pass or
  proven candidate physical failure. No blind cap increase, clamp or Legacy
  fallback. Determine intended supported production domain and a safe
  rejection/recovery path before any further high-load experiments. The
  exact samples are not established immutable thresholds, but changing
  coverage or limits requires explicit owner approval.
- R10 matched cadence provides strong descriptive evidence for restored
  uncoupled behavior; actual Jet Legacy terminal law inconsistency invalidates
  Legacy as an absolute oracle. Keep original HOLDs until model-consistent
  selected source/flow accounting and appropriate acceptance are agreed.
- FanLong three paced arms pass bounded original screens; no repeat needed.
  Zero Native storage-floor discards in the successful candidate remains
  a limitation, not a causal recovery claim. No new overflow/combined-epoch
  scenarios as prerequisites absent an original gate rationale.

No change to A/B/D gates, Phase 4 entry, Legacy default, or RW17 priority.
0002 is not final B closure. Local verification reviewed below;
next decide admission/physical gate contract before production generalization.

## B09-0002a/b verification and 0003 checkpoint

Archive `AO-phase35-b09-0002b-20261209T122134Z-6ece04c5.zip`, SHA256
`6aeae3be0d244c0771710a67f370672c889e1f9b84b88d9e1c638322c94e740d`. Outer and nested CRC PASS, 19/19 outer and
10/10 prior manifest entries, all ten LF-normalized postimages match the
reviewed plan. 0002 initially stopped at an unrelated generated-file whitespace
check; 0002a scoped check, Python 851 PASS / 2 skip and four managed suites
PASS, then build helper default RepoRoot failed before compilation. 0002b
reuses those exact test bytes and explicitly supplies RepoRoot. RW17
1.7.5028 rev893 build/deploy PASS, zero errors, five unrelated-source
warnings; built and deployed DLL hashes reported equal. DLL SHA256
`D08FAB39013251B19F3D7398F60FB2DC29D9006DFE53AC450BAB9DDBC9985CC3`,
MVID `e163f1e0-a9d7-46d2-b972-27fb2d349903`. Status before/after identical,
18.885 s, zero Native launches. Actual loaded DLL and runtime equivalence
NOT RUN; no new numerical or physical evidence. Duplicate dev/Workshop
package ID warning retained.

0003 records this evidence and commits exactly ten cumulative non-generated
paths, after pre/post-image and staged blob checks; no push. Build/deploy on
new HEAD to refresh manifest (require the same DLL identity for this
document-only change; if different, report and investigate, do not reset).
No new managed/Python suite or game launch: exact prior evidence reused.
The structural checkpoint is complete on successful local commit and build
verification, not a B/A closure.

## Proposed next decision — generalized R01 coverage and physical criteria

The historical Phase 2 matrix R01 requires a large positive pressure
difference to decay rather than grow, without artificial mid-run pressure
reset. The exact original AO_Test replay is owner-excluded, not the decay
obligation. The R10 screen (500 Pa maximum, 2 Q grille maximum) was defined
for a different trajectory. Keep its existing R01 HOLD as historical fact.
Do not retrospectively change the screen or present the 600 Pa experiment
as physical PASS. A distinct R01 decay gate is proposed, not adopted:

- Preserve all numerical, hard-envelope, epoch, rollback and final Record
  guards; distinguish seed, scratch, terminal and actual accepted transport.
- Predeclare a positive pressure-difference decay measure at the paired
  duct/room endpoints, report initial and subsequent samples, sustained
  decay, overshoot/rebound, actual elapsed ticks and no artificial resets.
  Do not require each cell or sample to be monotone without source evidence.
  Freeze quantitative bounds from reviewed historical decay controls before
  candidate acceptance; do not set them from candidate results alone.
- Compare selected source/accepted-volume accounting on a matched clock,
  and check wind/temperature and signed transport with existing model
  conventions. Neither a low final pressure nor a valid Record proves
  physical conservation. Keep original screen outcomes separately.
- Reuse 600 Pa raw evidence first (0008/0008a and exact 0011 historical
  controls); historical controls were not paced. Determine missing evidence
  before authorizing any new runs. No assumption that 600 Pa alone covers
  the mandatory generalized gate.
- 1600 Pa historical terminal exceeds 6 Q, 4000 Pa conflicts with the
  2000 Pa hard envelope. Decide the intended supported domain, safe rejection
  or recovery and required high-pressure coverage before experiments.
  Do not solve this by enlarging scratch/Record/pressure caps or falling
  back to the known unstable Legacy path. No arbitrary-map admission yet.

Owner decision required on adopting a distinct R01 decay evaluation contract
while retaining original historical HOLDs and all safety gates. Exact numeric
criteria and any coverage amendment must be separately reviewed before use.
R10 and Actual Jet physical HOLDs, selected B accounting, integrated A/B OPEN,
D NOT RUN, Phase 4 BLOCKED, Legacy default, RW17 priority unchanged.

## B09-0003 reviewed / B09-0004

Local checkpoint and identical DLL verified; owner approved distinct R01 decay evaluation. See [94](94-b09-r01-decay-contract.md) for evidence identity, observables, offline replay and remaining decision boundaries. No new solver or gate limits, no physical HOLD release.

## B09-0004 reviewed / B09-0005 decision boundary

The existing 200-cycle archive replay was collected; submitted report CRC,
13/13 manifest entries and six normalized documentation images independently
verified. See [94](94-b09-r01-decay-contract.md) for observed pressure decay,
control-only diagnostic proposal and model interpretation of signed flow.
No repeat of the 600 Pa candidate or FanLong is warranted merely for another
terminal pressure curve. Generalized R01 remains mandatory and OPEN. Owner
coverage decision required before additional high-pressure design or runs.

## B09-0005 reviewed / B09-0006

0005 local document/derived review PASS; owner approved bounded A-first
feasibility with conditional B, not a coverage change. See [95](95-b09-high-pressure-feasibility.md)
for static provenance and next offline investigation. No Native or solver
change, no gate closure.
