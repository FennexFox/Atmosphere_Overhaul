# B10-0164 — require AO map receipts before checkpoint publication

[228](228-b10-delivery-save.md) exercised a detached model. A successful
[272](272-b10-partial-checkpoint.md) save alone does not show that a
caught deep component failure prevents finalization. Under 0099 keep
all changes inside the isolated save prototype. No UI, shutdown,
permadeath, new payload or user saves.

## Protocol

Require exclusive paused ownership and the original debt, history and
partial-window snapshots. Bind each synchronous attempt by owner object,
map ID, path and thread. Wrap the actual SafeSaver action. Check the
same snapshot at entry and after deep serialization. Require each map
completion exactly once inside the action before returning control to
FinalizeSaving. Close the attempt even if the action never ran.
A successful SafeSaver return and inactive serializer still require
staged byte verification. Read the three payloads back and check
uniqueness, hash the XML and move the staged file into the new path
without overwriting. Publish the checkpoint receipt last.

First run the linked RW1.7 Scribe/SafeSaver suite from 228. Require
the original two distinct map ledgers, failure controls, wrong owner,
stale delegate and wrong path tests. No real user continuation.

Then one disposable RW1.7 1.7.5028 rev893 client. The ref path,
wrapped action and return interception cannot be tested by the
archived capture. Repeat only 272 step 1 on the pinned copy of B v4.
Normal .2 s with six-tick target, no warmup, 40 × 24 sweeps in seven
windows. 1–2 minutes based on 272, 180 s timeout, 15 s worker
watchdog. Stop on missing live cut, source/clock or queue discrepancy,
lost owner, link, guard or reference failure, unexpected output or
receipt mismatch. Run the R07 powered, delivery, history and partial
capture audits. No unchanged repeat, restore or actual exit test.
