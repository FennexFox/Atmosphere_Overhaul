# Fork development notes

Start with the [contribution guide](../CONTRIBUTING.md). Keep new research notes on
develop. Record the tested revision, scenario, result, limitations and next decision.
Include the evidence needed to review a submitted change in its PR.

## Playtest Alpha - active fork goal (2026-12-18)

Build on [Stage 1 / PR #10](https://github.com/h7lu/Atmosphere_Overhaul/pull/10)
to let players build an ordinary RW1.7 colony, fight, save and report problems
without abandoning Duct Recovery to use AO buildings. Collect feedback before
resuming Phase 3.5D, 4 or 5. Their acceptance criteria remain open. Alpha is a
fork milestone. Keep the submitted branch stable and the fork default out of it.

**Next step: review Stage 4A.** See the roof cowl note below. Fork PRs #8
through #12 integrated devices, wall grilles, hidden ducts, the cooler
condensate fixes and the DBH reload fix. Keep the 1x handoff and queue
limit. Track Legacy oscillation during fallback in wider playtests.
Wider moisture conservation stays in the backlog.

**Stage 4A roof cowl (2026-12-20).** Recovery accepts RoofVentCowl. Each
cut seals the roof state by building and uses that cut's outdoor state.
Only a network with an open cowl and an open port skips the zero net flow
check. Maps without a cowl keep the v2/v3 history bytes; maps with one use
v4. A cowl counts as a grille for the 16-port and edge limits. The Record
screen adds the flow the cowl's own head can drive, capped at the working
limit. Source-linked checks cover both flow signs, fans, edits, restore and
the gas batch. Native, DLL SHA-256 717CBC605E3F, a copy of Tiia: one cowl,
600 ticks, roof removed and restored, saved, removed. A new process loaded
the save and ran 900 ticks. No quarantine, and outdoor flow matched the net
grille flow. Limits: only exhaust was seen in Native. The trial replaced
rock roof over one cell. On the first reading after the load, cowl flow was
1.08 Q against 1.44 Q saved, then 1.50 Q after 900 ticks. Cause not
checked. Logs: AO_DevTools/artifacts/roof-cowl.
Rollback: builds before Stage 4A cannot read v4. Loading such a save there
stops Recovery, pauses the game and refuses to save; the file itself is not
changed. Keep a save from before the first cowl if you may go back. By code,
removing every cowl on a 4A build and saving again writes v2/v3. This path
has not been tried in game.

**Open: joining rooms at different pressures.** In the same trial a plain
FloorVentGrille at (91, 213) quarantined Recovery on opening: 8.2 Q against
the 4 Q Record screen. A cowl there did the same. The warm-up covers fresh
activation, not a later device edit. Changing the screen needs an owner
decision.

**Saves during a Legacy handoff (2026-12-20).** 71487b7 saves held blast
wind and pressure. 4d19cfc accepts a save six or more ticks after the
last cut while a handoff is pending. Such saves were refused before.
Source-linked checks cover 6, 40 and 571 ticks, repeated saves, damaged
records and older saves. Native, 4d19cfc, DLL SHA-256 9E5D342B8B3D, a
copy of Tiia: one bomb and one change to 2x, each saved eight ticks
after the last cut. Cuts, source clocks and blast inputs matched after
the load. Heat was read one tick later, so it is not an exact match.
Legacy took over 24 and 78 ticks after the load and ran 600 more ticks
without quarantine. MapModeFramework crashed two in-process loads, so
the 2x save was loaded in a new process. Still refused: holds for
other mods' air movers, and gravship hull air from six ticks on. Hull
air is not saved, so a save in the first five ticks can still lose it.
The moving acoustic wave is not saved, as in Legacy. Logs:
AO_DevTools/artifacts/explosion-hold.

**Stage 3B settlement approved.** A fan or floor grille moving to a
grid that already has a pipe keeps its own contents. For Alpha, retire
the displaced pipe as a construction loss and initialize a newly exposed
pipe from the ordinary donor. No dormant storage or compensation. Revisit
this alongside strict isolation and the other conservation cases below.

**Upstream coordination.** Existing issues cover [pressure instability](https://github.com/h7lu/Atmosphere_Overhaul/issues/2)
and [elapsed ticks](https://github.com/h7lu/Atmosphere_Overhaul/issues/8).
Added ambiguous saves and displacement to [the topology discussion](https://github.com/h7lu/Atmosphere_Overhaul/issues/9#issuecomment-7828362919).
Asked about [device accounting](https://github.com/h7lu/Atmosphere_Overhaul/issues/11),
[wall fan configuration](https://github.com/h7lu/Atmosphere_Overhaul/issues/12)
and [oxygen mixing order](https://github.com/h7lu/Atmosphere_Overhaul/issues/13).
The 4 to 1 displacement example is from the fork candidate. Upstream
behavior and maintainer intent are separate from fork decisions.

**Placement checks.** Recovery reserves the 16 grille slots across
floor and wall grilles, including disconnected devices, blueprints and
frames. Refuse edge ports before placement. Check pending construction
again before activation. Ordinary Legacy placement remains unrestricted
by this guard. A temporary Legacy handoff protects placement while
Recovery is enabled. After explicit disable, the saved re-entry marker
alone cannot restrict placement. Active drains and restores stay guarded. Run
`python Tests/RecoveryDevices/grille_placement.py` for the source-linked
placement and activation checks. This does not exercise the game UI.

**Late opening risk.** The fixed-response Transfer probe at 1,900 Pa
gave 223.29 Q on the wall layout and 198.48 Q on the floor control.
The initial diagnostic failed because it assumed both crossed 200 Q.
The test now checks their opposite sides of the ceiling and retains
the 10 and 4,199 Pa controls. Only the warm-up path adjusts the wall
guess. This probe does not reproduce a live opening after warm-up.
Keep working and final limits unchanged. A late opening under a large
pressure differential remains unverified.

**Native follow-up.** RW1.7 Release 797188D1CFA9 (SHA-256 prefix),
3c2423d plus the placement guard. One 1x launch from a copy of Tiia
(AO_Trial_WallOpenGuessA2FF7) with zero pending cuts. At elapsed 300
close all seven wall grilles, at 1,000 reopen them. Both pressure and
entry flow warm-ups were inactive at each command. Two closed samples
had zero flow on all seven grilles. The first post-open sample at
5,181,600 had max |Q| 0.581. Recovery completed 1,800 ticks without
handoff or quarantine. No artificial pressure load. The runner invoked
the placement postfix directly on accepted reports for both grille
types. It rejected x=0 with the edge message and allowed x=10. This
does not test UI placement or the 17th slot in game. No save written.
See AO_DevTools/artifacts/pr-stage3a-review/late.log.

**Stage 3A adopted for Alpha.** Merged d7f4eee in 46fa095 on
codex/recovery-gas. The scratch guess applies only during existing
warm-up. Release, Transfer, MapAdmission and inventory passed after
integration. a664717 also checks that a closed port and a separate
flowing component remain unchanged.

### Stage 3A scratch initialization trial

Over a2ff7ad, copy the pressure grid only when an open wall component
exceeds the initial 200 Q ceiling during bounded GeneralDuct warm-up.
Use the mean of that component's active port pressures at those ports
only. Recompute flow before iteration. Leave storage, RHS, operator,
working and final screens, Record and failure handling unchanged.
One additional float grid (422,500 bytes for 325 x 325) on the affected
cut. No throughput claim. Transfer (44 including installed Scribe),
MapAdmission and inventory (5) passed. The 4,199 Pa managed wall case
went from 493.47 Q to near zero at entry. Ordinary seeds and both floor
controls stayed identical. Final Release D80D3BEA6C61094FEE57CED53CF231C45630DE9B2CEC1559AFFCA608CA3FD903
adds a nonfinite-flow bypass to preserve rejection, tested in managed
code only.

External AO_DevTools/artifacts/alpha-3a-guess, three Normal launches.
Same closed checkpoint and all-open command as below. In first.log
(Release 3F0D5E83C4087E757F707C62434925C83B0B59B0FA6DD9BC213B5B348EE8DB71)
the adjustment ran once. Port 4 started at 0.000068 Q instead of
351.544 Q. Pressure settled on cut 2 at 583 Pa and the flow screen
resumed at 3.948 Q. Pump removed at elapsed 320, fan forced at 650,
2,400 ticks completed. In all.log (Release
10C74AC28FC2EC17787D77092A957AC4CDE08BF3EEEC690EF68D62BB9E98AF64)
the same screens settled. check.py independently solved the first
adjusted terminal linear system in double precision (50,994 active
cells, seven ports, fixed final coefficients). Worst absolute differences
0.013523 Pa and 0.000233 Q. Port 4 solved to 27.81581 Q against 27.81584 Q.
This checks the represented solve, not the nonlinear model or conservation.
Saved AO_Trial_WallOpenGuessA2FF7 after 1,200 ticks.
reload.log (uninstrumented Release
8096ABFB490A4715BC169613C16874F0C767AD0D387DA80C54385056CDE8C2D2)
restored at 5,180,317 with 5,180,316 committed and zero pending cuts.
Ran 900 ticks without forced commands, all seven ports flowing.
No quarantine in these three runs. This is a single colony and does
not establish safety for later high-pressure edits outside warm-up.

### Stage 3A opening diagnosis

Owner chose wall investigation first. Three fresh RW1.7 Normal runs,
300 ticks maximum each, no saves, same checkpoint at 5,179,116 (zero
pending), command at elapsed 90, fan off. External alpha-3a-seed under
AO_DevTools/artifacts holds probe.patch over aadc7fa, runner, logs and
per-port traces. Release SHA-256
5D38EF52CF655EBC806F59291B157CE04194B76DF55524A77E2C8D216CDAE963,
AO_Trial_WallPumpResume85D253 SHA-256
B98D20E644AB4C7E36C1CC12D46CF46B3F490713B1C7DAB6B719BE01F588F864.

| Open grilles | First working seed at cell 68649 | Outcome |
| --- | --- | --- |
| None | No active port | 300 ticks, last sampled commit 5,179,410 |
| Only 68649 | 1.66e-23 Q | 300 ticks, last sampled commit 5,179,398 |
| All seven | 351.544102 Q | Quarantine at elapsed 108, last sampled commit 5,179,206 |

Both open cases had 4,198.94458 Pa at this port and zero previous
flow. With one open port its pressure coefficient vanished. With seven,
local pressure contributed +371.978701 Q, other ports -20.434667 Q
and the constant term +0.000068 Q. Local ram head was -7.98e-7 Pa.
Native and affine seeds agreed. The failure precedes delivery and
reproduces the earlier 191-tick failure at a different observation
tick. Compare by input and cut, not wall time. The single-open control
still exceeded 4,100 Pa near the end. No warm-up completion claim.

### Stage 3B save migration

Owner approved common-first migration at 94b63ea on codex/recovery-gas.
Legacy used the last row for both nodes and keyed edge flow by cell and
axis alone. With two untagged rows in one cell, use the first for common
and the second for hidden, warn about possible swaps and clear ambiguous
parallel edge flows. Registration order cannot establish the original
owner. A unique old row follows its sole grid. New ductCells rows store
the full pipe or device layer, including explicit layer zero. Match by
cell and layer regardless of order. Key oriented edge flows by grid too.
Legacy single-owner live edits retain the cell fallback. Tagged loads
and overlaps do not use that fallback. Fan and floor-grille rows now
also store an optional deviceId from the captured graph. A matching ID
at the same cell on the opposite grid carries the device volume across
a live rebuild or a save taken before that rebuild. Clear affected
chain and floor-grille flow. Older tagged rows without an ID cannot
establish a switch. Keep their layer binding.

Transfer checks both directions, with and without overlapping pipes,
live and through installed Scribe. A replacement on another grid does
not inherit the volume. A separate mixed-network control verifies
that detached plain hidden pipes retain distinct pressures and advected
fields while a connected grille remains active. These are managed tests,
not a Native save during a player edit.

Transfer CheckLayers reproduces identical untagged samples (2 and 6)
with opposite owners. At volume 0.5 each the former 4 to 6 or 2 failure
now preserves 4 in either order. A single floor grille switched from
common to hidden retains tracer inventory 4 during a Legacy live edit.
The owner approved carrying a surviving floor grille or fan's internal
gas with the device, including automatic changes after neighboring pipe
edits. A wall grille has no device volume. Its connection alone changes.

**Future conservation work.** Review strict grid isolation alongside the
other Alpha conservation cases. Account for gas species, oxygen, vapor,
mist, mass and energy at the source and destination, including a detached
source. Compare carrying the device volume with returning it to the old
grid and charging the new grid for a replacement. Include displaced
pipes, newly exposed nodes, queued work, repeated switches and reloads.

RW1.7 Release built. Transfer passed offline (18) and with installed
Scribe (44), including real XML through LoadingVars, reversed order,
parallel fan chains and unique hidden flow. External alpha-3b-restore
under AO_DevTools/artifacts also replayed the 108 untagged rows from
each of AO_Test.rws (75fdd53f) and its backup (b929cbf6) on a reconstructed
hidden graph. Temperature, vapor, mist, oxygen and both oriented flows
matched after load and a tagged Scribe round trip with reversed node
order. This tested the Legacy XML path through LoadingVars.

### Stage 3B layered Recovery

Over 0d46d88, general checkpoint v3 binds each device's grid and
restores overlapping nodes by cell and grid. V1 and ordinary v2 retain
their encoding. Pending device identity uses negative IDs for hidden
connections in the identity header only. Rebinding unclaimed commands
clears switched targets and openings. Pay the old active cut first.
Preserve device contents and rotor spin, reset changed flow paths.
Common pipe edit keys remain cell indices. Hidden keys use their bitwise
complement. Editing one grid preserves the other at the same cell.

The managed CheckLayeredDeviceHistory fixture switches a floor grille
at cell 44 over two pipes. The graph constructor represents a device and
its underlying same-grid pipe as one node. The 0.5-volume device carries
tracer concentration 2. The target pipe at concentration 6 disappears
and the newly exposed source pipe takes the ambient donor with no tracer.
Total tracer falls from 4 to 1. The fixture now requires this approved
Alpha behavior. Physical conservation remains open. An unoccupied fan switch
preserves all tracer and clears the old chain flow.

RW1.7 Release and managed Transfer (45), Sources (54), MapAdmission
(14), VentMap (3) and inventory (5) passed, with installed Scribe for
Transfer and Sources. These cover overlapping grid reordering, changed
wall grid rejection, pending checkpoint replay and hidden pipe reconnection.

### Stage 3B Native checks

RW1.7 Release F7FB97EDDCDB411872A9CDFF3B9F96B28D4C495C36C39225E76C90B1753B8959
over b75eceb with the Stage 3B admission and shadowed pipe changes.
External runner and logs in AO_DevTools/artifacts/alpha-3b-restore.
The runner used a renamed AO_Test copy with permadeath disabled. Older
VBE references were missing. Transfer (45, installed Scribe), MapAdmission
(14) and inventory (5) passed. The first change ignored too many edits
and failed the device-edit rejection test. A subsequent check based on
grille geometry failed last-pipe removal. Both controls now pass using
the actual node layer. Reject duplicate pipes behind a device.

- grid.log, 1,200 ticks at 1x from 5,366,466. Forced the fan at cell
  66072 to common then Auto through the field and layout notification,
  without UI interaction. The graph changed from 108 to 109 nodes and
  back. Saved 102 hidden pipes and six hidden device rows.
- reload.log restored at 5,367,666 with 35 pending cuts, committed
  5,367,456. A temporary common pipe at (97,204) caused automatic
  reselection. Removed it at elapsed 560. At 1x the backlog reached
  48 cuts and requested fallback. Recovery handed off at 5,368,323
  with 5,368,002 committed and no delivery debt left. The runner
  incorrectly expected uninterrupted ownership and stopped without
  saving. This is a fallback observation and a performance limitation.
- speed.log, same checkpoint, 4,400 ticks. Allowed Legacy in the runner,
  moved the common pipe edit to elapsed 80/200 and requested Fast from
  300 to 653. Lag triggered the handoff request at 5,367,864, before
  Fast. At 5,368,435 Legacy took over with no unpaid delivery. Recovery
  resumed at 5,370,936 and settled on cut 2 at 1.678 Q. No quarantine.
  This exercised a speed change during draining, not a speed-triggered
  handoff. Grille 1177414 sampled +0.028 Q before handoff, +44.239 and
  -44.152 Q under Legacy, then +0.084 Q on the first post-return sample.
  The samples are not matched forcing or continuous extrema. Treat the
  1x fallback as an unresolved playability risk. The fork trial alone
  does not establish a new upstream defect.

### Stage 3B load timing follow-up

Two 4,400-tick Native runs at Normal on the same F7FB97EDDCDB Release
above, without edits, speed changes or saves. External Harmony timings
and logs in AO_DevTools/artifacts/alpha-3b-lag. Samples roughly every
30 ticks measure game tick minus committed tick, including active and
partial work. This is not the pending cut count. Times below measure
BeginRecovery to SettleRecovery by cut start, excluding idle gaps.

- cold.log (AO_Trial_Grid75FD, no pending cuts). Over ticks 0–600,
  600–1,200, 1,200–2,400 and 2,400–4,400, mean cut times were 169,
  114, 89 and 90 ms at 50.3, 58.8, 59.8 and 59.8 TPS. Mean worker
  times were 152, 104, 80 and 80 ms, including 107, 94, 72 and 73 ms
  in SolvePreparedPassiveTransaction. Sampled lag peaked at 283 ticks
  at elapsed 961 and fell to 8 by 4,382 without fallback.
- loaded.log (AO_Trial_GridReload75FD, 35 restored cuts). Exclude the
  first pre-play launch spanning loading. The next 21 cuts starting
  before elapsed 210 averaged 222 ms (198 worker, 3 dispatch, 22
  after worker, rounded) at about 43 TPS. The queue reached 48 at
  5,367,876. Legacy took over at 5,368,247 with no delivery debt.
  Recovery returned at 5,370,750. From elapsed 3,150 onward, 206
  completed cuts averaged 87 ms at 59.6 TPS with sampled lag at most
  16 ticks. Neither run quarantined.

Early worker time exceeded the six-tick budget even at reduced game
TPS. Later throughput caught up at nearly 60 TPS (100 ms per cut).
The saved backlog left only 13 spare slots. Keep fallback as designed.
These runs cannot isolate runtime warm-up from changing simulation
cost or quantify a Stage 3B regression. Stage 3A rejects hidden ducts
on this map. No claim of general sustained performance or Legacy safety.

### Stage 2D gas devices and conservation backlog

Owner approved the Alpha loss policy. At 7541dad Recovery excludes blocked
intakes before averaging and prorates credits by eligible share. A blocked
outlet cannot debit a tank. After acceptance, discard a blocked receiver's
signed volume and local oxygen and thermal mixing at application, without
reversing device accounting. Other cells, additive inputs and their order
survive. Gas channels are grouped by receiver across producers. Legacy
and its unsealed handoff path retain their own drain behavior.

**Future conservation work.** Reconcile compressor and PSA gas, vapor and
oxygen credits, release buffer and destroyed tank debits against applied
volume, heat and oxygen through blockage, spill, owner removal and reload.
Include pump exchanges and the humidity cases below. API acceptance alone
does not settle inventory. Keep original forced-refusal controls separate
from post-acceptance edits.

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

### Stages 2E and 3A - Odyssey pump and common wall grilles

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

### Stage 2C evidence and conservation backlog

On feature/recovery-humidity, 08425c5 charges accepted spray shares and
submits Recovery dehumidification and heat together. At f70c86e the owner
superseded door deferral. Use the served mask when applying positive
one-shot mist. Discard blocked shares once, without refund, redistribution,
replay or delaying construction. Deliver if reopened before application.
This accepts Legacy-like loss explicitly. Legacy drains into the field
without a mask check and can clear mist during a blocked-cell reset.
Keep net withdrawal and continuous source guards. See Stage 2D for gas inputs.

**Mixed mist in one cut.** Alpha uses the signed total per cell. A spray
of +1 and cooler withdrawal of -0.5 leave +0.5. A closing door may
discard that balance without reversing cooler credit. Zero also permits
closure. A negative total still guards the receiver. Pending saves retain
the net amount only. During conservation work, trace gross spray, actual
removal, latent heat and water credited to storage or plumbing separately
through edits and reload. Test both producer orders and exact cancellation.

**Future conservation work.** Separate refused spray (no debit), accepted
spray discarded at application (water spent), and stored mist cleared by
a later mask reset. Track each in kg using the emission conversion for
discarded spray. Compare against device fuel and surviving mist, including
save/load and reopening. Revisit the loss policy with the owner before
adding compensation. No new save fields for this policy.

**Dehumidifier decision.** For Alpha the owner accepts credit on accepted
input and the corresponding requested latent heat, including Legacy's
over-credit. Reconcile water and heat against actual removal in the same
conservation work as spray losses. Cover competing withdrawals, later
edits, transport, full storage, destroyed owners and pending reloads.
Do not count this allowance as a conservation pass.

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

### Stage 2C follow-up - cooler condensate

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
three times on 97e5316, including a lighter withdrawal. Cause unknown and not
introduced here. The no-withdrawal control timed out before its reload.

`TemporalPatchManager.TryGetMist` returns zero where no blast patch exists,
so coolers do not collect mist in ordinary play. This predates the fork. The
trial supplied the true mist for its two cells. Probe, logs and launcher are
in AO_DevTools/artifacts/condensate-debt-97e5316.

The dev installation was restored after both launches.

### Fan evidence (Stage 2A and 2B)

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

### Baseline coverage and reuse audit

Compared develop `b88aa70` with [archive 3799027](https://github.com/FennexFox/Atmosphere_Overhaul/tree/3799027c5ddc3d13b507646a1e7eb750652c1e4f).
Local Debug obj changes were excluded. RW1.7 Defs and Patches
match. The shared code is under `1.6/Source/AtmosphereOverhaul` with RW17.
The archived [TR-0008 inventory checks](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/Tests/RuntimeRegression/test_tr0008_unsupported_devices.py)
passed 3/3 against this checkout (names, placement hook/message, pending
construction order). This was a static audit with zero game launches.
Replace the fixed count of 16 with explicit reviewed sets as coverage grows.

RW1.7 defines 23 AO buildings, 22 with a designation category. Names below
omit `AO_`. The extra building is ArchotechWindProducer. The baseline split was

- **3 in Stage 1** - VentDuct, FloorVentGrille, DuctFan on the common grid.
  Keep existing limits, including 16 grilles, no edge ports and 1,024 nodes.
  Check vanilla vents, coolers, heaters, fuelled generators and DBH radiators
  as controls when their input paths change.
- **4 without a direct atmosphere input** - DopplerWeatherRadar, RainCollector,
  WaterFetchSpot and Irrigator. Smoke-test coexistence, including water use.
- **16 explicitly blocked** - ten in Stage 2, two in Stage 3 and four in Stage 4.
  [UnsupportedDevices](../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.UnsupportedDevices.cs)
  also checks CompGasPump by type. Check standing devices, pending blueprints,
  frames, first placement, installation and reinstallation separately.

The [archived trial index](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/plan/phase3.5-compatible-deflation/trial-readiness.md)
lists TR-0009 through TR-0014 as planned. Use the following order and keep each
change independently reviewable. The original upstream sequence ends at Stage 3.
Stages 4-6 below are fork work. See Stages 2 and 3 above. Four AO definitions remain blocked on codex/recovery-gas.

| Step and scope | Implementation available in develop | Missing work and decisive check |
| --- | --- | --- |
| 2A implemented / TR-0009 IndustrialBlower, HouseholdFan, WindUpFan, ArchotechWindProducer | CompSingleFieldFan, SourceWindCommands, IntervalOffers and PendingOffers | Verify direction, multiple slots, target blending, power, winding and overlapping fans. No stale source after removal or load. |
| 2B implemented / TR-0010 WallFan | Same fan plus AirVent and mask updates | Isolate the two existing indicator errors (G-0021b). Switch the opening and wind together across a wall, including power loss and removal. |
| 2C (implemented) / TR-0011 Humidifier, Dehumidifier | HumidityDevices, mist release, moisture and heat deltas | Check water supply, condensation heat, full storage and DBH water patches. Track accepted spray, blocked losses and actual vapor removal separately. |
| 2D (implemented) / TR-0012 AirCompressor, PsaSeparationUnit, GasReleaseSpot | GasTanks, signed point volumes, ordered oxygen operations and temperature-aware release | Exercise extraction and release in the same cell, PSA composition, cooling, tank destruction, empty/full tanks and reload. Compare actual receiver changes with tank inventory. |
| 2E (implemented) conditional pump coverage | GasPump and the OxygenPumpOwn patch | Check Odyssey OxygenPump, DBH and the alternate VanillaGravshipExpanded load path separately. Keep unknown CompGasPump implementations guarded until verified. |
| 3A implemented / TR-0013 WallVentGrille | VentDucts, separate Port and Duct fields, RecoveryVent, RecoveryVentHistory | Preserve distinct room and duct cells through rotation, receiver selection, edits and checkpoint restore. Use the verified Tiia backup. Original opening failed. Scratch initialization passed on Tiia and was adopted. |
| 3B implemented / TR-0014 HiddenVentDuct and hidden grille/fan modes | Existing grid selection, DuctNetwork.BoundedMigration and BoundedCheckpoint | Key by cell and layer across graph, commands, history and saves. Test coincident common/hidden runs, detach/reconnect and no cross-layer delivery. |
| 4A implemented RoofVentCowl | CompRoofCowl, DuctNetwork sky branches, DeviceCommands and v4 history | Check intake, several cowls, hidden-grid cowls and storm wind in Native. |
| 4B VentilationShaft | VentShaft, VentShaftOpening and LocalAtmosphereEngine.Shafts | Capture shaft state and endpoints per interval. Test obstruction, closure, removal and receiver balance. |
| 4C Turbojet | CompPairedJet, AirMoverTransport, JetTransport, NozzleJetRates and gas transfer | Distinguish owned jets from external movers. Verify fuel, inlet/outlet footprints, blocked lanes, multiple jets and cancellation without double pumping. |
| 4D HeatedFloorMat | HeatedFloorMat, AddGroundTemperatureDelta and AtmosphereGroundEnergyKernel | IntervalInputs rejects ground deltas. Carry the ground channel through queued work and restore. Compare ground and air heat with power off/on. |
| 4E source API boundary | AtmosphereInterface, SourceInputs, IntervalInputs and IntervalOffers | Separate target wind and buffered velocity impulses from continuous direct wind and pressure rates. Check AddWindImpulse and AddPressureDelta independently. Require a real caller before extending unused channels. |

**Reuse limits.** CompSingleFieldFan, HumidityDevices, GasTanks, GasPump,
VentShaft, VentShaftOpening, HeatedFloorMat, JetTransport and AirMoverTransport
match the archive byte for byte. Use these in place. Recovery scheduling,
migration and save code have changed or moved. Trace GeneralDuct through
BoundedMap, GeneralActiveHardware, NormalRecovery, RecoveryVent and RecoveryLoad.
A candidate classification alone cannot admit hardware. GeneralBoundedHardware
checks unique nodes per grid, distinct room ports, floor or cardinal wall
geometry. Each cowl must match its own grille by id, grid and key.
NormalRecovery excludes shafts and jets. Preserve the v1 to v4 readers when
adding device kinds.

The archive-only `Simulation/LocalAtmosphereEngine.B05RealJet.cs` assumes
two open grilles, eight nodes and a fixed footprint. Extract negative cases
from `Tests/RuntimeRegression/inspect_b05_jet_rollback.py`, timing questions
from `inspect_b07b_jet_paced.py` and mixing checks from `audit_b10_jet_mixing.py`
and `audit_b10_jet_exterior.py`. Keep trial flags and harnesses archived.
B08 duct-fan controls do not establish standalone fan support.

### Stage 5 - events and external interfaces

[RecoveryFallback](../1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.RecoveryFallback.cs)
currently drains queued work before Legacy takes over. Ordinary re-entry
requires 2,500 quiet ticks. Retain this control until each replacement passes.
A successful handoff counts as fallback coverage only.

| Priority | Reuse and remaining work |
| --- | --- |
| 5A Explosion, required directly | ExplosionPatches and ExplosionAtmosphereResolver match the archive. Reuse profiles and LocalAtmosphereEngine.ExplosionPressure. Capture impulse, pressure residue and affected cells once at the event tick. Check isolated and chained blasts, wall/duct destruction, backlog and save during the hold. |
| 5B Tornado | LocalForcings tracks moving vortex owners. Replay the path over represented ticks, including movement, destruction and expiry. |
| 5C Orbital beam | LocalForcings records start, center and duration. Check partial intervals, overlap, heat and termination across reload. |
| 5D Gravship hull air | Vacuum and pendingShipAir own delayed application. Check capture and restore on map transitions, including gas, heat and oxygen. |
| 5E External air movers and step listeners | AtmosphereInterface.AirMovers, LocalAtmosphereEngine.AirMovers and AtmosphereGasManager.AirMovers remain available. Verify pending and completed transfers, callback order and unregister. Persistent listeners can prevent re-entry. Document unsupported integrations. |

**Early safety check before combat trials.** [TR-0008c](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/plan/phase3.5-compatible-deflation/03-decisions-and-backlog.md)
reported loss of held explosion inputs on reload. Fixed for blast inputs on
2026-12-20, see the save note above. For 5B-5E, test safe
handoff and re-entry after the cause clears if direct support is deferred. Record the
remaining limits for the owner before inviting testers.

### Verification and Stage 6 exit

- For each row, use existing source-linked tests first. Extend
  `Tests/ElapsedTime/Sources` (BoundedWind, OrderedInputs, OxygenSave, PendingSave),
  `MapAdmission`, `VentMap` and `Transfer` (Migration, VentHistoryCases, QueueCases,
  RecoverySaveCases, ExitCases) selectively. Keep negative controls. Use an
  isolated candidate for in-game tests before lifting each placement block.
- Check activation, normal operation, power/state changes, removal, destruction
  and save/reload with pending work. Compare equal inputs separately from
  matched elapsed play. Track source ticks, stored pressure, signed flow,
  cooling, wind, damage, actual gas delivery and remote cells. Reject before
  mutation. Never retry a partially applied interval with Legacy.
- Qualify one identified RW1.7 build on new and existing colonies, original
  duct symptoms, mixed buildings, power loss, combat, edits, reload and
  1x/fast/1x transitions. Require usable 1x play, all AO buildings available
  within the supported domain, no sustained original oscillation, unexplained
  loss, duplication, quarantine or broken save. Report queue growth, TPS,
  frame tails, worker cost and fallback duration where measurable. Faster
  speeds retain Legacy. The current TrialAutorun only covers 1x.
- Ask testers for build ID, map/save copy, DLC/mod list, settings, tick and
  speed, last action, expected and observed behavior, Recovery status and log.
  Triage reproducible failures before resuming formal phases. Distribution,
  upstream submission and release require separate decisions.

## Upstream dependencies (parked)

**RimWorld 1.6 support and package layout.**
[Upstream PR #5](https://github.com/h7lu/Atmosphere_Overhaul/pull/5)
is open at `33bfabd` and already proposes both the WebGPU move and a
1.7-only layout. Its first commit (`8cf4e0a`) separates the WebGPU move
if both versions must remain supported. Develop already loads WebGPU from
the mod root and still builds 1.7 from 1.6 sources.

The owner expects the upstream maintainer back in January 2027. Plan
independent fork work in the meantime. Recheck both PRs on feedback or
at the end of January. Silence during the absence is expected.

Keep the split layout until upstream merges a layout change. Then compare
the merged tree with develop, checking project and test paths, version
metadata, conditional Compat loading and native library lookup before
porting. If upstream declines or the proposal is still open at that review, return
any fork-only change to the owner. Reassess if
[PR #10](https://github.com/h7lu/Atmosphere_Overhaul/pull/10) closes or
changes substantially. It remains open at `1831b72`.

## Fork setup and PR #7 evidence

[Fork PR #7](https://github.com/FennexFox/Atmosphere_Overhaul/pull/7) merged
at `7d4a5ff`. The maintenance refactor and its verification are complete.
Only this index and `.graphifyignore` changed between the sampled build and
merge. If cut or worker parity becomes necessary, check external measurement
first and stop before adding production instrumentation.

1. Stage 1 provides the source baseline at `1831b72`. Keep PR #10 review
   changes on stage1/duct-recovery and bring accepted fixes back through
   upstream-ready. Exclude fork default commit `c8931bd` from submissions.
2. Fork setup (steps 3 and 4) enables Recovery for missing settings, preserves
   explicit settings and provides a separate [trial runner](../Tests/TrialAutorun/README.md).
   Legacy remains the path above 1x. Leave historical build flags archived.
3. **Step 5 complete on refactor/duct-maintenance.** From develop at
   `21d8f98`, split the map component (`480e6dd`) and local engine (`115addc`),
   isolated diagnostic readers (`49a60a2`), folded the always-direct request
   (`b6d9f69`) and keyed the notices (`261546d`). No layout or save changes.
4. **Step 6 verification, 2026-12-17.** RW1.7 Release built at baseline, after
   each step and on repeat. All 12 managed results matched throughout.
   AffinePortLayout 79 and NativeDuctPreparation 17 (case-insensitive
   pass lines, including group summaries), CoupledPressure 3 groups,
   GuardedPortBlock 29, DynamicGuardedSolve 15, DuctPreparationIdentity 8,
   DynamicOperatorEpoch 6, DynamicNativeTransaction 4, AtmosphericSupport
   51 assertions, ElapsedTime Sources 46, MapAdmission 14 and Transfer 43.
   Sources and Transfer used the game Scribe assemblies.

The final stage-1 smoke log has no room or grille samples. For a matched
comparison, we ran the same external sampler on `21d8f98` and `261546d` with
copies of AO_Trial_Tiia. Both loaded WebGPU/FP32 from root `Native/WebGpu`
and restored Recovery at tick 5,212,987 with no pending cuts.

Both 1x runs advanced from 5,212,988 to 5,216,588 without Recovery faults or
quarantine. All 12 observation ticks matched (252 room and 84 grille
samples, identical keys and room cell counts). Using parity.py, the maximum
difference in mean pressure outside the freezer was 4.5 Pa (guide ~45 Pa).
Freezer pressure min/mean/max went from -324/661/1,457 to -219/475/1,386 Pa,
inside the historical -1,155 to 1,608 Pa span. The largest individual
differences were 1,273 Pa and 4.1 °C in the freezer, and 0.933 Q at a grille.
Neither run recorded cut counts or worker timings, so the historical
590-cut and performance checks remain unverified. Both logs contained the
same 22 startup error lines, including two existing AO_WallFan indicator errors. No new error lines appeared. Local evidence is under
`AO_DevTools/artifacts/duct-maintenance-261546d`.

## Historical research

Use the [Phase 1-3.5 research index](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/README.md)
on `archive/phase35-trial-final` for historical decisions, evidence and
scripts. All 450 archived Markdown files matched that revision by relative
path and Git blob ID before removal from develop. Historical instructions
apply only to that checkout.
