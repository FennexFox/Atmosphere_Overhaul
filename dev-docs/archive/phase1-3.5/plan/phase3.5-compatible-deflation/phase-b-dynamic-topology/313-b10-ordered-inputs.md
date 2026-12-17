# B10-0214 — preserve producer order behind a late update

## Bound and outcome

[312](312-b10-unheld-recovery.md) rules out replaying already sampled
wind edits against a different publication. Under 0099 test just
additive heat and moisture, two six-tick cuts behind one local worker,
a delayed gas receipt, then capacity exhaustion. Zero launches. Require
bitwise agreement with timely drains, no mutation of worker inputs and
no false collection, save or backdated coverage. Stop before live
scheduling on any unresolved producer, capacity or ownership issue.

**Detached order passes. Live scheduling remains on HOLD.** The
coordinator can reserve these terms in order with a stable mask.
It cannot recover a refused boundary after the next impulse merges
into incoming arrays. A larger finite FIFO does not resolve sustained
overload. Keep the prototype in Tests. The only shared code change
extracts the existing additive content check from PartialReady.
Pause, owner, interval and format requirements stay on the save path.

## Reproduce

Run python -B Tests/ElapsedTime/Sources/run.py. OrderedInputs.cs uses
a 55-cell detached map with actual registry update and unregister,
preflight, timely drain and additive application methods. Control
values are the worker inputs before clamping or physics. Keep impulses
in their accumulated form, then rates in registry order, after the
ambient field becomes available. The worker owns pending arrays.
At a synthetic ambient value of 1, two successive half-ULPs leave 1.
Grouping them before addition gives the next float. Adding half an
ULP then −1 gives zero. Reversing the two rates leaves half an ULP.

* Delay the tick-6 local work through 12 and 18. Move and change a
  rate at 8 and unregister at 14. Compare cursors, both pending maps
  and accumulated fields by bits. No duplicate publication. A changed
  mask blocks staging before writes. This cannot identify a transient
  close/reopen or prove surviving device identity.
* Reuse the Transfer queue fixture and actual BoundedDuctCycle checks.
  Hold the source owner through queue removal until the exact amount
  receipt completes. Check gas-only refusal separately with a clean
  source boundary, including a paused compact save at offset one.
  The receiver simulates amount installation. Species acceptance is
  a separate [285](285-b10-settled-inputs.md) obligation.
* The first trial could reserve two finite products whose sum overflowed,
  leaving an undeliverable cut. Preserve the negative. In the detached
  trial require each absolute term plus the largest finite float to
  round to a finite float before reserving. Monotonic addition then
  preserves finiteness for any finite base by induction. Check both
  signs at the overflow tie and one float below. This conservative
  experimental restriction cannot silently narrow admission.
* At capacity the tick-24 pair (2,3) and cursors survive refusal.
  After (5,7) at 25 the combined pair (7,10) cannot be assigned to 24.
  Freeing a slot did not authorize a backdated cut.

Independent review exposed gas assertions masked by a busy worker and
the need for a same-cell order control. Both now have separate cases.
Release RW1.7 default and opt-in passed with 6/5 warnings. Transfer
with RW1.7 Scribe and the pinned B v4 save passed separately, including
the original-cell payments and staged multi-owner checks. All seven
test_b10_partial cases passed.

This deterministic interleaving does not test thread contention or
measure B v4/v5 cost. PrepareTemperatureSources reads prior fields,
updates settings and prepares movers under engineLock. StepPreparing
can issue commands or change topology. Do not run either early or
assume a queued source cut can stand in for them.
