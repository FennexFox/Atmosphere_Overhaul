# Phase 3.5 — progress and handoff

**Live snapshot · B10-0051 · 2026-12-12**

Branch `feat/phase35-production-admission`. The five bounded screen dispositions in [03](03-decisions-and-backlog.md#physical-screen-dispositions) are owner approved. This snapshot supersedes all dated “Current”, “Next” and launch instructions in experiment records.

## Resume

1. Read this page and **Owner decisions** in [03](03-decisions-and-backlog.md#owner-decisions). Check the actual branch, working diff and applicable repository instructions.
2. Read only the relevant gate in [02](02-regression-matrix.md#b--dynamic-and-excluded-conditions), then the matching [topic](phase-b-dynamic-topology/README.md). Use [00](00-master-plan.md) for design context. Open original receipts when a claim needs verification.
3. Check that the proposed work addresses an open question below. A historical run request supplies evidence about its own revision. It grants no new execution scope.

## Gate snapshot

| Area | Evidence and remaining work |
| --- | --- |
| A, E4, C | Bounded A investigations, E4 measurement and frozen passive C complete. Integrated A/B OPEN. Preserve A eligibility, stored-energy and regional checks. |
| B numerical | Active-port no-coarse structure PASS, general numerical qualification HOLD. ExistingMap and staged failures stand. The specialized 0044 solver passed bounded 20/200 Pa tests. Generalized grid IC-GMRES passed 14 fixed managed comparisons. [183](phase-b-dynamic-topology/183-b10-native-predictor.md) passed the 20 Pa Native no-coarse screen only. No production selection. [168](phase-b-dynamic-topology/168-b10-fixed-operator-convergence.md) [173](phase-b-dynamic-topology/173-b10-managed-convergence.md) |
| Dynamic operator | [178](phase-b-dynamic-topology/178-b10-branch-effects.md) explains the two branches. The SOR4 predictor preserved the local jet. Duct transfer barely changed. [179](phase-b-dynamic-topology/179-b10-scratch-cost.md) reduced allocations without consistent time savings. [181](phase-b-dynamic-topology/181-b10-predictor-integration.md) verifies the approved GMRES predictor with compiled choke updates in managed replay. Bounded live Record verified in 183. Wider qualification OPEN. |
| R01–R04 | Generalized R01 OPEN. Reuse 600/1600/4000 Pa receipts. R02 has six historical passive controls (600 cycles). Independent two- and three-room qualification OPEN. Paced R03/R04 coverage accepted within its recorded scope. [169](phase-b-dynamic-topology/169-b10-original-gate-evidence-reconciliation.md) [175](phase-b-dynamic-topology/175-b10-physical-screen-audit.md) |
| Physical quality and selected accounting | Partial, overall HOLD. R10 wall and temperature-source contributions and Jet grille writes measured. Local mixing, incoming-air history, material unmatched forcing and outstanding selected source/flow joins still need disposition. [170](phase-b-dynamic-topology/170-b10-r10-content.md) [172](phase-b-dynamic-topology/172-b10-duct-mixing-and-remaining-gates.md) |
| Production | Unapproved. Legacy default. Bounded dispatch and containment only. Resource eligibility, safe recovery and physical quality remain separate. D NOT RUN. Phase 4 BLOCKED. [126](phase-b-dynamic-topology/126-production-admission-recovery-contract.md) [137](phase-b-dynamic-topology/137-b10-execution-boundary-checkpoint.md) |

## Open work by dependency

- **Integration.** [182](phase-b-dynamic-topology/182-b10-passive-predictor.md) covers managed passive layouts. [183](phase-b-dynamic-topology/183-b10-native-predictor.md) verifies work, Record and synchronized drain for 20 Pa no-coarse. Next verify predictor failure restoration and join accepted transport to Record. Keep SOR24 as reference. PCG comparison closed.
- **B closure.** Use the path-specific minimum checks in [172](phase-b-dynamic-topology/172-b10-duct-mixing-and-remaining-gates.md). Qualify signed decay and accepted transport, exact passive layouts and affected integrated A/B paths. Reuse the bounded approvals in 03. A threshold excursion alone does not justify repeating an explained experiment.
- **Admission.** Establish supported topology, numerical eligibility and resources before mutation. Resolve recovery ownership before any wider rollout. Quarantine is containment. No retry or automatic Legacy switch on partially mutated state.

## Maintaining this snapshot

Replace the snapshot at each logical increment. Follow the [commit and evidence discipline](03-decisions-and-backlog.md#evidence-and-commit-boundary). Record evidence, failures, provenance and reproduction details once in the numbered topic record. Add an index link when it aids discovery. Change 02 only for an authorized gate change and 03 for a decision or explicit supersession. Keep proposals labelled until approved. Before PR or phase closure, check links, obsolete instructions and temporary experiment ownership. See the [roadmap rules](../README.md#shared-working-rules) and [historical handoff](checkpoint-history.md) for provenance.
