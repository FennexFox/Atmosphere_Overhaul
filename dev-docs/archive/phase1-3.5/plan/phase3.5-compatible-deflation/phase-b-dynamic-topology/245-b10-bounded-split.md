# B10-0115 — settled split and rejoin

## Decision and prelaunch scope under 0099

[192](192-b10-immediate-r08.md) and [193](193-b10-immediate-r08-energy.md)
used a different solver and a float cache transfer. They cannot show
that the new graph retains deliveries, preparation history or precision.
Keep the old rejection and 500 Pa failure. Compare the same stopped-fan
layout, checking the pressure screen separately from source attribution.

Use [227](227-b10-reset-accounting.md) and [228](228-b10-delivery-save.md)
for reset and destination rules. Only a 42 ↔ 41 node transition with
one visible non-device cell changed, the same four original grille owners
and one stationary fan. The map retains the old graph through validation,
prepares the successor after collection and FIFO drain under engineLock,
then applies the fixture edit. Check the registry before publication.
Only identical directed paths inherit lagged flow and throttle. A newly
present cell uses the Legacy open-cell donor or constructor defaults.
Unpublished state cannot authorize payment. A post-command exception
latches containment. No retry, changed destination, replacement, broad
dirty-fan admission, general recovery or save policy.

First verify ownership, retained precision, nonzero carry, new or removed
contents and negative cases in the source-linked Transfer harness.
The bounded archived 24-start cohort in [243](243-b10-bounded-stores.md)
already covers the frozen R08 system, including the split. No formula
change. Verify the new receipt checks and default and opt-in builds.

Then **one** isolated RW1.7 1.7.5028 rev893 launch, [240](240-b10-bounded-powered.md)
flags, pinned B v4, zero warmup, Normal ordinary six-tick target,
40 synchronizations × 24 sweeps with seven windows. Use -Fixture B
-Solver RhsOnly -B10BoundedPowered -B10CycleFault OrdinaryDirectFan
-Measure 40 -FanSchedule '0:0' -VentSchedule '0:0' -DuctSchedule
'0:1,10:0,30:1'. Allow 1–2 min based on 193 and 240, timeout 180 s.
Stop on safety, ownership, identity, work or execution failure.
Require the exact 1/2/1 components, stage rows, queue and synchronized
flows, independent stored references on 1/10/11/30/31/40 and check the
original physical screen. Audit the unported bathroom across the full
run. No repeat on this budget. An observed trajectory does not establish
matched game time or prove payment to a removed destination.

### Bootstrap rejection and corrected budget

83cd4e0, MVID 90ef2d8d-d041-4fcf-a8b7-ad1c35a03d75, run
`20261214_005634_502_124f0f7c27d543ff96f6c09ee571ca8c` spent the first launch.
The fixture loader rejected the requested schedule before arming. Zero
solves, no migration. The launcher and runtime owner allowed the case
but an earlier fixture predicate still required a connected duct in
every interior trial. Use the same strict R08 predicate in both layers.
The controller keeps every other flag and pin. Isolated process closed
after checking its executable and unique save root.

Under 0099 one replacement launch on the corrected build is necessary
for the still missing B evidence. Same pinned B v4 settings above,
Normal ordinary, 40 × 24, 1–2 min, 180 s limit and identical stopping
conditions. No retry on the old build. Both builds, the Transfer suite
including Scribe and 1,089 RuntimeRegression tests (two skipped) passed
at preflight. The corrected opt-in build and Python suite were rechecked.
Independent review identified post-edit containment and live hardware
checks, both incorporated before the first launch.

## Native result

Run `20261214_005846_155_7a20a1be595f460baf8058d40a7a86ba`, 9d0062b, MVID
90a03744-63b7-4925-a7ed-e4278572d324, SHA-256
6541AE6365AED1781CD5E0FF68E02E014F2611E1AE2C7B7734D23D0C300146B6.
Uncommitted test-only Receiver.cs and the existing test README did
not enter the game assembly. Inspect with
inspect_b10_immediate_r08.py ROOT --bounded --output REPORT and
audit_b10_powered_bathroom.py ROOT --bounded --split.

- 40/40 completed, no pending duct batch at synchronization. Each stage
  at 10 and 30 retained 41 nodes, the one fan chain and all four grilles.
  The ensuing solves independently joined both changes to the expected
  two packed blocks then one, including recorded, queued and synchronized Q.
  No nonzero species in reset receipts. Cell 3602 removed at 6.24704 °C,
  vapor 3.57471 and 90885.04 Pa absolute. Reinserted at 5.11458 °C,
  vapor 4.96439 and 101325 Pa. Both had .5 amount, zero mist and 21% O2.
  The detached harness exercised nonzero debt and rejected an unsettled
  graph, stale devices and invalid donor. No live nonzero debt credit.
- Six independent terminal references passed. Worst individual pressure
  error .002505 Pa, flow error .00001756 Q, stored residual RMS .000337 Pa.
  One additional active cell at index 33634 between samples 31 and 40
  (58,047 → 58,048). Each reference used the actual mask. This is outside
  the edited duct. No source attribution for that map change.
- Original pressure and physical screens passed on this trace. Peak
  magnitude 369.867 Pa, wind .056925, temperature 19.7704–21.1447 °C,
  peak 1.491967 Q. The sealed bathroom changed −269.855782 Pa across
  40 cycles. Thermal −275.841572, wall +8.364005, velocity below .000001,
  diagonal estimate −2.378832, unassigned +.000617 Pa. Keep the 193 FAIL.
  402 source vs 240 represented ticks, 19/39 missed adjacent deadlines,
  final synchronization at 411. Do not infer a matched-play improvement.
  The earlier 13-solve rejection and execution HOLD remain visible.
