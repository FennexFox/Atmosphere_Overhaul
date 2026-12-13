# B10-0154 — ordinary partial checkpoint

## Isolated experiment under 0099

The settled history in [262](262-b10-first-restored-step.md) did not
retain an input accepted during an unfinished interval. Combine
[257](257-b10-paused-collection.md)'s producer-free collection with
[271](271-b10-partial-inputs.md)'s source checks. Limit to the
authenticated B v4 R07Bridge. The clock, serialization and source
injections are test-only. No release, ordinary save, exit or global
timing policy. Keep the original pressure precision.

At most two serial RW1.7 1.7.5028 rev893 clients on one isolated
Release build, Normal, six-tick target, .2 s, 24 pairs and seven
windows per solve. Estimate 1–2 minutes each from 262 and 269,
timeout 180 s each, 15 s paused worker watchdog. No unchanged repeat.

1. One R07Bridge capture, same pinned B v4 and flags as 262 with
   -B10PartialDelivery. 200/200 Pa, fan 100%, outside closed at 10
   and reopened at 30. Zero warmup, 40 synchronized solves. Pause
   at launch 40 plus one while the worker is live. Settle the
   pinned tasks, collect once, and retain the actual elapsed history.
   Before the checkpoint accept .125 temperature and .03125 moisture
   at 2346 plus a continuous source there at .03125 and .015625 per
   tick. Require the regenerated payload to match the captured inputs
   across saving. Verify all 262 delivery, powered and history gates
   and the partial input receipt before loading.
2. Only on success, one -B10RestoreDelivery -B10ResumeDelivery
   -B10PartialDelivery with those exact bytes. Preserve the 262
   payment intervention, original-cell ledger and same-hardware joins.
   Require the restored source owner and mask, one restore, and one
   untraced OpenFan step launched exactly six ticks after the prior
   launch. Check the one-shot drain, five ticks of continuous input,
   worker inputs, synchronized transport and terminal ledger.

Stop on a missing live cut, altered clock, identity, unsupported
input, unmatched queue, task, guard, numerical screen, malformed
receipt, missed intervening deadline or client failure. No claim
of earlier cadence, global quiescence, cross-map save or recovery.
