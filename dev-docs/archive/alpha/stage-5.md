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
