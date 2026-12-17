# B10-0254 — recovery state at a stock save boundary

## Map preview

[326](326-b10-save-order.md) demonstrated an accepted gas unit missed
when collecting inside component serialization. [337](337-b10-pending-resume.md)
proved R2 on the isolated terminal writer, only at a nonempty queue
and on the exact completion tick. [338](338-b10-stopped-recovery.md)
shows a different ordinary state, a paid interval followed by two
open ticks. Declining saves in this state would reject normal play.

Under 0191 and 0244 reuse the three optional fields, actual tick,
existing compact raw tail and original-cell ledger. The new preview
uses the observed boundary directly, leaving the terminal anchor,
pending inputs and live graph credits unchanged. The adapter checks
a settled graph, receiver identity, map time and the real worker
receipt. No extra solve, longer queue or new format. This boundary
remains necessary if Phase 4 changes step selection.

Linked Sources with installed RW1.7 Scribe matched the 0251 archive
and the new preview against the old two-cut bytes with the fixture
anchor unset. An empty queue through 612 with completion at 613
was saved at 613 and 617. Reload restored .03125 heat and 1.5
original-port give credit and re-encoded identical bytes. Tick 618
without the next complete interval refused. Default and opt-in
Release builds passed. No Native launch. Stock publication and
ordinary initialization remain unverified.

## Caller requirements

On installed 1.7.5028 rev893, GameDataSaveLoader.SaveGame catches
errors and sets lastSaveTick after SafeSaver returns. Check the
stage before returning to that assignment and propagate missing
publication outside the void caller. Manual feedback and the
autosave timer run at queue time. Permadeath menu and OS exit can
discard the map or schedule shutdown after the call. Preserve
[279](279-b10-queued-save.md)'s requirement for a verified result
before success effects. No actual quit or user data operations.
