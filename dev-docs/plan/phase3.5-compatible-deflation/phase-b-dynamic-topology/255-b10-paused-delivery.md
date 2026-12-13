# B10-0125 — paused payment across a real load

## Decision and budget under 0099

[246](246-b10-original-cell-payment.md) freed capacity without a load.
The normal map stream has no field for an original-cell delivery after
graph retirement. Detached Scribe cannot prove that the same obligation
survives a real game save, load and packed write. Limit the new field
to this disposable prototype, gated by both bounded and interval flags
and verified explicit replay. Ordinary saves and policy stay unchanged.

RW1.7 1.7.5028 rev893, same isolated DLL in two fresh clients, at most
one launch each, 1–2 minutes each from 246/254, timeout 180 s each.

1. Pinned B v4, no floor, 200 Pa, ordinary Normal, 0 warmup, 40 six-tick
   targets × 24 exterior pairs with seven correction windows. Use
   R07Bridge with fan 100%, outside grille 0:1,10:0,30:1, other edits
   off, plus `-B10SaveDelivery`. Require the original legacy load with
   absent field, full receipt chain and reference comparisons. Collect
   only after the final drain. Save paused. Read the committed XML and
   hash, compare all map debts and prove the saturated receiver.
2. Only after capture verification, `-B10RestoreDelivery -CheckpointRun
   <capture>`. Fresh explicit copy, paused at the identical tick, zero
   ticks, zero cycles and sweeps. No fixture initialization. Verify
   identity, loaded payload and packed value before a controlled removal
   of five units at cell 2355, payment and duplicate attempt. Cycle 40
   on the release receipt identifies the original producer.

Stop on first discrepancy, quarantine or timeout. This does not test
saving during work, resuming gameplay, preserving all graph state, exit
rollback or arbitrary saves. No clock or save adoption.

## Result

Both launches spent on d0bd851, MVID 84647fcd-a2e4-4c7a-b825-5e2c3a37fb26,
DLL SHA-256 5360FDAA1201E89FCC5FAB5BAE487E8D938CA69FBBBBE348DA8DB07F9DC2A4CD.
Default and isolated builds passed. Transfer passed with real Scribe,
legacy B v4, payment, migration, fault and precommit controls. Independent
review led to a terminal tick fence, restore failure latch, pre-save veto
except for the one writer and a separate payment audit before client close.

- Capture `20261214_020146_629_d89e1a55d5924776b749ac183afc347a`.
  40 synchronized drains and 160 port rows, 11 accepted debits and
  four credits by quantity. All six R07 selected references and projected
  screens passed. Tracer physical screen diagnostic only. 24 missed slots
  including export costs. Saved at tick 388, SHA-256
  2A4E4C1A0ADB212524BA2AC310879442360363EABA7A9B9387273982B6337EB5.
- Restore `20261214_020255_425_cce6c131c4924134b78d47bfa451e8c5`.
  Same bytes, map, tick and four debts. At 2355, 5.5049568427339155
  units owed. Packed 255 → 250 (test withdrawal) → 255 → 255. Paid
  five then zero. Fraction .5049568427339155 retained in memory.
  No new simulation step. A missing graph counts as zero graph gives.
  No claim about future graph rebuild, continued play, a second save,
  retaining fan spin or take requests, or generalized exit safety.

Recheck `inspect_b10_immediate_powered.py CAPTURE R07 --bounded` and
`audit_b10_bounded_delivery.py CAPTURE --restore RESTORE`. In-memory
changes to producer debt, restored packed receipt and copied bytes were
each refused. Both disposable clients closed. No actual adoption.
