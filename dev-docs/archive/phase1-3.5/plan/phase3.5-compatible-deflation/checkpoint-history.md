# Phase 3.5 checkpoint archive through B10-0045

> **Historical evidence only.** Every status, “Current”, “Next”, run instruction, pending request and approval in this file belongs to its original checkpoint. Resume from [01](01-progress-and-handoff.md). Use [03](03-decisions-and-backlog.md) for effective authority, [02](02-regression-matrix.md) for gates and the [B index](phase-b-dynamic-topology/README.md) for topic searches.
>
> This one-time archive preserves the prior handoff, the old result table and distinct displaced notes from the plans and indexes. Identical paragraphs appear once. Relative paths follow the archive location. Keep future observations in their topic records.

## Historical gate results

| Gate / evidence | Disposition | Reference |
| --- | --- | --- |
| A fixed input support/correction and multi-aggregate regression | PASS within tested scopes, 38/38 evidence and 34/34 matrix trace checks | [10](phase-a-atmospheric-correction/verification/10-multi-aggregate-runtime-verification.md) |
| A frozen post-smooth / terminal | PASS in measured supports; experimental only | [20](phase-a-atmospheric-correction/verification/20-native-terminal-projection-verification.md) |
| E4 | PASS measurement protocol, 19/19; performance parity NOT established | [22](evidence/E4/22-e4-performance-results.md) |
| C stationary synthetic comparisons | COMPLETE, conditional scope | [23](phase-c-base-coupling/design/23-base-coupling-stationary-study.md) |
| C first native lagged sweep, SOR24/Jacobi23 | PASS, 94/94 and 79/79 | [24](phase-c-base-coupling/experiments/24-native-base-sweep-probe.md) |
| C guarded nominal SOR/Jacobi | PASS, 94/94 combined exact stores | [25](phase-c-base-coupling/design/25-guarded-implicit-port-candidate.md) |
| C Scratch and Record fault | PASS for expected abort/rollback only; NOT solve convergence | [25](phase-c-base-coupling/design/25-guarded-implicit-port-candidate.md) |
| C guarded B v4 divisor 1 | FAIL twice: both final envelope gates failed; diagnostic 92/92 exact port stores and 23/23 block descents, full-row RMS decreases; precommit rejection and restoration reported | [26](phase-c-base-coupling/experiments/26-r14-c-bounded-protocol.md) |
| C historical R14-C divisor 128 | Historical FAIL retained; integrated guarded B v4 divisor 128 PASS under bounded protocol | [26](phase-c-base-coupling/experiments/26-r14-c-bounded-protocol.md) |
| C integrated B v4 divisor 1 and 128 | PASS both one-cycle Jacobi23 runs; 184/184 rounded port stores, 46/46 port descents, 6/6 coarse descents; bounded frozen passive scope | [26](phase-c-base-coupling/experiments/26-r14-c-bounded-protocol.md) |
| Original AO_Test / exact 31-cell replay | OUT OF SCOPE by explicit user decision; historical NOT RUN retained | Scope amendment in master plan |
| C no-coarse full small-system direct reference | PASS: 8/8 no-coarse dense-reference cases and 29/29 managed suite; nominal Native no-coarse and R14-C evidence retained | [27](phase-c-base-coupling/experiments/27-c-closure.md) |
| C closure | COMPLETE within agreed frozen passive scope; production readiness NOT established | [27](phase-c-base-coupling/experiments/27-c-closure.md) |
| B03b Native dynamic projection | SOR24 and WeightedJacobi23 (2/3) with/without coarse PASS; original unit Jacobi23 quality HOLD | [24](phase-b-dynamic-topology/24-b03b-native-candidate-verification.md), [32](phase-b-dynamic-topology/32-b03b-weighted-jacobi-verification.md) |
| B03b Native rollback | 3/3 SOR24 and 3/3 WeightedJacobi23 coarse-ON, transaction scope only | [26](phase-b-dynamic-topology/26-b03b-native-rollback-verification.md), [34](phase-b-dynamic-topology/34-b03b-weighted-jacobi-rollback-verification.md) |
| B03b bounded Native transport | 3/3 matched SOR24 arms plus weighted coarse-ON PASS, one passive cycle only | [29](phase-b-dynamic-topology/29-b03b-native-transport-verification.md), [36](phase-b-dynamic-topology/36-b03b-weighted-jacobi-transport-verification.md) |
| B03b nominal no-op | 2/2 coarse-ON, epoch 1 and bitwise fixed reference | [39](phase-b-dynamic-topology/39-b03b-nominal-no-op-verification.md) |
| B03b cleanup / closure | 0041 six-arm replay PASS; 0042 removal/relocation six-arm replay PASS, no numerical differences; bounded B03b CLOSED | [42](phase-b-dynamic-topology/42-b03b-regression-isolation.md), [43](phase-b-dynamic-topology/43-b03b-closure.md) |
| A/C pre-merge layout and harness cleanup | 0046 PASS: A runtime/frozen, C no-coarse SOR/Jacobi, B03b nominal two-arm unchanged; no new integrated acceptance | [04](04-ac-integration-and-cleanup.md) |
| B04 preparation, ordered affine port response, bounded skew, dynamic windows | Managed PASS; actual B-v4 nonzero F0, generation, support changes and final Record/Finish queue PASS in scoped SOR24 | [58](phase-b-dynamic-topology/58-b04d-sor-acceptance-and-handoff.md) |
| B04 R05/R06/R07/R08 | 0015 fixed165 SOR24 160/160 cycles; 24/24 independent reference samples PASS; R08 fan stopped; v1/earlier failures retained | [57](phase-b-dynamic-topology/57-b04d-native-sor-review-and-joint-basis.md), [58](phase-b-dynamic-topology/58-b04d-sor-acceptance-and-handoff.md) |
| B04 R09 | 0010a v1 inactive Legacy dispatch 40/40 PASS; not rerun on 0015/0016 | [58](phase-b-dynamic-topology/58-b04d-sor-acceptance-and-handoff.md) |
| B06 R09 same-binary inactive sentinel | 0006 PASS: 80/80, PackedSor24 both arms, 40/40 inactive receipts, no active Record/queue, physical screen PASS; not bitwise physical equivalence | [70](phase-b-dynamic-topology/70-b06-r10-review-and-r09-sentinel.md) |
| B04 Native rollback | 0016 R06 AfterUpdate and AfterRecord 2/2 PASS; post-setup ownership scope only, no full-step gas rollback claim | [58](phase-b-dynamic-topology/58-b04d-sor-acceptance-and-handoff.md) |
| B04 powered/dynamic WeightedJacobi23 | HOLD/NOT RUN, owner-deferred in 0018; offline 9/24 is not Native evidence; passive and managed support unchanged | [59](phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md) |
| B04 actual in-solve changing affine coefficients | Historical 0015 epoch 1, not live nontrivial proof; B06-0002 bounded passive actual X transition PASS (see separate B06 row), no simultaneous nonzero F0/sky/nozzle claim | [59](phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md) |
| B04 scoped closure / B05–B06 | SOR inter-step work accepted under owner scope amendment; 0019 closure committed `3fb1da7`; B05a controls collected; B05a/b scoped closure PASS (0004/0005 same binary); B05c bounded numerical/rollback PASS with Jet physical HOLD; B06 in progress, full B gate OPEN | [59](phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md) |
| B05b shared Sky/Open SOR24 trial | 0002 80/80 cycles, Sky 3/3 and trajectory PASS; Open 2/3 and trajectory HOLD, first flow error 4.338 Q; 0003 extended block first reference PASS but 9/40 abort before Record (energy guard); 0004 Open 40/40, reference 3/3 and trajectory PASS; 0005 Sky 3/3 and R05 6/6 reference, 80/80 cycles and unchanged trajectory screens PASS; R05 residual max .994569/1 Pa; bounded B05a/b closed | [62](phase-b-dynamic-topology/62-b05b-sky-open-first-trial.md), [63](phase-b-dynamic-topology/63-b05b-open-implicit-block.md) |
| B05c R12Zero shared affine | 0007 bounded 36-cell implicit block 40/40, independent references 3/3 and trajectory PASS; zero rate exact, epoch 1; positive nozzle 0008 80/80, 6/6 references PASS, changing RHS observed; 0009 actual Jet Legacy collected; 0011a real Jet 40/40, 3/3 independent references PASS, thermal/flow HOLD; 0012a bounded rollback PASS; historical actual coefficient gate resolved in B06-0002 passive scope | [64](phase-b-dynamic-topology/64-b05c-nozzle-integration-plan.md) |
| B05a matched boundary/nozzle controls | 10/10 arms, 400/400 cycles; observation only; R11 references computed | [60](phase-b-dynamic-topology/60-b05a-boundary-controls.md) |
| B06 passive actual in-solve coefficient gate | 0002 PASS: actual X update 6/6, epoch 7, unscaled RMS/max .053473/3.159871 Pa, drift .001157, restored terminal and zero-cycle pretransport Record; nonzero F0/sky/nozzle simultaneous transitions not covered | [66](phase-b-dynamic-topology/66-b06-affine-coefficient-projection.md) |
| B06 R10 integrated nonselected-region regression | 0003/0003a controls collected; 0004 regional HOLD; 0005 aggregate basis numerical PASS, trajectory HOLD (corridor min 16.922798 C); generalized basis policy OPEN | [70](phase-b-dynamic-topology/70-b06-r10-review-and-r09-sentinel.md) |
| B06 bounded aggregate assembly | 0007 PASS: 40/40 ordered partitions match 0005, managed cap/membership tests PASS, 3/3 reference and regional gates PASS; general Native dispatch OPEN | [71](phase-b-dynamic-topology/71-b06-aggregate-assembly-contract.md) |
| B06 historical B v3 defect mechanism on B v4 | 0008 diagnostic PASS (Legacy open amplified 74/120; closed and CoupledCoarse open zero). 0009 closed/fan ramp PASS, Open/Cycle reference HOLD (22/24 overall; all trajectory screens PASS). 0010 bounded refined open/cycle PASS (12/12 direct references, both trajectory screens); general policy OPEN | [72](phase-b-dynamic-topology/72-b06-b-vent-controls.md), [73](phase-b-dynamic-topology/73-b06-b-vent-affine.md), [74](phase-b-dynamic-topology/74-b06-b-vent-aggregate.md) |
| B06 R13 affine temporal | 0008 ordinary R09/R10 Legacy/CoupledCoarse compatibility evidence; 0016 isolated R10 lifecycle/numerical PASS, physical HOLD; separate physical accounting and R09 explicit affine sentinel temporal OPEN | [78](phase-b-dynamic-topology/78-b06-r10-temporal.md) |
| B06 R01 / long R03–R04 | 0011 six controls complete; 600 Pa scratch and 1600 Pa terminal flow exceed candidate screens; R01 admission OPEN; 0012 pressure guard HOLD; 0013 225/350, ordinary block energy certification rejection at solve 226, 7/7 prefix references PASS, thermal FAIL, no failure snapshot; 0014 build FAIL CS0136; 0014a 239/350, pressure cap rejected solve 240; live direct reference max 2000.192554 Pa exceeds unchanged 2000 Pa cap; thermal FAIL; 0013 ordinary block energy sign unclassified; long diagnostic replay closed, R03/R04 HOLD. 0015 build FAIL (missing helpers); 0015a repair, both Native arms 80/80, 80/80 ordered partitions and 9/9 direct references PASS; R10 thermal HOLD (16.829 C), vent screen PASS; 0016 exact R10 temporal affine lifecycle/numerical PASS, physical HOLD; 0017 manufactured group-cap rollback PASS (13 to 17 groups, unchanged 495 cells, zero cycles, restored owned checkpoint and retired lease); ordinary R10 40/40, ordered groups 40/40, 3/3 sparse references PASS, thermal HOLD (16.829 C) | [75](phase-b-dynamic-topology/75-b06-remaining-controls.md) |
| B06 Native group-cap rollback | 0017 manufactured 17 groups / same 495 cells rejected by actual cap, owned rollback PASS; normal R10 40/40 numerical PASS, physical HOLD | [79](phase-b-dynamic-topology/79-b06-aggregate-overflow.md) |
| D physical accounting / consolidated R01–R14 | NOT RUN as integrated candidate | Original D gate below |
| Phase 4 entry | BLOCKED; performance attribution is not production readiness | [Phase 4](../phase4-performance-optimization/00-master-plan.md) |

## Previous handoff through B10-0045

**Current B10-0045, pending owner review.** [Detached comparison](phase-b-dynamic-topology/171-b10-general-convergence.md) and [managed checks](phase-b-dynamic-topology/173-b10-managed-convergence.md) support one grid IC-GMRES candidate with balancing on eligible support. [Pressure-dependent replay](phase-b-dynamic-topology/174-b10-changed-epoch-replay.md) changes the choke trajectory. General numerical eligibility and production selection remain open. [Duct mixing and minimum gates](phase-b-dynamic-topology/172-b10-duct-mixing-and-remaining-gates.md) and [physical screen audit](phase-b-dynamic-topology/175-b10-physical-screen-audit.md) distinguish measured attribution from proposed screen dispositions. Physical HOLD, generalized R01, candidate R02, selected accounting and integrated A/B remain open. Legacy default, production unapproved, D NOT RUN, Phase 4 BLOCKED.

**Historical B10-0044.** [The finite-budget convergence study](phase-b-dynamic-topology/168-b10-fixed-operator-convergence.md) reports a bounded numerical PASS at 20 and 200 Pa for IC(0)-GMRES36 plus SOR24. ExistingMap and staged failures remain recorded. General no-coarse eligibility and solver adoption are open. [Jet stage attribution](phase-b-dynamic-topology/167-b10-jet-stage-attribution.md) traced the coldest room cell to duct delivery at the inside grille. [R10 selected accounting](phase-b-dynamic-topology/170-b10-r10-content.md) joined thermal carry and accepted duct field changes. [The gate audit](phase-b-dynamic-topology/169-b10-original-gate-evidence-reconciliation.md) verifies the historical passive B2/B controls. Independent R02, generalized R01 and integrated A/B remain open. Physical HOLD, Legacy default, production unapproved, D NOT RUN, Phase 4 BLOCKED.

**Historical B10-0042 (prepared, runtime NOT RUN):** [166 — selected source-to-RHS and storage ledger](phase-b-dynamic-topology/166-b10-selected-source-stage-ledger.md). [B10-0041](phase-b-dynamic-topology/165-b10-selected-source-use-sites.md) verified the archived selected R10, wall and Jet replays offline. R02 exact passive coverage, generalized R01, selected accounting, integrated A/B and production admission/recovery remain OPEN. Active-port no-coarse numerical and physical gates remain on HOLD. Legacy is the default, D is NOT RUN and Phase 4 is BLOCKED. Earlier checkpoints describe historical results and plans.

**Historical B10-0041 (0040 verified; offline raw replay prepared):** [165 — selected source boundaries and raw replay](phase-b-dynamic-topology/165-b10-selected-source-use-sites.md). No new Native run; latest local source/use-site export and R10/wall/Jet archive replay pending. R02 exact membership OPEN; original gates unchanged, physical HOLD, Legacy default, D NOT RUN, Phase 4 BLOCKED. Earlier current/next statements historical.

**Historical B10-0040 (0039 committed; owner-approved direction):** [164 — original coverage audit and convergence work unit](phase-b-dynamic-topology/164-b10-owner-approved-convergence-and-gate-plan.md). Audit R01–R04 and material accounting gaps first; separate general finite-budget convergence work, no seed/omega search or production activation. No new Native runs in 0040. Existing HOLDs, generalized R01, integrated A/B, selected accounting and production authorization OPEN; D NOT RUN, Phase 4 BLOCKED, Legacy default. Earlier current/next statements are historical.

**Historical B10-0039 (0038 verified; numerical investigation checkpoint prepared):** [163 — original gate reconciliation](phase-b-dynamic-topology/163-b10-gate-reconciliation.md). Archive replay confirmed staged numerical HOLD; exporter runtime NOT RUN. No further seed/omega trials or promotion. Original B gates remain OPEN, physical HOLD, Legacy default, D NOT RUN, Phase 4 BLOCKED. Owner decision required before new convergence implementation; no new Native run. Earlier current/next statements are historical.

**Historical B10-0038:** [162 — staged Native evidence checkpoint](phase-b-dynamic-topology/162-b10-staged-native-checkpoint.md). 0037 40/40 actual no-coarse cycles; run export identity absent, archive recheck and run-owned snapshot repair prepared. Independent 1/20/40 reference PASS/FAIL/FAIL; staged qualification HOLD. No new Native runs, no solver change; next assess original B gate boundary before further numerical work. Existing 200 Pa FAIL, physical HOLD, selected accounting/generalized R01/integrated A/B/production OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default. Earlier current/next statements historical.

**Historical B10-0034 (0033 reviewed; guarded detached candidate prepared):** [158 — guarded no-coarse schedule](phase-b-dynamic-topology/158-b10-guarded-no-coarse-schedule.md). Explicit relaxation epoch, source-linked archived-input qualification NOT RUN; no game dispatch or production authorization. Existing HOLDs and OPEN gates unchanged; D NOT RUN, Phase 4 BLOCKED, Legacy default. Earlier current/next statements historical.

**Historical B10-0033 (0032 witness collected; detached schedule screen complete):** [157 — no-coarse schedule sensitivity](phase-b-dynamic-topology/157-b10-no-coarse-schedule-screen.md). First solve has one unchanged epoch; 23 high-omega sweeps followed by one unit-weight sweep passes all five existing reference screens only on the archived first input. Next: source-linked guarded schedule test before any isolated Native candidate; no production change, no seed search. Numerical/physical HOLD, selected accounting, generalized R01, integrated A/B and production authorization OPEN; D NOT RUN, Phase 4 BLOCKED, Legacy default. Earlier current/next statements historical.

**Historical B10-0031 (checkpoint prepared; 0030 Native structural PASS / numerical HOLD):** [155 — independent dispatch checkpoint](phase-b-dynamic-topology/155-b10-independent-dispatch-checkpoint.md). No more seed search or unchanged replay; first-solve flow reference defect is dominated by atmospheric nonport residual. Active no-coarse execution observed, qualification OPEN; selected accounting, generalized R01, integrated A/B and production authorization OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED, Legacy default. Earlier current/next statements historical.

**Historical B10-0030 (prepared; 0029 Native FAIL):** [154 — lower-seed active-port no-coarse](phase-b-dynamic-topology/154-b10-low-seed-no-coarse.md). 200/200 Pa rejected before Record; 20/20 Pa separate bounded witness NOT RUN. No cap/production change; physical HOLD, generalized R01, selected accounting, integrated A/B, active no-coarse and production authorization OPEN; D NOT RUN, Phase 4 BLOCKED, Legacy default. Older current/next statements historical.

**Historical B10-0029 (prepared; 0028 verified):** [153 — active passive ports without coarse support](phase-b-dynamic-topology/153-b10-active-port-no-coarse.md). Nonzero wall production/delayed divergence ledger verified; no identical R10 replay. Active-port no-coarse actual qualification NOT RUN; generalized R01, integrated A/B, selected accounting and production authorization OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED, Legacy default. Earlier current/next statements historical.

**Historical B10-0028 (prepared; 0027 verified):** [152 — selected wall ledger](phase-b-dynamic-topology/152-b10-selected-wall-ledger.md). Ordinary selected accounting 40/40 verified; wall producer/consumer ledger NOT RUN. Generalized R01, active-port no-coarse Native, integrated A/B, selected accounting and production authorization remain OPEN; physical HOLD, D NOT RUN, Phase 4 BLOCKED, Legacy default. Earlier current/next statements are historical.

**Historical B10-0027 (prepared; 0026 verified):** [151 — ordinary selected accounting](phase-b-dynamic-topology/151-b10-ordinary-selected-accounting.md). Inactive R09 PASS, Jet rate/volume evidence rejoined from 0025; ordinary selected accounting NOT RUN. Generalized R01, active no-coarse Native, integrated A/B, selected accounting and production authorization remain OPEN; physical HOLD, D NOT RUN, Phase 4 BLOCKED, Legacy default. Older current/next statements historical.

**Historical B10-0026 (prepared; 0025 verified):** [150 — inactive selection and selected accounting gap](phase-b-dynamic-topology/150-b10-inactive-selection-and-accounting-gap.md). All 27 submitted direct reference comparisons PASS; inactive selection qualification pending. Active no-coarse, generalized R01, integrated A/B, selected accounting and production authorization remain OPEN; physical HOLD, D NOT RUN, Phase 4 BLOCKED, Legacy default. Older current/next statements historical; no gate amendment.

**Historical B10-0025 (prepared; 0024 verified):** [149 — direct terminal reference and residual gate audit](phase-b-dynamic-topology/149-b10-direct-reference-and-gate-audit.md). B05-free direct paths and bounded state-selected 600/1600/4000 Pa execution verified; selected direct numerical references pending. Generalized R01, integrated A/B, selected source/flow accounting and production admission remain OPEN; physical HOLD, D NOT RUN, Phase 4 BLOCKED, Legacy default. Older current/next statements are historical. No gate amendment.

**B10-0016 prepared / 0015 verified:** [140 — independent passive transaction and Legacy control](phase-b-dynamic-topology/140-b10-independent-passive-execution.md). 0015 verified 40 actual passive kernel/Record receipts. Actual independent launch and generic solve-local transaction pending validation; no general production grant, cap change or physical approval. Legacy default; R01/A-B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED.

**Historical B10 execution-boundary checkpoint (0012r verified):** [137 — verified scope and next-agent handoff](phase-b-dynamic-topology/137-b10-execution-boundary-checkpoint.md). 947 Python PASS / 2 SKIP, five managed suites, RW17 Release and 40 ordinary-owned nominal collections PASS; 0011a AfterQueue/AfterDrain containment PASS. Execution-boundary development checkpoint only, not B or production closure. Legacy default; generalized R01 and integrated A/B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED. See the current B10 entry above for next actions.

**B10-0007a verified / 0008 prepared:** [133 — common affine Record boundary](phase-b-dynamic-topology/133-b10-common-affine-record.md). 939 Python PASS / 2 SKIP; five Managed suites, RW17 and two paced R10 40-cycle arms PASS. Extract common Record envelope/lease publication; nominal R10 and existing R12Jet AfterRecord rollback pending. No production authority, fallback or physical approval. Legacy default; R01/A-B OPEN, D NOT RUN, Phase 4 BLOCKED.

**B10-0006 verified / 0007 prepared:** [132 — launch-owned affine dispatch](phase-b-dynamic-topology/132-b10-affine-dispatch-scope.md). 938 Python PASS / 2 SKIP; five Managed suites and RW17 PASS; 40 nominal R10 cycles and one v12 detached 24-sweep witness PASS. Bind existing affine selection across launch/prepare/solve/Record/Finish; two nominal controls pending. No production authority or recovery; Legacy default, R01/A-B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED.

**B10-0005 verified / 0006 prepared:** [131 — initial state admission](phase-b-dynamic-topology/131-b10-initial-state-admission.md). 938 Python PASS / 2 SKIP; five Managed suites, RW17, 40 nominal R10 cycles PASS. Early actual seed and joint support resource checks; one nominal and one existing detached high-seed witness pending. No automatic initialization, production authority or fallback; Legacy default, R01/A-B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED.

**B10-0004 verified / 0005 prepared:** [130 — affine resource preflight](phase-b-dynamic-topology/130-b10-affine-resource-preflight.md). 938 Python PASS / 2 SKIP; five Managed suites, RW17 PASS; 40 nominal cycles and two intended first-cycle containment aborts PASS. B10-0005 existing resource caps checked earlier; native validation pending. No production authority, fallback, or physical approval. Legacy default, R01/A-B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED.

**B10-0003a verified / 0004 prepared:** [129 — live cycle failure containment](phase-b-dynamic-topology/129-b10-live-cycle-failure-containment.md). Nominal paced R10 Legacy and affine 40+40 PASS, 936 Python PASS / 2 SKIP, five Managed suites, RW17 PASS. B10-0004 isolated first-cycle AfterQueue/AfterDrain expected aborts and same-DLL nominal control NOT RUN. No production admission or rollback; Legacy default, R01 and A/B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED. Prior B10 entries historical.

**B10-0002 verified / 0003 prepared:** [128 — isolated cycle execution fence](phase-b-dynamic-topology/128-b10-isolated-cycle-fence.md). 934 Python PASS / 2 SKIP, five Managed suites, RW17 Release build/deploy PASS. B10-0003 integrates a main-thread cycle fence only into the existing PreTickV1 harness; no production admission, full rollback, or physical approval. Two nominal R10 arms pending; Legacy default, A/B and generalized R01 OPEN, D NOT RUN, Phase 4 BLOCKED. Earlier B10 status entries are historical.

**B10-0002 (prepared):** [127 — cycle mutation ownership and detached decision contract](phase-b-dynamic-topology/127-b10-cycle-mutation-and-decision.md). Exact B10-0001 documentation images verified from submission; runner reported generated-path drift. Revalidate locally before B10-0002. Pure decision helper only, no live callers, no cap/gate change. Legacy default; R01 and A/B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED.

**Post-merge B10-0001 (proposed designation):** PR #4 merged at `b0434ce8`; see [126 — production admission and recovery contract](phase-b-dynamic-topology/126-production-admission-recovery-contract.md). Static audit and proposed design only; prior PR preparation/next-action entries are historical. No cap, default or gate change. Legacy default; generalized R01 and integrated A/B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED.

**PR #4 review closure:** [125 — consolidated review dispositions and verification](phase-b-dynamic-topology/125-pr4-consolidated-review-closure.md). 0027 checkpoint committed; Review-0001..0008 verified locally. Review-0009 consolidates the remaining findings and commits only after successful verification. Check actual Git/evidence before merge. Original gates remain OPEN/HOLD; Phase D NOT RUN, Phase 4 BLOCKED, Legacy default.

**B09-0027 — bounded integration checkpoint (historical):** [116 — PR readiness and next-agent handoff](phase-b-dynamic-topology/116-b09-pr-readiness-and-handoff.md). 0026 same-DLL ordinary Legacy/inactive controls PASS (120 cycles); 0023–0025 typed request, per-Solve policy and evidence ownership regression PASS. All older current/next/pending statements below are historical. Intermediate development PR only; integrated A/B and generalized R01 OPEN, D NOT RUN, Phase 4 BLOCKED, physical HOLD, Legacy default. Production admission/fallback is the next separate work unit; no new high-pressure exploration.

## Resume after the intermediate PR

Read [116](phase-b-dynamic-topology/116-b09-pr-readiness-and-handoff.md), [110](phase-b-dynamic-topology/110-b09-high-pressure-checkpoint.md), [111](phase-b-dynamic-topology/111-b09-admission-contract-audit.md), [114](phase-b-dynamic-topology/114-b09-policy-evidence-ownership.md) and the original [matrix](02-regression-matrix.md). Verify the actual merged revision and branch before editing. Begin with arbitrary-map admission and failure/fallback contract design, not new pressure trials. Preserve the original coupled operator, true pressure residual/coarse correction, non-duct Legacy dispatch and all historical evidence; do not treat a fixture regression request or rollback as a production authorization. See 116 for blockers and review sequence.

**B09-0025 verified (historical):** [Policy/evidence ownership cleanup](phase-b-dynamic-topology/114-b09-policy-evidence-ownership.md). 0024 immutable per-Solve policy and bounded detached/repeat regression PASS; maintain all historical receipt schemas, admission and safety checks. A/B and generalized R01 OPEN, D NOT RUN, Phase 4 BLOCKED, physical HOLD, Legacy default.

**B09-0024 verified (historical):** [Immutable B05 per-Solve policy](phase-b-dynamic-topology/113-b09-per-solve-policy.md). 0023 classification and bounded detached/transport PASS; preserve stop stages, caps, evidence and authorization; A/B and generalized R01 OPEN, D NOT RUN, Phase 4 BLOCKED, physical HOLD, Legacy default.

**B09-0023 verified (historical):** [Typed B05 protocol classification](phase-b-dynamic-topology/112-b09-typed-protocol-classification.md); no change to authorization, caps or gates.

**B09-0022 historical:** [111 — regression admission contract audit](phase-b-dynamic-topology/111-b09-admission-contract-audit.md). 0021a commit and identical RW17 DLL verified; freeze existing protocol semantics before typed-policy refactor. No solver/cap/publication change; A/B and generalized R01 OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default. Earlier entries historical.

**B09-0021 checkpoint:** [110 — bounded high-pressure feasibility closure](phase-b-dynamic-topology/110-b09-high-pressure-checkpoint.md). 0020 actual 4000 Pa 40-cycle numerical/decay/selected bridge-law PASS; physical HOLD and generalized R01 OPEN remain. A-first feasibility exploration ends; next consolidate experimental admission and design arbitrary-map safety/fallback, not higher-pressure experiments. A/B OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default. Earlier current/next entries are historical.

**B09-0020 historical:** [109 — owner-approved 4000 Pa 40-cycle decay trial](phase-b-dynamic-topology/109-b09-4000-repeat-decay.md). 0019 single-cycle actual bridge transport PASS. Explicit repeat-only scope; one initial coarse and tracer seed, all 40 cycles Scratch/Record 40Q, accepted pressure 2000 Pa; no physical approval or coverage amendment. A/B and generalized R01 OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default. Previous status entries historical.

**B09-0019 historical:** [108 — owner-approved 4000 Pa single-cycle tracer transport](phase-b-dynamic-topology/108-b09-4000-tracer-trial.md). 0018a 1600 Pa bridge control PASS; one 4000 Pa actual Record/transport trial only, 40Q Record/Scratch, 2000 Pa accepted pressure, 4500 Pa/400Q unaccepted seed. No physical approval or coverage amendment; A/B and generalized R01 OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default. Earlier status entries historical.

**B09-0018 historical:** [107 — owner-approved 1600 Pa single-cycle tracer control](phase-b-dynamic-topology/107-b09-1600-tracer-control.md). Existing 20Q Record/Scratch, no model change; 4000 Pa actual transport not authorized. All open gates and physical HOLDs retained. Prior status entries historical.

**B09-0017 historical:** 0016 actual 4000 Pa detached numerical witness PASS, 24 sweeps, zero Record/transport; see [106 — high-flow transport audit](phase-b-dynamic-topology/106-b09-high-flow-transport-audit.md). Transport model audit / nonzero tracer evidence design only; no cap change, physical approval or coverage amendment. A/B and generalized R01 OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default. Older entries are historical.

**B09-0016 historical:** [105 — 4000 Pa Native roundoff retry](phase-b-dynamic-topology/105-b09-4000-native-roundoff-retry.md). 0015 Managed PASS; bounded high-seed raw-residual receipts, one detached retry only. No transport, cap or gate change. Earlier entries are historical.

**B09-0015 historical:** [104 — actual 4000 Pa response / bounded roundoff probe](phase-b-dynamic-topology/104-b09-4000-roundoff-recovery.md). 0014 Native failed before first sweep; rollback succeeded, actual fixed replay positive. Temporary Managed residual-path probe only; no transport or gate changes. Older status entries are historical.

**B09-0014 historical:** [103 — owner-approved 4000 Pa detached numerical witness](phase-b-dynamic-topology/103-b09-4000-detached-trial.md). No Record or transport; no change to general envelopes or gate status. Prior status entries are historical.

**B09-0013 historical:** [102-b09-4000-fixed-operator-feasibility.md](phase-b-dynamic-topology/102-b09-4000-fixed-operator-feasibility.md). 1600 Pa numerical/selected receipt trial PASS, physical HOLD retained; 4000 Pa fixed-operator hypothesis only, no cap or coverage change.

**B09-0012 historical:** [101-b09-r01-1600-record-trial.md](phase-b-dynamic-topology/101-b09-r01-1600-record-trial.md). Owner approved isolated 1600 Pa / Record 20Q / SelectedV1 only; no production or physical approval. 0011 checkpoint committed.

**B09-0011 historical:** [100 — Record envelope audit](phase-b-dynamic-topology/100-b09-record-envelope-audit.md); [99 — 600 Pa Native initialization result](phase-b-dynamic-topology/99-b09-native-initial-coarse-trial.md). 0010 bounded Native PASS (40 cycles, one initial coarse, 20Q accepted scratch); checkpoint exact cumulative changes. Next: owner decision on isolated 1600 Pa Record experiment, not a physical/production approval. A/B and generalized R01 OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default. Older status entries are historical.

## Historical status / next action (2026-12-09) — B09-0009 detached dynamic adapter initialization probe

B09-0003 local checkpoint `0a397bb0138acadde115b7a1265b3c07d0c8ed20`; 0005 docs and derived evidence PASS. Owner approved limited A-first exploration, conditional B if major redesign is needed, potentially per pressure regime. Read [95 — high-pressure feasibility](phase-b-dynamic-topology/95-b09-high-pressure-feasibility.md), [94](phase-b-dynamic-topology/94-b09-r01-decay-contract.md), [93](phase-b-dynamic-topology/93-b09-integration-audit.md), [92](phase-b-dynamic-topology/92-b08-bounded-checkpoint.md). 0006 static audit verified; 0007 frozen screen reviewed: coarse-only candidate selected; read [96](phase-b-dynamic-topology/96-b09-frozen-initialization-screen.md). [97](phase-b-dynamic-topology/97-b09-managed-initialization-probe.md) managed probe PASS; next [98](phase-b-dynamic-topology/98-b09-dynamic-initialization-probe.md) dynamic adapter probe, no runtime implementation yet. No cap/coverage amendment, no new Native run or physical approval; original R01 and integrated A/B OPEN, physical HOLDs retained, D NOT RUN, Phase 4 BLOCKED, Legacy default, RW17 primary. Historical entries below are not current instructions.

## Historical status (2026-12-09) — B08 bounded checkpoint

Read [92](phase-b-dynamic-topology/92-b08-bounded-checkpoint.md), [91](phase-b-dynamic-topology/91-b08-r01-admission-audit.md), [90](phase-b-dynamic-topology/90-b08-paced-fanlong-admission.md), [master](00-master-plan.md) and [matrix](02-regression-matrix.md). 0008a replay PASS, 600 Pa isolated transport numerical PASS / physical HOLD, generalized R01 OPEN. Prepare one exact local checkpoint of accumulated FanLong controls and R01 evidence; no new Native runs, no push. After checkpoint, owner disposition required before cap/coverage/sequencing changes. B09 audit is not gate closure. Integrated A/B OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default, RW17 primary. Historical entries below are not current instructions.

## Historical status (2026-12-09) — B07b-0003 pilot

Read [85](phase-b-dynamic-topology/85-b07b-scheduler-and-pacing-contract.md) first, then [84](phase-b-dynamic-topology/84-b07b-matched-physical-comparison.md) and [83](phase-b-dynamic-topology/83-b07a-performance-and-cadence-attribution.md). HEAD remains `da48490f48fa894080851cb531a7148abea25205`; B07 work uncommitted. 0001/0002 local PASS, unchanged DLL, zero Native runs. Scheduler audit complete within named paths. 0003 bounded nonblocking pre-tick pilot pending; read the reviewed contract appended to 85 before launch. No scheduler/physics change, no production promotion or formal Phase 4 entry. Matched physical, selected accounting, R01, FanLong and integrated gates OPEN. RW17 primary, RW16 best effort.

## Historical checkpoint status (2026-12-09)

Read [82 — bounded engineering checkpoint](phase-b-dynamic-topology/82-b06-bounded-engineering-checkpoint.md), [81 — repository audit](phase-b-dynamic-topology/81-b06-repository-audit-and-evidence-layout.md), [master](00-master-plan.md) and [matrix](02-regression-matrix.md). 0019 layout smoke PASS: actual group-cap rollback, 40/40 normal R10, ordered partitions and Record/queue 40/40, sparse references 3/3. Physical R10 HOLD. 0020 records the evidence and prepares one local bounded B05/B06 engineering checkpoint commit, subject to exact pre-commit validation. No new Native launches. Integrated B/A/D OPEN; R01, long fan/energy, general admission and selected source accounting unresolved; Legacy default; Phase 4 blocked. Next action after checkpoint: owner decision on gate strategy in 82. No sequencing change, no promotion, no push/PR/merge. Older entries are historical evidence, not instructions.

**Historical status (B06-0018, pre-closure audit):** 0017 manufactured group-cap rollback PASS (13 to 17 groups, unchanged 495 cells, zero cycles, restored owned checkpoint and retired lease); ordinary R10 40/40, ordered groups 40/40, 3/3 sparse references PASS, thermal HOLD (16.829 C). 0016 bounded temporal PASS, physical HOLD; 0014a represented direct solution exceeds 2000 Pa cap; 0013 energy sign unclassified. Read [80 — gate disposition and cleanup audit](phase-b-dynamic-topology/80-b06-preclosure-audit.md) and [79](phase-b-dynamic-topology/79-b06-aggregate-overflow.md). Full B and A/B/D gates remain OPEN. No new Native experiments, production promotion or implicit waiver.

Historical 0017: [Bounded SOR24 acceptance and handoff](phase-b-dynamic-topology/58-b04d-sor-acceptance-and-handoff.md). 0015 active SOR24 reference 24/24 and trajectory screens PASS; 0016 AfterUpdate/AfterRecord rollback 2/2 PASS. Commit scoped SOR implementation/evidence readers; powered WeightedJacobi23 HOLD/NOT RUN pending owner disposition. B04 remains open; no B05 entry or production promotion.

Historical action (0016): [0015 acceptance / Native rollback](phase-b-dynamic-topology/57-b04d-native-sor-review-and-joint-basis.md#0015-actual-result--0016-native-rejection-and-rollback). Fixed165 SOR24 4/4 active arms, 160 cycles, reference 24/24 and trajectory screens PASS. Verify isolated AfterUpdate and AfterRecord rejection/receipt retirement; powered WeightedJacobi23 HOLD, no full B04 closure or promotion.

Historical action (0015): [Fixed SOR relaxation trial](phase-b-dynamic-topology/57-b04d-native-sor-review-and-joint-basis.md#0014-actual-result--0015-fixed-sor-relaxation-trial). 0014 four SOR arms complete; 23/24 reference PASS, R05 cycle 11 HOLD. Offline baseline bitwise 24/24; existing fixed omega 1.65 trial 24/24, weighted screen 9/24. Explicit bounded SOR trial only, no limit changes or promotion; weighted Native and rollback pending.

Historical action (0014): [Source-consistent pressure envelope](phase-b-dynamic-topology/57-b04d-native-sor-review-and-joint-basis.md#0013-actual-result--0014-source-consistent-pressure-envelope). 0013 R06 direct reference confirms a >500 Pa represented solution in a cooling isolated enclosure. Explicit joint B-v4 trial uses existing 2000 Pa hard ceiling; original 500 Pa exceedances retained, other screens unchanged. Four SOR arms pending; no physical acceptance or scope expansion.

Historical action (0013): [Targeted pressure-envelope observation](phase-b-dynamic-topology/57-b04d-native-sor-review-and-joint-basis.md#0012-actual-result--0013-targeted-pressure-envelope-observation). 0012 R06 completed 26/40 then rejected at 508.90 Pa. Three available references PASS; declining closed-room pressure needs source attribution. One unchanged R06 replay, failure-only snapshot; no threshold changes or candidate approval.

Historical action (0012): [Bounded coarse-trial rejection](phase-b-dynamic-topology/57-b04d-native-sor-review-and-joint-basis.md#0011-actual-result--0012-bounded-recovery). 0011 R06 aborted at solve 17, earlier 16 completed and three available reference snapshots PASS. Retain joint A basis; discard only finite uncertified affine coarse trials, preserve strict guards and frozen reference limits. Native re-test pending.

Historical action (0011): [SOR review and joint restricted atmospheric basis](phase-b-dynamic-topology/57-b04d-native-sor-review-and-joint-basis.md). 0010a 5/5 arms, 200 cycles, exact Record/queue and R09 dispatch PASS; independent reference 17/24, R06/R08 quality HOLD. Peak failed rows are isolated nonducted supports. Reuse existing A classifier and append disjoint constant indicators in explicit v2; retain limits, no promotion.

Historical action (0010a): [Native affine first SOR trial / compile recovery](phase-b-dynamic-topology/56-b04d-native-affine-first-trial.md#0010a-source-linked-compile-recovery). 0010 applied; affine managed groups 22/22 and B04 Python checks 9/9 passed. Native preparation bridge compile blocked by missing B04 request test double (CS0103); no build or candidate launch. Fix test double only; rerun existing gates without changing limits.

Historical action (0010): [Native affine first SOR trial](phase-b-dynamic-topology/56-b04d-native-affine-first-trial.md). 0009 full-row controls PASS; 24 fixed references computed and first-trial screens frozen. Explicit isolated B04 Native candidate prepared, runtime NOT RUN; no production change.

Historical 0009: [Native control rows](phase-b-dynamic-topology/55-b04d-native-control-rows.md). 0008a managed/build PASS; Native candidate remains NOT RUN. Collect only four existing SOR24 controls with selected full-row snapshots before candidate limits are frozen.

Historical action (0008): [Bounded response roundoff compatibility](phase-b-dynamic-topology/54-b04d-bounded-response-roundoff.md) is the previous implementation contract. 0007 control review retained; its proposed skew interval certification is superseded by a narrowly scoped affine-only raw-residual screen and symmetric correction preconditioner. Managed/build accepted in 0008a; Native B04d NOT RUN; numerical/physical limits OPEN. Existing C/B03b policy and Legacy default unchanged.

Historical foundation snapshot: 2026-12-08. Read this file, the [master plan](00-master-plan.md),
and the [regression matrix](02-regression-matrix.md) before changing solver code.

## Historical B06-0018 entry

The prior audit capture request is superseded by the current review above.

**B03b CLOSED within bounded scope, post-cleanup Native regression PASS.**
The final cleanup evidence was collected with local HEAD
`3d4697b1984377d0611f53eee74175b263793015` and the reviewed 0042 working-tree
changes. This is a launch revision, not the hash of the final closure commit.
The verified code/evidence checkpoint before cleanup is
`b5d346c7fcc18dfc6fb76513a9f3e79d6496e252`. Final cleanup and documentation were merged by PR #3 before B04; historical launch hashes above are not the current branch HEAD.

Read in order:

1. [B05a source audit and control contract](phase-b-dynamic-topology/60-b05a-boundary-controls.md)
2. [B04 closure and B05 entry](phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md)
3. [B04 bounded SOR24 evidence and replay](phase-b-dynamic-topology/58-b04d-sor-acceptance-and-handoff.md)
4. [B03b closure report](phase-b-dynamic-topology/43-b03b-closure.md) and [technical summary](phase-b-dynamic-topology/44-b03b-technical-summary.md)
5. [Historical B04 entry](phase-b-dynamic-topology/45-b04-handoff.md) and [B03b repository audit](phase-b-dynamic-topology/46-b03b-document-audit.md)

SOR24 and WeightedJacobi23 (2/3) pass bounded fixed-topology projection,
coarse-ON transaction rollback, one passive cycle and nominal no-op gates.
Unit Jacobi23 remains quality HOLD. Actual live X changes were verified in B03b.
B04 adds bounded inter-step topology, actual affine F0, joint A support and
post-setup recovery; nontrivial in-solve affine coefficient change, open/sky,
nozzle, long trajectories and species/energy accounting remain open.
Powered/dynamic weighted qualification is owner-deferred, not PASS. B05/B06
and D NOT RUN; Phase 4 remains blocked. C remains closed and
Legacy default. Original AO_Test/exact 31-cell reproduction excluded by
owner decision; generalized R01 remains. Common C#/WebGPU relocation separate.

For the A and C foundations, read the [A consolidated disposition](phase-a-atmospheric-correction/21-a-consolidated-disposition.md),
[C consolidated closure](phase-c-base-coupling/28-c-consolidated-disposition.md) and
[A/C integration and cleanup audit](04-ac-integration-and-cleanup.md).
The pre-merge A/C layout-only change and source-linked harness fix (0044/0045)
passed all six bounded Native smoke arms; see the [0046 evidence record](04-ac-integration-and-cleanup.md#verification-boundary-for-this-layout-increment).
No original numerical gate is widened. Historical B03b launch paths and
hashes remain historical. The C adapter's source pin follows its identical
blob to Regression/PhaseC. The accepted cleanup and documentation were committed
before integration PR #3 (historical).

## Historical B04a static audit (2026-12-08)

Post-merge baseline `15cdc92b225829a8123835649a23ffe63a0e82df` (PR #3).
See [B04a topology lifecycle audit and preparation contract](phase-b-dynamic-topology/47-b04a-topology-lifecycle-audit.md).
Static source audit only; B04b preparation identity lifecycle and managed
reference tests proposed next. R05–R07 powered controls require explicit
response certification; passive diagnostics cannot substitute for them.
No solver change, build, Native test, matrix disposition or automatic commit.
Local application accepted in 0001 (see [48](phase-b-dynamic-topology/48-b04b-preparation-identity.md)).
B04 Native NOT RUN; A integrated acceptance OPEN, C closed, Legacy default and Phase 4 blocked.

## B04b detached preparation identity (2026-12-08)

[0002 contract and managed gate](phase-b-dynamic-topology/48-b04b-preparation-identity.md)
adds an owner-local lifecycle helper and separate eight-group source-linked
suite (P01–P07 + overflow). No Native caller change; managed/build/Native
NOT RUN in author environment. Next review local managed/build evidence,
then design actual caller wiring and affine reconstruction. P08 NOT RUN;
no B03b proof pin, numerical gate, default, or automatic commit change.

All subsequent sections of this file are chronological evidence snapshots,
not current instructions. Use the latest handoff for commands and paths.

## B04b Native lifecycle wiring (2026-12-08)

[0003 wiring and accepted 0002 evidence](phase-b-dynamic-topology/49-b04b-native-lifecycle-wiring.md).
0002 managed 65/65, Python 144/144, RW17 build/deploy PASS (developer-run);
33/33 manifest and 7/7 submitted post-image blobs independently verified.
0003 connects existing isolated dynamic request to preparation generation,
solve lease, Record receipt and Finish/abandon boundaries. Source-linked
bridge tests and RW17 compile/deploy NOT RUN; no Native activation, P08,
affine reconstruction or matrix disposition change. Review 0003 before B04c.

## Historical revision and evidence identities (C/E4)

- Origin `feat/phase35-a-atmospheric-correction` was last observed at
  `e70aad125435fd2f174712deca6de2d3def732fa` (cleaned counterpart of
  `4010e92d8f2f5767f4d6efcc3f80ee4a7998542c`). The latter native first-sweep
  experiment remains valid for the identical checked source/validator blobs.
- User local guarded implementation launch revision
  `9fd6663260ae36e6971c716a0af1de712c7646a2`; recorded dirty status comprised
  build-generated bin/obj. Last clean tested revision
  `36fe3cce189109c0834c823b0155692ad9607f96` (Record fault).
  DLL MVID `58b01d6d-9c23-4f77-9582-541799680d67`, SHA256
  `6F0A1E2EFDD9A52648A03BBC02472BB94CA7343EBAC0D1992A51E42DD0569835`
  identical for all four nominal/fault arms; prepared C save SHA256
  `66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D`.
  `AO-phase35c-guarded-native-recovery.zip` and
  `AO-phase35c-guarded-record-fault.zip`: 80/80 hashes, nominal 94/94
  rounded port stores, 47/47 block descents, both injected rollback records accepted.
  No independent whole-map dump or Player.log in those archives.
- E4: `29cd98bbdefb6c214df98849f6f0f2a46b54a5d2`, 19/19 runs; see
  [results](evidence/E4/22-e4-performance-results.md). E4 is closed.

## C implementation and experiment history

- First guarded R14-C control: clean launch revision
  `78ebc91f9da84d997006ca5f74ebbb59d6287fb7`, DLL MVID
  `807d4e1e-6327-4fb2-98e4-cabfa58bc3a1`, SHA256
  `DAB8C09A74C66BE6754FAE7AE52B1E8977F4293C5123CCCFDD5B5CA96C601207`.
  `AO-phase35c-guarded-r14c.zip`, 23/23 manifest file sizes and hashes match.
  Historical B v4 save, divisor 1, Jacobi23, aborted/simulation_failed:
  `R14-C final pressure/flow envelope`. Native evidence reports restored,
  commitStarted=false, no recorded flow, zero completed solves/cycles.
  The earlier four nominal/rollback results are unchanged. Divisor 128 NOT RUN.
- Failure occurred after detached Solve and historical stiffness checks returned;
  the intermediate limits and block-energy checks did not reject. Actual final
  pressure/flow and residual values were not serialized by the old failure path.
  Do not infer which final condition failed or that the full-grid residual
  decreased. No isolated Player.log in the archive.
- Diagnostic replay `AO-phase35c-r14c-control-diagnostic.zip`, run
  `20261207_170330_613_0d309b7bb32d40b1abe0f8baf5c70786`, clean launch revision
  `e9eadd04279d04c13722a7187ed1bb5aad79d78b`, MVID
  `08dd0a1f-60e5-472f-97b3-391ae0dd3ce8`, DLL SHA256
  `76B30BC74190F59C9FBCBA6B34C98F28D5C0EE2B256C186F72ECD0871940CC90`.
  23/23 hashes. Historical save/request matched. Again aborted before commit,
  restored reported, no transport/recorded flow, zero completed cycles.
  All 92 port stores exactly match the independent rational reference;
  23/23 port block energy changes strictly negative. Initial/final full-map
  max pressure 13.9062495/13.9057231 Pa, initial/final flow 0.1252349/0.1186503
  m3/s, peak intermediate 0.1902927 m3/s. Both final gates FAIL, residual gate
  PASS (RMS 0.2835965 -> 0.0703260 Pa, 58047 active interior rows).
  The prior 5 Pa regional bound was incorrectly imposed on the whole field;
  the initial full field already exceeds it. Do not reinterpret this as PASS.
- Integrated candidate `native-component-rounded-galerkin-v1`: implementation
  increment, Native NOT RUN. Reuses native eligible closed duct-component
  membership (no multi-aggregate refinement), builds a Galerkin operator from
  the **same represented float32 row diagonal** as the implicit port smoother,
  refreshes exact affine flows, and applies corrections on detached pressure
  at sweeps 8/16/23. Checks actual stored energy with outward intervals and
  post-correction global pressure/flow bounds. The independent checker rebuilds
  the projected matrix and residual from captured cell rows and compares the
  stored result and energy. Fixture-region membership is taken from the same
  native region lists used by the trajectory sampler. Keep the whole-map 16 Pa
  and regional 5 Pa bounds distinct; final flow 0.05 and regional wind 0.2
  unchanged. B guarded replay selects this candidate; prior B no-coarse evidence
  remains a failed historical reference (the no-coarse managed core and nominal
  C path remain unchanged). Do not treat coarse success as proof of independent
  base convergence. Reconstructed Python suite: RuntimeRegression 438/438,
  CoupledPressure 12/12; guarded inspector 38/38 included in RuntimeRegression.
  Four earlier C nominal/fault archives retain their dispositions; prior B
  rejected scratch audit still 92/92 rounded stores and 23/23 block descents,
  and its normal completion gate still rejects. Full C# build and Native
  execution are NOT RUN in this environment.
- Integrated Native result: `AO-phase35c-guarded-r14c-integrated.zip`,
  46/46 sizes and hashes verified; both inspect_guarded_port and inspect_run
  independently rerun and passed. Launch HEAD `78ebc91f9da84d997006ca5f74ebbb59d6287fb7`
  with recorded staged/unstaged source and documentation changes plus bin/obj.
  MVID `cb084483-ff5c-4654-8872-383197e5af1d`, DLL SHA256
  `C80F4742F842FE5FF603C492630256FE483AF6C35D4CC45A5261EB5755BD9B0E`.
  Both runs share historical B v4 save and binary; divisor 1 and 128 each
  completed one Jacobi23 cycle with three accepted coarse corrections.
  Combined 184/184 exact rounded port stores, 46/46 port block descents,
  6/6 coarse descents. Peak intermediate flow 0.190293 / 16.030073 m3/s;
  final recorded flow 0.00858149 / 0.00263267 m3/s; final regional absolute
  pressure 1.218355 / 1.238492 Pa; regional max wind 0.000741505 / 0.0362455 m/s.
  All predeclared bounded gates passed. See [26](phase-c-base-coupling/experiments/26-r14-c-bounded-protocol.md).
  No higher live divisor; no isolated Player.log; dirty status is recorded,
  but complete dirty diff is not contained in the export.
- User-approved scope amendment: `AO_Test` and exact 31-cell historical
  replay are OUT OF SCOPE throughout the project. Keep generalized R01,
  B v3 and all other controlled regressions. Do not transfer the original
  save requirement to B, D or final review.
- Final C closure protocol (executed successfully; see current status): run the existing source-linked GuardedPortBlock managed
  test project with eight added full nine-row dense-reference cases (29
  total). No solver source or fixture change in this increment. The new
  cases have no coarse basis, cover SOR24/Jacobi23, passive single port,
  stiff common-mode null, duplicate ports, and two independent networks
  with a manufactured beta/reservoir term. See [27](phase-c-base-coupling/experiments/27-c-closure.md).
  Native R14-C and earlier nominal/fault replays are not repeated. If all
  managed tests pass, record output and close C within its frozen passive
  scope, then start B. Actual native open/sky/nozzle and dynamic coefficient
  integration remain B; generalized R01 and full R01–R14 disposition remain
  B/D. Do not claim the original save was fixed or all production gates pass.
  No automatic commit or build/deploy is needed for this test/docs-only increment.

## Update discipline

Each logical increment records source revision, build identity, exact request,
expected and observed disposition, artifact names and limits here or in the
linked detailed record. Update the matrix only on evidence. Preserve old
failures even when superseded; separate planned, implemented, locally tested,
Native tested, reviewed, and production-ready. Keep ZIPs/logs outside the repo.

### Commit discipline (user decision, 2026-12-07)

Do not commit automatically after applying a patch or after an experiment passes.
Apply patches against the actual accumulated working tree, test/build/run, and
record the HEAD, staged and unstaged source diff (including untracked source
files where relevant), DLL SHA256/MVID and fixture identity. A dirty tree is
not itself a failure; build/launch provenance checks must still agree. Do not
bypass manifest checks. At a logical validation boundary propose a commit
split for the user's review, preserving experiment evidence and source history.

## B01 static audit (2026-12-07)

Remote HEAD observed `25d426748a186b31340371a352b255503da33969`, parent
`62379944e7fe47256dddb215a9cae0973972e43b`: C implementation/tests and
closure documentation already separated. Local worktree not inspected.
See [B01 audit](phase-b-dynamic-topology/01-dynamic-operator-audit.md) for
coefficient, topology, nozzle and transport ownership findings and the next
bounded reference/instrumentation increment. No solver change, build, new
DLL/fixture identity or runtime execution; B Native gates remain NOT RUN.
C remains closed; no matrix disposition change, no automatic commit.

## B02 coefficient epoch contract (2026-12-07)

Remote HEAD still `25d426748a186b31340371a352b255503da33969`; patch assumes
B01 already applied. [B02 contract and reference](phase-b-dynamic-topology/02-coefficient-epoch-contract.md)
adds a diagnostic-only epoch/lease checker and a separate source-linked
managed suite (four coefficient transition probes plus two identity/fault
cases). Independent Python fixture preview 4/4 PASS; managed 6-case suite
NOT RUN (no .NET in analysis container). No Native caller, solver change,
DLL/fixture identity, Native evidence or matrix disposition change. Local
worktree unavailable; apply to actual accumulated tree and run the managed
suite before reviewing B03. C remains closed; no automatic commit.

## B02 managed acceptance (2026-12-07)

Developer-run source-linked suite 6/6 PASS, exit 0; four transition
lines report epoch 2. Evidence `20261207T092623Z-mvz_5fcq.zip`: 15/15
manifest checks, seven frozen blob identities, identical before/after
source snapshots. Local HEAD `25d426748a186b31340371a352b255503da33969`
with accumulated B01/B02 source/docs changes. See [B02 verification](phase-b-dynamic-topology/03-b02-managed-verification.md)
for DLL hash, exact request, warnings, provenance limits and proposed
commit split. B03 may begin with bounded passive/no-nozzle dynamic
coefficient integration. Native B remains NOT RUN; C remains closed.
No automatic commit, no matrix disposition or production change.

## B03a detached epoch schedule (2026-12-07)

Remote HEAD `a538d538f8b1c18d3ee3e3797cfb0d3a4831db00` after B02 closure.
[Windowed schedule and reference](phase-b-dynamic-topology/04-b03a-windowed-epoch-schedule.md)
adds a new detached adapter and source-linked 12-case suite; C and B02
core files unchanged. Explicit candidate schedule: intermediate updates
after completed 4/8/12/16/20 (after any scheduled coarse action), final
update before last sweep, coarse only 8/16/final, unchanged 23/24 budget.
Independent exact-rational preview 4/4 PASS; managed and Native NOT RUN.
B03b must integrate actual choke update, ownership, Record and rollback,
with matched baseline limits before Native trials. Local worktree not
inspected; no game build/deploy, new DLL/fixture identity, commit or matrix
change. C remains closed and Legacy remains default.

## B03a managed acceptance (2026-12-07)

Developer-run source-linked suite 12/12 PASS, exit 0; all four dynamic
cases report final epoch 3 and all four frozen controls pass. Evidence
`20261207T094742Z-i6lpoanj.zip`: 15/15 manifest checks, seven frozen blob
identities, identical before/after source snapshots. Local HEAD
`a538d538f8b1c18d3ee3e3797cfb0d3a4831db00` with accumulated B03a patch.
See [B03a verification](phase-b-dynamic-topology/05-b03a-managed-verification.md).
B03b may begin; Native choke/Record transaction and rollback are not yet
implemented or tested. No C reopening, Legacy change, matrix disposition,
production promotion or automatic commit.

## B03b Native transaction implementation (2026-12-07)

Remote HEAD `29632fd7a93382f42420e8267a0ded770829ab80` after B03a acceptance.
[Integration and compile gate](phase-b-dynamic-topology/06-b03b-native-transaction.md)
adds opt-in native dispatch, actual UpdateChoke/evaluator integration, solve-local
checkpoint and Record rollback, terminal drift probe, and 7 managed cases.
B03a interface regression and game project compilation NOT RUN. No launch
switch yet; freeze matching control/fixture bounds and independent inspector
before candidate trials. Reset-with-nonunit state is rejected, not repaired.
No Native execution, new game DLL/fixture identity, C reopening, Legacy change,
regression disposition, promotion or automatic commit. Local tree unavailable.

## B03b managed / RW17 compile acceptance (2026-12-07)

Developer-run managed 19/19 PASS; actual 1.7 game project compile exit 0,
five warnings and zero errors. Archive
`AO-phase35-b03b-rw17-compile-20261207T100738Z-hsb8f68i.zip`: 17/17 manifest
checks, 18/18 reported source identities, unchanged source snapshots. See
[B03b compile verification](phase-b-dynamic-topology/07-b03b-rw17-compile-verification.md)
for exact reference paths, prior NOT RUN attempts, output identity limits
and the correction from the originally misstated 1.6 build target. Native
launcher/baseline/inspector still pending; do not arm or advance to B04.
C remains closed, Legacy remains default, no automatic commit.

## B03b baseline collection tooling (2026-12-07)

[Matched Native baseline protocol](phase-b-dynamic-topology/08-b03b-native-baseline-protocol.md)
adds a baseline-only wrapper and independent observation/archive inspector.
Four nominal C Legacy/CoupledCoarse SOR24/Jacobi23 arms, same fixture and
RW17 binary; no candidate arming or numeric threshold change. Python
synthetic controls 7/7 PASS, Native NOT RUN. Whole-grid intermediate and
actual choke transition coverage remain required before candidate trials.
No C reopening, Legacy change, automatic commit or B04 entry.

## B03b matched baseline observations (2026-12-08)

All four existing-solver nominal C controls completed, 12/12 scheduled
corrections observed. Archive `AO-phase35-b03b-baseline-20261207T220359Z-ap1jkz0a.zip`:
19/19 outer and 84/84 inner manifest entries verified; source snapshots
unchanged. Independent baseline inspector replay agrees with exported metrics.
See [baseline observations](phase-b-dynamic-topology/09-b03b-baseline-observations.md).
The matched controls differ substantially in regional pressure relaxation
and wind despite similar final duct flow. Baseline collection accepted only;
whole-grid sweep/choke instrumentation, independent reference and predeclared
candidate limits remain outstanding. Candidate Native NOT RUN, no B04 entry,
C reopening, Legacy change, production promotion or automatic commit.

## B03b observed native controls (2026-12-08)

[Sweep/choke observation protocol](phase-b-dynamic-topology/10-b03b-native-sweep-choke-observation.md)
adds bounded instrumentation to the existing four nominal controls and an
independent raw-array replay inspector. Terminal UpdateChoke is a restored
probe, not an accepted update. Synthetic checks 11/11 plus 7/7 baseline PASS
in review; new RW17 compile and instrumented Native NOT RUN. Repeat the
same save/game controls, review actual transitions and residual before
freezing candidate gates. No C reopening, candidate arming or auto commit.

## B03b native observation acceptance (2026-12-08)

All four instrumented existing-solver controls completed; independent
raw binary replay agrees with all summaries, outer 25/25 and inner 88/88
manifest checks, build copy 13/13, Python 18/18 rerun PASS. See
[observation verification](phase-b-dynamic-topology/11-b03b-native-observation-verification.md).
Twelve actual and four restored terminal updates are coefficient no-ops;
all 14,304 face instances miss the pressure-ratio branch. Nominal C is a
no-op control only. Next design a separate bounded native nonunit face/RHS
transition experiment and freeze its reference/limits. Candidate Native
NOT RUN; C closed, Legacy default, no B04 entry or automatic commit.

## B03b detached nonunit protocol (2026-12-08)

[Detached native nonunit transition protocol](phase-b-dynamic-topology/12-b03b-detached-nonunit-protocol.md)
adds a separate measurement opt-in with low-ambient scratch inputs to the
actual native choke update, exact represented-array replay, recovery and
forced candidate-cache reset negative control, and checkpoint restoration.
Existing 200 Pa live solver inputs unchanged. Python baseline 7/7, observer
11/11, manufactured 10/10 PASS in review. Four archived nominal raw inputs
predict target Z face 3037 multiplier 1 -> 0.009797164239 -> 0.019594328478;
forced reset predicts four stale represented faces, return zero. Predictions
only; new RW17 compile and native manufactured execution NOT RUN. No live
topology reproduction, candidate authorization, C reopening or automatic commit.

## B03b detached nonunit acceptance (2026-12-08)

Four Native manufactured arms PASS; outer 30/30 and inner 92/92 hashes,
build-copy 14/14, Python 28/28 and independent raw replays PASS. See
[detached verification](phase-b-dynamic-topology/13-b03b-detached-nonunit-verification.md).
Nonunit and exact recovery reproduced; forced stamp reset confirms four
stale represented faces with zero reported change in every arm. All
checkpoints restored; nominal observations identical to record 11 except
run IDs. Forced defect reproduction is not a natural topology event or
candidate PASS. Next review bounded reset reconciliation, preserving the
existing fail-closed guard and historical negative control, then design
live transition gates. Candidate NOT RUN; C closed, Legacy default,
no matrix change, B04 entry or automatic commit.

## B03b reset reconciliation increment (2026-12-08)

[Reset reconciliation](phase-b-dynamic-topology/14-b03b-reset-reconciliation.md)
restores represented faces/sky and signed RHS before candidate invalidation
resets factors, returning a positive repack signal on nonunit reset. Shared
update changes only invalidation behaviour; candidate fail-closed guard kept.
Wire v2 positive control; v1 historical negative evidence preserved. Python
34/34 PASS and four archived states predict zero stale faces, change
50.0351753 and max reset RHS drift 2.454e-8. New RW17 compile and fixed-path
Native execution NOT RUN. No live topology/packed certification, candidate
promotion, C reopening, B04 entry, matrix change or automatic commit.

## B03b reset reconciliation acceptance (2026-12-08)

Four detached Native v2 arms PASS; 30/30 outer and 92/92 inner hashes,
14/14 build-copy identities, Python 34/34 and independent new binary
replay PASS. See [reset verification](phase-b-dynamic-topology/15-b03b-reset-reconciliation-verification.md).
Forced reset restores all four stale faces, change 50.0351753, RHS within
frozen rounding bound, all checkpoints restored. Nominal observations
unchanged. Live topology, nonunit packed repack and dynamic candidate
remain NOT RUN; preserve candidate guard, historical v1 evidence, C closure,
Legacy default and matrix dispositions. Next: bounded live transition gates.
User decision: defer common C# source relocation to a separate future
refactor outside Phase 3.5; not a B03b/B04 gate. No automatic commit.

## B03b live transition input screen (2026-12-08)

[Screen and proposed bounded live fixture](phase-b-dynamic-topology/16-b03b-live-input-screen.md):
independent v2 manufactured bundle replay, 20 counterfactual ambient/scale
conditions across four arms, 7 new Python tests PASS. Only ambient 2000 Pa,
scale 8 gives nonunit signal in both actual Legacy update schedules and
both hypothetical CoupledCoarse checkpoint schedules. No joint RHS change;
all signal faces on C's lobe/corridor axis. Scaled archived pressure is not
an evolved low-ambient solution. Do not raise duct seed with lobe seed or
promote screening exclusions to acceptance bounds. Live fixture runner and
pretransport safety guards still NOT IMPLEMENTED/NOT RUN; candidate NOT RUN.
Keep C closed, Legacy default, versioned source paths, no matrix change or
automatic commit.

## B03b isolated live projection pilot (2026-12-08)

[Protocol and implementation](phase-b-dynamic-topology/17-b03b-live-projection-pilot.md):
new one-attempt low-ambient C replay (2000 Pa, duct +1 Pa, lobe delta 1600 Pa).
Map-owned override, neutral duct pressure/history checks, bounded observed
solver stages, deliberate stop after actual Record/MatrixTrace before
pressure gradient and transport, special synchronization/quarantine path.
A successful collection is explicitly zero completed cycles; not a new
physical acceptance gate or whole-cycle rollback. 54/54 Python PASS (13
new synthetic controls); old v2 detached archive independently passes.
RW17 compile and Native projection pilot NOT RUN. Next review four matched
projection-only arms, then design transport safety and actual full-cycle
baseline; no automatic escalation. Candidate Native NOT RUN, C closed,
Legacy default, no matrix disposition or automatic commit. Source paths
unchanged; separate future refactor per user decision.

## B03b first live rejection and diagnostic preservation (2026-12-08)

[Evidence and next increment](phase-b-dynamic-topology/18-b03b-live-first-rejection.md).
0017 RW17 compile passed; first Legacy24 arm rejected at sweep 1 for
standard flow 0.35362223199327986 > 0.1 m3/s. Seed/prepare and quarantine
markers preserved; no completed solves, correction, Record or cycle. No
physical/candidate acceptance, no evidence of actual nonunit transition.
0018 records the complete rejected observation prefix, independently
replays finite evidence, reports native rejection rather than missing stop
marker, and retains INCOMPLETE/nonzero exit on rejection. Python 59/59 PASS;
new RW17 compile and rerun NOT RUN. No numerical limit, seed or production
solver change. Keep C closed and common C# relocation separate.

## B03b rejected-prefix diagnosis and normalized live input (2026-12-08)

[Diagnostic and 0019](phase-b-dynamic-topology/19-b03b-live-background-pressure.md).
0018 compile and first rejection prefix verified; -4.625 Pa background
matches zero-gauge save codec round-trip. Exterior port seed 0 Pa, neighbors
-4.625 Pa; first sweep port drop to -3.63543 Pa explains flow rejection.
0019 normalizes only isolated live stored pressure outside nonzero seeds,
certifies full initial field, retains the same guards and historical proof.
Python 63/63 PASS; new Native NOT RUN. No production serialization change,
transport/candidate acceptance, C reopening, or common source relocation.

## B03b normalized Native projection verification (2026-12-08)

[Reviewed evidence](phase-b-dynamic-topology/20-b03b-live-projection-verification.md).
0019 RW17 compile and four normalized projection-only arms verified; Python
63/63 PASS, independent full binary replay PASS. Twelve actual Legacy X
coefficient transitions, no RHS/sky/Z change or representation mismatch;
CoupledCoarse unchanged iterative operator. All unchanged projection guards
satisfied. Terminal probes restore but Legacy drift remains nonzero. Zero
completed cycles by design; no nonlinear convergence, transport safety or
candidate acceptance. Next audit and predeclare pretransport checks before
full-cycle low-ambient baseline. Candidate NOT RUN, C closed, Legacy default,
common C# relocation separate, no automatic commit.

## B03b pretransport numerical screen (2026-12-08)

[Screen and staged gate contract](phase-b-dynamic-topology/21-b03b-pretransport-screen.md).
Exact accepted 0020 archive, raw final pressure/recorded Q and terminal velocity/
temperature inputs: ~1.5% model cell exchange, ~0.374–0.386 m3/s ideal-gas port
Q, Legacy raw choke jet targets 82.24/87.08 m/s vs uncapped scalar gradient
3.92/3.69 m/s; CoupledCoarse scalar 21.28/23.36 m/s, no committed jets.
76/76 Python PASS; default reuses accepted immutable replay, optional new
full replay exceeded budget. No C# changes or transport authorization.
Next implement isolated postprojection/FinishStep preview, stop before Advect;
actual chain/node state and content ledgers still missing. C closed, Legacy
default, source relocation separate, candidate/full cycle NOT RUN.

## B03b candidate-first scope correction (2026-12-08)

[Candidate projection gate](phase-b-dynamic-topology/22-b03b-candidate-projection-gate.md).
Owner directs focus back to actual DynamicGuardedSolve Native integration.
Retain 0020 accepted baseline and 0021 diagnostic screen. Supersede the
standalone pretransport-preview-first ordering: freeze projection criteria,
activate existing Native candidate in the isolated fixture, independently
certify actual epoch/terminal consistency, then verify Update/Scratch/Record
rollback and limited actual transport compatibility before closure. No
further general low-pressure infrastructure, transport redesign or production
codec change. Candidate/rollback/full cycle NOT RUN, no B04 entry, C closed,
Legacy default, source relocation separate, no automatic commit.

## B03b Native candidate projection implementation (2026-12-08)

[23 — Candidate projection protocol](phase-b-dynamic-topology/23-b03b-native-candidate-projection.md).
Four isolated matched C candidate arms, same 0022 bounds and 23/24 schedule;
actual native coefficient transitions and terminal Record proof with
independent audit. Python 86/86 PASS. RW17 compile and Native candidate
NOT RUN; execute candidate projection next. Quality and nonunit coverage
are separate from evidence collection. Fault and transport remain closure
gates; C closed, Legacy default, source relocation deferred.

## B03b Native candidate projection verification (2026-12-08)

[24 — Reviewed Native candidate evidence](phase-b-dynamic-topology/24-b03b-native-candidate-verification.md).
0023 RW17 compile and independent binary audit 4/4 PASS; source map 40/40,
build-source map 21/21; Python 86/86 PASS. All four arms have six actual X
updates, epoch 7, exact final Record and restored terminal probe; no live RHS
change. SOR24 both quality PASS; Jacobi23 both HOLD (max residual 68.1273 Pa,
terminal relative change 21.9184%, localized corridor). Frozen 0022 criteria
unchanged. Next Native Update/Scratch/Record rollback on accepted SOR path;
resolve Jacobi quality separately without increasing the sweep budget or
relaxing bounds. Limited actual transport remains required, NOT RUN.
B03b open; C closed, Legacy default, common source relocation deferred.

## B03b Native rollback protocol (0025)

[25 — Native rollback protocol](phase-b-dynamic-topology/25-b03b-native-rollback-protocol.md).
SOR24/coarse ON only, Update4/Scratch8/Record24; independent raw named-slot
snapshots and actual prefix/affine checks against accepted 0024 arm. Three
isolated expected-abort runs, no completed cycle, no transport authorization.
Python 99/99 PASS; C# compile and Native fault trials NOT RUN. Jacobi23 quality
HOLD unchanged; limited actual transport required later. B03b open, C closed,
Legacy default, source relocation separate.

## B03b Native rollback verification (0026)

[26 — Reviewed Native rollback evidence](phase-b-dynamic-topology/26-b03b-native-rollback-verification.md).
0025 RW17 build exit 0, independent raw replay 3/3 PASS, Python 99/99 PASS;
43/43 source and 22/22 build-source identities. Update4/Scratch8/Record24
reach actual expected fault and restore all 37 array slots/11 scalar items
bitwise with Native reference flags; Record mutated live pressure and
recorded flow before rollback. No pending duct gas, zero completed cycles.
Accept bounded SOR24/coarse ON transaction gate only. Next limited actual
SOR transport compatibility; Jacobi quality HOLD remains separate. No
generic transport redesign, no B04 entry, C closed, Legacy default, common
source relocation separate.

## B03b limited Native transport protocol (0027)

[27 — actual one-cycle transport compatibility](phase-b-dynamic-topology/27-b03b-limited-native-transport.md).
Existing 0020/0024 exact canonical projections gate one completed SOR24
cycle each for Legacy, CoupledCoarse and Dynamic/coarse ON. Existing
transport arithmetic unchanged; actual one-key FinishStep, raw Advect,
queued/consumed gas ledger and final fields independently inspected.
Python 115/115 PASS. Actual build and all three Native trials NOT RUN.
No additional generic safety system or physical redesign. Jacobi23 HOLD,
B03b open, no B04 entry, C closed, Legacy default, relocation separate.

## B03b limited Native transport verification (0029)

[29 — Reviewed one-cycle transport evidence](phase-b-dynamic-topology/29-b03b-native-transport-verification.md).
0027 compiled/deployed; its first Legacy cycle was recorded aborted due to
historical regional 50 m/s guard. 0028 reconciled only that observation
with 0027's predeclared envelope; repeat all three arms independently
verified 3/3, 117/117 Python PASS, 49/49 source and 24/24 build-source
identities. Matched projection digests; actual one-key Advect, final fields
and gas consumption pass. Legacy/Dynamic wind 81.17/82.56 m/s exceeds
historical regional guard; no normal gameplay or production approval.
Accept bounded SOR24/coarse ON transport gate; Jacobi23 quality HOLD remains.
Next diagnose Jacobi corridor error from existing 0024 evidence, no sweep
budget or tolerance change. B03b open; no B04 entry, C closed, Legacy default,
common C# relocation separate; no automatic commit.
## B03b Jacobi23 smoothing diagnosis (0030)

[30 — Detached Jacobi23 smoothing/timing screen](phase-b-dynamic-topology/30-b03b-jacobi-smoothing-screen.md).
Reproduce 0024 Jacobi OFF/ON pressure and coefficient states bitwise at
14/14 boundaries; 18 counterfactual arms, 12/18 quality PASS, all sampled
pressure/flow envelopes PASS. Timing alone remains HOLD on max residual;
weight 2/3 with original schedule gives max 6.1823 Pa, RMS .0621 Pa and
drift .05077 in both coarse variants. Select separate opt-in WeightedJacobi23
candidate with unchanged update/coarse cadence, budget and gates. Detached
result only; existing Jacobi Native HOLD, weighted Native NOT RUN. Preserve
SOR24 approval, C closure, Legacy default and separate source relocation.
Next bounded implementation/verification; no generic transport expansion.

## B03b WeightedJacobi23 Native projection implementation (0031)

[31 — WeightedJacobi23 Native projection protocol](phase-b-dynamic-topology/31-b03b-weighted-jacobi-projection.md).
Implement the 0030 selected weight 2/3 in the nonport Jacobi smoother only;
explicit weight in the detached input, window and immutable relaxation epoch.
Default unit Jacobi direct store, SOR, direct block/coarse correction, and
all limits/cadence remain unchanged. Weighted v3 wire binds actual float32
weight to launch and JSON. Run four original 0024 canonical bitwise controls
before two weighted Native projections; replay all weighted smoothing stages
against verified direct correction frames and seven binary pressure boundaries.
No weighted fault or transport authorization in this increment. New managed
and Native tests NOT RUN in review; original Jacobi quality HOLD, weighted
Native NOT RUN. B03b open, C closed, Legacy default unchanged; no B04 entry.

## B03b WeightedJacobi23 Native projection verification (0032)

[32 — Reviewed weighted Native projection evidence](phase-b-dynamic-topology/32-b03b-weighted-jacobi-verification.md).
Six structural passes, four canonical 0024 controls identical, weighted
full-field boundaries 14/14 bitwise and both weighted quality gates PASS
(RMS .06206 Pa, max 6.18229 Pa, terminal drift .0507667). Original unit
Jacobi23 remains HOLD; SOR24 unchanged. 128/128 Python PASS; 51/51 source,
24/24 build-source identities. Frozen v3 canonical reference digests in
32. Next bounded weighted coarse ON rollback and one-cycle transport using
existing harness; no transport authorization from projection alone. Nominal
no-op candidate control and closure review remain pending. B03b open,
C closed, no B04 entry, Legacy default and separate relocation unchanged.

## B03b WeightedJacobi23 Native rollback protocol (0033)

[33 — Weighted rollback protocol](phase-b-dynamic-topology/33-b03b-weighted-jacobi-rollback.md).
Reuse the 0025 audit with the accepted 0032 coarse-ON v3 reference; three
explicit faults at Update4/Scratch8/Record23 with Native evaluation counts
9/19/56 and frozen prefix/pressure digests. Jacobi omega null encoding is
checked explicitly, all other raw restoration and zero-cycle guards retained.
133/133 Python PASS; historical SOR rollback report identical; weighted
synthetic replay 3/3 is not Native evidence. New managed/build/run pending.
No weighted transport authorization, no B04 entry, C closed and Legacy
production default unchanged. Nominal no-op candidate control still pending.

## B03b WeightedJacobi23 Native rollback verification (0034)

[34 — Reviewed weighted Native rollback](phase-b-dynamic-topology/34-b03b-weighted-jacobi-rollback-verification.md).
All three weighted coarse-ON fault runs PASS (4/8/23 sweeps, 9/19/56
Native evaluations); exact 0032 success prefixes and scratch pressures,
37 array and 11 scalar slots restored bitwise, zero cycles, no pending gas.
133/133 Python PASS; 51/51 source and 24/24 build-source identities.
Next bounded weighted coarse-ON transport using the frozen 0032 v3 digest
and existing 0027/0028 gates. Nominal no-op Native control and closure
review pending. B03b open, C closed, no B04 entry, Legacy default and
separate relocation unchanged.

## B03b WeightedJacobi23 bounded Native transport protocol (0035)

[35 — Weighted one-cycle transport](phase-b-dynamic-topology/35-b03b-weighted-jacobi-transport.md).
Reuse the 0027/0028 existing transport path for the 0032 v3 coarse-ON
projection, with no faults and exactly one actual completed cycle. Keep
all physical envelopes, old 50 m/s diagnostic and SOR references unchanged.
Python 136/136 PASS, historical SOR transport export reproduced exactly;
0032 weighted proof passes the transport-only projection gate. Native
build/run NOT RUN. Nominal no-op control and closure review still pending.

## B03b WeightedJacobi23 bounded Native transport verification (0036)

[36 — Reviewed weighted Native transport](phase-b-dynamic-topology/36-b03b-weighted-jacobi-transport-verification.md).
One actual coarse-ON weighted cycle PASS; frozen 0032 canonical projection,
7/7 full-field boundaries, unchanged physical gates and exact transport
report replay. Python 136/136; 51/51 expected and 24/24 build identities.
Peak 83.874 m/s exceeds historical 50 m/s diagnostic but passes 120 m/s
trial cap; A/B difference 1595.181 Pa, not physical accuracy approval.
SOR and weighted bounded integration, rollback and transport accepted.
Next nominal no-op Native controls, then closure/commit review. Unit
Jacobi HOLD, C closed, B04 not started, Legacy default unchanged.

## B03b nominal no-op control protocol (0037)

[37 — Native nominal no-op controls](phase-b-dynamic-topology/37-b03b-nominal-no-op-control.md).
Two coarse-ON projection-only arms at restored 0010 ambient, 1/200 Pa seeds;
require epoch 1, six no-op coefficient updates and no-op terminal probe,
bitwise match to an unsplit fixed operator solve and original proof gates.
Native build/run pending; B03b remains open, C closed and Legacy default.

## B03b Native nominal no-op verification (0039)

[39 — Reviewed nominal no-op controls](phase-b-dynamic-topology/39-b03b-nominal-no-op-verification.md).
0038 ambient refresh correction resolves 0037's pre-PrepareStep rejection.
Two actual coarse-ON nominal controls PASS, epoch 1 throughout, all six
updates and terminal probe no-op, fixed-reference bitwise equality,
weighted full-field replay 7/7, zero cycles and no transport. Independent
Python 141/141; 51/51 source, 24/24 build-source identities. All bounded
B03b experiment gates satisfied. Enter closure review (not final closure):
repository-wide document audit/update, standalone technical summary and
handoff, cleanup inventory and implementation, post-cleanup verification,
logical commits. Unit Jacobi HOLD, C closed, B04 not started, Legacy
production default and separate source relocation unchanged.

## B03b post-verification cleanup (0041–0042)

[42 — Regression isolation and retired probe](phase-b-dynamic-topology/42-b03b-regression-isolation.md)
records the 0041 six-arm independent replay and 0042 pending cleanup gate.
Earlier progress entries below the current status are chronological evidence,
not current instructions. The manufactured reset probe can be reproduced from
the pre-cleanup checkpoint; current Python inspectors still read those archives.

## 0043 closure

All six post-0042 Native regression arms independently replayed; numerical
reports identical to prior accepted reports except run IDs. See the closure
report for exact archive and assembly identities. Remaining execution task:
commit the verified cleanup and final documents separately, check staging and
preserve generated/unrelated changes outside commits. No additional Native
experiment is required for documentation-only closure.

**0010 review:** 0009 actual Legacy control collected; 0010 v4-jet candidate HOLD (26/40, 25 complete Jet receipts, available references 2/2 PASS, physical gates FAIL). 0011 is one diagnostic repeat with unchanged numerical/physical settings. [Trial contract](phase-b-dynamic-topology/65-b05c-real-jet-affine-trial.md). Cadence debt remains open.

**B07c-0003 review / 0004 trial (2026-12-09):** B07c-0003 bitwise checkpoint trial: numerical/physical screen PASS, median 296.521 ms (previous 291.244 ms; no demonstrated improvement). B07c-0004 removes eager indexed diagnostic construction from the choke representation guard only; one Detailed R10/40 cycles, no guard or gate change. See [83](phase-b-dynamic-topology/83-b07a-performance-and-cadence-attribution.md). Matched physical comparison remains open; no further speculative micro-optimization after this concrete defect.

**B07c-0004 review / B07a-0003 plan (2026-12-09):** 0004 measured 181.016 ms median, zero allocation in four-check choke test, reference/regional and bounded physical screen PASS. Next one Detailed R10/40 cycles for nested full evaluator attribution only; see 83. Existing HOLDs and matched physical gate remain open, no Phase 4 entry or guard change.

**B07a-0003 review / B07c-0005 trial (2026-12-09):** evaluator attribution PASS, 186.595 ms median, 649 ticks/40 cycles, reference/regional and bounded physical screen PASS. Require before/after is 52.979 ms/solve (84.26% of evaluator); actual Native evaluation 0.055 ms/solve. Next typed int/bool checkpoint value comparison only, one Detailed R10/40 cycles and informational managed comparison; no skipped guard. See [83](phase-b-dynamic-topology/83-b07a-performance-and-cadence-attribution.md). All earlier HOLDs, matched physical gate and Phase 4 entry remain unchanged.

**B07b-0002 accepted / 0003:** see 85. Nonblocking pre-tick local+gas gate, three R10 arms, 120 cycles maximum. Full applied-source and accepted transport history NOT RUN; physical gates OPEN.

**B07b-0003 review / 0004 offline audit (2026-12-09):** B07b-0003: PreTickV1 clock pilot PASS (3 x 40 cycles, launches 6..240, sync 7..241). Affine versus Legacy uncoupled-region mean gauge differences <= 1.372 Pa and mean temperature differences < 0.000229 C over all 41 recorded samples; ductRoom versus CoupledCoarse mean gauge differences < 0.014 Pa. These are descriptive matched observations, not new tolerances. Full applied source history, same-tick visibility and accepted transport accounting OPEN; retain original physical HOLDs. See [86](phase-b-dynamic-topology/86-b07b-matched-observations-and-source-accounting.md). No Phase 4 entry. Next: bounded selected source/transport instrumentation, not another unchanged Native run.

**B07b-0004 review / 0005 next:** 0004 source pins, matched-observation replay, four managed suites, 787 Python tests (2 skip) and identical RW17 assembly PASS; zero Native runs. [87 — SelectedV1 accounting](phase-b-dynamic-topology/87-b07b-selected-accounting.md) defines a separate opt-in on PreTickV1, three paced R10 arms x40, NOT RUN. Selected source/transport evidence only; wall accepted flux and full exogenous/physical ledger remain OPEN, no physical HOLD release, no Phase 4 entry or commit.

**B07b-0006:** R10 selected evidence collected, full physical accounting HOLD retained; no repeated R10. Exact paced R12Jet Legacy/v4-jet two-arm pilot (80 cycles, NOT RUN), see `phase-b-dynamic-topology/88-b07b-paced-actual-jet.md` and `87-b07b-selected-accounting.md` in Phase B. No production change, no Phase 4 entry.

**B07b-0006 review / 0007:** paced Jet clock and candidate reference PASS; both temperature screens HOLD, Affine flow screen now within limit. Legacy 20/40 positive rates (all even cycles zero), Affine 40/40; accepted 1.483532 vs 2.550973 cell-volumes. Identical observed command history does not establish complete source/transport equivalence. Next one bounded Legacy loaded-rate witness, 40 cycles, NOT RUN: [89](phase-b-dynamic-topology/89-b07b-legacy-jet-rate-witness.md). No production algorithm edit, no physical HOLD release, no Phase 4 entry.

**B07b-0007 review / B08-0001:** Legacy terminal rate law inconsistent in all 40 paced Jet cycles after final coarse correction (36 pumps); normalized recorded command histories match 40/40. Jet/R10 physical HOLDs retained; no upstream Legacy fix or new Jet experiment. Next exact B v4 FanLong candidate with PreTickV1, 350 cycles max, one Native arm, unchanged limits and original failure witness. See [90](phase-b-dynamic-topology/90-b08-paced-fanlong-admission.md). Integrated A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

### B08-0002 — bounded FanLong storage-floor recovery

See [90](phase-b-dynamic-topology/90-b08-paced-fanlong-admission.md) for B08-0001a reviewed failure and exact witness, and the scoped opt-in recovery plan. 210/350; exact positive rounded block energy at storage floor; previous pressure/physical HOLDs unchanged. One paced FanLong candidate, no controls, no production/default/cap changes. R01 and integrated gates remain OPEN.

**B08-0002 reviewed / checkpoint:** paced FanLong candidate 350/350, 10/10 selected refs and existing physical/fan screens PASS; 350 Record/queue, 2100 producer ticks. New ordinary storage-floor discard count zero, managed test PASS; Native recovery not demonstrated, prior failures not waived. See [90](phase-b-dynamic-topology/90-b08-paced-fanlong-admission.md). B07a/c, B07b and B08 bounded candidate work are separate logical commit boundaries, not integrated acceptance. Next two paced FanLong controls, then R01. A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

**B08-0003 planned:** checkpoint `f7a32c094236d51e4b0d3598fd85d826726a2451` committed (three logical commits); build identity unchanged from B08-0002. Admit only ordinary Legacy and CoupledCoarse PreTickV1 B-v4 FanLong controls, existing exact fixture and schedule, 350 each, 6 ticks/0.2 dt, no affine/MatrixTrace/accounting. Ordinary control relaxation remains existing settings; candidate fixed omega policy unchanged. Reuse original candidate archive, revalidate original run ID, compare recorded initial states, clocks, environment, fan stages and trajectory/flows. New DLL differs only in regression admission, not solver/transport; candidate is a historical pinned binary, not same-binary control. No full source/transport ledger or new tolerance. Existing screens and HOLDs retained. 2 runs/700 cycles; 2100 producer ticks per arm; previous ordinary 77–78 s each, total estimate 3–4 min. No automatic retry or commit. R01 follows; A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

**B08-0003 review / 0004 next:** paced FanLong controls 2 x 350 PASS, historical candidate reused; all screens/fan gates PASS, bathroom Legacy difference 54.008 Pa (not exact equivalence). Full physical accounting and previous HOLDs retained. No further unchanged FanLong. Generalized R01 historical control admission audit (0004a: raw replay conditional on exact original availability, otherwise historical summary only), 0 Native runs, no cap or solver changes: [91-b08-r01-admission-audit.md](phase-b-dynamic-topology/91-b08-r01-admission-audit.md). Integrated A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

**B08-0004a reviewed / 0005 next:** historical FanLong replay PASS; R01 raw original absent, no new R01 evidence. One exact 600 Pa C-v1 R10 pre-sweep witness with unconditional rollback and zero completed cycles; unchanged caps, no Record/transport, no candidate admission. See [91](phase-b-dynamic-topology/91-b08-r01-admission-audit.md). A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

**B08-0005 reviewed / 0006 next:** original R01 0011 recovered and audited (160 historical cycles); actual 600 Pa prepared initial Native/Affine/stored flow 47.00848 Q exceeds 20Q scratch, pressure within 2000 Pa; rollback PASS, zero sweeps/cycles. Extend isolated witness with frozen represented rows and independent sparse reference, no cap or solver changes, no Record/transport. See [91](phase-b-dynamic-topology/91-b08-r01-admission-audit.md). Owner approval required before live admission policy changes. A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

**B08-0006 reviewed / 0007 owner-approved next:** frozen initial 600 Pa reference 4.590013 Q, max 63.5552 Pa, seed 47.00848 Q. Owner approved only explicit first-solve detached v8 diagnostic scratch 64Q, live 20Q/2000Pa/6Q unchanged, 24 sweeps maximum, mandatory rollback before Record/transport, zero completed cycles, no auto widening. See [91](phase-b-dynamic-topology/91-b08-r01-admission-audit.md). R01 admission OPEN; 1600/4000 excluded; A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

**B08-0007 reviewed / 0008 owner-approved next:** detached SOR24 600 Pa terminal 4.589122 Q, reference screens and rollback PASS, no changed epochs or transport. Explicit v9 isolated 40-cycle paced transport only: first Solve 64Q, subsequent 20Q, unchanged 2000Pa/6Q/energy guards, actual cap receipts. See [91](phase-b-dynamic-topology/91-b08-r01-admission-audit.md). R01 admission OPEN; 1600/4000 excluded; A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

B08-0008/0008a: 600 Pa isolated first-only 64Q transport completed 40/40; dedicated reference and regional screens PASS, physical HOLD (seed/first grille flow). Common dispatcher repair and offline replay only; see phase-B 91. No expanded admission or production approval.

**B10-0008a verified / 0009 prepared:** common Record rollback PASS; next common live operator binding/update/terminal check, existing nominal, Jet rollback and B06 projection witness only. See [134](phase-b-dynamic-topology/134-b10-common-live-affine-operator.md). Production opt-in not enabled; prior gates unchanged.

**B10-0009 verified / 0010 prepared:** shared operator and projection replay PASS; correct ordinary scheduler handle ownership and fail-closed bounded collection. See [135](phase-b-dynamic-topology/135-b10-ordinary-scheduler-boundary.md). Production domain proposed, not authorized. Existing gates unchanged.

**B10-0010 verified / 0011 prepared:** nonpaced nominal success PASS; reuse exact R10 fault sites on ordinary scheduler branch, test save-entry rejection and guarded tick reentry, no production or recovery approval. See [136](phase-b-dynamic-topology/136-b10-ordinary-fault-probe.md).

**B10-0011a verified / 0012 prepared:** ordinary AfterQueue and AfterDrain containment PASS. One final authenticated ordinary nominal R10 control, 40 cycles, to verify queue ownership success before checkpoint. See [136](phase-b-dynamic-topology/136-b10-ordinary-fault-probe.md). No production admission, recovery or gate change.

- B10-0016 verified; [141 — pre-source topology selection and clean rejection](phase-b-dynamic-topology/141-b10-pre-source-topology-rejection.md) is the next implementation increment. Production opt-in remains closed.

- B10-0017 verified; [142 — direct affine without B05 diagnostics](phase-b-dynamic-topology/142-b10-direct-affine-no-b05.md) is the next implementation increment. Production opt-in remains closed.

- B10-0018 verified; [143 — independent Sky candidate](phase-b-dynamic-topology/143-b10-independent-sky-candidate.md) is the next increment. Production opt-in remains closed.

- B10-0019 verified; [144 — independent fan and vent candidate](phase-b-dynamic-topology/144-b10-independent-fan-and-vent-candidate.md) is the next increment. No B/D approval or production opt-in.

- B10-0020r: 430/430 direct cycles; FanLong completes but thermal screen HOLD. See [145 — independent open-boundary candidate](phase-b-dynamic-topology/145-b10-open-boundary-candidate.md). B/D gates unchanged; no public opt-in.

- B10-0021: 40/40 independent R11Open direct cycles; B10-0022 adds shared-inlet Jet candidate using existing source law. See [146](phase-b-dynamic-topology/146-b10-independent-jet-candidate.md). Physical HOLDs and B/D gates unchanged.

B10-0022 direct Jet 10/40 then extended block energy / row-floor rejection; ordinary quarantine retained. B10-0023 bounded certified rounded alternative and failure-only witness, not a tolerance waiver; see [147](phase-b-dynamic-topology/147-b10-certified-extended-jet-backtrack.md). No physical approval, generalized R01 and A/B OPEN, D NOT RUN.

B10-0024: [state-selected R01 initialization](phase-b-dynamic-topology/148-b10-state-selected-r01-initialization.md) prepared; 0023 Jet direct execution PASS, physical HOLD retained.

**B10-0035 update:** 0034 guarded archived-input PASS; bounded staged Native qualification prepared, NOT RUN. See [159](phase-b-dynamic-topology/159-b10-staged-no-coarse-native.md). Historical no-coarse numerical/physical HOLD and all remaining B/D/release gates are unchanged.

**B10-0037 update:** 0036 Native FAIL after 1/40 cycles; first receipt reference PASS; second solve rejected solely for balanced nonzero F0. Align isolated staged entry with existing closed passive component balance, all other constraints unchanged. Prepared, NOT RUN; see [161](phase-b-dynamic-topology/161-b10-staged-balanced-intercept.md). Existing B/D gates and Legacy default unchanged.

## Plan checkpoints and earlier navigation

Status: implementation in progress. **This directory is the canonical Phase
3.5 implementation plan.** Keep the scoped static model analysis in
[Phase 3.5-0](../phase3-model-analysis/00-master-plan.md); physics derivations
and producer ledgers remain in the [simulation model reference](../../simulation-model/README.md).

**Historical checkpoint (B09-0009):** B08 bounded engineering checkpoint committed;
see [92](phase-b-dynamic-topology/92-b08-bounded-checkpoint.md) and
[93 — B09 integration audit](phase-b-dynamic-topology/93-b09-integration-audit.md).
B09 admission layout verified in 0002a/b; 0003 local checkpoint complete.
Owner approved distinct R01 evaluation; see [94](phase-b-dynamic-topology/94-b09-r01-decay-contract.md).
0004 raw replay reviewed; 600 Pa terminal decay strongly supported. B09-0005 proposes a bounded diagnostic screen, not a formal acceptance gate. Owner approved A-first feasibility exploration with conditional B fallback; see [95](phase-b-dynamic-topology/95-b09-high-pressure-feasibility.md). 0006 static audit PASS; see [96](phase-b-dynamic-topology/96-b09-frozen-initialization-screen.md) for 0007 offline initialization feasibility. 0007 coarse-only frozen screen promising; [97](phase-b-dynamic-topology/97-b09-managed-initialization-probe.md) detached managed probe PASS; [98](phase-b-dynamic-topology/98-b09-dynamic-initialization-probe.md) dynamic adapter probe pending. No cap, coverage or gate change. The detailed B row below is a
historical B06 snapshot supplemented by later
records; integrated A/B and generalized R01 remain OPEN, D NOT RUN and Phase 4
BLOCKED. No change to original acceptance or owner amendments.

## Navigation and document ownership

- [Current progress and handoff](01-progress-and-handoff.md): read first when resuming; update on every logical work increment.
- [Regression matrix and original gates](02-regression-matrix.md): predeclared criteria and observed dispositions; preserve historical failures and NOT RUN items.
- [Decisions and backlog](03-decisions-and-backlog.md): algorithm choices, rejected alternatives and deferred work; no implicit new prerequisites.
- [Phase A records](phase-a-atmospheric-correction/README.md), [Phase C records](phase-c-base-coupling/README.md), [Phase B](phase-b-dynamic-topology/README.md), [Phase D](phase-d-physical-accounting/README.md), and [common evidence](evidence/README.md).

- [A/C integration and cleanup audit](04-ac-integration-and-cleanup.md): consolidated maintenance boundary and inherited implementation; does not close A's integrated gate or reopen C.

## Fixed execution order

| Stage | Status / gate |
| --- | --- |
| 3.5-0 static reconstruction | COMPLETE within documented scope |
| 3.5-A atmospheric correction and MultiAggregate | Bounded numerical investigations complete; integrated candidate acceptance remains open |
| E4 | Measurement milestone COMPLETE; no performance parity claim |
| 3.5-C base coupling | COMPLETE within frozen passive scope: nominal and injected rollback passed; historical no-coarse control FAIL retained; integrated bounded R14-C divisor 1 and 128 PASS; managed no-coarse dense-reference 8/8 and full suite 29/29 PASS |
| 3.5-B dynamic/excluded conditions | Historical B06 snapshot (see 116 for current disposition): B01–B03b bounded complete; B04 inter-step SOR24 scoped closure committed `3fb1da7`; powered WeightedJacobi23 deferred HOLD; actual changing affine epoch gate carried to B05/B06; B05a 10/10 controls accepted; B05b bounded Sky/Open SOR24 and R05 sentinel PASS (0004/0005 same binary); B05c R12Zero bounded PASS (0007); positive nozzle 0008 bounded PASS; 0009 actual Jet Legacy collected; 0011a real Jet candidate 40/40, 3/3 references PASS, physical HOLD; 0012a bounded rollback PASS; B06-0002 passive actual atmospheric coefficient gate PASS; 0005 R10 aggregate numerical PASS / physical HOLD; 0006 R09 inactive sentinel PASS; 0007 bounded R10 aggregate assembly refactor PASS; 0008 B-v4 controls reproduce Legacy defect; 0009 Closed/FanRamp PASS, Open/Cycle reference HOLD; 0010 bounded OpenAggregate/CycleAggregate numerical and trajectory screens PASS (80 cycles, 12 references); 0011 six R01-style/long fan controls collected (860 cycles); high-pressure admission OPEN; 0012 pressure guard HOLD; 0013 225/350, ordinary block energy certification rejection at solve 226, 7/7 prefix references PASS, thermal FAIL, no failure snapshot; 0014 build FAIL CS0136; 0014a 239/350, pressure cap rejected solve 240; live direct reference max 2000.192554 Pa exceeds unchanged 2000 Pa cap; thermal FAIL; 0013 ordinary block energy sign unclassified; long diagnostic replay closed, R03/R04 HOLD. 0015 build FAIL (missing helpers); 0015a repair, both Native arms 80/80, 80/80 ordered partitions and 9/9 direct references PASS; R10 thermal HOLD (16.829 C), vent screen PASS; 0016 exact R10 temporal affine lifecycle/numerical PASS, physical HOLD; 0017 manufactured group-cap rollback PASS (13 to 17 groups, unchanged 495 cells, zero cycles, restored owned checkpoint and retired lease); ordinary R10 40/40, ordered groups 40/40, 3/3 sparse references PASS, thermal HOLD (16.829 C); integrated B remains OPEN |
| 3.5-D physical accounting and integrated regression | NOT RUN pending B/C |
| Phase 4 | BLOCKED pending accepted numerical operator |

Phase 3.5-C precedes B because the base solver must not depend on eligible coarse
support. E4 remains closed. New experiments may be added only if needed to close
an existing gate or explicitly approved; do not expand the critical path with
optional optimization. Keep Legacy default and production promotion blocked.

## B03b and B04 closure boundaries (2026-12-08)

The [bounded B03b closure](phase-b-dynamic-topology/43-b03b-closure.md),
[technical summary](phase-b-dynamic-topology/44-b03b-technical-summary.md)
and [historical B04 entry](phase-b-dynamic-topology/45-b04-handoff.md) preserve
prior evidence. The [B04 closure and B05 entry](phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md)
is the scope closure companion; [B05a control contract](phase-b-dynamic-topology/60-b05a-boundary-controls.md) records the control procedure; [B05a/b closure and B05c handoff](phase-b-dynamic-topology/63-b05b-open-implicit-block.md#0005-reviewed-result-and-b05c-entry) is the historical B05c entry. B04 scope amendment does not
satisfy the entire B gate. B05/B06 and D require their original evidence,
including actual changing affine epochs. No production promotion, C reopen,
Phase 4 entry or common-source relocation.

**0011a review / 0012 next:** 0011a real Jet candidate completed 40/40; independent references 3/3 PASS, terminal law PASS; local grille cooling and flow screens FAIL, no owner rejection; numerical coupling retained, physical HOLD. 0012 bounded first-solve real-pump rollback (AfterUpdate/AfterRecord) NOT RUN. Changing actual affine face/beta epoch and matched physical comparison remain OPEN. [Trial contract](phase-b-dynamic-topology/65-b05c-real-jet-affine-trial.md). Cadence debt remains open.

**0012a review / 0013 next:** both real-pump first-solve rollback arms PASS. Numerical and thermal/flow dispositions of 0011a unchanged. Selected coefficient/RHS evidence and one nominal R12Inlet control are next, NOT RUN. Actual nontrivial atmospheric epoch still OPEN by B06; no closure or production approval. See [65](phase-b-dynamic-topology/65-b05c-real-jet-affine-trial.md).

**0013 reviewed / B06-0001:** nominal RHS control PASS (126 RHS-only, 114 no-op, no atmospheric tracker masks; 18 independent row receipts). Actual atmospheric coefficient coverage OPEN. Jet trajectory HOLD unchanged. See [66](phase-b-dynamic-topology/66-b06-affine-coefficient-projection.md). No new Native trial in preflight.

**B06-0002 reviewed / 0003a next:** six actual X changes, epoch 7, terminal restoration and exact pretransport Record PASS for the passive shared affine path. [R10 controls](phase-b-dynamic-topology/67-b06-r10-control-plan.md): Legacy collected, repeat CoupledCoarse after observer-only repair; full B/A/D and real Jet physical HOLD remain open.

**B06-0004 reviewed / 0005 next:** R10 40/40, direct reference and
trajectory screen PASS; regional convergence HOLD. The enclosure-only
indicator misses the lobe differential mode. Reuse the existing native
aggregate partition (13 disjoint groups, 495 cells, unchanged caps) in one
bounded R10 SOR24 trial; no threshold/sweep changes. Frozen terminal-row
screen supports the choice, not Native approval. See
[69](phase-b-dynamic-topology/69-b06-r10-aggregate-refinement.md).
Remaining integration and Jet physical HOLD unchanged.

**B06-0005 reviewed / 0006 next:** R10 native aggregate basis 40/40,
reference and regional screens PASS (maximum pressure RMS error .019005 Pa;
A/B/corridor RMS .00363369/.00363368/.00000479835), trajectory HOLD at
cycle 39–40 (min 16.922798 C, unchanged 17 C floor). Preserve all screens.
Same 495 cells, 13 groups, 120 coarse corrections, no discarded trials.
R09 inactive dispatch sentinel is independently actionable; no new R10
trial or physical-model change. See [70](phase-b-dynamic-topology/70-b06-r10-review-and-r09-sentinel.md).

**B06-0007 reviewed / 0008 next:** bounded aggregate assembly equivalence PASS, no general activation or Native overflow rollback claim. Existing R10 and Jet physical HOLD retained. Collect fan-stopped B v4 closed/open controls for the historical B v3 defect mechanism; see [72](phase-b-dynamic-topology/72-b06-b-vent-controls.md).

**B06-0008 reviewed / 0009 next:** ordinary controls complete, B v4 defect mechanism reproduced. Bounded new affine vent request, static/dynamic vent and short fan schedule; no production changes or general aggregate admission. See [73](phase-b-dynamic-topology/73-b06-b-vent-affine.md).

**B06-0016/0017 update:** [78](phase-b-dynamic-topology/78-b06-r10-temporal.md) bounded R10 affine temporal lifecycle/numerical PASS, physical HOLD; [79](phase-b-dynamic-topology/79-b06-aggregate-overflow.md) explicit detached 17-group/495-cell overflow rollback and ordinary R10 numerical regression PASS; physical HOLD. General arbitrary-map admission and Native cell-cap qualification OPEN; no production promotion.

**B06-0018 pre-closure audit:** [80](phase-b-dynamic-topology/80-b06-preclosure-audit.md) reconciles original gate obligations and prepares the repository-wide documentation/source inventory. Full B/A/B/D approval remains OPEN, no new Native trial or scope waiver.

**B06-0018 reviewed / 0019 pending:** [81](phase-b-dynamic-topology/81-b06-repository-audit-and-evidence-layout.md) records the verified repository inventory and current-document corrections, plus layout-only extraction of affine receipt helpers. Two bounded R10 layout smoke arms NOT RUN. Full original gate unchanged; no source-model or production-policy change.

**B06-0019 reviewed / 0020 checkpoint:** [82](phase-b-dynamic-topology/82-b06-bounded-engineering-checkpoint.md) records layout smoke PASS (rollback, 40/40 R10, 3/3 independent references), physical HOLD and local checkpoint plan. No change to original integrated B/A/D gates or Phase 4 entry; next gate strategy requires owner decision.

## Owner amendment — B07 diagnostic priority (2026-12-09)

Owner approved [82](phase-b-dynamic-topology/82-b06-bounded-engineering-checkpoint.md)'s limited pre-Phase-4 diagnosis within B after local 0020 checkpoint. [83](phase-b-dynamic-topology/83-b07a-performance-and-cadence-attribution.md) is the current contract. No formal Phase 4 entry or changes to equations, caps, schedules, ownership, dispatch or acceptance criteria. B07b matched comparisons, B07c necessary improvements only with scoped review, B08 remaining gate resolution, B09 integrated B/A review are proposed subdivisions of existing obligations, not new acceptance gates.

B07a-0002 attribution collected; the owner approved continuing after reviewing the original objective. The first scoped B07c trial precedes B07b only to remove failure-message allocation from the epoch finite scan, with unchanged numerical and physical contract and one R10 run. See [83](phase-b-dynamic-topology/83-b07a-performance-and-cadence-attribution.md). No formal Phase 4 entry or broader optimization authorization.

B07c-0001 measured numerical PASS and one bounded R10 physical screen PASS; no matched physical approval. B07c-0002 read-only RequireCurrent trial PASS, median 291.244 ms, physical screen PASS only. B07c-0003 byte-span checkpoint equality passed without demonstrated speedup; B07c-0004 removes eager indexed choke diagnostic construction only; see 83. All existing gates unchanged.

## Owner platform priority (2026-12-09)

RW17 (RimWorld 1.7) is the primary supported development, build and validation target for this project. The owner reports 1.7 has officially released and explicitly directs that 1.6 compatibility is desirable only when incidental: it must not constrain architecture, optimization choices or the critical path. Do not add a 1.6 fallback, conditional implementation or separate test/build campaign solely for compatibility. Do not deliberately break compatibility when no tradeoff is needed; do not remove historical 1.6 files, change package metadata or relocate shared sources as part of this decision. The 1.6/Source directory is still the shared input to the RW17 build. Existing fixture/build identity pins (including 1.7.5028 rev893) are reproducibility constraints for this batch, not a claim about the latest game revision. If a later game build differs, rebaseline explicitly instead of silently weakening the pin. All existing A/B/D gates and Legacy default remain unchanged.

## B07c-0005 review / B07b-0001 (2026-12-09)

B07c-0005 reviewed: typed int/bool comparison retained, median 169.162 ms, bounded R10 screens PASS. Close the narrow individual optimization campaign, not performance or Phase B acceptance. B07b starts with historical time-axis audit, zero new Native runs; matched physical gate remains OPEN. See [84](phase-b-dynamic-topology/84-b07b-matched-physical-comparison.md).

## B07b-0002 scheduler audit (2026-12-09)

0001 local verification PASS, 769 Python PASS / 2 Skip, unchanged DLL, 0 Native launches. Static audit and proposed R10 pacing contract in [85](phase-b-dynamic-topology/85-b07b-scheduler-and-pacing-contract.md). Explicit review required before harness implementation and Native runs; no scheduler or physics changes in this increment. Matched physical and selected source/flow gates remain OPEN.

B07b-0003: 0002 source audit accepted; bounded R10 pre-tick clock pilot only (see Phase B 85). Production scheduler unchanged; no full exogenous history, accounting or integrated acceptance.

### B08-0002 — bounded FanLong storage-floor recovery

**B08-0002 bounded review:** paced FanLong candidate completes 350/350 and passes existing numerical/physical/fan screens; zero Native ordinary port storage-floor discards (managed coverage only). Matched controls and full accounting remain OPEN; next two paced FanLong controls then generalized R01. No change to integrated A/B, D or Phase 4 admission; see [90](phase-b-dynamic-topology/90-b08-paced-fanlong-admission.md).

**B08-0008a reviewed / bounded checkpoint:** full common CLI replay PASS, 40/40 original cycles, 960 sweep frames, three independent references and regional screens PASS; first 64Q then 39 x 20Q, terminal <=6Q. Original physical screen HOLD (600 Pa seed and first 4.589Q grille flow); no changed epochs or production admission. Generalized R01 remains mandatory and OPEN (1600/4000 Pa unqualified); no gate waiver, no Phase D/4 entry. See [92](phase-b-dynamic-topology/92-b08-bounded-checkpoint.md).

## Regression review notes

**B09-0027 disposition:** [116](phase-b-dynamic-topology/116-b09-pr-readiness-and-handoff.md) records verified policy refactor and same-binary Legacy/inactive controls, without amending any original gate. The 600/1600/4000 Pa isolated R01 decay diagnostics are positive, not generalized R01 or physical acceptance. A/B OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default. All earlier snapshots below are historical.

**B09-0020 evidence (historical):** 4000 Pa isolated 40-cycle numerical, terminal decay diagnostic and selected bridge-law PASS; see [110](phase-b-dynamic-topology/110-b09-high-pressure-checkpoint.md). Generalized R01 and integrated A/B remain OPEN; historical normal-trajectory screen HOLD, D NOT RUN. No gate amendment.

**B09-0011 (historical, before 1600 Pa authorization):** [99](phase-b-dynamic-topology/99-b09-native-initial-coarse-trial.md) records 600 Pa initial-coarse Native PASS within bounded scope; [100](phase-b-dynamic-topology/100-b09-record-envelope-audit.md) audits experimental Record ceiling and proposes isolated 1600 Pa scope, not yet approved. Existing physical HOLDs and original gate coverage retained.

Status: current disposition and preserved original staged gate contract.

**B06-0002:** 0001 preflight PASS; one isolated low-pressure affine projection (first solve only) authorized, Native NOT RUN. Actual coefficient change and numerical quality remain OPEN; zero completed cycles/no transport required. See [66](phase-b-dynamic-topology/66-b06-affine-coefficient-projection.md). Jet trajectory HOLD unchanged.

**0002 reviewed / 0003a next:** passive actual X coefficient witness accepted within its declared comparison limits. Remaining generalized R01–R04, B-v3 defect replay, R09/R10/R13/R14 dispositions, integrated A/B/D and Jet physical comparison are OPEN.

**B06-0003a reviewed / 0004 next:** R10 Legacy and CoupledCoarse controls accepted as evidence, not a physical PASS. One bounded affine R10 SOR24 candidate; direct and selected-region numerical screens and separate trajectory screen frozen in [68](phase-b-dynamic-topology/68-b06-r10-affine-candidate.md). Native NOT RUN. Other integrated and Jet physical gates unchanged.

**B06-0011:** [75](phase-b-dynamic-topology/75-b06-remaining-controls.md) records 0010 acceptance and remaining high-pressure/long fan control protocol. Native NOT RUN; no candidate admission or physical approval.

**B06-0012:** [76](phase-b-dynamic-topology/76-b06-long-fan-affine.md) records both aborted bounded long fan trials and 0014 dual failure diagnostic; R01 high-pressure admission OPEN, no cap change.

**B06-0018 reviewed / 0019 pending:** historical 0017 rollback, common and numerical validators replay PASS; physical HOLD. Repository review and layout-only smoke protocol in [81](phase-b-dynamic-topology/81-b06-repository-audit-and-evidence-layout.md). No new scenario approval or gate amendment.

**B07a diagnostic increment (owner-approved, 2026-12-09):** [83](phase-b-dynamic-topology/83-b07a-performance-and-cadence-attribution.md) records 0001a four-arm timing PASS, both affine numerical PASS / physical HOLD; 0002 two-arm guarded-window attribution collected, numerical PASS / physical HOLD. B07c-0001 allocation-only trial collected, numerical PASS and bounded physical screen PASS; prior HOLD and matched physical gate remain open. B07c-0002 read-only check allocation trial PASS (bounded R10 screen PASS only); B07c-0003 byte-span checkpoint trial PASS (bounded R10 only, no demonstrated speedup); B07c-0004 choke diagnostic trial NOT RUN; no existing gate disposition changes. Legacy default; Phase D/4/5 entry requirements unchanged.

## B07c-0005 review / B07b-0001 (2026-12-09)

B07c-0005 40/40 R10 reference/regional and bounded physical screen PASS; B07b-0001 historical cadence audit collected (5 prior runs, zero new runs); matched physical comparison and selected source/flow accounting OPEN. No changed gate, tolerance, or prior HOLD. See [84](phase-b-dynamic-topology/84-b07b-matched-physical-comparison.md).

## B07b-0002 scheduler audit (2026-12-09)

B07b-0003 pacing pilot: NOT RUN. Same-clock and gas completion vector check only; physical accounting remains OPEN even if clocks match. See Phase B 85.

## B09-0004 owner-approved evaluation distinction

[94](phase-b-dynamic-topology/94-b09-r01-decay-contract.md) defines R01-specific decay observables and offline replay. Existing R10 screen HOLD is preserved for 600 Pa; no new R01 numerical acceptance thresholds or physical PASS, no cap or coverage change. Generalized R01, integrated A/B and selected accounting remain OPEN; D NOT RUN, Phase 4 BLOCKED.

## B09-0005 reviewed decay evidence

[94](phase-b-dynamic-topology/94-b09-r01-decay-contract.md) records 200 historical
cycles and the separate seed witness. The 600 Pa candidate exhibits strong
terminal-series decay; no same-run pre-sweep endpoint pair, matched controls,
full transport ledger or general admission. Proposed retrospective diagnostic
screen is not an amended gate. Original 600 Pa R10 physical HOLD retained.
1600/4000 Pa unqualified; owner coverage disposition required. No new Native
run, no cap or formal gate change. Integrated A/B OPEN, D NOT RUN, Phase 4
BLOCKED.

## B09-0006 owner strategy

[95](phase-b-dynamic-topology/95-b09-high-pressure-feasibility.md): explore
minimal A with existing model/time integration first, conditional B if major
redesign is necessary. Existing R01 coverage and limits remain binding; no
new acceptance thresholds, cap changes or Native launches. 0007 offline
reference and initial-iterate feasibility before any new trial request.

## Decision history

The following labels use the terminology of the archived revision.

## Current B10 decisions

Use the [handoff](01-progress-and-handoff.md) for execution status and the
[matrix](02-regression-matrix.md) for gates. The owner approved reviewing the
original R01–R04 coverage and selected accounting gaps before a separate
general finite-budget convergence work unit. Algorithm selection, tolerances
and production activation remain open. The staged no-coarse trial remains on
numerical HOLD. The current R10 source-stage observation is prepared and its
new runtime run is NOT RUN. See [the approved direction](phase-b-dynamic-topology/164-b10-owner-approved-convergence-and-gate-plan.md)
and [the observation contract](phase-b-dynamic-topology/166-b10-selected-source-stage-ledger.md).

## Historical B10 execution-boundary decisions

See the [B10-0012r checkpoint](phase-b-dynamic-topology/137-b10-execution-boundary-checkpoint.md)
for the verified containment and ownership scope.

## Historical B09 disposition

See [116](phase-b-dynamic-topology/116-b09-pr-readiness-and-handoff.md) for the B09 checkpoint. The isolated 600/1600/4000 Pa exploration succeeded within its approved scope. The caps bound those experiments. Production arbitrary-map admission, recovery and general initialization remain unresolved alongside full accounting, integrated A/B, generalized R01 and D. Powered/dynamic WeightedJacobi23 and source relocation remain deferred.

## B03b decisions (accepted bounded closure)

| Decision | Disposition |
| --- | --- |
| Dynamic schedule | 23/24 sweeps, six real updates, coarse before coincident updates, last update before last sweep; terminal probe restored. No extra sweeps. |
| Epoch | Exact represented coefficients, response, support, topology and relaxation identity. Do not use a relative threshold as a version key. Reassemble each window. |
| Smoother | SOR24 and explicit WeightedJacobi23 (binary32 2/3) PASS in bounded fixture; unit Jacobi23 HOLD. No default change or universal optimal weight claim. |
| Choke reset | Reconcile represented face/sky and signed RHS before resetting caches; preserve positive repack signal. Detached manufactured override retired after evidence preserved. |
| Transaction | Own coefficient and pressure/Record mutation set after setup; restore on rejection, not full-step rollback. No unsafe Legacy fallback. |
| Physical checks | Existing one-cycle transport equations unchanged. Legacy 50 m/s regional exceedance retained in reports; 120 m/s frozen experiment cap is not a gameplay quality approval. |
| Cleanup | Seven reusable B03b partials isolated in Regression/B03b; historical offline readers retained; one-shot Native manufactured entry retired. Generalizing fixture-only adapter belongs to B04. |
| Next | [B04 handoff](phase-b-dynamic-topology/45-b04-handoff.md); no new C gate, general pressure codec change, wider low-pressure feature, common C#/WebGPU relocation or Phase 4 optimization here. |

The [closure](phase-b-dynamic-topology/43-b03b-closure.md) preserves numerical
and physical coverage gaps; actual RHS/sky change and arbitrary prepared
network support must not be inferred from detached controls.

## B04 decisions (0018 owner-approved scope disposition)

| Decision | Disposition |
| --- | --- |
| SOR24 critical path | Bounded B-v4 fixed165 accepted in 0015; 0016 rollback 2/2; commit `e246a39556c9e65e5a386f563c183d36d6962c79`. Keep fixed trial omega and 2000 Pa envelope fixture-specific, not universal settings. |
| Joint basis | Reuse A classifier, disjoint constant indicators, raw affine response with bounded symmetric correction preconditioner; no extra solver or duplicate correction. Retain energy/residual checks and documented optional trial discard. |
| Powered/dynamic WeightedJacobi23 | HOLD/NOT RUN, explicitly deferred by owner. Offline 9/24 does not authorize Native support. Revisit only with separate measured justification and approval; no parity research prerequisite to SOR path. |
| Actual changing affine epoch | OPEN, mandatory by B06; observe actual operator/RHS/sky changes, rebuild and verify windows and terminal Record. If no live change observed, use a bounded real-source control, not a synthetic claim. |
| B04 diagnostic organization | Retain isolated v1/v2 adapters and historical readers for B05 reuse/replay; do not enable on normal maps. Consolidate or retire fixture-only probes before final upstream promotion; no common-source relocation. |
| Next | [B05 entry contract](phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md); actual open/sky/nozzle support, accepted pressure/transport comparison. B06 original integrated matrix and D physical accounting remain mandatory. |

## B06 pre-closure maintenance (0019 pending)

Separate existing receipt serialization from the fixture-bound transaction without changing method bodies, calls, schemas or guards. Preserve historical reproduction adapters/readers and B03b proof dependencies. General admission and original R01/long fan/source-accounting gates remain open; no implicit sequencing waiver. See [repository audit](phase-b-dynamic-topology/81-b06-repository-audit-and-evidence-layout.md).

## B06 bounded engineering checkpoint (0020)

0019 layout smoke reviewed PASS. [82](phase-b-dynamic-topology/82-b06-bounded-engineering-checkpoint.md) records the bounded checkpoint and an owner decision proposal on sequencing; no amendment is adopted. R01, long fan/energy, general admission, physical accounting and integrated approval remain open.

## B07 diagnostic-only authorization

Owner approved the second strategy in 82 on 2026-12-09. See [83](phase-b-dynamic-topology/83-b07a-performance-and-cadence-attribution.md). Prioritize attribution of runtime/cadence cost; do not rerun unchanged FanLong or relax any screen. Optimization, physical model changes, broad new probes and source relocation remain outside this increment. R01, 0013 energy sign, full R03/R04, matched source/flow accounting, natural admission and integrated A/B remain OPEN.

## B07c-0001 scoped implementation decision

After B07a-0002, continue with allocation-only failure-message construction in epoch finite scan, no removed checks or snapshots. This is a narrowly scoped cadence-enabling trial before matched B07b comparison, not Phase 4. See [83](phase-b-dynamic-topology/83-b07a-performance-and-cadence-attribution.md) for evidence, one-run budget and stop rules. No algorithm redesign or production promotion.

B07c-0001 measured improvement; retain all guards. B07c-0002 read-only check trial PASS, detached Observe ownership retained. B07c-0003 uses RW17 byte-span comparison in exact checkpoint equality; no skipped checks or semantic change. See 83 for results, scope and one-run budget.

## B07c-0005 review / B07b-0001 (2026-12-09)

Stop individual B07c optimizations after 0005; remaining safety checks must not be removed without an ownership proof. B07b prioritizes matched input/time and source/transport accounting, not performance parity. Packed SOR, explicit SIMD, Jobs and broader production optimization remain deferred; see [84](phase-b-dynamic-topology/84-b07b-matched-physical-comparison.md).

## B07b-0002 scheduler audit (2026-12-09)

B07b-0003 decision: avoid blocking map-tick waits without a transitive dependency proof; use isolated nonblocking pre-tick pilot. Deferred: full applied source and accepted transfer receipts; no production scheduler change. See Phase B 85.

## Phase B index notes

**Historical B10-0029 (prepared; 0028 verified):** [153 — active passive ports without coarse support](phase-b-dynamic-topology/153-b10-active-port-no-coarse.md). Wall ledger verified, new isolated no-coarse witness NOT RUN; no gate or production authorization change.

**Historical B10-0028 (prepared; 0027 verified):** [152 — selected wall production and delayed divergence ledger](phase-b-dynamic-topology/152-b10-selected-wall-ledger.md). Ordinary direct R10 selected receipts verified, new wall ledger NOT RUN. No gate or production authorization change.

**Historical status (B09-0009):** owner approved A-first bounded high-pressure feasibility, conditional B if major redesign is necessary. Read [95](phase-b-dynamic-topology/95-b09-high-pressure-feasibility.md), [94](phase-b-dynamic-topology/94-b09-r01-decay-contract.md), [93](phase-b-dynamic-topology/93-b09-integration-audit.md), [92](phase-b-dynamic-topology/92-b08-bounded-checkpoint.md). 0006 static audit PASS; [96](phase-b-dynamic-topology/96-b09-frozen-initialization-screen.md) 0007 offline screen reviewed; coarse-only selected for [97](phase-b-dynamic-topology/97-b09-managed-initialization-probe.md) detached managed probe PASS; next [98](phase-b-dynamic-topology/98-b09-dynamic-initialization-probe.md) dynamic adapter probe. No cap/coverage changes or physical approval. Generalized R01 and integrated A/B OPEN, D NOT RUN, Phase 4 BLOCKED, Legacy default.

**Historical status (B07b-0002):** 0001 historical audit and local tests/build PASS, same DLL, zero Native runs. Read [85](phase-b-dynamic-topology/85-b07b-scheduler-and-pacing-contract.md) for static scheduler audit and proposed R10 pacing contract requiring explicit review. [84](phase-b-dynamic-topology/84-b07b-matched-physical-comparison.md) retains historical comparisons. Matched physical and full B gates OPEN, Phase 4 blocked; no production change.

**Historical status (B06-0020, bounded engineering checkpoint):** 0019 layout smoke independently reviewed PASS; full B gate OPEN. See [82 — checkpoint and next decision](phase-b-dynamic-topology/82-b06-bounded-engineering-checkpoint.md), [81 — repository audit](phase-b-dynamic-topology/81-b06-repository-audit-and-evidence-layout.md) and [80 — original gate reconciliation](phase-b-dynamic-topology/80-b06-preclosure-audit.md). No production admission, no gate waiver, no formal Phase 4 entry. Local checkpoint commit pending runner; follow current handoff.

Historical action (0011): [SOR review and joint restricted atmospheric basis](phase-b-dynamic-topology/57-b04d-native-sor-review-and-joint-basis.md). 0010a Native execution PASS, reference quality HOLD (17/24); R06/R08 peak errors outside duct basis. Existing restricted A selector reused for bounded joint v2 SOR trial; no limit changes.

Historical B03b status (2026-12-08): **B01–B03b COMPLETE within bounded scope.**
Post-cleanup six-arm Native regression accepted. Unit Jacobi23 quality HOLD;
SOR24 and WeightedJacobi23 bounded B03b PASS. B04 v2 fixed165 SOR24 bounded numerical/trajectory and injected rollback PASS; weighted powered qualification HOLD; B05/B06 NOT RUN, C closed and Legacy
default unchanged. Read [closure](phase-b-dynamic-topology/43-b03b-closure.md), [technical summary](phase-b-dynamic-topology/44-b03b-technical-summary.md),
[B04 handoff](phase-b-dynamic-topology/45-b04-handoff.md) and [documentation/cleanup audit](phase-b-dynamic-topology/46-b03b-document-audit.md).
For historical audit context use [81](phase-b-dynamic-topology/81-b06-repository-audit-and-evidence-layout.md), [80](phase-b-dynamic-topology/80-b06-preclosure-audit.md) and [79](phase-b-dynamic-topology/79-b06-aggregate-overflow.md); historical bounded temporal trial [78](phase-b-dynamic-topology/78-b06-r10-temporal.md), [77](phase-b-dynamic-topology/77-b06-joint-aggregate-assembly.md), [76](phase-b-dynamic-topology/76-b06-long-fan-affine.md), [75](phase-b-dynamic-topology/75-b06-remaining-controls.md) and [74](phase-b-dynamic-topology/74-b06-b-vent-aggregate.md); [63](phase-b-dynamic-topology/63-b05b-open-implicit-block.md#0005-reviewed-result-and-b05c-entry) and [61](phase-b-dynamic-topology/61-b05-implementation-review.md) are historical B05 contracts; [59](phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md) retains the B04 scope contract; [58](phase-b-dynamic-topology/58-b04d-sor-acceptance-and-handoff.md) retains the 0017 evidence. The following numbered entries are historical experiments, not next-action commands. No production authorization.
See the [original B gate](02-regression-matrix.md#b--dynamic-and-excluded-conditions).

**B04a static audit accepted:** [topology lifecycle and preparation identity](phase-b-dynamic-topology/47-b04a-topology-lifecycle-audit.md).
**B04b detached implementation prepared:** [identity contract and managed gate](phase-b-dynamic-topology/48-b04b-preparation-identity.md).
0002 managed/build accepted (65/65 managed, 144/144 Python, RW17).
**B04b Native wiring prepared:** [0003 bridge and evidence](phase-b-dynamic-topology/49-b04b-native-lifecycle-wiring.md).
0003 bridge tests/build accepted in 0004; subsequent actual Native lifecycle/rollback evidence is in [58](phase-b-dynamic-topology/58-b04d-sor-acceptance-and-handoff.md).

The following numbered entries are chronological historical evidence. Statements
such as NOT RUN, next action, paths and old commands describe those snapshots;
use the current handoff and latest cleanup record for runnable instructions.

Original `AO_Test` / exact 31-cell replay is OUT OF SCOPE. Preserve generalized
R01 and the controlled regression matrix; see the master plan scope amendment.

B01 static audit: [dynamic operator and topology audit](phase-b-dynamic-topology/01-dynamic-operator-audit.md).
Next increment: source-linked coefficient epoch evidence and manufactured
transition/rollback tests; no Native candidate trial or production change yet.

B02 implementation prepared: [coefficient epoch contract and reference](phase-b-dynamic-topology/02-coefficient-epoch-contract.md).
Independent Python fixture preview 4/4 PASS; source-linked managed 6-case
suite 6/6 PASS (developer-run, reviewed evidence). See
[B02 managed verification](phase-b-dynamic-topology/03-b02-managed-verification.md). B03 may begin
with bounded dynamic coefficient integration; Native B remains NOT RUN.
No solver path or production gate change in this documentation increment.

B03a implemented: [detached windowed epoch schedule](phase-b-dynamic-topology/04-b03a-windowed-epoch-schedule.md).
Independent exact-rational preview 4/4 PASS; source-linked managed 12-case
suite 12/12 PASS (developer-run, reviewed evidence). See
[B03a managed verification](phase-b-dynamic-topology/05-b03a-managed-verification.md). B03b may begin;
Native adapter, choke rollback and Record integration remain NOT RUN.
No C/Legacy dispatch or B Native disposition change.

B03b Native transaction implementation prepared: [integration and compile gate](phase-b-dynamic-topology/06-b03b-native-transaction.md).
Managed 19/19 and actual RW17 game compile PASS; see
[B03b compile verification](phase-b-dynamic-topology/07-b03b-rw17-compile-verification.md). Native
launcher and matched-control/inspector protocol pending; do not arm candidate.
C and Legacy remain unchanged; B Native remains NOT RUN.

B03b baseline collection: [matched native baseline protocol](phase-b-dynamic-topology/08-b03b-native-baseline-protocol.md).
Existing solver controls only, synthetic archive checks 7/7 PASS; Native
NOT RUN. Candidate remains unarmed pending complete baseline/limits.

B03b matched controls collected: [reviewed observations](phase-b-dynamic-topology/09-b03b-baseline-observations.md).
Four existing-solver runs completed; no candidate activation. Next add
observational sweep/choke evidence and freeze independent candidate gates.
B Native candidate remains NOT RUN.

B03b observation tooling: [native sweep/choke protocol](phase-b-dynamic-topology/10-b03b-native-sweep-choke-observation.md).
Synthetic 11/11 and existing baseline 7/7 PASS in review; RW17 compile and
instrumented Native runs pending. Terminal probe is restored; physical
limits and candidate authorization are still outstanding.

B03b observed controls accepted: [verification](phase-b-dynamic-topology/11-b03b-native-observation-verification.md).
RW17 build and four instrumented controls PASS, independent binary replay
PASS; no nonunit choke transition. Nominal C is a no-op control. Next design
bounded native face/RHS transition conditions and candidate gates.
Candidate Native remains NOT RUN; C remains closed.

B03b [detached nonunit protocol](phase-b-dynamic-topology/12-b03b-detached-nonunit-protocol.md):
synthetic low-ambient inputs to shared native choke update, recovery, forced
cache-reset negative control and exact restoration. Python 28/28 PASS;
archive-based reference preview predicts nonunit/RHS changes and four stale
faces on reset. New RW17 build and Native manufactured execution NOT RUN.
Live low-ambient fixture and candidate gates remain outstanding.

B03b detached manufactured accepted: [verification](phase-b-dynamic-topology/13-b03b-detached-nonunit-verification.md).
Four Native arms and independent replay PASS; forced stale multiplier reset
confirmed, all checkpoints restored. Not a live topology reproduction or
candidate PASS. Next review bounded reset reconciliation before live
low-ambient candidate trials. Preserve fail-closed guard, C closure and
Legacy default; B Native candidate remains NOT RUN.

B03b [reset reconciliation](phase-b-dynamic-topology/14-b03b-reset-reconciliation.md) implemented:
reconcile stored face/sky coefficients and signed RHS before cache reset;
positive repack signal. Historical v1 evidence retained, v2 fixed-path
control requires independent replay and restoration. Python 34/34 PASS;
new RW17 compile/Native execution NOT RUN. Candidate reset guard preserved.

B03b reset v2 accepted: [verification](phase-b-dynamic-topology/15-b03b-reset-reconciliation-verification.md).
Four detached Native arms and independent replay PASS; stale face mismatch
zero, positive repack signal, nominal observations unchanged. Actual live
nonunit/packed/topology and candidate gates still outstanding. User deferred
common C# source relocation to a separate future refactor, not a Phase 3.5
or B04 prerequisite. Keep C closed and Legacy default.

B03b [live input screen](phase-b-dynamic-topology/16-b03b-live-input-screen.md): validated v2 archive,
20 counterfactual conditions, 7 synthetic tests PASS. One coefficient-only
shortlist (2000 Pa, scale 8), no joint RHS signal. Lobe/corridor targets
allow a separate low-duct-seed design. Actual low-pressure fixture/guards
remain unimplemented; live baseline and dynamic candidate NOT RUN.

B03b [low-pressure projection pilot](phase-b-dynamic-topology/17-b03b-live-projection-pilot.md):
implements isolated 2000 Pa, 1/1600 Pa seeds, real solver observation and
deliberate pre-gradient/pretransport stop plus quarantine. Python 54/54
PASS, prior detached v2 evidence preserved. Native compile/run NOT RUN;
no full-cycle/transport or candidate approval. Review four matched pilot
arms before implementing transport gates. Common source relocation deferred.

B03b [first live rejection and prefix diagnostics](phase-b-dynamic-topology/18-b03b-live-first-rejection.md):
0017 RW17 compile PASS; Legacy24 reached sweep 1 and rejected standard flow
0.353622232 > 0.1 m3/s. Zero completed cycles; quarantine recorded no pending
duct gas and skipped normal synchronization. Remaining arms NOT RUN. 0018
preserves the offending sample for independent diagnostic replay without
changing guards, input or success criteria. Python 59/59 PASS; rerun NOT RUN.

B03b [background pressure diagnosis and normalized input](phase-b-dynamic-topology/19-b03b-live-background-pressure.md):
0018 rejected prefix independently verified; dominant -4.625 Pa background
matches the save codec zero round-trip. 0019 normalizes isolated stored
pressure and checks initial full-grid pn/pressure, no guard change. Python
63/63 PASS, new Native NOT RUN; no transport or candidate acceptance.

B03b [normalized Native projection verification](phase-b-dynamic-topology/20-b03b-live-projection-verification.md):
four matched projection-only arms accepted, 63/63 Python PASS and independent
raw replay. Actual Legacy X coefficient transitions, no RHS transition,
no representation mismatch; terminal drift remains. No guard relaxation.
Zero completed cycles, transport/candidate NOT RUN. Next pretransport
safety design before full-cycle baseline; C closed, relocation deferred.

- [21 — B03b pretransport screen and staged gate](phase-b-dynamic-topology/21-b03b-pretransport-screen.md):
  offline raw projection-derived gradient, jet and cell exchange diagnostics;
  independent passive mixing reference and proposed preview checks. No actual
  transport, candidate or production acceptance; next native preview stops
  before Advect. Source relocation remains separate.

- [22 — B03b candidate-first verification boundary](phase-b-dynamic-topology/22-b03b-candidate-projection-gate.md):
  owner scope correction; freeze projection guards and method-specific empirical
  screens, activate the existing Native candidate next, then independent epoch/
  terminal and fault verification. Supersedes 20/21 next-step ordering: standalone
  pretransport preview is not a prerequisite. Limited actual transport remains
  a closure gate. Candidate/rollback/full-cycle NOT RUN, C closed, Legacy default.

- [23 — B03b Native candidate projection protocol](phase-b-dynamic-topology/23-b03b-native-candidate-projection.md):
  explicit four-arm activation of the existing dynamic adapter, separate raw
  proof and exact block/coarse audit, zero-cycle stop before transport.
  Python 86/86 PASS; candidate Native, rollback and transport NOT RUN.

- [24 — B03b Native candidate projection verification](phase-b-dynamic-topology/24-b03b-native-candidate-verification.md):
  4/4 structural proofs independently accepted, all epoch 7 with actual X
  transitions and exact final Record. SOR24 both quality PASS; Jacobi23 both
  HOLD (corridor max residual 68.1273 Pa and terminal drift 21.9184%).
  0022 thresholds unchanged. Native rollback and limited transport NOT RUN;
  B03b open, C closed, Legacy default, relocation separate.

- [25 — B03b Native rollback protocol](phase-b-dynamic-topology/25-b03b-native-rollback-protocol.md):
  SOR24/coarse ON Update4/Scratch8/Record24 isolated expected faults; independent
  raw slot snapshots, prefix and affine verification, no transport. Python
  99/99 PASS; Native fault trials NOT RUN. Jacobi HOLD and 0022 limits unchanged.

- [26 — B03b Native rollback verification](phase-b-dynamic-topology/26-b03b-native-rollback-verification.md):
  actual SOR24/coarse ON Update4/Scratch8/Record24 independently accepted
  3/3; 37 arrays/11 scalar observations restored, matched success prefixes,
  actual post-Record rollback, zero cycles. Python 99/99 PASS. Limited SOR
  transport next; Jacobi quality HOLD; no B04 entry, C closed, Legacy default.

- [27 — B03b limited Native transport protocol](phase-b-dynamic-topology/27-b03b-limited-native-transport.md):
  actual one-cycle matched Legacy/CoupledCoarse/Dynamic SOR24/coarse ON,
  exact accepted projection digests, existing FinishStep/Advect/gas sync,
  single mixing key/zero chains, bounded field and ledger audit. Python
  115/115 PASS; C# compile and actual cycles NOT RUN. Jacobi HOLD unchanged.

- [28 — B03b transport region guard reconciliation](phase-b-dynamic-topology/28-b03b-transport-region-guard.md):
  original 0027 Legacy completed worker/sync but historical region guard
  rejected 81.17 m/s; retain aborted disposition. Select already declared
  bounded transport envelope only in authenticated one-cycle observation.

- [29 — B03b Native transport verification](phase-b-dynamic-topology/29-b03b-native-transport-verification.md):
  actual three SOR24 arms 3/3 independently accepted; Python 117/117 PASS,
  exact canonical projection, one-key raw Advect, final field and gas
  consumption. Historical wind guard exceedances remain explicit; no physical
  accuracy or production claim. Bounded SOR24/coarse ON transport gate PASS;
  Jacobi23 quality HOLD is the next focus, B03b remains open, C closed.
- [30 — B03b Jacobi23 smoothing/timing screen](phase-b-dynamic-topology/30-b03b-jacobi-smoothing-screen.md):
  actual 0024 arrays reproduced 14/14 window boundaries, detached 18-arm
  comparison. Timing alone fails max residual; weighted 2/3 with original
  schedule meets unchanged quality limits in both coarse variants. Select
  separate opt-in candidate, Native NOT RUN; original Jacobi HOLD persists.
  No C reopening, no production default switch, no new transport infrastructure.
- [31 — WeightedJacobi23 Native projection protocol](phase-b-dynamic-topology/31-b03b-weighted-jacobi-projection.md):
  opt-in 2/3 Jacobi configuration, immutable relaxation identity and v3
  weighted boundary proof. Four original canonical controls followed by
  weighted coarse OFF/ON; independent full-field smoother replay plus existing
  exact port/coarse/epoch/Record checks. Native build/run pending. No weighted
  fault/transport authorization or default switch.

- [32 — WeightedJacobi23 Native projection verification](phase-b-dynamic-topology/32-b03b-weighted-jacobi-verification.md):
  six structural passes, four exact historical controls, 14/14 weighted
  full-field boundaries and 2/2 weighted quality PASS; original unit Jacobi
  HOLD retained. 128/128 Python PASS. Frozen v3 canonical reference digests;
  bounded weighted rollback/transport next, no production approval.

- [33 — WeightedJacobi23 Native rollback protocol](phase-b-dynamic-topology/33-b03b-weighted-jacobi-rollback.md):
  reuse the existing fault harness with frozen weighted success prefixes,
  explicit v3 weight and null omega identity; Update4/Scratch8/Record23.
  Python 133/133 PASS, historical SOR export unchanged, synthetic weighted
  verifier replay 3/3. New Native compile/run pending; no transport approval.

- [34 — WeightedJacobi23 Native rollback verification](phase-b-dynamic-topology/34-b03b-weighted-jacobi-rollback-verification.md):
  3/3 actual faults PASS; exact success prefixes, bitwise restoration of
  all observed slots, 133/133 Python PASS, zero completed cycles. Next
  weighted coarse-ON one-cycle transport and nominal no-op control.

- [35 — WeightedJacobi23 bounded Native transport protocol](phase-b-dynamic-topology/35-b03b-weighted-jacobi-transport.md):
  single coarse-ON weighted arm with frozen 0032 v3 projection digest,
  same 0027/0028 gates and existing gas synchronization. Python 136/136
  PASS; historical SOR report reproduced exactly. Actual Native cycle pending.

- [36 — WeightedJacobi23 Native transport verification](phase-b-dynamic-topology/36-b03b-weighted-jacobi-transport-verification.md):
  one actual coarse-ON cycle PASS; exact 0032 projection and transport
  replay, 136/136 Python PASS, historical high-wind diagnostic retained.
  Nominal no-op control and closure review remain; no production approval.

- [37 — Nominal no-op control protocol](phase-b-dynamic-topology/37-b03b-nominal-no-op-control.md):
  two coarse-ON projection controls; require unchanged represented operator,
  epoch 1 and bitwise fixed-reference equivalence. Native execution pending.

- [39 — Nominal no-op control verification](phase-b-dynamic-topology/39-b03b-nominal-no-op-verification.md):
  0038 ambient refresh correction; two actual coarse-ON controls PASS,
  epoch 1, zero coefficient changes, exact fixed reference and 141/141
  Python PASS. All bounded B03b experiment gates satisfied; closure
  review, repository-wide documentation and temporary-structure cleanup
  remain. No production authorization or B04 entry.

- [42 — Regression isolation and retired probe](phase-b-dynamic-topology/42-b03b-regression-isolation.md):
  0041 six-arm Native independent replay, identical historical reports except
  run IDs. 0042 removes obsolete manufactured Native inputs, groups seven
  retained partials, preserves historical readers. 144/144 Python PASS;
  0042 Native compile/run NOT RUN. No production approval.

- [43 — B03b closure](phase-b-dynamic-topology/43-b03b-closure.md): 0042 six-arm regression independently replayed, unchanged metrics; bounded B03b accepted.
- [44 — Technical summary](phase-b-dynamic-topology/44-b03b-technical-summary.md): implemented equations, transaction ownership, call graph, restrictions and residual gaps.
- [45 — B04 handoff](phase-b-dynamic-topology/45-b04-handoff.md): standalone next-agent start guide, commands, acceptance and non-goals.
- [46 — Documentation and cleanup audit](phase-b-dynamic-topology/46-b03b-document-audit.md): repository-wide inventory and dispositions.

B07b-0003: [85](phase-b-dynamic-topology/85-b07b-scheduler-and-pacing-contract.md) records accepted 0002 evidence and bounded PreTickV1 pilot.

**B07b-0003 review / 0004:** B07b-0003: PreTickV1 clock pilot PASS (3 x 40 cycles, launches 6..240, sync 7..241). Affine versus Legacy uncoupled-region mean gauge differences <= 1.372 Pa and mean temperature differences < 0.000229 C over all 41 recorded samples; ductRoom versus CoupledCoarse mean gauge differences < 0.014 Pa. These are descriptive matched observations, not new tolerances. Full applied source history, same-tick visibility and accepted transport accounting OPEN; retain original physical HOLDs. See [86](phase-b-dynamic-topology/86-b07b-matched-observations-and-source-accounting.md). No Phase 4 entry.

**B07b-0006:** R10 selected evidence collected, full physical accounting HOLD retained; no repeated R10. Exact paced R12Jet Legacy/v4-jet two-arm pilot (80 cycles, NOT RUN), see `88-b07b-paced-actual-jet.md` and `87-b07b-selected-accounting.md` in Phase B. No production change, no Phase 4 entry.

### B08-0002 — bounded FanLong storage-floor recovery

- [147 — B10 certified extended Jet block proposal](phase-b-dynamic-topology/147-b10-certified-extended-jet-backtrack.md)

B10-0025: [direct terminal reference and residual gate audit](phase-b-dynamic-topology/149-b10-direct-reference-and-gate-audit.md) prepared; 0024 bounded state-selected seed execution PASS. No production authority or gate amendment.

B10-0026: [inactive selection and accounting gap](phase-b-dynamic-topology/150-b10-inactive-selection-and-accounting-gap.md) prepared; 0025 direct reference 27/27 reported PASS. No B/D approval.

B10-0027: [ordinary selected accounting](phase-b-dynamic-topology/151-b10-ordinary-selected-accounting.md) prepared; 0026 inactive R09 PASS. No B/D approval.

## Roadmap checkpoints

**Current work:** Phase 3.5-B10. The [handoff](01-progress-and-handoff.md) tracks the next run and the [regression matrix](02-regression-matrix.md) tracks acceptance. B10-0041 verified archived selected R10, wall and Jet evidence by offline replay. B10-0042 prepares a selected R10 source-to-RHS and storage observation. Its new runtime run is NOT RUN. Legacy remains default and Phase 4 is blocked.

Historical evidence includes the [B09 checkpoint](phase-b-dynamic-topology/116-b09-pr-readiness-and-handoff.md)
and the [B10-0012r execution-boundary checkpoint](phase-b-dynamic-topology/137-b10-execution-boundary-checkpoint.md).
E4, bounded C, B01/B02/B03a/B03b and scoped B04 SOR24 are closed.
Bounded B05/B06, paced FanLong, isolated 600/1600/4000 Pa decay, selected tracer
transfer, request/policy refactor and same-DLL Legacy/inactive regression have
positive evidence within their contracts. Integrated A/B, generalized R01,
production admission/fallback and full accounting remain OPEN; historical
physical HOLDs retained. Powered/dynamic WeightedJacobi23 is owner-deferred.
Legacy default; D NOT RUN, Phase 4/5 blocked.

- Phase 3.5 implementation plans and experiments live under
  [phase3.5-compatible-deflation](00-master-plan.md);
  [phase3-model-analysis](../phase3-model-analysis/README.md) retains the static closure
  and migration index. Read and update the Phase 3.5 handoff, gate matrix and
  decisions/backlog with each logical increment.
- Future phase master plans specify goals, non-goals, dependencies, acceptance
  criteria, and expected deliverables. Update their progress only with evidence.

## Validation checkpoints

This validation note predates the 0042 readback.

## Current B10 validation

Use the [handoff](01-progress-and-handoff.md)
and [regression matrix](02-regression-matrix.md)
for run status and acceptance gates. The B10-0041 offline replay verified selected
R10, wall and Jet evidence from archived runs. The B10-0042 R10 source-to-RHS
and storage observer is prepared, with new runtime evidence still NOT RUN.
The selected observations leave whole-map source and physical accounting open.
See the [B10-0042 contract](phase-b-dynamic-topology/166-b10-selected-source-stage-ledger.md).

## Model reference pointer

Status: historical source-derived model reference (Phase 3.5-0, 2026-12-06).
See the [current handoff](01-progress-and-handoff.md)
for implementation and verification status. The
[B10 source-stage record](phase-b-dynamic-topology/166-b10-selected-source-stage-ledger.md)
describes the current selected source-to-RHS and storage observations and their limits.

## Phase 4 and 5 dependency snapshot

Current dependency (2026-12-11): Phase 3.5 acceptance remains open.
The bounded B10 execution and replay evidence leaves integrated A/B,
generalized R01, general production admission/recovery and selected source
accounting open. Active-port no-coarse convergence remains on HOLD, and D
is NOT RUN. Powered/dynamic WeightedJacobi23 remains owner-deferred.
Phase 4 is blocked and Legacy remains the default. See the
[current handoff](01-progress-and-handoff.md)
and [regression matrix](02-regression-matrix.md).

## Stage index snapshots

Current status: bounded numerical work packages complete; integrated acceptance OPEN.
Read the [consolidated disposition](phase-a-atmospheric-correction/21-a-consolidated-disposition.md),
[technical summary](phase-a-atmospheric-correction/22-a-technical-summary.md) and [maintenance handoff](phase-a-atmospheric-correction/23-a-handoff.md)
first. [Current handoff](01-progress-and-handoff.md), [gates](02-regression-matrix.md).

## Frozen passive index snapshot

Current status: COMPLETE within the agreed frozen passive scope.
Read [consolidated closure](phase-c-base-coupling/28-c-consolidated-disposition.md),
[technical summary](phase-c-base-coupling/29-c-technical-summary.md) and [maintenance handoff](phase-c-base-coupling/30-c-handoff.md).
[Current handoff](01-progress-and-handoff.md), [gates](02-regression-matrix.md).

## Physical accounting dependency snapshots

NOT RUN as integrated candidate. Entry requires B/C acceptance. See [D gate](02-regression-matrix.md#d--staged-physical-accounting-and-consolidated-regression).

Historical dependency (2026-12-09): B06 numerical evidence does not close B.
The R10/Jet/FanLong physical HOLD and the cadence/source-accounting confound
are retained in [B06 gate review](phase-b-dynamic-topology/80-b06-preclosure-audit.md)
and [repository audit](phase-b-dynamic-topology/81-b06-repository-audit-and-evidence-layout.md).
No D entry or automatic transfer of B obligations is authorized.

**Historical dependency update (B08-0008a):** matched FanLong screens PASS, bounded 600 Pa transport numerical PASS / physical HOLD. Generalized R01 and B source/flow accounting remain OPEN, no D entry or transfer. See [92](phase-b-dynamic-topology/92-b08-bounded-checkpoint.md).

**Current dependency (B09-0026):** bounded high-pressure numerical, transport and selected tracer evidence and policy/Legacy regression PASS; this does not close integrated B or the full source/flow accounting gate. Generalized R01, arbitrary-map admission and fallback remain OPEN; historical physical HOLDs retained. D NOT RUN, no entry or transfer authorized. See [116](phase-b-dynamic-topology/116-b09-pr-readiness-and-handoff.md).


## Earlier roadmap and comparison context

Historical Phase 2 review: Phase 2 PR #1 merged into `develop` at
`f46bc2013edd7182094cce39f3a6e3184e088c13`; review follow-up `a592cbe0987fd58bcde69673d6852c8119452deb`
passed seven native-linked C# groups, 1.7 Release build/deployment and opt-in
smoke test on the developer machine. Profiling comparison included seven
sessions; one large tail-latency anomaly did not reproduce on the extra run.
No isolated lock-cost or performance equivalence claim. Stiff coupling remains
an explicit Phase 3/3.5 limitation; all PR review threads were closed (one
administratively deferred). Legacy remains default. Original upstream baseline
`ecb798d3f7ac27d50995355416da2c1593107e8f`.

| Phase | Scope | Status / exit gate |
|---|---|---|
| [0 — Development environment](../phase0-development-environment/00-master-plan.md) | Reproducible isolated build/deploy | Established on 1.7; 1.6 validation out of scope |
| [1 — Native performance instrumentation](../phase1-native-performance/00-master-plan.md) | Original solver instrumentation and benchmark protocol | Implemented; controlled legacy comparison remains to be run |
| [2 — Native duct pressure solver](../phase2-native-duct-pressure/00-master-plan.md) | Port v4 reference numerical behavior, diagnostics, tests | Merged; native C# harness 7/7 passed; Phase 2 gate complete |
| [3 — Runtime regression](../phase3-runtime-regression/00-master-plan.md) | Verify reference path, quantify compatibility/convergence regressions | Phase 3 evidence collection complete on 1.7 (bounded results, FAIL/NOT RUN retained); [closure](../phase3-runtime-regression/06-validation-closure.md); Phase 3.5 open, not release-ready |
| [3.5 — Compatible deflation](00-master-plan.md) | Restore consistent coarse acceleration in mixed maps | In progress: bounded C closed, integrated A/B OPEN. B10 selected source accounting and finite-budget convergence remain open. Production admission and recovery OPEN, D NOT RUN. |
| [4 — Performance optimization](../phase4-performance-optimization/00-master-plan.md) | Reduce allocations and CPU cost without numerical regressions | Blocked pending numerical acceptance; E4 priorities recorded |
| [5 — Final verification and upstream review](../phase5-upstream-review/00-master-plan.md) | Candidate validation, documentation, proposed PR | Planned; explicit review required |
