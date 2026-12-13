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

## One launch spent

813ffb2, MVID 15428259-ad9f-48f4-8ed5-55838d94e265, SHA256
A81C5059D125D0ADD7FBFDC25E53AB3EC7504EF18C17FBF66D4FFE7DB98C39CC,
20261214_053314_510_b1cc39627af54860b94b06ef580e22d4. Run inspect_b10_immediate_powered.py
ROOT R05 --bounded --map-door and audit_b10_powered_bathroom.py
ROOT --bounded. FullFan throughout. The two actual door invalidations
joined launches 11 and 31 at ticks 138 and 276. Duct groups 3 → 2 → 3.
Forty direct builds, 960 sweeps, 280 windows, 240 callbacks. Six
selected references and projected groups passed, worst .002505 Pa
and .00001398 Q. All 160 port joins passed. Max absolute signed
queue imbalance 2.21e-15. Forty collections, both handles consumed
and no pending gas. No measured species credit inferred.

The original R05 screen passed at 338.28 Pa, 1.7251 Q, .3822 m/s,
16.525–21.161 °C. The separate 17 °C threshold does not apply here.
Bathroom total −238.274 Pa from thermal −242.321, wall +6.256,
negligible velocity, estimated diagonal −2.210 and +.00058 remainder.
Keep prior thermal limitations. Last launch at 336 after 240 represented
ticks. Through sync 350 there were 40 registrations in 58 nominal slots
including two later empty slots. Solve median/max 59.06/145.07 ms.
This verifies ordinary refresh on the isolated controlled edit, without
credit for timely service, arbitrary edits or default activation.
