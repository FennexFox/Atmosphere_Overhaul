# B10-0256 — save with work outstanding and clear after cold load

[341](341-b10-stock-publication.md) stopped by design with 16 new
whole intervals waiting. It never exercised an outstanding dispatch
in the save collector. Replaying [338](338-b10-stopped-recovery.md)
v5 per-cut durations from that point estimates first clearance near
359 and peak about 17 including active work. Cold compilation and
actual service can differ. No need yet for more than 24 slots, a
different format or any change to time policy. Both active worker
settlement and chronological recovery survive a future step change.

## Budget before Native under 0099 and 0244

One serial capture and, only on exact publication, one same-DLL
restore. Isolated RW1.7 0104 Release, Normal v5 200/200 Pa, six ticks,
.2 s, 24 pairs, seven windows, six refreshes. Fan 0/100/0 at slots
0/8/40, insideA open/closed/open at 0/16/32. Estimate 1–2 minutes
per process from 338 and 341. Timeout 240 s each. No startup
performance credit or imposed gameplay wait.

1. Pause for an actual save from tick 55 on an outstanding worker
   with mixed commands and real cells behind the head. Ceiling 180
   ticks and 12 completions. The stock caller must collect that exact
   batch and publish matching grid and R2 without a new solve. Verify
   the entire staged file again against post-save owners.
2. Require the actual cold install and all ends through 900 including
   saved and new work, at most 150 total completions over the pair.
   Absolute clock guard 960. Check four ports and accepted batch per
   receipt, full elapsed schedules, no missed cut, actual clearance
   and subsequent cadence. Distinguish post-drain observation from
   a later same-tick source cut. Stop on any missing or invalid
   receipt, refusal, drift, overflow or budget. No ordinary exit or
   general workload claim.
