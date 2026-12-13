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
