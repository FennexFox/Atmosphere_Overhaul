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

## Prepared and replayed

Isolated RW1.7 1.7.5028 rev893, fc5e176, MVID
828d0847-4125-4796-b2df-4585f1bad5ab, DLL SHA256
D43E8EDC7FB0DB752C51F64C2A54073DE86F318C8EFCFAC8990C51E87DAF7CAE.
Later Python inspector and experimental C# working changes after deployment
are not inputs to this DLL. Preparation `20261214_001958_681_fffb600629104c019499c818e3183f55`.
V5 origin (66,4), save SHA256
40DD11459A9A81966D7E90536EFF1A004F70EA6559FC825F82BF5FEBF92A8FA9.
Run inspect_b10_interior_vent.py ROOT --require-timing or
inspect_b10_immediate_powered.py ROOT R06, both with
--bounded --independent --save-sha256 SAVE --output SUMMARY.

| Arm | Run root | Source / pressure ticks | Max cell error Pa | Max flow error Q | Disjoint max cell error Pa |
| --- | --- | --- | ---: | ---: | ---: |
| Vent | `20261214_002101_878_858af11971f848fcb5168de9d63c5ca7` | 378 / 240 | .002505 | .00001992 | .00001562 |
| R06 | `20261214_002407_596_0a1291d823b94b85b00dc212d25173b4` | 390 / 240 | .002505 | .00001539 | .00001814 |

Both completed 40/40 direct solves, each 960 guarded sweeps and 240 callbacks.
No failed independent or projected screens at 1,10,11,30,31,40. R06 insideA
cell 4829 recorded and queued zero while closed. Maximum queue imbalance
3.95e−15 per cycle. Vent open inside and insideA had one adjacent reversal
each and peaks .179 and .145 Q, with end magnitude .064 and .053 Q or less.
These short histories cannot establish sustained physical behavior.

The extra room was sealed in the pressure operator, with zero beta, zero
boundary faces, no port, and an exact 24-cell aggregate. Mean at 40 was
−294.396/−302.040 Pa, respectively. All twelve sampled changes reconcile
to represented RHS, diagonal rounding and projected residual. At vent 40,
−4.66055 Pa came from −4.59241 RHS and −.06815 rounding with residual
below .000001 Pa. The room cooled from 21 to 19.791–20.230 °C. Independent
review confirmed the decomposition. No pressure-face coupling was found.
The total RHS does not separate heat, vapor or lagged wall exchange.
Unrelated-room matched elapsed histories and source ledgers remain open.

RuntimeRegression discovery 1076 tests, two skips, no failures. No accepted
species, gameplay damage, matched Legacy or sustained cadence credit.
