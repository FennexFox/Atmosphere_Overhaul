# B10-0255 — stock publication and cold installation

[340](340-b10-stock-recovery.md) can describe a settled save but
[337](337-b10-pending-resume.md) used a private writer and installer.
That cannot establish that Harmony reaches the real writer, that
the saved grid agrees with the recovery owner, or that the stock
load callback installs before the next tick. Reuse R2 and the
existing v5 scenario. Both file safety and original-cell delivery
remain necessary if Phase 4 changes interval selection. No new
fields or extended overload buffer.

The opt-in wrapper collects only pre-existing work during a paused
save, before vanilla serializes the grid. Require one receipt per map,
match the recovery grids and paired payloads, verify actual XML, then
move the sibling stage over the destination. For a requested backup
first copy the current file to a temporary sibling and rename it to
.old. A failed final rename can leave .old refreshed to the still
active bytes. No guarantee against power loss. SaveGame must throw
on missing publication despite its internal catch. The cold callback
restores before the next tick. The test can only observe that install.

Default, interval, opt-in and amount Release builds passed. Linked
Transfer used installed Scribe and SafeSaver, queued and synchronous
paths, two map roles, corrupt stage and stale owners, initial write,
overwrite, locked backup and locked active destination. Linked Sources
covered inferred endpoint and restored the archived paused and pending
saves. Admission, 32 managed groups and 1,289 Python tests (two skipped)
passed. Stock manual feedback, timer, actual exit, tiny managed gas
payments, mixed live workers and unrestricted player edits remain open.

## Bound under 0099 and 0244

At most two serial disposable 0104 RW1.7 Release launches, one
unheld opt-in DLL. Normal v5 200/200 Pa, six ticks, .2 s, 24 pairs,
seven windows and six refreshes. As in 337 estimate 1–2 minutes
each, timeout 240 s each. No performance credit or gameplay wait.

1. PendingCheckpoint + SaveCoast, 150 nominal cycles, fan 0/100/0
   at slots 0/8/40 and insideA open/closed/open at 0/16/32. Stop
   at first post-producer paid opportunity with mixed commands and
   actual additive cells from tick 54, at most 12 completions and
   180 ticks. Require real stock publication and exact grid,
   input, history, map and hash receipts.
2. Only on verified capture, RestoreCoast + PendingCheckpoint.
   Require the same file and build, cold owner installed before
   service, ordered saved cuts plus one new cut, elapsed commands,
   source identities and four actual port joins per completion.
   Stop by 25 completions or 360 further ticks. Stop either process
   on error, ownership drift, wrong work or missing evidence.
   No actual user saves or quit actions.
