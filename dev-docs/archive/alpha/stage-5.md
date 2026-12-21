# Stage 5 - events

Finished record, moved verbatim from the former dev-docs/README.md on 2026-12-20.
"Above" and "below" refer to that page. Next steps written here are historical.
Current rules and limits are in [ducts.md](../../ducts.md).

## Saves during a Legacy handoff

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

## Stage 5A explosions

2026-12-20, on top of 37d26d5. An explosion used to hand the map to Legacy.
Recovery now takes blast wind and pressure residue into its cuts, like its
other inputs. A queue with an explosion is saved as AOQ5. Older readers stay.

Native at 1x, core 100AE23C36CD, a copy of Tiia. The bomb had its normal
strength and no damage, in a 10-cell duct room with 12 cuts queued. Then four
bombs of 800 damage, 10 ticks apart, broke a granite wall and 6 of 58 duct nodes.
Legacy was switched on at the load, so its ducts already oscillated.

| | Recovery | Legacy |
| --- | --- | --- |
| Before the bomb, room pressure and largest flow | 3 Pa, 0.30 Q | 6,999 Pa, 37 Q |
| One bomb, room pressure 900 ticks later | 8 Pa | 8,118 Pa |
| One bomb, room temperature 900 ticks later | 30.2 C | -3.5 C |
| Chain, peak stored pressure on the map | 72,942 Pa | 80,928 Pa |
| Chain, room temperature about 870 to 900 ticks later | 254 C | 46 C |
| Remote room | Unchanged | Unchanged |

Without a bomb the room stayed at 22.4 C. Blast wind and residue that the
producer made equaled what the cuts applied (one bomb 486.321 and 0.084, both
with the chain 7,938.354 and -19.490). In Legacy the single bomb
produced the same amounts. Mean worker time was 82.7 ms per cut with the bomb
and 86.7 ms without. Recovery kept the map throughout.

Saves 8 and 200 ticks after the bomb and 60 ticks after the chain loaded in a
new process and ran 600, 600 and 1,800 ticks. The pending wind (486.321) and
residue (0.454) were applied once. Air above 120 C is saved as 120 C, an
existing limit that also applies to Legacy.

Two earlier builds quarantined in the chain. Both causes are fixed:

- The first hot cut reached 222 Q, above the 200 Q working limit.
- The relief ended on the first calm cut. The hot air then moved again, at
  6.0 Q in one run and 8.3 Q after a load, above the ordinary 4 Q screen.

Source-linked cases cover cut, single application, a blocked cell, damaged
queues, the open blast in a save, and the relief limits. The seven suites,
GuardedPortBlock, VentMap and the turbojet check passed. Not checked in game:
an explosion beside a running turbojet, during a handoff, or that reaches the
600-cut limit. Logs: AO_DevTools/artifacts/explosion-direct.

Review fixes for PR 23: a load started the relief over, with a new 2,000 Q
phase and a new 600-cut deadline. A jet running with every grille shut kept an
old calm count. A relief that ended with every grille shut left the 2,000 Q
limit to a later jet. Flow above 200 Q beside a running jet had no deadline.
Checked by source-linked cases and the suites above, not in game.

## Stage 5B tornadoes

2026-12-20, on top of 2b613bc. A tornado used to hand the map to Legacy.
Each Recovery cut now keeps its own sample of every tornado.

Native at 1x, a copy of Tiia. One tornado at full strength started 30 cells
east of the 10-cell duct room and moved west through it at 3 m/s, for about
1,320 ticks. Legacy was switched on at the load, so its ducts already
oscillated. The first two columns used core AD678091A98C, the others
B530908123EC.

| | Recovery | Legacy | Recovery, no roof | Recovery, half roof |
| --- | --- | --- | --- | --- |
| Room pressure before | 7 Pa | -587 Pa | 7 Pa | 7 Pa |
| Largest sampled room pressure | 291 Pa | 40,545 Pa | 11,045 Pa | 5,567 Pa |
| Largest sampled flow | 11.4 Q | 133 Q | 9.9 Q | 9.7 Q |
| Room temperature range | 21.1 to 22.7 C | -65.9 to -1.0 C | 20.8 to 23.6 C | 20.4 to 23.5 C |
| Room pressure 1,800 ticks later | 9 Pa | 74 Pa | 1 Pa | 2 Pa |
| Roofs and buildings lost | 39, 5 | 39, 7 | 39, 31 | 39, 23 |

In every Recovery run 200 cuts applied the tornado, and each sample matched the
registered tornado at its end tick. The ordinary limits returned 478 ticks
after the tornado. Mean cut time was 62 to 65 ms during it and the longest
queue was 11. A remote room stayed within 0.3 C of its start in all runs.

A save in the middle of the path and one just after the end each loaded in a
new process. The first applied the remaining 100 cuts without a mismatch. The
limits returned 478 and 535 ticks after the tornado.

The first run without a roof quarantined with "Missing complete bounded duct
enclosure" before the tornado arrived. The check before a cut refused a duct
room that was open to the sky. A room in that state now has no coarse group.
Those groups are only checked, not used, by the Recovery solve. Partial roof
loss failed the same check. Before 5B the handoff hid this from a tornado.

Source-linked cases cover capture, the path of late cuts, the save format,
damaged records, the relief, and rooms without a roof. The seven suites,
GuardedPortBlock, VentMap, CoupledPressure, the repaired Support suite and the
device checks passed. Not checked in game: two tornadoes at once, one removed
during a backlog, one beside a running jet, or a hit that breaks ducts. Logs:
AO_DevTools/artifacts/tornado.

Review fixes for PR 24: 600 cuts with every grille shut ended the relief of an
explosion or tornado without a check. It now waits for an opening. A closed cut
with a blast beside a tornado or jet left the blast to the next cut. Checked by
source-linked cases and the suites above, not in game.

## Stage 5C orbital beam

2026-12-20, on top of cc1c771. An orbital power beam used to hand the map to
Legacy. Each Recovery cut now keeps its own sample of every burning beam.

Native at 1x, a copy of Tiia, core DC25B451EF08. Two 600-tick beams, 301 ticks
apart and started inside a cut, struck outdoors 28 and 29 cells from a 10-cell
duct room. An outdoor grille of the same ducts was 7 cells from the first one.
Legacy was switched on at the load, so its ducts already oscillated.

| | Recovery | Legacy |
| --- | --- | --- |
| Room pressure during the beams | -1,492 to 463 Pa | -41,040 to 37,095 Pa |
| Room temperature during the beams | 19.4 to 22.6 C | -51.6 to 52.2 C |
| Largest sampled flow | 10.3 Q | 184 Q |
| Lowest mean oxygen in the room | 12.5% | 10.0% |
| Centre of the first beam | 3,000 C, ground 1,500 C | 3,000 C, ground 1,492 C |
| Roofs and buildings lost | 17, 6 | 18, 5 |

All 150 cuts with a beam matched the beams at their end tick, and Recovery
kept the map. The ordinary limits returned 608 ticks after the beams. Mean cut
time was 71 ms and the queue was at most 18, which was already so before the
strike. The remote room stayed within 0.3 C in both runs.

A save with both beams burning and 8 cuts waiting, and one just after the end,
each loaded in a new process and ran on in Recovery. The load registered both
beams with their old start ticks and did not repeat the blast. The limits
returned 664 and 737 ticks after the beams. The tool marked the first cut of
that load, because it had not read the beams yet. Its ages were right.

A beam on the duct room itself quarantined the map in its first cuts: 3,978 Q
against the 2,000 Q limit. An uncommitted build without that limit computed
two such beams to the end. Its largest sampled flow was 7,038 Q in one sample,
then under 60 Q, and the room reached 194 kPa against 545 kPa in Legacy. Whether
such a flow is sound is not shown, so the limit stays and such a beam goes to
Legacy (core E9F8F68DF020). The map was handed over 58 ticks after the strike,
and Recovery returned 2,504 ticks after the last beam, with the room still near
2,000 C. A save in the tick of the strike loaded with the handoff pending,
completed it and returned in the same way.

Source-linked cases cover capture, beam ages in late cuts, onset, oxygen, roofs
and walls, cut length, the save format, damaged records, the relief and the
distance to a duct room. The seven suites, GuardedPortBlock, VentMap,
CoupledPressure, Support and the device checks passed. Not checked in game: a
beam beside a running turbojet or tornado, one that breaks a duct while
Recovery runs, or a load of a Legacy map during a beam. Logs:
AO_DevTools/artifacts/beam.

A PR review then found that a cut that already waits runs on the rooms as they
are at its launch, so a room that closes near the beam in that time would still
take the beam. Such a cut now leaves that beam out (core 775BB8631A76). Offline
cases cover it. It was not reproduced in game. The opening blast of a waiting
cut still runs, like any other explosion.

## Stage 5D gravship hull air

2026-12-20, on top of f956444. A landing used to hand the map to Legacy, and a
save before that lost the hull air or was refused. Recovery now seeds the hull
between two cuts, by the Legacy rule, once the hull is in its masks.

Native at 1x, a copy of Tiia, core 0036658A21A9. A ship of 84 cells, with a
35-cell cabin, an open deck and one duct with a grille on each, was built on
the map, launched with the game's own code and placed 403 ticks later by the
game's own placement call. The trial replaced the measured cabin air with 424
hPa, 40 C and 16% oxygen. The map had 824 hPa. The launch and landing scenes
and a flight over the world map were not part of it.

| Cabin after the landing | Recovery | Legacy |
| --- | --- | --- |
| Seeded | -20,000 Pa, 40 C, 16% | -20,000 Pa, 40 C, 16% |
| 13 ticks | -8,579 Pa, 48.6 C | -8,573 Pa, 48.7 C |
| 45 ticks | -1,566 Pa, 53.6 C | -1,548 Pa, 54.6 C |
| 1,509 ticks | 3 Pa, 43.5 C, 17.0% | 3 Pa, 43.6 C, 17.0% |
| Largest sampled flow on the map | 16.7 Q | 261 Q |

Legacy was switched on at the load, so its home ducts already oscillated.
Recovery kept the map through the launch and the landing, seeded 35 cells once
and took the open deck to ambient air. The ordinary limits returned after 657
ticks. Mean cut time was 65 ms and the queue was at most 2.

A save in the tick of the landing, which settled it first, and one 63 ticks
later each loaded in a new process and ran on in Recovery without a second
seed. The first one drove 227 Q in one cut after the load, which the limit for
explosions allowed. Their limits returned after 731 and 740 ticks.

With 16 grilles already on the map, the same landing with two more quarantined
Recovery on the next tick ("Unsupported registered general device geometry").
The same check stood before this stage. The [next section](#stage-5d-landing-above-the-limits) fixes it.

Source-linked cases cover the boundary, a single seed, cells by cabin, deck and
wall, two ships, Legacy, a new map, a handoff and the relief. The seven suites,
GuardedPortBlock, VentMap, CoupledPressure, Support and the device checks
passed. Not checked in game: a full flight to another map, a vacuum map, a
breached cabin, or a ship with fans. Logs: AO_DevTools/artifacts/ship.

## Stage 5D landing above the limits

2026-12-20, on top of the hull air change. A duct map above 16 grilles and
cowls now goes to Legacy instead of quarantining Recovery.

Native at 1x, the same map and ship, core 1FC897957B9B. The map had 16 grilles
and the ship brought two more.

| Trial | Result |
| --- | --- |
| Landing | Handed over on the next tick. Cabin seeded once at -20,000 Pa, then -8,345 Pa at 17 ticks and 3 Pa at 1,800 |
| Three grilles removed | Recovery came back within 2,500 ticks and reached its normal limits in about 16 |
| Save in the landing tick | Handed over, then saved. The load stayed on Legacy without a second seed |
| Landing within the limit, no save | Recovery kept the map and seeded on the next tick. Limits returned after 657 ticks, queue at most 4 |

In both handovers the running cut held the only waiting inputs, so the return
of queued cuts was checked offline only. A source-linked case compares it with
a map that never queued them, for heat, water, mist, mixing, wind impulses,
ground heat, blasts, point volumes and oxygen operations. Sampled shafts,
tornadoes and beams are not returned. Since Stage 5E captured mover steps return too. Another covers the release,
the save boundary, the cause and the 16 and 1,024 limits. All offline suites
and device checks passed. Logs: AO_DevTools/artifacts/ship/over-limit.

## Stage 5E air movers and step listeners

Another mod's air mover and the two step events no longer hand the map to
Legacy. Each cut seals the steps of every registered mover. The Recovery
order is StepPreparing when a cut is sealed and StepApplied when it is paid,
both with the cut's end tick. A cut with a mover that is not a jet arms the
jet relief. A queued plain mover step saves in AOE9, which adds an exhaust
flag to each step. Queues of jets alone still write AOE6.

Game check on build `fc50bf235ef1`, AO_Trial_Tiia at 1x, 2026-12-21. A trial
mod registered a mover in a 10-cell duct room, owned by its floor grille,
1.5 m³ per tick, 500 Pa rise, with RotStink at the inlet.

| Run | Phases | Result |
| :-- | :-- | :-- |
| Recovery | listeners 600 ticks, mover for 100.5 ticks, then indefinite for 600, save, unregister, 600 more | Kept the map. Relief began within 9 ticks of each start. It ended 117 ticks after the finite mover was registered and 14 ticks after the unregister. Gas moved, the outlet took 20 of 255. Max 0.6 Q, queue 2, cut mean 64 ms |
| Load of that save | indefinite mover, unregister, 600 ticks | Kept the map, relief armed again. Queue rose to 15 in the slow first ticks after a load |
| Legacy | the same phases | Ran, with the room swinging to -42,520 Pa and -92 °C. Recovery stayed within 13 Pa |

Listener series: every StepPreparing and StepApplied came 6 ticks after the
last with elapsed 6, and the elapsed sum equalled the span in all phases of
all runs. Recovery reports the cut's end, 8 ticks behind the game, and Legacy
its launch, 2 ticks behind.

Source-linked cases: mover capture (finite, unregistered, despawned owner),
admission with a mover and with listeners, and the AOE9 round trip.
Not checked: blocked ports, owner despawn in game, several mods at once,
and listeners that change devices. Evidence is in `AO_DevTools/artifacts/ext`.

Review fixes. A listener that starts a handoff before an idle cut now stops
that cut instead of quarantining the map, and listeners run before the idle
cut's device commands are read. A handoff above the limits returns queued
mover steps to Legacy, oldest first. Covered by an admission case and the
returned-inputs case. A rerun of the Recovery phases on build `7af285046900`
ended OK: the slow first ticks after the load handed the map to Legacy for
falling behind, it came back after the calm wait, and the listener series
stayed contiguous with elapsed 6 through every phase.

## Stage 5 integration regressions

The five fixes on `fix/stage-5-integration` were checked offline on top of
`42d2dc8`. MapAdmission verifies that a listener registering the 17th grille
leaves the waiting cut unclaimed for Legacy. The oversize and listener save
fixtures each preserve 18 elapsed ticks across an in-memory Scribe round trip,
including fallback for older saves. AffinePortLayout checks blast flow expiry
at 599, 600 and 601 closed cuts with concurrent forcing. The tornado fixture
checks that a beam excluded by the launch geometry does not rearm relief.
Sources, Transfer, VentMap, held explosion and shaft checks also passed.

RimWorld 1.7.5041 rev1065 at 1x, PR build `a404ccd` (core MVID
`56305f9f-b46e-4a2e-98cd-df60737fd304`), isolated Tiia profile.

- **Stock save and fresh-process reload passed for both handoffs.** The
  oversize landing saved the committed tick (5214888). With the first Legacy
  launch deliberately delayed to 5214906, the reloaded map spent 18 ticks and
  cleared the anchor. The pending listener handoff saved the last callback
  tick (5213112) separately from the last observed cut (5213106). Its first
  Legacy callback received the expected 90 elapsed ticks after reload.
- **Late listener edit passed in game.** The listener registered the 17th
  grille with 12 waiting cuts. On the next tick all 12 returned to Legacy,
  and the map stayed out of quarantine.
- **Controlled in-game relief checks passed.** Direct calls to the loaded
  closed-cut method returned 2,000 Q at cut 599 and 200 Q at cuts 600 and 601,
  with a mover, tornado, beam, or no concurrent forcing. A beam sample
  injected before preparation on the live map was filtered by the closed room
  geometry and left relief unchanged. The open-geometry control was accepted.
  Natural play with sustained forcing over 600 closed cuts or a live orbital
  strike was not tested for these two fixes.

Build record and logs: `AO_DevTools/artifacts/stage5-pr28-20261221-084408`.

## Joining rooms at 1,495 Pa, grille trace

2026-12-21, develop 0582f5a (DLL SHA-256 C964891DB2DD), Native at 1x on a copy
of Tiia, with a trial assembly that logs each grille's loss, throttle, port and
duct node pressure on every cut. The 169-cell room was raised by 1,800 Pa to
1,495 Pa and a FloorVentGrille placed at (91, 213), as in the
[Stage 4 runs](stage-4.md#joining-rooms-at-different-pressures-2026-12-20).

| Cut | New grille Q | Loss z | Throttle | Port minus node Pa | Room Pa |
| --- | --- | --- | --- | --- | --- |
| 1 | 33.7 | 6.4 | 0.57 | 1,231 | 654 |
| 2 | 5.5 | 79.4 | 1 | 598 | 621 |
| 3 | 3.9 | 91.4 | 1 | 487 | 458 |
| 4 | 8.7 | refused | | | |

The loss follows the mean of the last two flows, so a large first cut makes
the next two carry far less than the steady law (about 13 Q at 598 Pa), and
the flow rebounds as the mean falls. The fourth cut was refused by the 4 Q
transport screen and the map quarantined. The duct node rose only 130 to 260
Pa, so most of the difference stayed across the new grille. Log:
AO_DevTools/artifacts/limits-join/join-1495-detail.log. The game folder was
restored afterwards.

## Joining rooms without limits and with the refined loss

2026-12-21, branch claude/project-thread-bl4say on top of ab14119, uncommitted
working tree. Same save, room and grille cell as the trace above; the room was
raised by 1,800, 2,200 and 2,500 Pa. Native at 1x. Largest grille flow on the
new grille per cut after placement.

| Build | Room before | Cut 1 | Cut 2 | Cut 3 | Cut 4 | Cut 5 | Quarantine |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Limits removed | 1,495 Pa | 33.7 Q | 5.5 | 3.9 | 8.7 | 5.0 | No |
| Limits removed | 1,894 Pa | 39.0 Q | 4.8 | 4.5 | 13.3 | 6.7 | No |
| Limits removed | 2,194 Pa | 42.4 Q | 5.1 | 4.6 | 17.3 | 7.8 | No |
| Refined loss | 1,495 Pa | 12.8 Q | 11.8 | 9.8 | 8.5 | 6.9 | No |
| Refined loss | 1,894 Pa | 14.9 Q | 13.7 | 11.7 | 10.4 | 8.6 | No |
| Refined loss | 2,194 Pa | 16.3 Q | 15.1 | 13.0 | 11.7 | 9.9 | No |

Without limits the old loss rebounded and settled after about 20 cuts. With the
refined loss the flow fell with the room pressure and the room reached 0 to 10
Pa after about 110 ticks. The only errors in the logs came from other mods.
Logs: AO_DevTools/artifacts/limits-join/nolimit-join-plus*.log and
lossfix-join-plus*.log.

Legacy side check, same save with Duct Recovery off, no bomb, 900 ticks from
load, in the 10-cell duct room used for explosions:

| Law | Room pressure range sampled | Largest flow | Room temperature at 900 ticks |
| --- | --- | --- | --- |
| Old | -8,104 to 4,375 Pa | 96 Q | -29.6 C |
| Refined | -7,681 to 11,337 Pa | 86 Q | -27.3 C |

Logs: legacy-oldlaw.log and legacy-newlaw.log in the same folder. The game
folder was restored after each set.

## Beam on a duct room without the handoff

2026-12-21, on top of 673e3ab with the handoff removed (uncommitted), Native at
1x on a copy of Tiia. Two 600-tick beams, the first at the centre of the
10-cell duct room and the second 8 cells away 301 ticks later, as in the
[Stage 5C trial](#stage-5c-orbital-beam).

| | Recovery | Legacy |
| --- | --- | --- |
| Largest flow, one sample at the strike | 7,012 Q | 2,361 Q |
| Largest flow afterwards | about 30 Q, one sample 193 Q | 33 to 83 Q |
| Highest room pressure | 196 kPa | 667 kPa |
| Room pressure near 0 after | about 75 ticks | more than 450 ticks |
| Room temperature at the end | 1,491 C after 4,200 ticks | 1,979 C after 1,800 ticks |

Recovery kept the map with no quarantine, and the pressure it made and paid
matched (105.192). Mean cut time was 67 ms during the beams and 61 ms after.
The strike sample matches a loss linearized at the cold pressure of the cut
before the beam heat; this is an estimate, not checked with finer steps.
Logs: AO_DevTools/artifacts/limits-join/beam-over.log and beam-overlegacy.log.
The game folder was restored afterwards.

## Events without limits, against Legacy

2026-12-21, 485a4eb, Native at 1x on a copy of Tiia, with the Stage 5 trial
tools adapted to the removed relief and kept from saving. Legacy was switched
on at the load, so its ducts already oscillated. Each pair used the same
script as its earlier Stage 5 or Stage 4C run.

| Run | Solver | Room pressure range | Room temperature range | Largest flow | Quarantine |
| --- | --- | --- | --- | --- | --- |
| One bomb, 900 ticks | Recovery | -62 to 280 Pa | 21.7 to 37.5 C | 17.6 Q | No |
| One bomb, 900 ticks | Legacy | -12,500 to 11,905 Pa | -30.3 to 31.9 C | 103 Q | |
| Four 800-damage bombs, 1,800 ticks | Recovery | -396 to 63,050 Pa | 151 to 727 C | 77.5 Q | No |
| Four 800-damage bombs, 1,800 ticks | Legacy | -32 to 116,229 Pa | 72 to 506 C | 133 Q | |
| Tornado through the room | Recovery | -541 to 380 Pa | 21.4 to 22.6 C | 12.5 Q | No |
| Tornado through the room | Legacy | -14,724 to 35,273 Pa | -56.9 to -21.5 C | 140 Q | |
| Indoor jet 0 to 100%, 300 ticks | Recovery | peak 5,232 Pa | | | No |
| Indoor jet 0 to 100%, 300 ticks | Legacy | peak 3,772 Pa | | | |

Recovery made and paid the same blast pressure and wind. The bomb chain broke
the wall and 5 of 58 duct nodes in both runs. The jet peak equals the Stage 4C
value and falls in the first full cut; the Recovery jet went out within 300
ticks, the Legacy one did not. Mean cut time stayed between 62 and 85 ms.
Logs: AO_DevTools/artifacts/limits-join/ev-*.log. The game folder was restored
afterwards.

