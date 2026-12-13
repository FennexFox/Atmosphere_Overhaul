# B10-0175 — elapsed rates and paused graph payment

## Decision and budget

Extend [285](285-b10-settled-inputs.md) through rate application.
An elapsed nonzero rate requires the same live target and owner before
a one-shot is consumed. Preserve legitimate moves with explicit old
interval flushes. Ground-only contributions do not require air. Hold
the source registry lock through application, with the incoming lock
nested across both drains. Match CommitDetection's early out at bounded
admission and after callbacks. An initially inactive patch could otherwise
acquire ownership after selection. No changes to actual patch schedules.

Sources linked targets, owner, drains and rates. At tick 2 flush to
the old cell then move, reject a blocked second cell without advancing
the cursor and verify both cells on reopening at 6. MapAdmission linked
the temporal preflight, including an inactive patch eligible to start,
callback drift and disabled detection. Transfer with Scribe, Support,
31 runtime groups, both duct preparations and both Release builds passed.
Python discovery 1,200 with two skips.

Under 0099, [279](279-b10-queued-save.md) cannot prove the new source
cut or graph service. Capture identity requires the same revision and
assembly as restore. Use [272](272-b10-partial-checkpoint.md)'s exact
two serial isolated clients on one RW1.7 rev893 DLL. Normal, 200/200
Pa, six-tick target, .2 s, 24 pairs and seven windows. Expect 1–2 min
each, timeout 180 s and existing 15 s paused watchdog.

1. R07Bridge 40 cycles, zero warmup. Require launch 40 plus one
   paused checkpoint, full delivery and history receipts, six numerical
   checks, original owner, rate and accepted queued inputs.
2. Only then reload once. While paused and before the first step
   hand the original balances to the exact surviving graph. Test
   saturated, freed by five and repeated payment through the settled
   collector's method without advection. Recollect after each.
   Require the same packed words, readback and ledger arithmetic,
   unchanged history, no queue or worker, five elapsed source ticks,
   then one untraced OpenFan step with verified order and collection.

Stop at any guard, clock, identity, evidence or payment failure.
No permission for a new fixture, clock adoption, actual save change
or production activation.
