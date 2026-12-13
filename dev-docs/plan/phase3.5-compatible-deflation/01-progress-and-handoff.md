# Phase 3.5 — progress and handoff

**Live snapshot · B10-0067 · 2026-12-13**

Branch `feat/phase35-production-admission`. The five original bounded screen dispositions in [03](03-decisions-and-backlog.md#physical-screen-dispositions) are owner approved. This snapshot supersedes all dated “Current”, “Next” and launch instructions in experiment records.

## Resume

1. Read this page and **Owner decisions** in [03](03-decisions-and-backlog.md#owner-decisions). Check the actual branch, working diff and applicable repository instructions.
2. Read only the relevant gate in [02](02-regression-matrix.md#b--dynamic-and-excluded-conditions), then the matching [topic](phase-b-dynamic-topology/README.md). Use [00](00-master-plan.md) for design context. Open original receipts when a claim needs verification.
3. Check that the proposed work addresses an open question below. A historical run request supplies evidence about its own revision. It grants no new execution scope.

## Gate snapshot

| Area | Evidence and remaining work |
| --- | --- |
| A, E4, C | Bounded A investigations, E4 measurement and frozen passive C complete. Integrated A/B OPEN. Preserve A eligibility, stored-energy and regional checks. |
| B numerical | Active-port no-coarse structure PASS, general numerical qualification HOLD. ExistingMap and staged failures stand. The specialized 0044 solver passed bounded 20/200 Pa tests. Generalized grid IC-GMRES passed 14 fixed managed comparisons. [184](phase-b-dynamic-topology/184-b10-immediate.md) passed the 20 Pa Native no-coarse screen. [187](phase-b-dynamic-topology/187-b10-immediate-r01-native.md) passed three bounded Native R01 numerical checks. No production selection. [168](phase-b-dynamic-topology/168-b10-fixed-operator-convergence.md) [173](phase-b-dynamic-topology/173-b10-managed-convergence.md) |
| Dynamic operator | Immediate GMRES is the sole candidate. [184](phase-b-dynamic-topology/184-b10-immediate.md) verifies cold and changing compiled Choke feedback. [178](phase-b-dynamic-topology/178-b10-branch-effects.md) explains why the local jet differs. Predictor is historical. [191](phase-b-dynamic-topology/191-b10-immediate-vent.md) verified live coefficient and support changes between solves on B v4 with a stopped fan. [195](phase-b-dynamic-topology/195-b10-immediate-live-epoch.md) passed six live changes within one controlled projection through Record. Natural onset and transport were outside that test. |
| R01–R04 | Generalized R01 OPEN. [194](phase-b-dynamic-topology/194-b10-r01-accounting.md) signed decay at 600/1600/4000 Pa and opposing flow explained at four selected states. Original R10 physical screens remain on HOLD. R02 has six historical passive controls (600 cycles). [189](phase-b-dynamic-topology/189-b10-immediate-r02-native.md) completed B2. [190](phase-b-dynamic-topology/190-b10-immediate-r02-entry.md) completed B with detached first entry. Both fan-absent R02 layouts passed within scope. Paced R03/R04 coverage accepted within its recorded scope. [169](phase-b-dynamic-topology/169-b10-original-gate-evidence-reconciliation.md) [175](phase-b-dynamic-topology/175-b10-physical-screen-audit.md) |
| Physical quality and selected accounting | Partial, overall HOLD. R10 wall and temperature-source contributions and Jet grille writes measured. Local mixing, incoming-air history, material unmatched forcing and outstanding selected source/flow joins still need disposition. [170](phase-b-dynamic-topology/170-b10-r10-content.md) [172](phase-b-dynamic-topology/172-b10-duct-mixing-and-remaining-gates.md) |
| Production | Unapproved. Legacy default. Bounded dispatch and containment only. [196](phase-b-dynamic-topology/196-b10-matched-vent-cost.md) measured 232.42 vs 4.09 ms median worker solve and 17 vs 6 ticks median spacing on VentCycle. [188](phase-b-dynamic-topology/188-b10-immediate-cost.md) retains allocation evidence. Decouple execution from regression tracing before activation. D NOT RUN. Phase 4 BLOCKED. [126](phase-b-dynamic-topology/126-production-admission-recovery-contract.md) [137](phase-b-dynamic-topology/137-b10-execution-boundary-checkpoint.md) |

## Open work by dependency

- **Integration.** Immediate passed bounded Native Record and two solve-local fault checks in [184](phase-b-dynamic-topology/184-b10-immediate.md). [185](phase-b-dynamic-topology/185-b10-immediate-transport.md) joins Record to queue and accepted temperature/moisture. No nonzero species transfer witnessed. [186](phase-b-dynamic-topology/186-b10-immediate-r01-entry.md) passed six frozen R01 comparisons. [187](phase-b-dynamic-topology/187-b10-immediate-r01-native.md) verified direct first-cycle correction with unchanged working and Record guards. The R01 starts stayed at epoch 1.
- **R08 bounded credit.** [193](phase-b-dynamic-topology/193-b10-immediate-r08-energy.md) split, rejoin and synchronized flows accepted. Six sealed bathroom balances show dominant RHS forcing. Retain the 500 Pa FAIL for thermal attribution and [192](phase-b-dynamic-topology/192-b10-immediate-r08.md) execution HOLD. No repeat. Keep failure capture enabled on the next applicable run.
- **Cost and sequencing.** [197](phase-b-dynamic-topology/197-b10-frozen-cost-attribution.md) exhausted the bounded exception. Even removing the largest isolated cost leaves >100 ms. Continue independent Phase B accounting. Broader optimization before numerical acceptance needs an owner trade-off against deferring it and repeating clock-sensitive checks.
- **B closure.** Use the path-specific minimum checks in [172](phase-b-dynamic-topology/172-b10-duct-mixing-and-remaining-gates.md). Qualify signed decay and accepted transport, exact passive layouts and affected integrated A/B paths. Reuse the bounded approvals in 03. A threshold excursion alone does not justify repeating an explained experiment.
- **Admission.** Establish supported topology, numerical eligibility and resources before mutation. Resolve recovery ownership before any wider rollout. Quarantine is containment. No retry or automatic Legacy switch on partially mutated state.

## Maintaining this snapshot

Replace the snapshot at each logical increment. Follow the [commit and evidence discipline](03-decisions-and-backlog.md#evidence-and-commit-boundary). Record evidence, failures, provenance and reproduction details once in the numbered topic record. Add an index link when it aids discovery. Change 02 only for an authorized gate change and 03 for a decision or explicit supersession. Keep proposals labelled until approved. Before PR or phase closure, check links, obsolete instructions and temporary experiment ownership. See the [roadmap rules](../README.md#shared-working-rules) and [historical handoff](checkpoint-history.md) for provenance.
