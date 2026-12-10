# Phase 3.5 — decisions and deferred work

**Current B10 execution-boundary checkpoint (0012r verified):** [137 — verified scope and next-agent handoff](phase-b-dynamic-topology/137-b10-execution-boundary-checkpoint.md). 947 Python PASS / 2 SKIP, five managed suites, RW17 Release and 40 ordinary-owned nominal collections PASS; 0011a AfterQueue/AfterDrain containment PASS. Execution-boundary development checkpoint only, not B or production closure. Legacy default; generalized R01 and integrated A/B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED. Older current/next/pending statements below are dated historical snapshots; 137 governs next actions.

**B10-0003a verified / 0004 prepared:** [129 — live cycle failure containment](phase-b-dynamic-topology/129-b10-live-cycle-failure-containment.md). Nominal paced R10 Legacy and affine 40+40 PASS, 936 Python PASS / 2 SKIP, five Managed suites, RW17 PASS. B10-0004 isolated first-cycle AfterQueue/AfterDrain expected aborts and same-DLL nominal control NOT RUN. No production admission or rollback; Legacy default, R01 and A/B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED. Prior B10 entries historical.

**Post-merge B10-0001 (proposed designation):** PR #4 merged at `b0434ce8`; see [126 — production admission and recovery contract](phase-b-dynamic-topology/126-production-admission-recovery-contract.md). Static audit and proposed design only; prior PR preparation/next-action entries are historical. No cap, default or gate change. Legacy default; generalized R01 and integrated A/B OPEN, physical HOLD, D NOT RUN, Phase 4 BLOCKED.

## Current B09 disposition

See [116](phase-b-dynamic-topology/116-b09-pr-readiness-and-handoff.md) for current next-agent instructions. The decisions and next actions below describe their dated snapshots. The owner-approved minimal A-first exploration succeeded for the isolated pressure cases (600/1600/4000 Pa); do not extend it to higher pressures or infer production coverage. Historical caps are experiment bounds, not intrinsically physical thresholds. Keep numerical/transaction guards and existing physical restrictions; distinguish comparison to Legacy from truth. Production arbitrary-map admission, fallback and general initialization are the next separate work unit; full accounting, integrated A/B, generalized R01 and D remain unresolved. Powered/dynamic WeightedJacobi23 and source relocation remain deferred. Do not transfer B obligations to D or start Phase 4.

| Decision | Disposition / reason |
| --- | --- |
| Atmospheric correction | Restricted isolated nonducted supports; actual float32 storage energy guard; no blanket legacy deflation. [A design](phase-a-atmospheric-correction/design/01-phase35-a-design.md) |
| MultiAggregate | Experimental; matched controls and guard evidence retained; no production promotion. [Runtime verification](phase-a-atmospheric-correction/verification/10-multi-aggregate-runtime-verification.md) |
| PostSmooth / terminal constant projection | Restricted frozen experiments succeeded on measured supports. Generalization and Jacobi extension deferred, not C prerequisites. [Terminal verification](phase-a-atmospheric-correction/verification/20-native-terminal-projection-verification.md) |
| Base coupling | Prefer guarded implicit unique-port-cell block for C stability candidate; adaptive relaxation and fixed lag alternatives remain comparison records. No universal stability claim. [Study](phase-c-base-coupling/design/23-base-coupling-stationary-study.md) |
| R14-C | Bounded historical B v4 experiment; no higher live divisor, no production fallback to unstable legacy duct case. [Protocol](phase-c-base-coupling/experiments/26-r14-c-bounded-protocol.md) |
| Original AO_Test / exact 31-cell replay | OUT OF SCOPE (user-approved 2026-12-07), including B/D/final review. Generalized R01 and controlled defect tests remain in scope. |
| E4 | Measurement complete; clean Coarse solve +90.9%, local simulation step +25.4%; not measured game-wide MSPT. [E4](evidence/E4/22-e4-performance-results.md) |

## Phase 4 optimization backlog (not prerequisites to C)

1. Recover packed SOR efficiency preserving coefficients and sweep semantics.
2. Reuse assembly workspace and topology metadata with explicit invalidation.
3. Separate numerical execution from diagnostic serialization/full-field evidence checks, retaining actual storage and recovery guards.
4. Consider support classification caching only with validated operator/topology invalidation.
5. Generalized terminal correction and Jacobi extension only if explicitly promoted and revalidated.
6. Dense solve optimization only if larger measured workloads justify it.

Inherited physical-model changes remain out of scope unless required by an existing gate or separately approved. See original gate contract and simulation model reference.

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

## Owner platform priority (2026-12-09)

RW17 (RimWorld 1.7) is the primary supported development, build and validation target for this project. The owner reports 1.7 has officially released and explicitly directs that 1.6 compatibility is desirable only when incidental: it must not constrain architecture, optimization choices or the critical path. Do not add a 1.6 fallback, conditional implementation or separate test/build campaign solely for compatibility. Do not deliberately break compatibility when no tradeoff is needed; do not remove historical 1.6 files, change package metadata or relocate shared sources as part of this decision. The 1.6/Source directory is still the shared input to the RW17 build. Existing fixture/build identity pins (including 1.7.5028 rev893) are reproducibility constraints for this batch, not a claim about the latest game revision. If a later game build differs, rebaseline explicitly instead of silently weakening the pin. All existing A/B/D gates and Legacy default remain unchanged.


**B07c-0003 review / 0004 trial (2026-12-09):** B07c-0003 bitwise checkpoint trial: numerical/physical screen PASS, median 296.521 ms (previous 291.244 ms; no demonstrated improvement). B07c-0004 removes eager indexed diagnostic construction from the choke representation guard only; one Detailed R10/40 cycles, no guard or gate change. See [83](phase-b-dynamic-topology/83-b07a-performance-and-cadence-attribution.md). Matched physical comparison remains open; no further speculative micro-optimization after this concrete defect.


**B07c-0004 review / B07a-0003 plan (2026-12-09):** 0004 measured 181.016 ms median, zero allocation in four-check choke test, reference/regional and bounded physical screen PASS. Next one Detailed R10/40 cycles for nested full evaluator attribution only; see 83. Existing HOLDs and matched physical gate remain open, no Phase 4 entry or guard change.

**B07a-0003 review / B07c-0005 trial (2026-12-09):** evaluator attribution PASS, 186.595 ms median, 649 ticks/40 cycles, reference/regional and bounded physical screen PASS. Require before/after is 52.979 ms/solve (84.26% of evaluator); actual Native evaluation 0.055 ms/solve. Next typed int/bool checkpoint value comparison only, one Detailed R10/40 cycles and informational managed comparison; no skipped guard. See [83](phase-b-dynamic-topology/83-b07a-performance-and-cadence-attribution.md). All earlier HOLDs, matched physical gate and Phase 4 entry remain unchanged.

## B07c-0005 review / B07b-0001 (2026-12-09)

Stop individual B07c optimizations after 0005; remaining safety checks must not be removed without an ownership proof. B07b prioritizes matched input/time and source/transport accounting, not performance parity. Packed SOR, explicit SIMD, Jobs and broader production optimization remain deferred; see [84](phase-b-dynamic-topology/84-b07b-matched-physical-comparison.md).

## B07b-0002 scheduler audit (2026-12-09)

0001 local verification PASS, 769 Python PASS / 2 Skip, unchanged DLL, 0 Native launches. Static audit and proposed R10 pacing contract in [85](phase-b-dynamic-topology/85-b07b-scheduler-and-pacing-contract.md). Explicit review required before harness implementation and Native runs; no scheduler or physics changes in this increment. Matched physical and selected source/flow gates remain OPEN.

B07b-0003 decision: avoid blocking map-tick waits without a transitive dependency proof; use isolated nonblocking pre-tick pilot. Deferred: full applied source and accepted transfer receipts; no production scheduler change. See Phase B 85.

**B07b-0003 review / 0004 offline audit (2026-12-09):** B07b-0003: PreTickV1 clock pilot PASS (3 x 40 cycles, launches 6..240, sync 7..241). Affine versus Legacy uncoupled-region mean gauge differences <= 1.372 Pa and mean temperature differences < 0.000229 C over all 41 recorded samples; ductRoom versus CoupledCoarse mean gauge differences < 0.014 Pa. These are descriptive matched observations, not new tolerances. Full applied source history, same-tick visibility and accepted transport accounting OPEN; retain original physical HOLDs. See [86](phase-b-dynamic-topology/86-b07b-matched-observations-and-source-accounting.md). No Phase 4 entry. Next: bounded selected source/transport instrumentation, not another unchanged Native run.

**B07b-0004 review / 0005 next:** 0004 source pins, matched-observation replay, four managed suites, 787 Python tests (2 skip) and identical RW17 assembly PASS; zero Native runs. [87 — SelectedV1 accounting](phase-b-dynamic-topology/87-b07b-selected-accounting.md) defines a separate opt-in on PreTickV1, three paced R10 arms x40, NOT RUN. Selected source/transport evidence only; wall accepted flux and full exogenous/physical ledger remain OPEN, no physical HOLD release, no Phase 4 entry or commit.


**B07b-0006:** R10 selected evidence collected, full physical accounting HOLD retained; no repeated R10. Exact paced R12Jet Legacy/v4-jet two-arm pilot (80 cycles, NOT RUN), see `phase-b-dynamic-topology/88-b07b-paced-actual-jet.md` and `87-b07b-selected-accounting.md` in Phase B. No production change, no Phase 4 entry.

**B07b-0006 review / 0007:** paced Jet clock and candidate reference PASS; both temperature screens HOLD, Affine flow screen now within limit. Legacy 20/40 positive rates (all even cycles zero), Affine 40/40; accepted 1.483532 vs 2.550973 cell-volumes. Identical observed command history does not establish complete source/transport equivalence. Next one bounded Legacy loaded-rate witness, 40 cycles, NOT RUN: [89](phase-b-dynamic-topology/89-b07b-legacy-jet-rate-witness.md). No production algorithm edit, no physical HOLD release, no Phase 4 entry.

**B07b-0007 review / B08-0001:** Legacy terminal rate law inconsistent in all 40 paced Jet cycles after final coarse correction (36 pumps); normalized recorded command histories match 40/40. Jet/R10 physical HOLDs retained; no upstream Legacy fix or new Jet experiment. Next exact B v4 FanLong candidate with PreTickV1, 350 cycles max, one Native arm, unchanged limits and original failure witness. See [90](phase-b-dynamic-topology/90-b08-paced-fanlong-admission.md). Integrated A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

### B08-0002 — bounded FanLong storage-floor recovery

See [90](phase-b-dynamic-topology/90-b08-paced-fanlong-admission.md) for B08-0001a reviewed failure and exact witness, and the scoped opt-in recovery plan. 210/350; exact positive rounded block energy at storage floor; previous pressure/physical HOLDs unchanged. One paced FanLong candidate, no controls, no production/default/cap changes. R01 and integrated gates remain OPEN.

**B08-0003 review / 0004 next:** paced FanLong controls 2 x 350 PASS, historical candidate reused; all screens/fan gates PASS, bathroom Legacy difference 54.008 Pa (not exact equivalence). Full physical accounting and previous HOLDs retained. No further unchanged FanLong. Generalized R01 historical control admission audit (0004a: raw replay conditional on exact original availability, otherwise historical summary only), 0 Native runs, no cap or solver changes: [91-b08-r01-admission-audit.md](phase-b-dynamic-topology/91-b08-r01-admission-audit.md). Integrated A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

**B08-0004a reviewed / 0005 next:** historical FanLong replay PASS; R01 raw original absent, no new R01 evidence. One exact 600 Pa C-v1 R10 pre-sweep witness with unconditional rollback and zero completed cycles; unchanged caps, no Record/transport, no candidate admission. See [91](phase-b-dynamic-topology/91-b08-r01-admission-audit.md). A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

**B08-0005 reviewed / 0006 next:** original R01 0011 recovered and audited (160 historical cycles); actual 600 Pa prepared initial Native/Affine/stored flow 47.00848 Q exceeds 20Q scratch, pressure within 2000 Pa; rollback PASS, zero sweeps/cycles. Extend isolated witness with frozen represented rows and independent sparse reference, no cap or solver changes, no Record/transport. See [91](phase-b-dynamic-topology/91-b08-r01-admission-audit.md). Owner approval required before live admission policy changes. A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

**B08-0006 reviewed / 0007 owner-approved next:** frozen initial 600 Pa reference 4.590013 Q, max 63.5552 Pa, seed 47.00848 Q. Owner approved only explicit first-solve detached v8 diagnostic scratch 64Q, live 20Q/2000Pa/6Q unchanged, 24 sweeps maximum, mandatory rollback before Record/transport, zero completed cycles, no auto widening. See [91](phase-b-dynamic-topology/91-b08-r01-admission-audit.md). R01 admission OPEN; 1600/4000 excluded; A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

**B08-0007 reviewed / 0008 owner-approved next:** detached SOR24 600 Pa terminal 4.589122 Q, reference screens and rollback PASS, no changed epochs or transport. Explicit v9 isolated 40-cycle paced transport only: first Solve 64Q, subsequent 20Q, unchanged 2000Pa/6Q/energy guards, actual cap receipts. See [91](phase-b-dynamic-topology/91-b08-r01-admission-audit.md). R01 admission OPEN; 1600/4000 excluded; A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

**B08-0008a reviewed / bounded checkpoint:** full common CLI replay PASS, 40/40 original cycles, 960 sweep frames, three independent references and regional screens PASS; first 64Q then 39 x 20Q, terminal <=6Q. Original physical screen HOLD (600 Pa seed and first 4.589Q grille flow); no changed epochs or production admission. Generalized R01 remains mandatory and OPEN (1600/4000 Pa unqualified); no gate waiver, no Phase D/4 entry. See [92](phase-b-dynamic-topology/92-b08-bounded-checkpoint.md).
