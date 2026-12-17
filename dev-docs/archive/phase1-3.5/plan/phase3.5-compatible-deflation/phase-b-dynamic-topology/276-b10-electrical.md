# B10-0163 — electrical interruption on the independent branch

Under 0099 and the 0085 ordinary powered target, does a live vanilla
power change reach the same bounded map and actual duct transport?
[273](273-b10-held-edits.md) forced the trader on at every launch.
Neither that run nor slider tests exercise a real supply interruption.
Keep the original ideal control. No player save, manual PowerOn write,
save prototype, scheduler adoption or new physical acceptance.

One disposable RW1.7 1.7.5028 rev893 client, the pinned 273 v5 copy,
same build flags and held Normal clock. Use that EndpointFan command
with -B10Battery, -FanSchedule 0:100 and -GrilleSchedule 0:1. Require
one unconnected load, clear exterior and the original paused identity.
Install one roofed vanilla battery there with 200 Wd. Hold slider full,
switch on and all ports open. At launches 51 and 61 remove all stored
energy then recharge to 200 Wd. Only the game can shed and restart
the consumer. Compare launch-sampled power, effective target, actual
spin recurrence, head, model watts and signed port deliveries. Keep
supply interventions separate from electrical load readings.

150 updates × 24 sweeps, seven windows, 900 scheduled ticks, .2 s,
zero warmup, 200/200 Pa. Check all 600 port joins and 13 independent
terminals including 50/51/55/60/61. Allow one sample beyond the
20/200-tick vanilla checks for loss/restart. Estimate 70–120 s from
273, timeout 240 s. Stop on first placement, link, signal, cadence,
ownership, guard, publication or numerical discrepancy. No unchanged
repeat. Use inspect_b10_coast.py and audit_b10_coast_sources.py with
ROOT --battery --map-owner --interval-gate and --output REPORT for
the first. Inspect fixture HP and roofs separately. The battery sits
outside the observed footprint.

## Result

One launch spent. Release 0521b65, MVID ca64522c-8f3a-4c77-9706-6ef0c58f8538,
SHA256 B22CCBD8D751F1D8412C170EDC9F0826EFCBA0C2FDA64B6B6FDE76CA8FE2EE6E,
root 20261214_050458_844_847426ff44054823a2e06131f3464870. Both builds
passed. Independent raw review confirmed these bounded results.

- Fan 42719 and battery 47296 remained on the same one-load net.
  At tick 306, cut 199.79474 Wd to zero. Last on at 318, first off
  324. At 366 refill to 200 Wd. Last off at 396, first on 402.
  Spin fell from .995008 to .271171, then rose to .340529. Trader
  demand sampled zero during the outage while model watts remained
  ten. This is command and load readback, not an energy balance.
- 150/150 EndpointFan with the new support check. 3600 sweeps,
  1050 windows, 900 live checks, 600 port joins and 13 selected
  references passed. Worst errors .002617 Pa and .00001893 Q.
  All queues drained. No accepted tracer or species balance credit.
- 1.65153 Q, .062475 m/s, 18.6505–21.1657 °C. Retain the diagnostic
  500 Pa crossing at 102 and 662.444 Pa peak. Bathroom mean change
  −555.823 Pa from thermal −564.564, wall +22.596, negligible
  velocity and estimated diagonal −13.858 with +.00362 Pa remaining.
  All 899 observed ticks retained 188 buildings, 42980 HP and 271 roofs.
- Source and represented 900/900 under the isolated deadline veto.
  39 deadlines held, 152 vetoes, 2577 ms total and 478 ms longest.
  Observed 50.18 TPS. P95 sync gap and prior age 7 and 12 ticks.
  Main work P95/max 8.56/203.76 ms, one of 4107 frames over 100 ms.
  Worker after five median 77.37 ms, 27.23 MB, sampled heap 1.65–3.07 GB.

Retire the disposable supply, export and launch hooks. Retain both
battery-aware inspectors, command vs effective speed distinction and
negative tests. Historical held and unheld controls still pass their
own inspectors. No time or electrical policy, ordinary layout extension
or production activation.
