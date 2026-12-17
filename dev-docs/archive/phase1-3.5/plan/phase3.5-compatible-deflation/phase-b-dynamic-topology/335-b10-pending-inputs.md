# B10-0248 — preserve pending inputs when saving

## Smaller alternatives under 0191, 0237 and 0244

Capture after the active batch's verified original-cell receipt
and before the vanilla grid write per [326](326-b10-save-order.md).
The live producer arrays alone no longer contain earlier accepted
offers. [329](329-b10-interval-offers.md) clears them and advances
rate cursors. The old partial field cannot reconstruct those cuts.
Finishing all queued physics at save entry adds work and would
require a new frozen-clock distribution and gas ordering policy.

For each named synchronization read waiting=n in b10-recovery.csv.
Sum workerEnd minus workerStart divided by frequency, worker bytes,
and 28 × cells + 12 × rates + 8 × points over the next n actual
receipts. Independent review and local recomputation agree.

| Record / tick | Cuts | Worker ms | Allocated bytes | Raw additive bytes |
| --- | ---: | ---: | ---: | ---: |
| 330 / 69 | 7 | 418.31 | 111345112 | 22288 |
| 331 / 135 | 12 | 951.19 | 190826592 | 97720 |
| 332 / 82 | 8 | 560.68 | 127768280 | 22456 |

These sums are not measured save latency. 332 included observers.
The payload estimates exclude metadata, environment, open tail,
encoding and save overhead. A pending canopy alone adds 250,000
bytes on these maps. A shared wall sample must retain its actual
HP-dependent values. No peak or capacity claim.

Test ordered records on linked sources first. Reuse the existing
binary primitives, original-cell ledger and open tail. Keep extra
simulation out of the save transaction. Preserve
realized rate values and point order even if the producer changes.
Keep clock bounds explicit. Prove refusal on malformed history,
changed identity, a claimed cut or mismatch. No stock activation,
new scheduling policy or large queue system. No Native budget.
Reassess against limited variable steps before any substantial
fixed-period infrastructure. 322 already disproves exact merging.

## Investment check

The 334 v5 queue at sync 69 held ends 30–66. Its following seven
workers totaled 468.37 ms, with 22,176 additive bytes. B v4 at sync
49 held ends 18–48, six workers totaling 583.27 ms and 1,260 additive
bytes. These are replay windows, not stock save measurements.

Even an illustrative perfectly admissible 12-tick coalescing policy
would still require at least four and three solves for those windows
before event boundaries. It cannot recover a discarded point, wall
sample, device command or rate. Earlier 4-B work would need to overcome
[322](322-b10-sealed-gap.md)'s actual transfer difference and the
cold guard, then recheck chronology. No demonstrated saving in the
required ownership work. Keep the current phase sequence. Limit this
experiment to lossless sections for the existing queue. No compression,
expanded capacity, cadence tuning or save schema adoption.

## Linked results at 91ae23c plus this change

The isolated R1 interval text binds the raw input section, open
window and sampled environment to the exact existing delivery and
history strings. It keeps the map, mask, generation, cut boundaries,
last launch, actual completion tick, fan and grille identities,
canopy age and wall conductances. Only a consecutive identical wall
object shares storage. Shape and digest checks include the inner
open-window anchor. A valid tail starting at 611 cannot follow
the cut through 612. Original inputs remain available on rejection.

Run Tests/ElapsedTime/Sources/run.py with the [323](323-b10-resume-series.md)
paused checkpoint as --paused-branch, both with and without --scribe
pointing to installed RW1.7. The isolated SafeSaver and LoadingVars
round trip used the existing three map tags. Two distinct queued
commands and wall tables, a canopy change, launch 603, receipt 608,
represented through 600, captured through 612 and save 613 survived.
Environment 500,376 bytes, interval 688,433 characters on 250 × 250.
A detached graph received balances 1.5, .125, .375 and .5 once.
A second return refused. This is ownership, not a gas payment.

The source driver initially refused a missing restored generation.
Keep that refusal. With generation restored, ends 606, 612 and 618
drained once for .28125 heat and 1.5 water. Separately the 906/912
case retained a removed rate producer, ordered points and the open
913 inputs through 918. Substituting decoded offers during the busy
[328](328-b10-normal-recovery.md) trial preserved all five bounded
results by bits. Tamper, stale clock, wrong device, changed mask,
invalid wall path, duplicate receipt and claimed work controls passed.
Both 1.7 Release builds passed with existing warnings, as did
MapAdmission, 32 runtime groups and Python discovery (1,285, two skips).

Independent review identified pending next-projection wall and heat
terms, the old trial's synthetic source and assumed one-tick tail,
and early oxygen binding as live integration dependencies. The old
frame Source column intentionally measures launch spacing in 334,
with represented ticks separate. Retain that distinction on resume.
This test manually joins detached owners. It does not execute the
restored environment in a live worker, publish a playable save or
prove atomic load, simulation equivalence or stock exit safety.
Keep the recovery save refusal outside verified isolation.
