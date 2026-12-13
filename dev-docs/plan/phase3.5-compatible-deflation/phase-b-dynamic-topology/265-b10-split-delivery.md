# B10-0142 — original receiver through split and rejoin

## Decision and preflight under 0099

[245](245-b10-bounded-split.md) transferred an empty species ledger.
[244](244-b10-bounded-transport.md) moved actual smoke but never replaced
the graph. Neither challenges stale ownership of a nonzero balance.
Keep the same 0097 reset and 0098 original receiver requirements and
the stopped-fan one-node edit. No changed or removed grille is eligible.

A staged graph now names the exact predecessor and cannot own a bounded
cycle, drain, collect, return or save gas. Under the map edit lock the
post-command registry check precedes acceptance. Compare both detached
carry tables and require both queues idle. Retire the old owner and
clear both old stores immediately before the reference swap. A failed
validation preserves the old stores. This requires exclusive settlement
through publication. No recovery after an irreversible command is claimed.

Transfer with RW1.7 Scribe and the original B v4 base passed, including
split and join, survivor precision, one final collection and stale,
queued, unready, tampered, retired and duplicate negatives. The
ordinary Legacy path is unchanged. Opt-in and default builds passed.

## Native budget

One isolated RW1.7.5028 rev893 client, pinned 245 B v4. Normal ordinary
unheld six-tick clock, 200/200 Pa, no warmup, 40 × 24, seven windows
and six callbacks per solve. Estimate 1–2 min from 244 and 245,
timeout 180 s. Stop at first guard, ownership, work, seed or identity
error. No second launch. No save, policy change or replacement identity.

~~~powershell
& ./Tests/RuntimeRegression/RunRegression.ps1 -GameDir $iso -BuildManifest $manifest -FixtureBase $base -Fixture B -Solver RhsOnly -B10CycleFault OrdinaryDirectFan -B10BoundedPowered -B10SplitDelivery -Measure 40 -FanSchedule '0:0' -VentSchedule '0:0' -DuctSchedule '0:1,10:0,30:1' -TimeoutSeconds 180 -CloseOnCompletion
~~~

At first drain only, seed the same 100/255 bridge pair as 244. Accept
only a clean graph with expected signed donor and receiver. Require
positive give debt across both events. Join 42 → 41 → 42 by cell and
layer, original device IDs and cells, concentrations, amount references,
removed and added contents and both carry tables. Check six references,
all 160 Q joins, grid readbacks, room and map totals and the original
physical screens. The tracer arm cannot replace the unseeded controls.
