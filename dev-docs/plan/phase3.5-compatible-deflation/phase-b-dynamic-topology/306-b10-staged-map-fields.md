# B10-0204 — bind staged checkpoint fields to each map

## Delegated decision under 0099 and 0191

[279](279-b10-queued-save.md) checks deep completion, then the isolated
writer looks for each expected tag anywhere in the file. A moved tag
can have the right value under the wrong component. Receipt counts
alone also cannot rule out swapped fields. Preserve the isolated
single-map restriction. No payload, loading, UI or default change.

Freeze expectations with map IDs and owner references before queuing.
Keep the real serializer checks. Stream the complete staged XML once
and require the exact RW1.7 savegame/game/maps/li envelope, unique
IDs and matching AO component fields. Verify optional interval absence.
An explicitly inactive detached map must still provide its AO owner
and no checkpoint values. Fail on extra or missing maps, attribute or
location mismatches and malformed XML. Hash that same open file.
Recheck the paused owner, paths and snapshot between consumption and
the move. Keep post-move hash and final checks before the success marker.
Late failure can still leave bytes without caller success.

## Verification

* Source-linked Transfer/run.py with --scribe on RW1.7.5028 rev893
  and --legacy-b on the B v4 fixture from [228](228-b10-delivery-save.md).
  Existing first/overwrite, swallowed component failures, ownership,
  queue, retained action, legacy and transport tests passed. All four
  simulated callers now reject owner loss between write and publication.
* In a disposable SafeSaver stage, serialize two distinct delivery
  ledgers at the same cell and a third map without checkpoint fields.
  Require the file digest and one publication and continuation. Supply
  all three callbacks even on missing, substituted, swapped, misplaced
  and unexpected data. Each fault withheld both effects. Test null,
  duplicate, nested and malformed inputs separately. This exercises
  actual Scribe with a manufactured envelope and synthetic histories.
  It does not run three game maps.
* Local ao204/archive.csproj reads only the archived stages from
  [279](279-b10-queued-save.md), [294](294-b10-branch-checkpoint-delivery.md)
  and [299](299-b10-packed-scratch.md). Verified saved SHA256, external
  delivery and history receipts, and interval SHA256 where present.
  Original large interval, absent interval and compact interval passed.
  RW1.7 default and opt-in Release built. Independent review found no
  blocking issue in the scoped parser. Retain the single-map live limit.

## 0205 — isolated publication check under 0099

The pre-move validation and frozen XML checks have not run through the
actual queued Harmony boundary. One isolated opt-in RW1.7 Normal client
as [299](299-b10-packed-scratch.md) arm 2 only. B v4 R07Bridge, 200/200 Pa,
six ticks, .2 s, no warmup advance, 40 cycles with 24 sweep pairs in
seven windows and six callbacks each. Full fan, close exterior after
10 and reopen after 30. Pause at last launch plus one tick with live
work. Expect 1–2 minutes from 0194, 180 s timeout, 15 s paused watchdog.
Check six independent references, 160 joins, debt, history, compact
partial interval, stage removal, destination digest and final receipt.
Stop on identity, work, safety, numerical or ownership failure. No
repeat or new reload as the payload and loader are unchanged.
