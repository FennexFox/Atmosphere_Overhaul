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

## Outcome

20261214_033946_680_435fe4b140964814ad45c730c20f8c06, revision 14d664f,
MVID 918fbc04-2683-4caa-abec-4c2819463cfa, DLL SHA-256
A17151190CBDF6447A39E9B4D12B789FBBDEF0268AFFA7700340C3414CA8B69E.
One launch spent. From Tests/RuntimeRegression run
inspect_b10_immediate_r08.py ROOT --bounded --output REPORT,
audit_b10_bounded_delivery.py ROOT --split and
audit_b10_powered_bathroom.py ROOT --bounded --split.

- Both the split (launch 162, sync 175) and rejoin (306, 316) preserved
  all four original grille IDs and cells. Each take request and give
  balance matched exactly across each cut. All four cells had positive
  due amounts. Totals were 1.999887527 and 2.000056187. Each transition
  preserved 41 node amount references and smoke concentrations by cell
  and layer. Removed node 3602 had .5 reference and 56.236368 smoke
  concentration. Its −28.118184 weighted reset is a diagnostic, separate
  from delivery. The new node started with .5 and no smoke.
- 160 port joins, 40 drains. Starting grid 355, 66 debited, 64 credited,
  final 353, zero intervening net change. Final give balance 1.999968468,
  with .000031532 difference between debits and modeled offers. No
  final clearance or broad conservation claim. Replacement or removal
  of a receiver, unsettled edits and general save recovery remain open.
- Six independent references and the original physical screens passed
  on this tracer arm. Peak 360.421 Pa, .05693 m/s and 1.492 Q. Temperatures
  19.851–21.145 °C. Bathroom mean change −260.408 Pa, residual after
  estimated diagonal and measured forcing +.00063 Pa. 378 source vs
  240 represented ticks. Preserve 193's historical 500 Pa FAIL.
  The bounded control in 245 peaked at 369.867 Pa.
- Review moved the positive debt prerequisite ahead of the world edit,
  retaining the measured post-edit check. No further game run. Both
  builds passed again. Python discovery ran 1156 tests, two skipped.
  Launcher preflight checked six positive arms and 26 negatives.
