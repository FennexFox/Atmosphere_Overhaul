# B04c — affine dynamic windows (0005)

> Historical B04 experiment record. Status, limits and commands below belong to their recorded trial, not the current next action. See [B04 closure and B05 entry](59-b04-closure-and-b05-handoff.md). Preserve all FAIL/HOLD/NOT RUN evidence.

2026-12-08. 0004 detached affine reconstruction accepted; 0005 source-linked
implementation prepared. Native NOT RUN. Follow [handoff](45-b04-handoff.md),
[identity](48-b04b-preparation-identity.md), [wiring](49-b04b-native-lifecycle-wiring.md)
and [affine layout](50-b04c-affine-reconstruction.md). No production promotion.

## Reviewed 0004 evidence

`AO-phase35-b04c-0004-20261208T064123Z-9542d79f.zip`, SHA256
`5b9d90028086a4240f1a44f024e85f1258bc236ba6ba16ee25c77feebc9805ea`.
50/50 manifest records, 19/19 normalized source blobs independently checked.
Developer-run 80/80 managed (9 new), 144/144 Python, RW17 build/deploy
zero errors and five warnings. Built/deployed reported SHA256
`BB392E8ADFABB6B76BC07AF2B0F8CCDEF87E3F877C2DC2EC80C637DF9324609A`, MVID
`4f22f104-0393-4254-97e5-4b98b867a674`. Native and RW16 NOT RUN. No DLL
bytes supplied. No independent managed rerun. HEAD remained the PR #3 merge.

## Commit boundary

Owner requested logical commits. Stage the exact verified 0001–0003 tree
from the original base using a cumulative cached-only patch; check every
staged blob and the exact path set before committing. Common README/handoff
must use the 0003 versions, not the 0004 working tree. Preserve the 0004
working tree and generated outputs. Commit `feat: establish duct preparation
lifecycle identity`; no push. This is managed/compile implementation
acceptance, not Native approval. After the commit, apply 0005 separately.

## Contract and scope

Use the existing `DynamicGuardedSolve.RunCore`, not a duplicate scheduler.
`RunAffine` explicitly selects `GuardedPortBlock.SolveAffine` for each
window. `Run` and `RunNative` remain passive and keep their historical
behavior. Affine entry requires combined dominance and SOR24 (unit Jacobi
weight) or WeightedJacobi23 (2/3, no omega). Unit Jacobi23 remains HOLD.
No changes to sweep budget, coarse cadence (8,16,final), update cadence
(4,8,12,16,20,total-1), epoch capture or rollback ordering. Only X/Z/beta/RHS
may change within a transaction; fixed response/support for its duration.

`AffineDynamicSolve.Run` is a detached, single-preparation bridge. Inputs:
atmospheric arrays without a competing response, positive generation from
caller-owned lease, fresh response capture, lease validator, initial full
flow, optional coefficient update and full per-grille evaluator. The caller
must own the preparation under its existing engine lock and validate the
same lease throughout. The bridge cannot grant a lease, replace support,
certify live eligibility, consume a receipt or perform physical rollback.
Exact snapshot match before/after evaluator and coefficient callback; reject
inactive preparations (separate dispatch required), nonfinite/unwritten
flows, inactive nonzero flow, evaluator pressure mutation and terminal
full-flow mismatch. Compact mapping follows native component summation
order; output full flow and per-grille port pressure in original order,
including inactive ports. No `Record`, pressure write or `Finish` occurs.
Caller owns rejection/rollback. The full evaluator receives a detached
pressure array. No live B04 protocol or historical B03b repinning.

## Frozen manufactured gate

D01–D04: four SOR24/WeightedJacobi23, coarse OFF/ON arms, six actual synthetic
coefficient changes (X/Z/beta/RHS), 7 windows/epochs, exact dyadic port
pressures from independent full packed dense assembly, independent float32
nonport smoothing, full ordered flow at each block/coarse store and exact
terminal Record inputs. Full residual and coarse shift compare at 1e-10
relative/absolute scale. No energy relaxation. The disconnected smoother
row gives a nonzero coarse correction at sweep 8; this is a manufactured
schedule/affine check, not evidence of long-run physical convergence.
D05: no-op updates preserve epoch 1 and fixed affine result for both methods.
D06: same-size order/mapping change, stale lease rejection, close/reopen
one grille across preparations with exact new results.
D07: three scratch fault sites leave caller pressure/RHS untouched; owner
remains responsible for rejection. D08: response mutation, inactive or
unwritten flow, attempted pressure write, independent terminal mismatch.
D09: unit/mismatched sweep rejection, old passive F0 guard, inactive dispatch
classification (not a Native dispatch result).

Require 9/9 new D groups plus 80/80 existing managed, 144/144 Python, fresh
RW17 build/deploy and exact staged source identities. Do not mark these
PASS before developer evidence. No Native game harness in this increment:
new B04 protocol and matched control/limits must precede activation.

## Next gate

Review 0005 evidence. Finish B04c managed acceptance and commit its logical
unit after review. B04d needs explicit isolated versioned request policy,
actual preparation/transport ownership across cycles, support selection,
full native evaluator and Record, affine-aware rollback and no-active
Legacy dispatch. Existing R05/R06/R07 powered schedules, R08 stopped-fan
split/reconnect, R09 inactive, matched pre-change controls and predeclared
scenario-specific numerical/physical limits remain mandatory. No arbitrary
map activation, mid-solve graph mutation, new physics, source relocation,
performance work or original AO_Test replay. A integrated gate OPEN;
C bounded closed; Legacy default; B04 Native/B05/B06/D NOT RUN.
