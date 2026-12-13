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

## Result and limits

Both launches spent. Release 5a4ec01, MVID 185a42fa-ba68-497c-bb23-50e17b06311f,
SHA256 53CAF8D925469688F31E615DCFEAE2DC3627E2613EFE0CD2DEEF1CD27D701347.
Use audit_b10_partial.py with the following roots in order.

- 20261214_042734_608_2b4f90c3876341c3b5112934896ed7fd
- 20261214_042851_588_0dafe3d899884bc2ae293a116cc1bbfb

All 40 cycles completed. Six selected reference checks, maxima
.002505 Pa and .00001398 Q, 160 joins, 12 packed smoke units taken
and seven given. Source/represented 402/240, 27 missed slots.
The live-worker guard and single collection passed at launch 402,
pause 403. The save SHA256 was
51B4F58A6100E6755B0F7E7D042C5B0939A1DE35805908A8B820E8AC8281BE8C.
42 nodes and four ports in 3,311 history bytes. The 750,113-byte
input payload includes the full mask and incoming arrays. Source 1,
owner 42658, cell 2346 and cursor 403 matched after Scribe reload.

At 403 free five packed units at 2355, pay four once and zero on
recheck. Remaining give .5049568431. The later packed change 254 to
150 precedes local drain. No packed credit on that drain. The untraced
OpenFan worker launched at 408, .2 s and 24 sweeps, synchronized at
415 with empty queue. Timing remains late beyond the checked interval.
The empty pending pair became .125/.03125 at drain and .28125/.109375
after five ticks of continuous input. Worker values .2774238884/.109375
include other forcing. No isolated heat attribution.

Independent receipt review agrees. This is a controlled single-map
cut with an injected source and ledger intervention. No uninterrupted
Native trajectory equivalence or general persistence claim. Linked
five-offset controls, default and opt-in Release, 27 focused tests
and 1,174 discovery tests (two skipped) passed.
