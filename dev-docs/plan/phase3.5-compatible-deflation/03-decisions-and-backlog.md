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
