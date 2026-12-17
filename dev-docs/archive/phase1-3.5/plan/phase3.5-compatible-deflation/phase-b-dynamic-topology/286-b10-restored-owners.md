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

## Both clients spent

f78ed98, MVID 4cbc3c60-ccc5-4071-97ff-2f8005f0a9f7, SHA256
98B1FDC1DD70FB5E43D54AF0A67EAC3D33EF2B96568A7A9CABDE189B18A04225.
Use the 279 checks plus audit_b10_partial.py CAPTURE RESTORE --idle-payment.

- 20261214_060700_380_2be923bb690245c6abac82aa682ed14b. Capture tick 379,
  SHA256 A607738E66684BFEAAF240E10D2DDBF17A40235F504AA00B33218436A85074F6.
  40/40, 160 joins, six selected references within .002505 Pa and
  .00001398 Q. Eleven smoke units debited, four credited. 378 source
  vs 240 represented ticks and 23/63 missed slots.
- 20261214_060815_213_b2f8314371b74845a00bcca4402234bc. Same 42 nodes,
  3311 history bytes, spin .9816843622. Before step one, full cell
  2355 owed 5.505343350201354. After independent withdrawal to 250,
  graph service paid five once. No repeat, .505343350201354 retained.
  Restored one-shot .125/.03125 and five source ticks yielded
  .28125/.109375 before other forcing, .2774239/.109375 at worker.
  OpenFan, no observer, launch 384, sync 413, 23 ticks past the next
  deadline. No pending transfer.

The paused graph paid without any new step. No natural idle-frequency
claim. Retain clock, UI, real removal and ordinary save restrictions.
Independent review identified a later worker read of mutable target
wind after the registry lock is released.
