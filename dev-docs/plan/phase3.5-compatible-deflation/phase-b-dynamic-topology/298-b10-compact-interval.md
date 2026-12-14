# B10-0193 — compact partial inputs on the isolated checkpoint

Under [0191](../03-decisions-and-backlog.md#b10-0191-owner-clarification--2026-12-14)
test whether [272](272-b10-partial-checkpoint.md) needs three dense
arrays. Accepted heat and moisture cannot be inferred from committed
state or the source registry. Keep ordered rate cursors and exact mask
identity, including cells without pending work. Do not infer ordinary
save compatibility, removal safety or timing continuity.

AOS2 uses one bit per exact +0/+1 mask cell and an ascending list of
(cell, heat bits, moisture bits) for pairs with any nonzero bit, including
negative zero. Preserve AOS1 for other masks or when smaller or equal.
Verify size, digest, ownership, registry order, target and payload before
publishing staged values. Re-encode using the loaded format for the
isolated byte witness. Only the existing isolated B10 partial checkpoint
requests compact captures. No new ordinary Scribe fields or dependencies.

From b5826df with the codec, linked tests and inspector here, run
Tests/ElapsedTime/Sources/run.py. Both formats matched continuous
execution through two drains for offsets 1–5. Tested rejected payloads,
noncanonical order, nonfinite data, owners, cursor, mask, signed zero
and dense fallback. The 250² case shrank from 750,113 to 7,942 bytes
before Base64. Replaying the archived 272 interval in the detached
codec reproduced dense bytes and recovered the same input from compact.
Seven Python tests passed. The updated audit_b10_partial.py also passed
[286](286-b10-restored-owners.md)'s original capture and restore with
--idle-payment. Managed proofs do not establish an actual compact load.
Keep [0098](../03-decisions-and-backlog.md#prior-owner-decisions) separate.
