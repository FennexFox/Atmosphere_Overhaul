# B10-0116 — original-cell payment with no fresh output

## Decision under 0099

[244](244-b10-bounded-transport.md) reached saturation at cell 2355.
All three later credits there were enabled by the same drain taking gas
first. An unserved integer carry can outlive both the mixing operation
and the original grille. A stable graph alone cannot ensure payment.

The updated [228](228-b10-delivery-save.md) Transfer suite source-links
the same DuctDeliveries class as the isolated RW1.7 opt-in trial. It
reproduced both outcomes using the actual MoveDuctGas and packed accessors.
With no tracer and no take, 4.504956842734019 units stayed owed even at
density 250. With an active sister path the legacy loop delivered four
to the receiver with zero flow there. After explicit settled handoff to
the original map and species, without mixing, RW1.7 Scribe preserved the
debt, capacity allowed four once, and subsequent offers accumulated with
the remaining fraction until retirement. An independent sister balance
survived. The last offer was simulated. Preserve wrong-map, obstruction,
wrong-cell, stale queue, duplicate and readback failure controls.

## Isolated launch budget

One RW1.7 1.7.5028 rev893 isolated run on the pinned B v4 save with 240
flags. Same R07Bridge settings as 244 plus -B10DeliveryRelease.
Normal ordinary, zero warmup, 40 six-tick target cycles × 24 sweeps,
1–2 min based on 244, 180 s timeout. The missing evidence is an actual
packed grid write at an independently freed destination without another
queued step. Preserve all original joins through the final synchronization.

Only at completed cycle 40 with no outstanding work, transfer the gives
to the map, attempt payment at capacity, then explicitly withdraw five
units of BlindSmoke from the saturated original outside cell. Try to pay
twice with no new inputs, no step and no advancement. Require the original
debt, exact byte and sibling values, unique credit, retained fraction or
excess and empty graph ownership. Stop on any fixture, numerical, execution
or payment failure. No post-intervention solve. No live save, exit,
redistribution or storage policy. Default and opt-in builds passed,
RuntimeRegression ran 1,090 tests with two skips, and 244 re-audited
without a release receipt.

## Result

68c9aab, MVID 2603aac1-d20c-4820-bcb0-919c4c644a99, SHA-256
7C590D2AEF941AD18119426692092BA5B86C24D2983F8B02513B94DE2FCC2003,
run `20261214_010412_494_e8e47910250140b8b0a4de51781d2edb`. Both 244 inspectors passed.
All 40 drains and 160 port receipts joined. Six bounded references
passed. Tracer physical comparisons stay diagnostic. This trajectory
withdrew ten and credited two prior to the independent action. Neither
tally is an invariant across ordinary replay clocks.

At synchronization tick 355, cell 2355 had 6.504956843688443 owed.
The full bridge accepted zero. After the explicit five-unit withdrawal,
the grid read back 250 then 255 then 255. Five credited once with no
new gas step, 1.5049568436884426 still owed there. Other outstanding
gives were .6411791673, .2729475650 and .5809164240. Graph and queue
were empty of gives after collection. There were no nonzero sibling
bytes here. The source-linked replay exercised those separately.

This establishes a single settled payment. General servicing after every
drain or edit, durable owner state through actual saves, whole-cycle
recovery and continued play with an outstanding balance are still open.
