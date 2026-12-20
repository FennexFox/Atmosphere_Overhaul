# Stage 2 - devices

Finished record, moved verbatim from the former dev-docs/README.md on 2026-12-20.
"Above" and "below" refer to that page. Next steps written here are historical.
Current rules and limits are in [devices.md](../../devices.md) and [conservation.md](../../conservation.md).

## Fan evidence (Stage 2A and 2B)

The owner chose the application-time mask for pure fan target wind. Other
owners and mixed rates retain their receiver guards. A previously blocked
slot now receives 3.9375 for a six-tick command (target 4, blend 0.5) if open
at application. Closing the other slot suppresses its command. The queue
round trip includes removal before application. No save format change.

Fork branch `feature/recovery-standalone-fans`, implementation `4198237`,
mist guard test `64ba2f3`. The Release trial used the corresponding dirty
sources over `b796d08` before a comment-only edit. Main DLL SHA-256
`D209B2BF3010FBBEABC40298E2A16A9A0D220152CCA238CD14C86D6880EB746A`.
Inventory 4/4, Sources 49 PASS lines including the mist guard, Transfer and
MapAdmission passed. Sources and Transfer used installed Scribe. The older
VentMap fixture fails to compile against current map methods. The focused
ReceivesOffer test covers live and queued guards, not the full vent suite.

Three isolated 1x trials on RW1.7.5041 with an external runner, Tiia copies
and forced power. No quarantine, Recovery handoff or new startup errors.
The missing WallFan indicator errors disappeared (22 to 20 startup errors).

- 3,600 ticks from 5,212,988. All five devices switched off/on/off/on
  (4/2/2/35/3 slots). Twelve room and grille samples. The first fixture
  spawned standalone devices on mud or water, so keep its rotation refusals
  separate from the placement-checked trial.
- 900 ticks after restoring tick 5,216,588 (committed 5,216,586, no queued
  cuts). All five resumed and left zero registered slots after destruction.
- 1,500 ticks with legal terrain. All four rotatable devices reversed.
  IndustrialBlower disables easy rotation by design. The Archotech slot
  stayed registered at zero Z velocity behind a wall, then showed +9 after
  removal and -9 after reversal. Published velocity still showed +9 at
  elapsed tick 1,120 after reversal at 900, then -9 by 1,220. This does
  not establish command latency or immediate settling. No automated pawn
  construction, real power grid, map-edge or performance qualification.

External fixtures and logs are under `AO_DevTools/artifacts/alpha-2a-b796d08`.

## Stage 2C evidence and conservation backlog

On feature/recovery-humidity, 08425c5 charges accepted spray shares and
submits Recovery dehumidification and heat together. At f70c86e the owner
superseded door deferral. Use the served mask when applying positive
one-shot mist. Discard blocked shares once, without refund, redistribution,
replay or delaying construction. Deliver if reopened before application.
This accepts Legacy-like loss explicitly. Legacy drains into the field
without a mask check and can clear mist during a blocked-cell reset.
Keep net withdrawal and continuous source guards. See Stage 2D for gas inputs.

At 314ba64, Tests/RecoveryDevices/Humidity/run.py links device tick and
engine moisture methods with stubbed API receipts, fixed temperature,
capacity 10, published vapor 9 and default 40% goal. Each device sees a
cell at target and the same shared cell. In vapor units, one device credits
and removes 2.5. Four simultaneous devices credit 10 but remove 9. One
device followed by a wall credits 2.5 but removes zero. Both modes show
the discrepancy. These are isolated controls without transport.

At ac52327 both devices are admitted on the fork. RW1.7.5041 Release
DLL SHA-256 61EB886C65FC8A5DF0BCFBCBDE240A92FF6C113DE2C234CBD037F2224090E619
used the placement change over 1313303, isolated outputs and a separate
runner in AO_DevTools/artifacts/alpha-2c-1313303. Sources (51 PASS lines
including Stage 2D), VentMap (3), MapAdmission (14) and inventory (4)
passed. Updated the old mist pin expectation while retaining net withdrawal
and mixed-gas guards. Managed EmitWater covers partial pipe acceptance,
blocked placement and retry via stubs.

Two 1x Tiia trials with DBH loaded, legal placements and forced power.
No Recovery quarantine or handoff. First run 1,201 ticks from 5,212,988,
empty then refilled tank, wall placement/removal and power cycle. Sampled
backlog peaked at 29 of 48 cuts. Fuel use fell from 24 to 19.2 g per
interval while one of five cells was blocked. Restored 16 pending cuts
at 5,214,189 (committed 5,214,090), fuel 3.905599 units and water pool
0.2808655 kg matching the last sample. Both resumed, then were removed
during the 601-tick run. No performance, real grid or plumbing qualification.
Additional log errors versus the fan trial were a duplicate Alias.Doormats
package and Map Mode Framework asynchronous cache access after the second
quit request. Causality unverified.

## Stage 2C follow-up - cooler condensate

RW1.7 routes DBH indoor AC, freezer and vanilla cooler water through the
Sewage network at the device origin. Air components remain in place.
Only working storage counts. Empty receiving tanks start Treated and
existing water keeps its quality. Unaccepted whole units drop near the
cold outlet, with residual kg saved on the device. Lite, absent DBH and
DCH use the drop path. Outdoor collection remains deferred.

Two isolated 1x Tiia launches on b7de1bb plus the cooler changes, RW
1.7.5041, DBH full, Recovery, Release core E9511F26ADC2 and DBH DCCD784D05AB
(SHA-256 prefixes). At 160 ticks the fixture saved to a new slot after
direct hook offers of 0.12375 kg per device. All three resolved the tank's
network and added 0.123 kg each. Both DBH devices retained Air. A tank
with 0.125 kg free returned 0.25075 of 0.37575 kg and stayed contaminated.
A full tank returned the entire offer. The 60-tick reload restored both
0.0007499978 kg pools and the 2000 kg tank. After emptying the test tank,
forced active condensation calls delivered 0.121 kg from vanilla (0.1211821
credited) and 0.038 kg each from the DBH units. These are controlled calls,
not ordinary thermostat operation or proof of field removal under transport.

Run `python Tests/RecoveryDevices/Humidity/condensate.py` for the isolated
receiver, competing withdrawals within one input cut, refusal, DBH contract
double, quality, save field and placement retry checks. Final Release core
64246D0BEFBE and DBH 8A68A03E0154 add managed-tested accounting for a
partial stack merge before failed placement. No repeat Native run for that
case. The cooler caps requests against the snapshot and every withdrawal
that snapshot does not show yet: live input, the running Legacy step and
queued Recovery cuts. A Legacy save keeps the unpaid cooler share in
`aoCondensateCells`, `aoCondensateVapor` and `aoCondensateMist` and owes it
again after loading. Recovery checkpoints already carry that input. Saves
without these tags load with nothing owed. The script also covers delayed
steps, queued cuts, save before payment and the Recovery to Legacy handoff.
Later mask edits, transport before payment and explosion patches remain
open with the conservation backlog above. Before deployment verify Lite and
DBH absent in game and build DCH with its missing external assemblies.

Native checks at 97e5316 (Release core 3F14D22F9B4C, DBH 83071CFEE736,
RW 1.7.5041, 1x Tiia copies). Two DBH units and a vanilla cooler were called
directly on two indoor cells at 100% humidity, then the game saved before
payment. Units are vapor (hPa) summed over both cells.

- Legacy, two runs: 37.54 owed, saved, restored and debited once. The
  control without reload debited the same amount. Water did not change.
- Recovery: the checkpoint restored 37.54 and debited it once. The same save
  loaded in a fresh process ran 420 ticks on both f831959 and 97e5316.
- Repeated calls during delayed steps: 43.25 (Legacy) and 54.04 (Recovery)
  credited and debited, with no clamping.
- Saves without the tags loaded. Reload error stayed within field rounding.

In-process reload of these Recovery saves quarantined in all four attempts
("terminal flow exceeds transport screen", limit 4 Q), once on f831959 and
three times on 97e5316, including a lighter withdrawal. Not introduced here.
Likely the stale DBH controllers found in [Stage 4](stage-4.md#second-load-in-one-process-2026-12-20). The no-withdrawal control timed out before its reload.

`TemporalPatchManager.TryGetMist` returns zero where no blast patch exists,
so coolers do not collect mist in ordinary play. This predates the fork. The
trial supplied the true mist for its two cells. Probe, logs and launcher are
in AO_DevTools/artifacts/condensate-debt-97e5316.

The dev installation was restored after both launches.

## Stage 2D gas devices and conservation backlog

Owner approved the Alpha loss policy. At 7541dad Recovery excludes blocked
intakes before averaging and prorates credits by eligible share. A blocked
outlet cannot debit a tank. After acceptance, discard a blocked receiver's
signed volume and local oxygen and thermal mixing at application, without
reversing device accounting. Other cells, additive inputs and their order
survive. Gas channels are grouped by receiver across producers. Legacy
and its unsealed handoff path retain their own drain behavior.

At 5861f76 the source-linked Gas fixture runs rated device blocks with
stub receipts and the engine point-volume method at standard pressure.
A compressor credits 0.3333 m3 and a release spot consumes 0.6 m3 from a
2.5 m3 tank even if the receiver subsequently blocks. Open-cell volume
entries are -0.066535 and +0.12 respectively, both zero on blocked cells.
API success only means submitted. The separate forced-refusal control
is synthetic.

RW1.7 Release DLL 3C0E6808CC79F838A567C43203C7186468B327969D779EB7759DDE4A0C777C3A
built over 6ef5292 with the 7541dad source changes. Managed Sources (52),
Transfer (43), VentMap (3), MapAdmission (14), inventory (4) and gas
controls passed, including blocked net-zero partial save, ordered oxygen,
reopening and neighboring burst shares. External runner and logs in
AO_DevTools/artifacts/alpha-2d-6ef5292. Discard the first 1,500-tick
placement control: a wall overlapped the 2x2 compressor. With legal
placement, 1,500 ticks from 5,212,988 and 800 after reload at 1x.
Adjacent wall closed and reopened, forced power cycled, devices resumed
and were removed. Save had no queued cuts on restore. Release retained
one tank and 0.6600043 m3, PSA retained both pools. Compressor ran before
the first reload sample. Peak sampled backlog 12 cuts, no quarantine.
Tank bursts tested as managed inputs, no Native explosion qualification.

## Stages 2E and 3A - Odyssey pump and common wall grilles

Candidate over 7541dad, RW1.7.5041 Release SHA-256
DF1614CC559E58FDC9CC69344F93BF44311298DB636940DA9ED796326659F0BC.
Odyssey and DBH loaded, no Vanilla Gravship Expanded. Only the AO-owned
normal-ticking OxygenPump was tested. The CompGasPump placement check
does not cover the separate VGE CompResourceTrader_OxygenPusher bridge
or prove refusal of already installed third-party pumps. Verify both
before widening pump coverage. No claim for real hauling or power. Managed
inventory (5), MapAdmission (14) and Transfer (44, installed Scribe)
cover patch routing, four normals, opposite flows, shared duct with
distinct delivery cells, rotation mismatch, disconnection and restore.
General history v2 already binds both cells and the normal. Keep historical
solver gates unchanged.

External logs in AO_DevTools/artifacts/alpha-2e-pump. Current Tiia has
seven floor grilles. The previous backup (SHA-256 prefix 85D25382) has
seven wall grilles, 50 pipes and one fan. Tested a copy with permadeath
disabled and a unique name. Old mod references including VBE definitions
were missing on load. First 1,500 ticks at 1x from 5,177,616, grilles and
fan initially off. Forced pump power, release, capture, enrichment and
off/on. Stored oxygen fell from 9.075 to 7.483538 m3, sampled oxygen rose
from 21 to 23%. Saved closed grilles and restored at 5,179,116.

resume.log FAIL. Opening all seven grilles after 90 ticks reached a
floor-only solver guard and quarantined the cycle at elapsed 162. No
save or in-process retry. The corrected adapter relies on the validated
GeneralActiveHardware geometry only for bounded GeneralDuct. Other
candidates retain the floor check. No pressure or flow equations changed.
Fixed Release SHA-256
43D58D7B9D55A2FC25297EB24C48D974A550ACADAE544EEC3B03CC8687483AC9.
fixed.log FAIL. Fresh process, same checkpoint, zero pending cuts,
pressure warm-up armed at 4,198 Pa (ordinary limit 2,000). The pump
resumed with 7.460437 m3 oxygen at elapsed 2. All seven grilles opened
at 90. Initial working flow at port 4 reached 351.5441 Q against 200 Q.
Quarantined at 5,179,308 (191 elapsed), before pump removal or fan start.
This is a seed, not delivered flow. Quit without saving. Wall changes
and their tests remain outside the branch in wall-trial.patch (also
move WallVentGrille from blocked to supported in the inventory and
remove AO_WallVentGrille from DefNames to reproduce). Wall admission remained blocked until the scratch trial above.
Pump-only c0171b7 plus diagnostic 0d2eb9d built with walls gated,
SHA-256 A80A118AC8306853951D0E609EBC1389508F7EEBDD3C70BE59141BA2A3B409E5.
Inventory (5) and Transfer (43) passed. Native observations above are
from combined candidates. No final gameplay or performance qualification.
