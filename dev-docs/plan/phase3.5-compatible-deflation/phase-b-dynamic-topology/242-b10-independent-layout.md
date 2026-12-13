# B10-0112 — independent branch layout

## Prelaunch budget under 0099

B v4 is the only archived layout with a wired vent and four powered ports.
To challenge geometry dependence use BIndependent v5 with an asymmetric
trunk, three ducted rooms (48, 36, 20), an unported 20-cell bathroom and
an isolated 24-cell room. Same pressure and lobe settings 200/200,
four grilles and one fan. RuntimeRegression 30/30 including disjoint,
vent, door, split/rejoin and descriptor negatives. Opt-in build as 241.
No change to B v4 pins. No transfer of fixture-only physical screens.

One isolated RW1.7 preparation launch, pinned raw Quicktest from 238's
base root (Saves/ao-regression-base.rws, SHA256
64593F67E697313CA1C281925166FC300AF80C8E573441A536AE61647F4B2A18).
Use RunRegression.ps1 -PrepareFixture -Fixture BIndependent -BaseRun BASE,
Normal paused before measurement, zero cycles and sweeps. Stop at the
first identity, preparation or geometry error. Verify descriptor and save
before measurement.

Then at most two serial isolated ordinary replays on the new fixture
if preparation passes. First 241 vent schedule with reference captures,
then 240 R06 only after vent execution and reference review. Change
-Fixture to BIndependent and -FixtureBase to the verified root.
No timing-only or interval switch. Zero warmup, Normal six-tick target,
40 × 24 sweeps each in seven windows. Budget 1–2 min per launch from 240
and 241 (including preparation load), 180 s timeout each. Stop on first
identity, execution, work or reference failure or unexplained excursion.
Check sealed support, signed response, pressure and flow against actual
terminal operators, queue and clock. Keep v4 diagnostics separate.
No new support policy or admission.
