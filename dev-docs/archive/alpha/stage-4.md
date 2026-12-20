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

In the 1,495 Pa run the new room read 654, 622 and 458 Pa after the first
three cuts. The fourth reached 8.7 Q at the new grille and was refused. The
room on the other side was not recorded, so the remaining pressure difference
is unknown.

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

## Stage 4C turbojet

On feat/recovery-turbojet over 8fe1a65 (2026-12-20). Seven source-linked
suites, the held-save check and `python Tests/RecoveryDevices/turbojet.py`
passed. The last one runs the production rate update on detached fields for
seven windows and compares the rates with the jet law:

| Fixture at 100 cell volumes per 6 ticks | Accepted flow | Peak Pa | Largest law defect |
| --- | --- | --- | --- |
| Open air, one or two jets | 99.1% | 931, 1,033 | 4E-8 |
| Two closed rooms, one jet or three | 87.4%, 71.3% | 11,282, 25,433 | 4E-7 |
| 49-cell closet to open air | 33.2% | 67,774 | 2E-8 |

Native at 1x, DLL SHA-256 24AC5AB9E22C, a copy of Tiia with seven open
grilles, one continuous script. Peaks are the largest |p| of one cell.

| Step, ticks | Map peak Pa | Peak at a grille Pa | Grille peak Q | Ticks per second |
| --- | --- | --- | --- | --- |
| No jet, 900 | 1,073 | 9 | 0.62 | 54 |
| Outdoor jet 2 cells from a grille, 100%, 2,400 | 1,740 | 299 | 5.36 | 51 |
| Same after save and load, 900 | 1,549 | 316 | 4.54 | 49 |
| Plus a jet in a 492-cell room, 25%, 900 | 1,484 | 298 | 4.55 | 51 |
| That jet at 100%, 900 | 7,968 | 297 | 4.91 | 50 |
| Plus two more outdoor jets, 100%, 900 | 2,136 | 296 | 4.06 | 49 |
| One jet rotated, then one removed, 600 | 2,127 | 296 | 4.42 | 47, 51 |
| All stopped, 1,500 | 1,426 | 240 | 3.40 | 54 |
| Quiet, 900 | 1,346 | 12 | 0.31 | 55 |

No quarantine or handoff, and the queue stayed at 2 cuts or fewer with jets.
The save of this run held no queued cut. The run of the previous build
(4D406115BDE3) held two with 36 jet steps each, and one was still queued after
loading. The ordinary limits returned on the first cut after the last jet
stopped. The indoor jet went out by itself at 100%, as under Legacy in an
earlier probe, where that room peaked at 2,516 Pa. It reached 4,283 Pa in the
previous build and 7,968 Pa here. See the indoor runs below. Grille flow near
the jet changed sign 109 times over seven grilles in the second step
(threshold 0.05 Q).

Solver time per 6-tick cut, 100 ms available at 1x, same colony, profiler on:

| Build | No jet ms | One jet at 100% ms | Four jets at 100% ms |
| --- | --- | --- | --- |
| 4D406115BDE3 | 65 to 69 | 95 to 100 | Not measured |
| CBC447220526, factor kept when only the source changes | 65 | 67 to 74 | 95 to 104 |
| 24AC5AB9E22C, jet mixing on indexed arrays | 59 to 64 | 67 to 70 | 64 to 72 |

- The first build filled the 48-cut queue twice with one jet at 100% and handed
  the map to Legacy. The second ran one jet for 15,000 ticks with at most 3
  queued cuts, but four jets reached 43 in 2,250 ticks.
- The final build ran four jets for 9,000 ticks with at most 3 queued cuts. After
  about 5,000 ticks only three jets were left on the map. Existing wind code
  takes 30% of a jet's hit points for each pawn it sucks in and 10% to 40% for
  each item. The last pawn went in shortly before, but the trial did not log
  the hit points.
- Each solver window refreshes the jet source. The operator epoch took that as
  a new operator and factored it again, 7 times per cut. The factor does not
  read the source, so it is now kept. A new affine case gets identical bits
  from a kept and a fresh factor in both backends.
- The jet mixing looked up two dictionaries for every path cell of every
  substep. The array version gave identical bits in 300 random cases (one-off
  comparison, kept in AO_DevTools).

Review fixes after these runs, 6CF55B8449D8: a mover step keeps whether a jet
of this mod submitted it, and cuts with every grille shut count toward the 600
cuts. All offline suites passed. This build was not run in game.

Indoor runs, 24AC5AB9E22C, same room, jet from 0 to 100% 300 ticks after
loading, every cut sampled for 300 ticks:

| Fresh process, worker delay per cut | Runs | Peak Pa | Jet steps in the solver after | Out within 300 ticks |
| --- | --- | --- | --- | --- |
| None | 3, and one before a failed reload | 5,232 in all | 28 to 51 ticks | 3 of 4 |
| 30 ms | 3 | 5,232 in all | 172 to 199 ticks | 0 of 3 |

- The peak is the first full cut and does not depend on solver speed. Air and
  jet input use game ticks only. The jet reads oxygen from the last finished
  cut, so a backlog delays its flame-out.
- The jet went out and relit several times as oxygen settled near the limits.
- 7,968 Pa did not come back, also not in one run from 25% to 100% (4,623 Pa).
  The earlier script did not sample every cut and can have missed peaks, so
  4,283 and 7,968 Pa are not comparable. The cause of 7,968 Pa is unknown.
- Explosions (two of these runs, and one more in a longer run) and roof
  collapses followed in the room. An explosion hands the map to Legacy by
  design.
- A second load of the same save in one process quarantined within two seconds,
  before any jet was placed: 4.42 Q at a grille that had 0.004 Q, limit 4 Q.
  Cause below.

The first launch of this script quarantined 660 ticks after loading: a cut
that spans several ticks leaves the gas its jets moved in the transfer list,
and the domain check refused it. Fixed, and covered in MapAdmission. One
colony, one machine. Logs: AO_DevTools/artifacts/turbojet.

## Second load in one process (2026-12-20)

Test builds carried the tracked DBH DLL (4ECD06C0CA6F), which predates the
reload fix 094e5d1. Its controllers outlive the unloaded game, so a device that
runs at the same tick again divides its heat by 1 tick instead of 250. The
solver state, sealed inputs and flows of the first nine cuts were identical in
both loads. In the twelfth cut one DBH unit added 71.5 C instead of 0.29 C.

Native at 1x, plain Tiia copy, 300 ticks per load, core 6CF55B8449D8:

| DBH DLL | Loads in one process | Outcome |
| --- | --- | --- |
| 4ECD06C0CA6F, tracked copy | 2, in two processes | First load passed, second quarantined at 4.42 Q, both times |
| AC0EBFD8D6B7, current source | 3 | All passed |

`Tests/DbhHeatReload` fails with the tracked copy and passes with the rebuilt
one. The four [Stage 2](stage-2.md) reload quarantines ran code without the
fix and fit this cause, but were not repeated. MapModeFramework ended the
process on leaving a game in two launches, so the trial removed that hook.
Logs and states: AO_DevTools/artifacts/second-load.

## Stage 4D heated floor mat

On feat/recovery-heated-mat at 687f7b5 (2026-12-20). Seven source-linked
suites passed. They cover capture, single application, a cell that closed
meanwhile, both saved formats, malformed records and edits around queued heat.

Native at 1x, core 2F8429E2E3D4, DBH B60B55F51C40, a copy of Tiia. One mat set
to 30 C in a 492-cell room at 24.3 C, power switched without a grid. The Legacy
column is the same script with Duct Recovery off.

| Step, ticks | Ground C, Recovery / Legacy | Air over the mat C, Recovery / Legacy |
| --- | --- | --- |
| On, 900 | 29.97 / 29.97 | 25.14 / 25.14 |
| Off, 600 | 29.96 / 29.96 | 24.77 / 24.76 |
| Removed, 600 | 29.94 / 29.94 | 24.65 / 24.64 |
| Placed again, on, 600 | 29.98 / 29.98 | 25.16 / 25.16 |
| Fire 6 cells away, 900 | 39.98 / 30.00 | 47.05 / 48.98 |

The ground never passed the target in Recovery, also when the mat was placed
with 11 and 31 cuts queued. Before the fire the Recovery run set the mat to
40 C and saved one queued cut with ground heat. The same process loaded it:
the ground reached 40.00 C once. The ground under the fire reached 176.88 C in
Recovery and 176.86 C in Legacy.

Fire on develop (408f0ca, core B2580B1A6101): Recovery quarantined 64 ticks
after the fire started ("Unsupported Normal recovery offer ... ground"). The
new build ran the same fire for 900 ticks without quarantine.

Worker time per 6-tick cut, mean ms, 100 ms available:

| Step | New build | Develop |
| --- | --- | --- |
| No mat, first 900 ticks | 106.5 | 82.6 |
| On, 900 | 77.4 | |
| Off, 600 | 80.5 | |
| Removed, 600 | 78.4 | |
| On again, 600 | 76.9 | |

The mat did not add measurable time. The first 900 ticks after a load were the
slow part and varied between launches. In an earlier launch, with the mat
placed 120 ticks after the load, the queue filled to 48 cuts and the map went
to Legacy 920 ticks later. The cause of the slow start was not checked. One
colony, one machine. Logs: AO_DevTools/artifacts/floor-mat.

Review fix for PR 21: between the worker's publication and the removal of the
cut, the mat counted the cut's heat twice and could skip one heating update.
Publication now marks the cut under the same lock that the mat reads. Checked
by a source-linked case and the seven suites, not in game.

## Stage 4E source API boundary

2026-12-20, on top of c8c4330. The public API accepts inputs that a Recovery
cut does not carry: pressure changes, and continuous sources of direct wind,
pressure, mist or ground heat. Nothing in this repository sends them,
compatibility code included. Other mods were not searched. Before this change
the API accepted such an input and the next cut quarantined the map. Now it
requests the existing handoff, waits in its buffer and is applied by Legacy.
Wind impulses and target wind were already carried and stay in Recovery.

Native at 1x, a copy of Tiia, a test mod calling the API:

| Input | Build before (c8c4330) | New build, core 9D2AAB610929 |
| --- | --- | --- |
| Wind impulse of 2 | Stayed in Recovery | Stayed in Recovery |
| Pressure change of 1 (1,000 Pa in one cell) | Quarantined after 4 ticks | Legacy after 54 ticks with 10 cuts queued |
| Direct wind source | Not run | Legacy after 4 ticks |

Legacy added the pressure once (318.7 to 1,318.7 Pa, room sum +1,000 Pa) and
Recovery returned after 2,506 quiet ticks. Saving during the second handoff was
refused and wrote no file, as with other mods' air movers. A source that stays
registered keeps the map on Legacy.

Source-linked cases cover the four source channels, the pressure buffer, the
held cell during an edit and the handoff. Not checked: loading a Recovery save
when another mod registers such a source during the load, and mist, pressure
and ground heat sources in game. Logs: AO_DevTools/artifacts/mod-inputs.

Review fix for PR 22: a live source still pinned its cell, so a wall built on
it before the handoff finished quarantined the map. Collection of a finished
cut also ran before the tick's cause check, so a new pressure change could pin
its cell the same way. Live sources no longer pin while a handoff is pending,
and a map edit checks for a cause first. Rates in queued cuts still pin.

| Wall built in the same frame as the input | 91555ca | Fixed build, core 3FD3717B027D |
| --- | --- | --- |
| Direct wind source, 10 cuts queued | Quarantined after 1 tick | Legacy after 66 ticks, source still registered |
| Pressure change, finished cut waiting | Not run, found in code | Legacy after 1 tick |

Legacy drops a pressure change whose cell is now a wall. The seven suites,
VentMap and the turbojet check passed. Logs: AO_DevTools/artifacts/mod-inputs/edit.
