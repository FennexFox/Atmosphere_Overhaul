# 127 — B10-0002 cycle mutation ownership and detached decision contract

Status: implementation/test package prepared; owner execution pending. No live
production admission, fallback, retry, numerical/model/limit changes, or gate
amendment. Legacy default; generalized R01 and integrated A/B OPEN, physical
HOLD, D NOT RUN, Phase 4 BLOCKED. Read [126](126-production-admission-recovery-contract.md)
and [116](116-b09-pr-readiness-and-handoff.md).

## B10-0001 evidence disposition

Submitted `AO-phase35-b10-0001-20261210T041939Z-d44d5860.zip`, SHA256
`2cc45f8f61bfe248abd1179f318763395d7d40b3e0ac8d3230233719086d9021`.
CRC and 14/14 manifest entries verified; 19/19 reported preimages matched;
all six existing document postimages reversed to pinned blobs, new document
SHA256 matched. Patch applied; unrelated-status check failed after 72 new
untracked `obj` paths appeared. No other added/removed status entry outside
the seven target docs. Background tool generation is plausible, not proven.
Do not reapply or reset. Verify cumulative exact images against an isolated
Git index, recheck unchanged source pins, and record generated-path drift
separately. Non-generated unrelated changes or staged changes remain errors.
No retrospective claim of complete original runner PASS.

## Ownership audit (merged b0434ce8; shared source tree)

| Boundary | Actual owner and side effects | Safe handling / remaining proof |
| --- | --- | --- |
| MapComponent tick, 345–384 | Refresh settings/masks, `PrepareTemperatureSources`, clear pending flags, set launch tick before worker creation. | The last non-mutating candidate selection boundary must precede source capture/launch bookkeeping, not just `PrepareDucts`. Existing settings/mask refresh and other gameplay updates may need explicit ownership; do not claim full-step atomicity. |
| `AtmosphereMapComponent.cs:2390–2490` | Launch preparation mutates duct opening/speed/sky state; worker under engineLock applies ground/source/provisional/air mover/jet changes before pressure. | A solve-local restore cannot replay these changes. Mark mutation before first write. |
| `LocalAtmosphereEngine.cs:206–269` | Provisional velocity/scalar advection, humidity and phase changes; projection adds sources then finalizes wind and pressure-dependent state. | Checkpoint in B04Affine excludes earlier changes; post-projection failure cannot be treated as a rejected scratch result. |
| `LocalAtmosphereEngine.DuctPreparation.cs` / `Ducts.cs` | Existing lease owns response/Record/Finish identity, not all physical arrays. | Reuse identity checks; no separate invented receipt, no Finish after lost lease. |
| `AtmosphereMapComponent.Ducts.cs:392–445` | Detaches engine Ducts, consumes Finish, thermal/temporal outlet effects, clones flow/amount into queue. Normal path publishes directly; isolated evidence path publishes after receipts. | Queue publication is not gas application or whole-cycle success. Failure after Finish is partial; never replay the batch automatically. |
| `AtmosphereGasManager.Ducts.cs:53–160+` | Drains queue to scratch under GasLock before processing; changes amount references, concentrations, carry and donor storage, including bridge gas. | Dequeue is not a transaction. Missing map/grid can discard drained work. Never re-enqueue or retry a partially applied batch; future ownership needs explicit batch outcome. |
| `AtmosphereMapComponent.cs:2511–2545` | Global subcycling repeats ground/source/provisional/Finish per substep. | Later substep failure does not undo earlier substeps; no automatic full-cycle retry. Initially exclude unqualified temporal execution before mutation, not by suppressing its physics. |
| `AtmosphereMapComponent.cs:2548–2598`, 390–395 | Ordinary completion logs failure, then may publish masks/API, synchronize gas, increment counters/clock and notify step applied; scheduled gas collected first. | New opt-in needs interception before collection, and no false completion, no subsequent launch. Do not change ordinary path in detached increment. |
| `AtmosphereGasManager.cs:446–520` | Scheduled gas collection and pending air mover transfers have separate task/cursor ownership. | Settlement of solver alone is insufficient. Preserve older unrelated batches; coordinate gas tasks and prevent unsafe collection on failed opt-in cycle. |
| `AtmosphereMapComponent.cs:195–250,414–441` | Save waits and can collect, then serializes live fields; removal uses bounded waits and regression quarantine. | Future opt-in must define settled vs consumed vs safely serializable, cancellation and bounded removal. Paused/quarantined does not mean safe to save. No save/reload guarantee from this audit. |

Audit is targeted, not a full transitive mutation inventory of sources,
external APIs, native DuctNetwork, gas scheduler or serialization. No live
fault reproduction. Do not infer that every listed risk is an observed defect.

## Detached decision contract

`Simulation/AffineCycleAdmission.cs` is an internal pure decision helper,
compiled but not called from gameplay. It introduces no settings, flags, new
lease, cap or solver. A candidate route requires explicit opt-in, active ducts
and supported eligibility; ordinary/no-active preserves existing selection,
not a fallback after failure. Unknown/invalid eligibility rejects the active
opt-in. Eligibility is an input contract; actual topology/operator/resource
checks still need integration. Stages are marked BEFORE mutations in future
callers; default/unknown stage is containment, not pre-mutation safety.

Unsettled workers mean defer collection nonblockingly, never wait or assume
restoration. Settled pre-mutation rejection is distinct from a contained
partial cycle. Local solve restoration is identified but does not authorize
retry, Finish, replay, Legacy, or next-cycle launch. No full rollback or
alternate solver is claimed. Record and Finish predicates require the
candidate route, appropriate stage, real owner-validated lease/receipt and
numerical certification. They are necessary decision conditions only, not
proof of provenance; the real owner still enforces identity and single use.
A failed route must be latched by the future owner before any publication;
this stateless helper is not a fault latch or transaction. No claim of actual
stale-identity verification beyond negative inputs to these predicates.

## Verification and next integration

Recheck B10-0001 exact postimages, all original and added source pins; apply
B10-0002 only to clean new targets. Full RuntimeRegression Python suite, five
existing source-linked Managed suites, one RW17 build/deploy. RuntimeRegression
adds three groups: selection, failure stage/worker/restoration, and exhaustive
publication combinations including invalid enum negatives. No fresh Native
launch, cycle, tick or sweep; the helper has no live callers. Build verification
is compile/deploy only, not a numerical or runtime gate. Do not rerun old
pressure trials. No commit yet; keep B10-0001 and 0002 cumulative for the first
logical implementation boundary. Generated changes are recorded, never cleaned.

Next: choose the narrow integration seam BEFORE adding arbitrary-map selection.
Carry a single owner-specific lifecycle through pre-mutation launch, worker,
Record/Finish and collection. Use existing DuctPreparationIdentity and
PacedRegressionBoundary where compatible, not regression flags as production
authority. Determine safe treatment of old gas batches and failure-latched
save/remove before live opt-in. First integration should remain isolated and
fault-injectable, with no public switch; predeclare normal and failure arms
and actual completion/receipt/queue/clock assertions. A rejected or contained
cycle is not a successful physical scenario. No unbounded whole-map snapshot
or second full solver without an explicit cost/benefit decision.
