# Stage 4 - remaining AO buildings

Finished record, moved verbatim from the former dev-docs/README.md on 2026-12-20.
"Above" and "below" refer to that page. Next steps written here are historical.
Current rules and limits are in [ducts.md](../../ducts.md).

## Stage 4A roof cowl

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

## Joining rooms at different pressures (2026-12-20)

Warm-ups now run again when terminals join, on fix/device-edit-pressure over
03daecb. Seven source-linked suites passed. Native at 1x on copies of Tiia,
plain FloorVentGrille at (91, 213), the case that quarantined at 8.2 Q. Room
pressure was raised by hand before placing the grille where noted.

| Room Pa at opening | Peak Q by cut | Outcome |
| --- | --- | --- |
| -305, natural | 8.2, 3.4, 1.0 | 900 ticks, removed and placed again, 900 ticks |
| -305, saved at 8.2 Q | 3.1, 1.0 after load | New process, 900 ticks |
| 795, raised | 21.0 peak | Normal screen on the third cut, 900 ticks |
| 1,495, raised | 33.7, 5.5, 3.9, above 4 | Quarantine |
| 1,896, raised | 39.0, 4.8, 4.5, 13.3 | Quarantine |
| 2,197, raised | 42.4, 5.1, 4.6, 17.3 | Quarantine, with an extra pressure warm-up since removed |

The natural case ran again on the final build, DLL SHA-256 1520E65D2968. The
save, load and 795 Pa runs used an earlier build, EA4A34E51D63, with the same
logic. Opening a closed grille and joining by pipe were checked only in
managed tests of the join rule. One colony, one cell. Logs:
AO_DevTools/artifacts/device-join.

## Stage 4B ventilation shaft

On feat/recovery-vent-shaft over f055866 (2026-12-20). Seven source-linked
suites and `python Tests/RecoveryDevices/ventilation_shaft.py` passed. They
cover source balance, blocked and one-sided rings, closure, removal, per-cut
capture, the AOE5 round trip and malformed saves.

Native at 1x, DLL SHA-256 7A13FD5BF68E, copies of Tiia. One shaft at (68, 191)
in a 331-cell room, with one floor grille added on an existing duct in that
room. Outdoor 22.9 C, room 16.5 C. The trial changed the roof to thick rock,
removed two buildings and switched the shaft's power on without a grid.
The Legacy column is the same script with Duct Recovery off.

| Step, ticks | Recovery peak Q | Legacy peak Q | Room mean Pa at the end, Recovery / Legacy |
| --- | --- | --- | --- |
| Fan, 900 | 0.85 | 121.6 | 6.8 / 6.5 |
| Closed, 400 | 0.79 | 225.8 | 7.7 / -59.8 |
| Passive, 600 | 0.82 | 282.7 | 7.8 / 77.9 |
| Fan, two ring cells walled, 400 | 1.11 | 188.0 | 19.8 / 111.4 |
| Removed, 300 | 2.06 | 163.3 | 25.7 / 30.6 |
| Placed again, fan, 300 | 1.44 | 239.5 | 20.1 / 99.8 |

Peaks cover every grille on the map, and Legacy already peaked at 127 Q before
the shaft was placed. After 900 fan ticks the highest wind in the room was
4.97 m/s in Recovery and 5.00 m/s in Legacy, and the air around the shaft was
at 22.8 and 22.7 C. Some Recovery grilles changed direction after edits. The
late rise to 2.06 Q in the removed step was not explained.

Two saves were loaded in new processes and ran 900 ticks: one with an empty
queue, and one with 13 queued cuts, 3 of them with the shaft (AOE5). Both
restored the same queue. No quarantine or handoff in any Recovery run. The
queue was already at 13 to 14 cuts before the first shaft was placed, and at
1 to 5 at the end of the 900-tick fan runs. One colony, one shaft. Logs:
AO_DevTools/artifacts/vent-shaft.
