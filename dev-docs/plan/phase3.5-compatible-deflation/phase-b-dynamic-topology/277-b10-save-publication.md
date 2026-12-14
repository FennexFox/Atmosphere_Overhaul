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

## Results and limits

The linked 228 tests passed with the installed Assembly-CSharp and the
old B v4 input. Two distinct map completions allowed first save and
overwrite. Missing, duplicate, wrong-object, stale, swallowed deep
failure and failed final check preserved active bytes and withheld
the synthetic continuation. Existing SafeSaver cleanup still removes a
prior backup. Wrong paths, early or repeated consumption and callbacks
retained across a skipped call were rejected. Independent review led
to explicit EndCall, same-attempt checks, serializer mode checks
and staging outside Saves.

One client spent. fd0713f, MVID e13827fd-bd6c-4396-adf5-1af67e573ab1,
assembly SHA256 4BCA05466596FA02BE645555FCF1238F941DEFA37F0B5760EAE4125E591CEE86,
root 20261214_051206_658_e76454fbc83a4af8bf1acc159d9b632f. Live worker
at 402, pause and checkpoint at 403, 40/40 and six references
(.002505 Pa, .00001398 Q maxima). Source/represented 402/240, 27
missed slots. All four capture audits passed. The new file hash
C4E5AAC27616EC1B76E4E9C1D4D18481E9BD7D61BE23563E06FA41345B6D5A71
matched the receipt. No staged file remained.

The partial input tag matched 272 exactly. The two launch histories
first differ at update 9 (132 vs 138). The duct history and ledger
differ. Here 160 port receipts reconcile 12 taken, six accepted,
5.999806096 still owed and .000193904 held at the key. The saturated
original receiver still owns 4.504956843. Keep 272's seven credits
and restored-step result separate. No replay of this new file.

Native evidence covers a successful single-map staged capture. Failure
and multiple owners used detached Scribe. This cannot certify unrelated
objects that swallow errors, UI feedback, exit, autosave scheduling,
real overwrite, disk fault recovery, or rollback of in-memory mutation.
No real continuation was invoked.
