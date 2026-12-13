# B10-0184 — accepted branch delivery

[292](292-b10-independent-forcing.md) joined flow on the independent
branch without nonzero gas. [284](284-b10-inflight-grille.md) and
[265](265-b10-split-delivery.md) used the shorter B v4 graph. Check
accepted transport across 65 nodes with simultaneous forcing and
inside edits. No changes to solver, gas model, policy or production.

## Delegated budget under 0099

One isolated 1.7.5028 rev893 Release, pinned BIndependent v5
as 292, EndpointFan ideal power, held Normal, 200/200 Pa, 0.2 s,
six ticks, zero warmup, 150 × 24 pairs in seven windows with six
updates each. Same 292 coast command plus -B10Delivery only. First
drain seeds 100 inside and 255 outside on the packed BlindSmoke
bridge. Full fan after 8, close insideA after 16, reopen after 32,
stop after 40. Expect 70–120 s from 292, timeout 240 s, watchdog 15 s.
Stop on any identity, stage, clock, worker, admission, numerical,
ownership, delivery or unexplained transient discrepancy. Preserve
any receipt failure, no release, save, rerun or policy adoption.

Require all 600 port joins, 13 selected terminal checks and both source
audits as in 292 with --delivery. Reconcile readbacks with mover,
queue, key mixing, amounts, carries and empty post-sync queues with
audit_b10_bounded_delivery.py ROOT --coast. Treat closed zero flow
and prior credits separately. Keep between-drain changes separate
from the accepted transfers. No inference of tracer-free physics.
Both Release builds and PowerShell argument preflight passed.
Crossed release and checkpoint requests refused.
