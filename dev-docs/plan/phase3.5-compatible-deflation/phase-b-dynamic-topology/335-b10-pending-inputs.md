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
