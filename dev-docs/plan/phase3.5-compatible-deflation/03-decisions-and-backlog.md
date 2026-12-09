# Phase 3.5 — decisions and deferred work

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
