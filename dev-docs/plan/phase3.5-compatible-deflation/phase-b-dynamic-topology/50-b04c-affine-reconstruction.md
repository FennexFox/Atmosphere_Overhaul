# B04c — represented affine reconstruction (0004)

> Historical B04 experiment record. Status, limits and commands below belong to their recorded trial, not the current next action. See [B04 closure and B05 entry](59-b04-closure-and-b05-handoff.md). Preserve all FAIL/HOLD/NOT RUN evidence.

Date: 2026-12-08. **B04b managed/compile accepted; B04c detached implementation
prepared; Native NOT RUN.** Read [47](47-b04a-topology-lifecycle-audit.md),
[48](48-b04b-preparation-identity.md), [49](49-b04b-native-lifecycle-wiring.md)
and [45](45-b04-handoff.md). No production promotion or broadened Native gate.

## 0003 evidence disposition

`AO-phase35-b04b-0003-20261208T062930Z-3f86aff6.zip`, SHA256
`8ad428735f87a5cd706631661afd4d7e09339095fd81ecb0751370e413baa153`.
All 44/44 manifest members independently verified; patch and plan identical to
distribution; 14/14 actual normalized submitted post-image Git blobs match.
Developer-run 8/8 preparation, 6/6 bridge, 29/29 C, 6/6 B02, 15/15 B03a,
7/7 B03b managed (71/71), 144/144 Python. Fresh RW17 1.7.5028 rev893
Release, SDK 10.0.404, ref pack 10.0.15, zero errors, five prior warnings.
Built/deployed AO SHA256 `1673BD162B5FB6F15B589228BE8724B160E55C83E988C2B16FFD8899A97660AD`,
MVID `011863a4-b80d-44d7-adec-e7a34f5c0f1f`. DLL and build staging identities
are reported, not independently read as bytes. No local .NET rerun. HEAD
`15cdc92b225829a8123835649a23ffe63a0e82df`, accumulated uncommitted 0001–0003.
Native, real engine ownership and RW16 NOT RUN. No B04 runtime acceptance.

## Scope

Native `DuctNetwork` constructor packs each component's grille indices in
`ComponentGrilles`, with contiguous `ComponentGrilleStart/Count/YOffset`,
and allocates `Ys` with `Math.Max(1,yCursor)`. `PrepareStep` zeros closed
rows/columns and inactive F0; `EvaluateFlows` writes zero for disconnected
ports. `FinishStep` consumes full ordered per-grille `FRecorded` and
`PortEvalUnits`. Preserve this convention; never deduplicate flows by cell.

`AffinePortLayout.Build` validates the exact packed layout from the existing
preparation response, including unique grille IDs, component range and
membership, closed row/column and affine zeros, and the empty sentinel.
It copies data; its output is transaction-owned, not a thread-safe cache.
Compact active grille order follows Native component order (preserving the
within-component summation order). Multiple grilles sharing a cell remain
separate columns/rows; cells are grouped only by the existing block solver.
`ProjectFlows` rejects nonfinite/inactive nonzero full flows. `ExpandFlows`
returns full original grille order with exact zero inactive flows. All
inactive is a classification, NOT permission to call the block solver or
proof of Legacy dispatch. All full port indices must be in grid; active
port interior/mask eligibility is the solver's responsibility. Retain the
existing 16-port total cap (including inactive) and MaxCells; no cap increase.

For incidence P (one unit per grille at its atmosphere cell),
`F(p)=Y P^T p+F0`, `B=A+P Y P^T`, `r=b-P F0-Bp`. The represented diagonal
is Native float32, not a recomputed continuous model. `F0` contributes to
residual and energy gradient, NOT to the Hessian or coarse projected matrix.
The stored-step energy delta is `-r^T d + 0.5 d^T B d`. No float32 RHS
folding, no Y symmetrization or tolerance relaxation. Existing residual,
block and coarse energy implementations already use the full affine term;
0004 exposes a separate explicit `GuardedPortBlock.SolveAffine` entry.
The original `Solve` still requires exactly F0=0. The affine entry requires
finite F0, exact source and assembled symmetry, combined positive row-sum
certificate (`CertifyCombinedDominance`), all existing condition/energy/
pressure/flow checks, and existing active-cell eligibility. It does not
claim that physical powered flow is passive or conservative. No existing
caller is switched to this entry. Detached tests use an independent full
packed-row evaluator and dense reference, not the solver's own helpers.

Coarse groups remain selected externally with existing air-mover eligibility;
closed grilles may still nominate support under existing rules. The layout
adapter must not infer coarse eligibility from active ports. Rebuild all
layout, groups, rows and factors per preparation; no cross-solve cache.
`DynamicOperatorEpoch` tests stale response/support against changed order and
same-size generation. B04b lease must separately authorize real Native use.

## 0004 acceptance contract (before results)

| ID | Managed case |
| --- | --- |
| A01 | Compact/full mapping, duplicate cells, independent full flow, detached copy |
| A02/A03 | Jacobi/SOR one sweep, dense exact rounded block, final flow and residual |
| A04/A05 | Same with nonzero coarse correction, projected dense reference |
| A06 | Same-sized port reorder/move, new generation/support, stale lease rejection |
| A07 | Closed component and all-inactive classification |
| A08 | Malformed packing, missing/duplicate membership, inactive nonzero, duplicate IDs |
| A09 | Old passive rejection, affine finite/symmetry/combined SPD/envelope guards, scratch rollback |

Exact float32 stored block and coarse pressures, exact independent full flow;
coarse shift and residual diagnostics use relative/absolute 1e-10 reference
comparison, no numerical Native acceptance limits implied. Require 9/9 new,
71/71 existing managed, 144/144 historical Python, fresh RW17 build/deploy
and staged source hashes. No Native or C reopened. New source-linked tests
and small callsite-independent entry only; compiler and harness execution
must be performed on the developer machine. Do not commit automatically.

## Next

Review 0004 first. Then explicitly carry affine policy through detached
coefficient windows (existing SOR24/WeightedJacobi23 schedule unchanged)
and validate reordered/closed/duplicate multi-component arrays and exact
full terminal Record against independent reference. Do not arm old B03b
collector on changed source or repin historical evidence. Separate B04
versioned Native protocol, matched Legacy/accepted controls and predeclared
scenario bounds precede powered R05–R07 and stopped-fan R08. R09 inactive
actual dispatch, unsupported active rejection, preparation/transport/gas
ownership, actual nonzero F0, Native rollback and reconvergence still open.
No original AO_Test replay, relocation, new physics, or performance work.
A integrated acceptance OPEN; C bounded closed; Legacy default; B04 Native,
B05/B06/D NOT RUN; Phase 4 blocked.
