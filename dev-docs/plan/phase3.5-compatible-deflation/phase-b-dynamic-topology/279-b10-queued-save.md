# B10-0167 — queued checkpoint result

## Delegated decision and budget

[277](277-b10-save-publication.md) established staged success before
the final move. Independent review of RW1.7 confirmed the caller risks
in [228](228-b10-delivery-save.md). Manual feedback and the automatic
timer advance at queue time. Quit to menu also queues a scene and
disposes maps. Quit to OS schedules shutdown after a void save.
An isolated save prefix alone cannot guard these effects.

Queue only the synchronous action, with the original paused owner
checked before queueing, on dispatch and after final publication.
Require the staged writer's consumed receipt, move without overwrite,
hash the destination and complete auxiliary receipts before releasing
one caller result. Keep failures terminal. A late failure can leave
committed bytes without the success signal. No real user continuation,
scene operation, UI, timer reset, permadeath, deletion or shutdown.

Transfer/run.py with installed Scribe and the original B v4 input
passed 277 and four counter-only caller routes. Each route covered
success, preflight failure, post-queue owner loss, skipped writer,
unconsumed stage, publication exception, final owner loss, inline
dispatch and a retained action after enqueue failure. Replays and
reuse rejected. The two-map SafeSaver failures remain separate.
Opt-in Release 0 errors / 5 warnings. Python 1195 with two skips.

Under 0099 test the real action queue and the changed worker with
one isolated RW1.7 1.7.5028 rev893 Release build. Use [272](272-b10-partial-checkpoint.md)
R07Bridge and its pinned fixture, inputs and conditions. Normal,
.2 s, six-tick target, 200/200 Pa, zero warmup, 24 sweeps in seven
windows. At most two serial clients, 1–2 min each from 272/277,
180 s timeout per client and existing 15 s paused worker watchdog.

1. Capture after the 40th launch plus one tick with a live worker.
   The sole queued continuation publishes the test receipt. Require
   40 synchronizations, exact paid and pending gas, history and
   partial inputs. Check final SHA256 and absence of a staged file.
2. On success only, reload those bytes and require one untraced step
   with the restored five-tick remainder, original receiver payment,
   accepted input and no duplicate. The queued file and scoped worker
   lack this join in earlier evidence.

Stop on identity, owner, queue, clock, guard, receipt, publication
or safety discrepancy. No unchanged retry. No user save policy.

## Result

Both clients spent on 9a43fd5, MVID 211d78a6-e90d-45e4-9cfa-36efc64173db,
SHA256 64B0AFB9774CF17CCAAD88D392FF356D0137A464E325AD64E675219E1C44F035.

- 20261214_052649_253_67a99940c99f47fdb4950c64f980a5bb. The queued action
  published at paused tick 385 after launch 384. The final SHA256
  B41AECCCC6D4C16EAC6E9A1A6E497D0F6089B4462E4C32E5B96B5C8725877FA7
  matched the receipt and no stage remained. R07 40/40, six selected
  references within .002505 Pa and .00001398 Q. 384 source ticks for
  240 represented, 24 missed slots. Delivery audit passed with 11
  debits and four accepted credits. The full original receiver still
  owned 5.505343350201351. Retain the separate tracer diagnostics.
- 20261214_052822_184_a4cc040b498b4a64904522aafa991807. Same 42 nodes,
  fan spin .9816843622 and 3311 history bytes. Test withdrawal of five
  made room for exactly five units at 2355, .5053433502013513 still
  owed, repeat zero. The partial audit found heat .125 → .28125 and
  moisture .03125 → .109375 across the five remaining ticks. Worker
  heat .27742389 includes subsequent sources. One observer-free
  OpenFan update, spin .9834273256 and no pending step. Launch 390,
  sync 415, 19 ticks beyond the next six-tick deadline.

The queue result covers one successful isolated action. Failed effects
were simulated. Real stock manual feedback, automatic rescheduling,
permadeath, exit and disposal remain unqualified. No cadence credit,
multi-map gameplay, recovery, activation or policy adoption.
