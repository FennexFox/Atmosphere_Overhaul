# B10-0169 — map-owned powered door

## Decision and budget under 0099

Independent review found that [240](240-b10-bounded-powered.md)
issued R05 through the test driver and explicitly refreshed the map,
wall leak and air connectivity. [278](278-b10-scoped-rows.md)
did not cover this powered transition. A door changes duct supports
even though all grilles stay open.

Keep the existing FullFan contract. Check fan identity, location,
direction and layer plus grille attachment and layer at opt-in, on
both sides of source callbacks and before draining the old gas step.
A changed target can take effect at a later launch. It cannot change
the recipient of a completed step. The isolated driver issues only
the actual door command before the ordinary dirty-mask check. Require
a clean mask becoming dirty through the game hook. Skip fixture
topology and vent writers on this arm. Require the ordinary refresh
and synchronized validation. No hold or change of supported hardware.

MapAdmission, Support, both preparation variants, 31 runtime groups,
Release opt-in and default passed. Python discovery 1197, two skips.
The launcher preflight prefix accepted the exact new R05 arm and
refused R06, Immediate, BIndependent and interval variants.

One isolated 1.7.5028 rev893 Release client on the pinned B v4 from
240, same R05 command plus -B10MapOwner only. Normal unheld six-tick
target, .2 s, 200/200 Pa, no warmup, 40 × 24 guarded sweeps in seven
windows, 100% fan, open at 10, close at 30. Estimate 1–2 min from
240 and 279, 180 s timeout. No tracer, clock or save trial. Require
FullFan throughout, both invalidations at launches 11/31, support
3 → 2 → 3, all six reference and projected checks, stored flow,
Finish, queue and synchronized receipts. Retain arm-specific screens,
thermal warning and source gaps. Stop on any owner, edit, refresh,
safety, numerical or unexplained physical failure. No unchanged retry.
