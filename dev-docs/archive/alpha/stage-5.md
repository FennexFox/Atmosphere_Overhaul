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
