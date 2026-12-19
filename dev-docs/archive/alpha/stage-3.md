# Stage 3 - wall grilles and hidden ducts

Finished record, moved verbatim from the former dev-docs/README.md on 2026-12-20.
"Above" and "below" refer to that page. Next steps written here are historical.
Current rules and limits are in [ducts.md](../../ducts.md).
The first wall grille trials are with the pump in [stage-2.md](stage-2.md).

## Stage 3A opening diagnosis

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

## Stage 3A scratch initialization trial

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

## Stage 3A adoption and late opening check

**Stage 3A adopted for Alpha.** Merged d7f4eee in 46fa095 on
codex/recovery-gas. The scratch guess applies only during existing
warm-up. Release, Transfer, MapAdmission and inventory passed after
integration. a664717 also checks that a closed port and a separate
flowing component remain unchanged.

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

## Stage 3B save migration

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

RW1.7 Release built. Transfer passed offline (18) and with installed
Scribe (44), including real XML through LoadingVars, reversed order,
parallel fan chains and unique hidden flow. External alpha-3b-restore
under AO_DevTools/artifacts also replayed the 108 untagged rows from
each of AO_Test.rws (75fdd53f) and its backup (b929cbf6) on a reconstructed
hidden graph. Temperature, vapor, mist, oxygen and both oriented flows
matched after load and a tagged Scribe round trip with reversed node
order. This tested the Legacy XML path through LoadingVars.

## Stage 3B layered Recovery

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

## Stage 3B Native checks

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

## Stage 3B load timing follow-up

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
