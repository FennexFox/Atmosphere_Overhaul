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
