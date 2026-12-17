# B10-0262 — what must a player be able to rely on?

Review at 00386dc, 2026-12-14. Recommendations only. [Owner decisions](../03-decisions-and-backlog.md#owner-decisions)
and the [matrix](../02-regression-matrix.md) still apply. No new run,
policy adoption, support change or release. Legacy remains default.
The comparison below uses isolated builds with different histories.
Only paired observations within each record are direct comparisons.

## Decision in brief

Keep the coupled correction, normal play without a clock hold, safe
ownership of real work and playable edits and saves. Keep the existing
six-tick path as the B control. Stop expanding historical reconstruction.
A practical target is that the player can open a vent without destructive
oscillation, see a response, edit a running colony, save and resume
without losing a paid transfer or encountering a routine forced reload.
A correct answer to an old command can still arrive too late.

| Existing evidence | What it establishes | Limit |
| --- | --- | --- |
| [325](325-b10-stopped-service.md), common open ticks 87–185 | Legacy → bounded without full catch-up, 12 → 0 adjacent reversals, B minimum 13.705 → 20.609 °C. Over 6–240 max B wind 2.625 → .062 m/s. | No observed damage in either arm. Only 21 vs 35 published steps by 240. Different forcing histories. This isolates no single cause and does not qualify time loss. |
| [328](328-b10-normal-recovery.md), five old services | 54–120 whole ticks outstanding at the last receipt, even with up to 89 timely launches at the end. [324](324-b10-powered-service.md) missed work even after warmup. | A candidate could look stable simply by simulating less. TPS alone cannot establish useful throughput. A truncated backlog alone does not prove permanent loss. |
| [338](338-b10-stopped-recovery.md), both layouts on one DLL | Both covered 900 ticks by 902, about 60 TPS after startup, 1,200 port joins. On common published open ticks 139–187, B reversals 4 → 0 and minimum 13.849 → 20.619 °C. | A viable fixed-step control. Different versions from 325. No causal cost comparison or full species proof. |
| [344](344-b10-vent-input-clock.md), live vent | Correct commands and eventual clearance, but first visible changes 81 and 55 ticks after issue (about 1.35 and .92 seconds at 60 TPS). | Response delay matters to the player even after debt clears. Do not install a new arbitrary delay limit. |
| [347](347-b10-ordinary-map.md) and [348](348-b10-live-door-order.md) | Unknown notification with two outstanding intervals quarantined one map at 218. Later door observation had 140 ordered receipts through 900, zero due, four partial ticks. | No causal attribution of 347. Keep 348's terminal observer FAIL. Five consecutive successes at the very end are not an owner criterion. |

## Keep, simplify, relax or transfer

### Time, inputs and edits

[Legacy dispatch](../../../../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs)
uses hash ticks and a pending flag. A busy slot need not create another
solve. Some rate and forcing terms use elapsed ticks while the ordinary
duct and projection step uses the configured interval. Legacy neither
replays every interval nor uniformly drops every input. Restoring its
clock alone would leave the different integration times unresolved.

- **Keep** complete Normal recovery on the representative runs, including
  warmup debt, live edits, pause and load. Reconcile actual elapsed,
  represented, outstanding and partial time. Keep exactly one application
  of accepted amounts, ordered impulses and transfers to their valid
  recipients. Require real response during forcing and recovery after it.
  Check effects on air, heat, wind, damage and unrelated rooms separately.
- **Simplify** by distinguishing committed facts from environmental samples.
  Preserve identity and order across fan, door, grille, connection, receiver
  and support changes. A changed mask can suppress a pending source and a
  late read can give new gas to an old transfer ([226](226-b10-boundary-batching.md)).
  The [348](348-b10-live-door-order.md) door record costs 21 bytes per pending
  command. A short open/close pair can disappear under last-value sampling.
  Preserve the existing small events. No replay of historical pawn actions,
  damage, future plant offers or entire world snapshots. Preserve accepted
  deltas even when their producer has gone ([319](319-b10-producer-boundary.md)).
- **Proposed relaxation, owner decision 1.** Require recovery as an outcome
  under ordinary supported Normal loads. Outside the demonstrated envelope,
  consider allowing some atmospheric steps to go permanently unsimulated
  under exceptional overload only if a simpler alternative is needed.
  This would let the player experience less air exchange or cooling over
  a given period. No acceptable amount has been established. Recommend
  keeping 0237 today. Any exception needs a defined trigger, quantified
  limit, comparison with ordinary recovery and explicit approval.
  Account for any unrepresented duration. Never relabel it recovered.
  Keep six ticks per actual B solve,
  preserve all accepted quantities and event boundaries, and refuse a path
  that repeatedly slows ordinary atmospheric evolution, loses a short command,
  changes a transfer materially or makes normal saves unavailable. This would
  revise 0237/0242. It is not needed to explain the original symptom. Until
  approved, all elapsed time remains owed. No silent loss, variable step,
  global wait, speed restriction or post-mutation fallback.
- **Proposed relaxation, owner decision 2.** Permit resampling or rebuilding
  ordinary continuous background conditions at service or load where they
  have no committed amount or discrete change. Examples include a cache for
  the next new offer or slowly varying background weather. Keep actual wall
  exchange, source integrals, discrete changes and identity. Demonstrate no
  material change in selected room, wind, thermal and transfer comparisons
  before dropping an existing sample. No prior evidence establishes that all
  environmental sampling is interchangeable. Keep existing history in place
  until such a replacement justifies its cost.
- **Keep a real operating boundary.** [NormalRecovery](../../../../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.NormalRecovery.cs)
  limits the isolated queue to 24 including active work. [345](345-b10-live-vent-reload.md)
  peaked at 17. A full queue, structural edit, unsupported source or unknown
  dirty notification can latch a failure, pause and prevent saving. This
  protects suspect state but is unacceptable as ordinary edit handling.
  Prefer a verified paid boundary, original-owner settlement and rebuild.
  Never clear the latch on partially mutated state to improve apparent
  availability. Fixed four-grille trials and excluded listeners, movers
  and special boundaries are evidence limits. Neither broaden the feature
  nor narrow official support to those fixtures by inference.

**Independent source finding.** Even a fully paid queue cannot by itself
enable a connection edit. RegisterDuctNode and DeregisterDuctNode set
ductTopologyDirty. The [recovery tick](../../../../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L850)
rejects that flag unconditionally before trying dispatch. The ordinary
[rebuild](../../../../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.Ducts.cs#L246)
uses TransferDuctState or clears an empty graph. The verified migration in
[BoundedSplit](../../../../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.BoundedSplit.cs)
publishes a fixture-specific graph. [265](265-b10-split-delivery.md) carried
about two units due at each edit. Removing the dirty check would expose
the wrong transfer path. The smallest independent next check is a settled
single-node split/rejoin with surviving equipment, staged identity and
exclusive debt transfer, outside fixture dispatch. Prove that boundary
before investing in arbitrary historical graph replay.

### Saves and caller effects

**Keep** the pre-grid join of already dispatched work. [326](326-b10-save-order.md)
reproduced a saved packed value of 250 instead of 251, both with .5 still
owed. AO's component runs too late to repair that. Legacy
[duct serialization](../../../../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.Ducts.cs)
stores cell scalars and grille flows. It cannot reconstruct a consumed
source, an already debited give or the prior mask from the current door.

Keep optional MapComponent.ExposeData state for committed fields, original
debts, accepted pending inputs, partial amounts and minimum clock and edit
continuity. Preserve old saves with absent tags and reject invalid ownership
before install. [345](345-b10-live-vent-reload.md) had a live open vent but
five sealed closed inputs. [336](336-b10-projection-inputs.md) found that
omitting two already produced wall and heat terms erased +10.02 and −8.77 Pa
equivalents in a constructed case. Retaining them cost 28 bytes. A .388 Pa
change for a *future* offer from a rebuilt mean did not lose an impulse.
Do not pursue bitwise restart of caches or every subsequent trajectory.
Safe mod removal and downgrade remain unverified.

[335](335-b10-pending-inputs.md) had 500,376 environment bytes and 688,433
interval characters in one detached example. Finishing 7–12 pending steps
would consume .42–.95 s of previously measured worker spans and 111–191 MB
of allocation in the examples, before serialization. These are estimates,
not measured save latency or peak memory. A forced save-time drain still
leaves the last wall exchange pending and needs new ordering rules. Avoid it.

**Proposed simplification, owner decision 3.** Reuse the installed RW1.7
1.7.5028 rev893 stock transaction. Rechecked SafeSaver.Save and DoSave,
ScribeSaver.FinalizeSaving, Scribe_Deep.Look, Map.ExposeComponents,
GameDataSaveLoader.SaveGame, Dialog_SaveFileList_Save, Autosaver,
MainMenuDrawer, LongEventHandler and NamePlayerFactionDialogUtility against
[228](228-b10-delivery-save.md), [341](341-b10-stock-publication.md) and
[342](342-b10-save-callers.md). Separate failure of an AO write from general
file recovery. The following describes a target, not the running DLL.

| Intervention | Recommendation and trade-off |
| --- | --- |
| Separate path, copy, hash and replacement | Return the unmodified path and backup choice to SafeSaver. Avoid competing file ownership and backup semantics with other save mods. Stock clears prior .old/.new before writing and rolls back a failed second move on a best-effort basis. This cannot promise 341's previous-backup behavior. Keep the existing writer pending a deliberate choice and fault checks. |
| Independent file verification | A component receipt alone misses a separately swallowed GasGrid exception. Retain the paired AO and actual packed-grid check **before** stock rotation initially. One candidate location is after the stream closes inside DoSave's try. A finalized-target check is too late. A stock-writer-only alternative uses paired serializer receipts and immutable state, with full XML decode in tests. It cannot detect successful writes of wrong bytes or placement. Require equivalent protection before replacing the existing check. Avoid general save repair. |
| Manual UI | Prefer the stock dialog, filename, knowledge save and close. SavedAs appears on enqueue. Keep clear failure feedback even on AO preflight refusal. If stock feedback would wrongly imply success on failure, defer only that notification. A full replacement conflicts with other UI patches. |
| Autosave | Return timer, retry cadence and filename rotation to stock. A failed attempt then waits for the next configured interval. Remove private counter access and custom retry only if that longer gap is accepted. No reset of AO work on failure. |
| Save and quit | SaveGame catches stock exceptions. Require a fresh successful writer result for this invocation and propagate failure before returning. The synchronous long event then skips map clearing, scene loading and shutdown scheduling. No direct exit replacement needed for that ordering. Verify stale queued game/owner rejection before removing the current queue guard. |
| Permadeath faction rename | Keep a narrow old-name and alias guard. The stock action changes name before saving and can delete the old file afterwards. Restore the name on refusal and prevent deletion. Avoid intercepting unrelated long events. |

Wrong owner, duplicate/missing map, mismatched gas and AO data, changed
payload, initial write failure, failed overwrite, same-tick stale success
and destructive continuation remain negative tests. UI, actual quit,
rename, ordinary multi-map operation and other mods are unqualified.
No new file protocol or general repair of Vanilla failures is warranted.

### Gas, resets and numerical guards

- **Keep 0097/0098.** Legacy can lose spin and outstanding balances
  on reorder. A cell alone can alias two layers ([226](226-b10-boundary-batching.md)).
  Preserve verified survivors and original cell by map and gas species.
  Real [removal](288-b10-retired-grille.md) left 5.505 due and
  [replacement](297-b10-replacement-owner.md) left 3.505. Five and
  three whole units respectively were paid once after making space.
  Retire an unused take request with its old device. Start genuinely
  new hardware and space with approved Legacy initialization. Keep reset
  accounting in tests. Reconstructing air removed by a door or turning
  a concentration proxy into actual mass is outside B.
- **Simplify the precision objective.** A quantized receiver need only
  accept its representable increase. Keep the rest in the sparse balance.
  .5 + .75 can pay one. A fresh managed value at or below .001 can vanish
  on save ([228](228-b10-delivery-save.md), [342](342-b10-save-callers.md)).
  Neither number is a disposal threshold. No demand for immediate payment
  into a full cell, exact real arithmetic or global zero drift. Recurring
  bias, duplication, unbounded growth or a lost debit is material. Keep
  the [drain journal](290-b10-drain-journal.md). A fault after debit left
  an empty queue, while raw journal values cost about 1.7 kB on that
  example. General scalar diffusion and quantization belong in D09.
- **Keep numerical safety.** The [original shift](../05-playability-review.md#why-correcting-the-flow-record-alone-is-unsafe)
  produced stored-pressure replay −160.665 vs +17.552 Q recorded.
  [213](213-b10-integrated-scope.md) found roughly 284 Pa difference in
  an unrelated room despite close duct flows. Keep coupled correction,
  valid aggregates, exact current operator and epoch through actual
  stored pressure, Record, FinishStep, queue and synchronization. Keep
  nonfinite, material energy/residual, intermediate and final guards,
  independent reference and per-cell/region checks. Reject before
  mutation. Never retry a partially changed cycle. Distinguish safe
  no-op, local restoration, containment and actual whole-cycle recovery.
- **Simplify failure handling within approved limits.** Earlier Immediate
  [201](201-b10-completed-mist.md) and [214](214-b10-powered-transitions.md)
  stopped on real uphill proposals of one and two float spacings.
  [215](215-b10-powered-store.md) discarded 17 complete proposals under
  existing floor and flow checks. All 18 references and 480 flow joins
  passed in that bounded powered comparison. Keep the certified prior
  state where explicitly allowed. No general epsilon increase or automatic
  extension to [Interior](../../../../1.6/Source/AtmosphereOverhaul/Simulation/GuardedPortBlock.Interior.cs).
  A rejected 23.504 Q raw start in [259](259-b10-bounded-r02.md) remains
  rejected for ordinary entry despite a successful pinned detached replay.
- **Separate diagnostics from play.** Keep the applicable references and
  original fixture screens. A decaying reversal, a failed observer streak
  or a diagnostic 500 Pa flag is not by itself a runtime abort. Keep
  [193](193-b10-immediate-r08-energy.md) FAIL and its distinct energy HOLD,
  [264](264-b10-bounded-fanlong.md) 16.854959 °C FAIL and the later
  [330](330-b10-normal-service.md) 17.1515 °C observation separately.
  Apply the [approved dispositions](../03-decisions-and-backlog.md#physical-screen-dispositions)
  to R01, R10, FanLong and Jet only where authorized. No credit for a
  fresh unexplained transient, damage, unresolved selected amount or
  safety failure. A partial scan experiment in 264 saved a paired median
  .40 ms. Removing guards has no demonstrated path to solving overload.

## Whole-project choice

| Path from here | Player trade-off | Remaining cost and recommendation |
| --- | --- | --- |
| Revert to a busy-slot Legacy clock with just a solver repair | Potentially earlier response, repeated silent time gaps and changed source exposure. Old speed and extra loss are both possible. | Smaller scheduling surface, substantial requalification of sources, edits and saves. Do not switch on present evidence. |
| Keep bounded fixed-six recovery, simplify persistence and distinguish background samples from accepted work | Preserves demonstrated Normal coverage and actual payments. Historical lag and preflight limitations still need ordinary-use checks. | **Preferred.** Reuse the proven path where it pays for itself. Prioritize routine edits, save availability and response over more replay fidelity. A second permanent clock or writer adds integration paths. |
| Expand exact replay to deep overload, all producers, edit sequences and cache states | Potentially closer trajectories, potentially older visible reactions and larger saves. | Highest maintenance and requalification cost. No demonstrated player benefit commensurate with new infrastructure. Reject further investment under 0244. |

Costs are relative engineering judgements. 338 measured about 15.9 MB
allocated per worker, not retained queue memory. No measured FPS or
save-time gain from removing history can be inferred. The coupled solver,
ownership, edit boundaries and negative tests also protect later designs.
Deep fixed-period storage and scheduling are most exposed to rework.

**Carry forward without changing policy.** Reuse applicable A/C and B
controls including [233](233-b10-local-comparison.md), [263](263-b10-bounded-r01.md),
[268](268-b10-bounded-r14.md), [270](270-b10-special-preflight.md) and
[274](274-b10-epoch-transport.md). Keep inactive, nonport, no-coarse,
late failure and real within-solve change coverage. Special-boundary
rejection is not positive support. B still needs credible ordinary edits
including connection changes, overload data protection, affected save
and cold paths, independent selected source and accepted species amounts,
and the two layouts on one identified candidate. Use existing controls
before any new run. Test an alternative only if it could remove a concrete
blocker at lower lifetime cost. Keep instrumentation out of play.

**Transfer.** D owns physical validity, redistribution, wider mass and
thermal accounting, remaining attributed model questions and consolidated
regression. Phase 4 owns sustained throughput, accelerated play and
architecture comparisons including bounded variable steps. A raw 12-tick
start failed in [220](220-b10-full-map-capacity.md). [322](322-b10-sealed-gap.md)
measured different small signed volumes (.000101235 vs .000169882) for
6+6 vs 12. This defeats exact equivalence, without establishing meaningful
player harm. No early adoption. Production default, release and support
policy remain separate decisions.
