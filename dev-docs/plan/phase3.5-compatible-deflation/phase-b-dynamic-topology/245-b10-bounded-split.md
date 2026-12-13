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
