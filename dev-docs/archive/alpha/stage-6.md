# Stage 6 - Playtest Alpha checks

Running record. The plan and the unit table are in
[alpha-plan.md](../../alpha-plan.md#stage-6-work). Current rules and limits
are in [ducts.md](../../ducts.md).

## S6-2 baseline

2026-12-21, b3ed320 (develop 18ca849 plus the summary window option), MVID
c119b130, Native at 1x on `AO_Trial_Tiia`, Recovery only, read-only, on
HomeFox. Every run held Recovery for every tick, with no quarantine,
handoff or refusal. Logs: `AO_DevTools/artifacts/trial-logs/s6-2-*.log`.

The residual is the largest row residual of the bounded solve over its
windows, in diagonal-scaled Pa. The ratio is final over initial residual for
the same cut. Cut time is the worker time per six-tick cut; the 1x budget is
100 ms.

### Quiet Tiia

Three runs of 3,600 ticks, 600-tick windows. Run 1 was the first after
deploy; the three runs agree.

| Window | Mean ms | p95 ms | Max ms | Queue max | Residual max | Ratio max |
| --- | --- | --- | --- | --- | --- | --- |
| 0-600 (after the checkpoint load) | 118-119 | 184-273 | 481-505 | 18-20 | 2.956 | 0.136 |
| 600-1,200 | 72-73 | 86-113 | 123-139 | 18-19 | 0.10 | 0.12 |
| 1,200-3,600 | 64-80 | 74-135 | 106-186 | 2-6 | 0.02-0.22 | 0.03-0.11 |

The load costs the first 600 ticks: the queue rises to about 20 and drains
by tick 1,200. Earlier single runs of 3,600 ticks gave means of 77 to 99 ms
for the same code, so compare builds over several runs.

### Many grilles, without the load

2026-12-21 to 22, develop ef8afe7, HomeFox, 1x, 600-tick windows, three
runs each. Scratch copies of `AO_Trial_Tiia` with floor grilles added on a
stride-3 lattice in its largest closed rooms, joined to its duct network.
"Load" is the first 1,200 ticks, "after" the rest (3,600 ticks for Tiia,
6,000 for the others). Ranges are over runs; p95 is the highest window.
Logs: `AO_DevTools/artifacts/trial-logs/grille-*.log`.

| Grilles | Mean ms, load | Mean ms, after | p95 ms, after | Max ms, load | Max ms, after | Fell behind |
| --- | --- | --- | --- | --- | --- | --- |
| 7 (Tiia) | 89-125 | 70-91 | 96-136 | 492-567 | 128-180 | never |
| 32 | 105-111 | 78-80 | 104-115 | 509-560 | 144-158 | never |
| 64 | 114-130 | 86-97 | 100-131 | 488-579 | 105-154 | once per run, within the load |
| 128 | 149-179 | 113-147 | 141-213 | 561-587 | 152-295 | twice per run |

- The load sets the max cut on every map, and inflates p95, queue max and
  residual max. It adds 5 to 13 ms to a whole-run mean. Judge headroom on
  windows after tick 1,200 only.
- The mean after the load is the headroom figure: above 100 ms the queue
  grows without end. 64 grilles is near the edge and 128 is over it, so the
  limit for this map and PC lies between them, below the size limit of 128.
- The 64-grille save was loaded with 20 cuts already waiting, and it had
  held 16 to 27 for 8,000 ticks when it was made. Its handoff during the
  load is therefore not from the load alone. Its "after" figures are the
  windows after re-entry, where the queue stayed at 2 to 12.
- The 128-grille map ran Recovery for about 40 to 60% of the ticks.
- 256 grilles handed over at once on the size limit, as intended.
- The first Tiia run after deploy was slower again (91 ms, queue 47 after
  tick 1,200); the other two gave 70 to 71 ms and a queue of 2 to 3.

### Events

The adapted Stage 5 harnesses (blast, storm and indoor jet, saving off),
each run twice, with 300-tick windows. Summary turned on through the dev
mod's settings file. Peaks and room values match the
[Stage 5 comparison](stage-5.md#events-without-limits-against-legacy).

| Run | Mean ms (worst window) | Queue max | Residual max | Ratio max |
| --- | --- | --- | --- | --- |
| One bomb, then four 800-damage bombs | 139-188 in the first window, 63-103 after | 25 and 45 | 41 at the chain, under 1 within 600 ticks | 0.13 |
| Tornado through the room | 114-154 in the first window, 59-86 after | 26 and 12 | 940 for about 600 ticks, 9 at tick 900, under 0.7 after | 0.22 |
| Indoor jet 0 to 100% | 111-134 before ignition | 23 and 13 | 2.956 before ignition | 0.136 |

- Bomb run 2 reached a queue of 45 of 48 during the first bomb, the closest
  to a full-queue handoff seen so far. A slower PC would likely hand over.
- The harness stops the jet 300 ticks after ignition, before its window
  closes, so no line covers the jet itself. [S6-4](#s6-4-m1-game-checks) ran
  the longer one.
- Jet run 2 caught fire (hp 425), run 1 did not.
- Both tornado runs logged a NullReferenceException ticking
  `AO_WindBorneThing`, from Combat Extended's suppression code on a carried
  pawn. AO with CE, not Recovery. It was not in the Stage 5 storm logs.

### Reporting threshold

Diagnostic only; nothing refuses or hands over on it. Ask for a log and a
save when a summary line shows any of:

- ratio max above 0.5 (highest seen 0.22: the solve then removes less than
  half of the residual it starts with);
- residual max above 5,000 (highest seen 940 in a tornado), or above 10
  for more than 2,500 quiet ticks (quiet maps settle below 1 within 1,200
  ticks of a load or event);
- queue max of 40 or more later than 1,200 ticks after a load (45 seen once
  in a bomb run; a load alone reached 46 on Tiia).

## S6-3 Alpha build

2026-12-21, PR 35, HomeFox. Build `b5a7cd134faa` (clean ID from the real
checkout passed by Build.ps1), DBH compatibility DLL rebuilt. Three loads of
`AO_Trial_Tiia` in one process gave identical room temperatures, with no heat
spike, AO error or quarantine; MapModeFramework's ClearAllMapsAndWorld prefix
crashes the third in-process load, as on 2026-12-20, and was removed for the
check. Three 1x-3x-1x cycles logged every handoff and showed the messages once.

**Legacy cools the small ducted rooms.** After the three cycles one room was at
-181 C. With Recovery off at 1x for 4,300 ticks, Legacy alone took Tiia's six
10-cell rooms with grilles (x 71-74, z 197-209) to about -100 C, their pressure
swinging between 75,000 and 94,000 Pa, and the room mean from 20.9 to 3.6 C.
Recovery steadied them within 300 ticks of re-entry. In a speed cycle most of
the cooling fell in the 2,500-tick wait at 1x, so the owner chose a 60-tick
re-entry after a speed handoff. Logs: `s6-3-cold-unpatch.log`,
`s6-3-coldlegacy-unpatch.log`.

## Saving an edit above the solver budget

2026-12-22, PR 37, HomeFox, scratch builds with lowered limits, Tiia copies.
An edit in the same paused tick as the save, then a reload in one process.

| Edit | Save code of ef8afe7 | 4398f7e |
| --- | --- | --- |
| 20 single cells walled off (101 groups, limit 100) | Saved with a Recovery checkpoint; the load quarantined the map | Legacy took the map before the write; the save loaded in Legacy |
| A grille and 60 ducts (1,798 cells, limit 1,700) | The save threw, no file written | The same handoff; the save loaded in Legacy |

Walls were spawned, not built. Logs: `AO_DevTools/artifacts/trial-logs/s71-*.log`.

## Removing a device on hidden ducts

2026-12-22, found on Tiia_Full during S6-4. Recovery quarantined with
"Bounded duct migration: unexpected removed node" on the tick after a roof
cowl on hidden ducts was destroyed, and every later save was refused.

A device on the automatic grid choice reads as plain once it has left the
map, so the map marked the plain cell while the hidden node disappeared. By
the code this covers a roof cowl, floor grille or duct fan on hidden ducts,
however it is removed. The edit now takes the grid of each retired and each
new device from the two graphs. Regression: `CheckHiddenDeviceRemoval` in
`Tests/ElapsedTime/Transfer`, which fails on 7e74332. In the game the
old code failed for a cowl destroyed and for one deconstructed by a colonist,
and passed for a cowl on common ducts. The fixed build passed all of them with
a save and a reload after each, and colonists built a floor grille and a duct
fan on hidden ducts without an error.

## A grille alone on a closed duct network

2026-12-22, found in the same S6-4 run after a floor grille was removed.
Recovery quarantined with "GuardedPortBlock: response diagonal", which
refuses a grille whose own flow response is below zero. The response of a
grille alone on a closed network is exactly zero, and rounding left it at
-5.6E-17 in about 1 in 400 cuts on random layouts. It does not need hidden
ducts or an edit, only a network left with one grille and no open cowl. A
negative value within rounding is now stored as zero; a larger one is still
refused. Regression: `CheckClosedRunResponse` in `Tests/ElapsedTime/Transfer`.
The game case had -4.2E-17 on a grille alone in its network,
after both cowls were gone. The fixed build repeated the failing sequence:
5,200 ticks at 1x with the lone grille, a save and a reload, then the hidden
duct fan deconstructed, a save and a reload. Recovery stayed at 100%, no AO
error, mean cut 64 ms after the first 1,200 ticks.

## S6-4 M1 game checks

2026-12-22, HomeFox (i5-13600KF, 32 GB, RTX 3080 Ti), Native at 1x unless
noted. Rows marked "before" ran on 4398f7e, the code of 7e74332; the others on
7e74332 plus the two fixes above. Tiia_Full is `AO_Trial_Tiia_Full`, a Tiia copy
with 38 more AO buildings placed as designs and built by colonists. Research
and materials came from development tools. Cut times are worker times and leave
out the first 1,200 ticks after a load, except for the 60,000-tick run.

| Run | Recovery share, handoffs | Cut mean / worst window p95 / max, ms | Queue max | Residual max |
| --- | --- | --- | --- | --- |
| (a) Tiia, 60,000 ticks, six saves (before) | 100%, 0 | 60 / 86 / 163 | 3 | 1.6 |
| (b) Tiia_Full, 20,000 ticks, new devices on (before) | 100%, 0 | 62 / - / - | 3 | 9.0 |
| (b) Every device removed or destroyed, 13,212 ticks | 100%, 0 | 64 / 92 / 178 | 3 | 3.9 |
| (c) 1x 3,000 and 6x 5,000 ticks, three times | 43%, 3 for speed | 62 / 98 / 135 | 2 | 0.6 |
| (d) Tiia, 4 logical CPUs, 15,000 ticks | 83%, 1 | 87 / 140 / 280 | 48, then 15 | - |
| (d) Tiia_Full, 4 logical CPUs, 15,000 ticks | 83%, 1 | 85 / 144 / 250 | 48, then 7 | 1.8 |

No unexplained quarantine, AO error or refused save was left on the fixed
build. TPS was 60 at 1x, with short dips at saves and loads, and a median of
57 to 58 in (d).

- **(b) States, before the fixes.** Eight devices with a switch, the compressor
  and the PSA switched off and on, wall grilles closed and opened, fan and blower output, the three
  shaft modes, and saves and reloads straight after a change. A save settles
  its one waiting cut first, so no save with pending cuts was seen.
- **Turbojet.** 30%, 100%, 30% and off over 4,500 ticks. The residual reached
  33 at 100% and went back to about 2. This is the run owed from S6-2.
- **(c) Speed.** Recovery came back 50 to 56 ticks after each return to 1x.
  The trial helper ran 6x (Superfast), not the 3x first reported.
  Two bathrooms fell to -82 and -89 C over the 6x stretches under Legacy and
  warmed again at 1x (one from -70 to -32 C in 3,000 ticks). Tiia_Full itself
  was saved cold for the same reason, with the new devices on or off.
- **(d) Slow PC.** Affinity to four logical CPUs of a fast one; the game still
  starts 20 threads, so this only approximates a slower PC. The first window
  after the load averaged 228 ms on Tiia. The queue filled 551 and 840 ticks
  after the load, Legacy took over for about 2,900 and 2,800 ticks, and
  Recovery then kept up to the end.
- **Freezer.** Kitchen 33 swings between 0 and 5 kPa below ambient. It is the
  closed freezer that swung in the same way under Legacy in the Phase 3.5
  trials, where the cooler's thermostat cycle explained it. Not traced again.
- Not run: the plain weather radar and water scoop have no building def, and
  the optional extra duct fan was left out of Tiia_Full.

Logs: `AO_DevTools/artifacts/trial-logs/tfull-*.log`.

## S6-6 M1 verdict

2026-12-23. **M1 passes the minimum exit on source 52ac2bd** (develop after
PR 39), within the limits below. The release ZIP is a second build of the same
commit without debug paths; its three rebuilt DLLs have the same method IL as
the first build (ilspycmd 9.1 dump, MVID and data labels normalised). HomeFox,
no other game running.

| Run | Build | Recovery share, handoffs | Cut mean / worst window p95 / max, ms | Queue max | Residual max |
| --- | --- | --- | --- | --- | --- |
| Tiia, 60,000 ticks, six saves | First | 100%, 0 | 64 / 101 / 153 | 3 | 4.4 |
| Tiia_Full, state changes and turbojet, three reloads | First | 100%, 0 | 69 / 109 / 431 | 4 | 33 |
| Hidden grille, fan and ducts built, cowls and grille destroyed, one grille left, a reload | First | 100%, 0 | 67 / 122 / 173 | 8 | 9.8 |
| Tiia_Full, nine devices deconstructed, 15 destroyed, a reload | ZIP | 100%, 0 | 64 / 100 / 240 | 3 | 3.1 |
| Tiia, grille flows, 15,000 ticks | ZIP | 100%, 0 | 65 / 100 / 166 | 3 | 0.6 |
| Tiia, 1x-3x-1x three times | ZIP | 1x only, 3 for speed | 60 / 106 / 140 | 3 | - |
| Tiia, 1x-6x-1x three times | ZIP | 1x only, 3 for speed | 63 / 105 / 158 | 3 | - |

Cut times leave out the first 1,200 ticks after each load, except that the
nine-and-15 removal run counts the ticks after its one reload.

**Grille flow on Tiia.** Signed flow of all seven grilles, read once per cut
after the first 1,200 ticks. A strong reversal is the TR-0005 definition: a
flow above 1 Q with the sign opposite to the last flow above 1 Q.

| | Recovery, 13,796 ticks | Legacy, 3,797 ticks, same save |
| --- | --- | --- |
| Largest flow | 2.4 Q | 304 Q |
| Strong reversals per grille | 1 on one grille, 0 on six | 272 to 460 |
| Per minute at 60 TPS | 0.26 on that grille | 258 to 436 |

The strong flows of the one event lasted 16 ticks. All seven grilles moved in
the same cut, rang for about 50 ticks and settled at new flows, with a residual
below 0.15 and a queue of 2. That looks like a step in room pressure, and the
dining room and a kitchen rose from about -320 and -183 Pa to near zero within
the same 600 ticks. Doors were not logged, so the cause is not confirmed. Small sign changes remain: five grilles changed
sign 36 to 188 times a minute. Four of them stayed within 0.35 Q; the fifth is
the one with the event.

| M1 minimum exit | Result |
| --- | --- |
| One identified build | Source 52ac2bd, not dirty; startup log shows 52ac2bdaf596 in both builds; DBH DLL rebuilt |
| Usable 1x play | 60 TPS outside saves, no handoff at 1x, no growing queue |
| All AO buildings available | Built by colonists on Tiia_Full with the 4398f7e build; switched, removed and reloaded on 52ac2bd |
| No sustained original oscillation | None at 1x, table above. Legacy still shows it above 1x |
| No unexplained loss, duplication, quarantine or broken save | None seen. No separate mass balance was run |
| Measurements | Tables here and in [S6-4](#s6-4-m1-game-checks) |

What the verdict does not cover:

- **Faster play stays bad for small ducted rooms.** Over three 5,000-tick
  stretches under Legacy, bedroom 37 fell from 15 C to -78, -159 and -212 C at
  3x, and to -201 C at 6x. It warms only slowly at 1x.
- The four-CPU runs were on 7e74332 plus the same two code changes, and nobody
  checked for other programs during them.
- In the state-change run one cut took 1,219 ms about 600 ticks after a
  reload, inside the ticks left out above. That window's p95 was 87 ms and the
  queue 2. Garbage collection or JIT is a guess.
- A first try of the 60,000 ticks overlapped with another game. Cuts after the
  load averaged 204 ms, the queue filled and Legacy took over for about 3,000
  ticks. It is left out, but shows what a loaded PC does after a load.
- The DCH and VGE compatibility DLLs are the copies in the repository. Those
  mods are not installed on HomeFox, so nothing here tests them.
- One PC and one colony. The rest is in the
  [M2 qualification](../../alpha-plan.md#verification-and-stage-6-exit).

Logs: `AO_DevTools/artifacts/trial-logs/tfull-m1*.log`, `tfull-flowRec.log`,
`tfull-flowLeg.log`, `tfull-ev2c.log`, `tfull-speeds*.log`.

## M2 checks moved from M1

2026-12-23. The five checks that M1 left out ran on the installed 52ac2bd
release build, on copies of Tiia_Full, 1x, HomeFox while its owner used the PC
for light work. **All five pass for Duct Recovery:** no quarantine, no
handoff, no error from the mod, and every reload resumed Recovery. Weather
wind, room pressures and the backlog were forced by a test helper, and the
devices were spawned, not built.

| Check | Forcing | Queue max | Residual max, ratio max |
| --- | --- | --- | --- |
| Storm | Wind 10 to 80 m/s in gusts, 0 to 60 m/s steps, a reload at 60 | 8 | 39, 0.14 |
| Shaft raid, no smoke | The incident at 1,500 points, two reloads | 33 | 14, 0.10 |
| Shaft raid, smoke and tox gas | Started directly, reloads before and after the raiders emerge | 3 | 3.4, 0.10 |
| Map edge and shallow water | Three running fans, a stopped duct fan and wind-up fan, a mat at the first legal line, two mats on water, a reload | 3 | 3.4, 0.10 |
| Turbojet over the edge | Full power, lane past the map edge, a reload, destroyed while running | 3 | 88, 0.22 |
| Mats under a backlog | Five mats, queue held near 30 for 4,800 ticks, a reload at 30 | 32 | 15, 0.10 |
| Late wall grille | Closed kitchen at 1,000 to 5,000 Pa above and 1,900 and 5,000 Pa below, a reload just after opening | 2 | 3.4, 0.10 |

The table leaves out the first 1,200 ticks after the first load, but not those
after the later reloads. The first raid run's queue reached 37 before that
point and was still draining when the raid began.

- **Storm.** Under Recovery neither cowl changed direction in steady or gusty
  wind above 30 m/s. Each reversed once when a 60 m/s wind stopped or started,
  as the head does. In the same wind Legacy reversed the hidden-duct cowl
  strongly 14 to 35 times per 600 to 900 ticks in wind up to 25 m/s, Recovery
  never. The plain cowl reversed as often under both (6 against 4 times in the
  20 m/s gusts, where the head and the room balance). No building or roof was
  lost.
- **Raid.** The shaft jammed open at 60% HP, stayed jammed until it was
  repaired, and then took all three modes again. The raiders' 600-tick delay
  and the remaining smoke survived a save. Room pressure stayed within about
  200 Pa, also after the room opened into its neighbours in the fight.
- **Map edge.** The game refuses every AO building within 10 cells of the
  edge, also in god mode, so the mod's own edge rule for grilles is never the
  first to refuse in ordinary play. Fans and the jet have outlets that reach
  past the edge from legal positions. Cells outside the map are skipped (30 of
  the jet's 39 were left).
- **Shallow water.** The game refuses the mat there, because the mat needs
  light terrain support, although `PlaceWorker_MatTerrain` allows it. That
  allowance has no effect. This is upstream behavior and is not changed. Mats
  forced onto water held 39.9 to 40.0 C at a target of 40.
- **Mats.** No ground cell was heated above its target at any tick, across target
  changes, switching, the reload and the drain. The queue fell from 30 to 1 in
  about 600 ticks. No ducted room reached its mat's target, so the mat's
  unchecked air heat was not tested near it.
- **Late wall grille.** Flow peaked at 6 Q for 1,000 Pa, 11 Q for 1,900 Pa and
  19.5 Q for 5,000 Pa. The room settled in 25 to 70 ticks with at most one
  strong reversal of the grille. Legacy gave similar peaks, but its floor
  grilles on the common network reversed strongly 29 to 76 times in each
  530 ticks. The 223 Q of the Transfer probe is for its fixed response, not
  for this two-room hidden duct.

Not covered: a spreading fire on mats, a shaft raid with several shafts,
pawn-built devices at the edge, and a storm that destroys roofs near a cowl.

Logs: `AO_DevTools/artifacts/trial-logs/m2pre-*.log`. Harness:
`AO_DevTools/harness-m2pre`.

## Legacy correction, game comparison

2026-12-23, HomeFox, copies of Tiia. Legacy and Recovery ran on f336bfb,
"corrected" on f336bfb plus the [Legacy room correction](../../ducts.md#legacy-room-correction),
all with the same harness and the first 1,200 ticks after a load left out. 26
runs, with no NaN or quarantine, and no handoff after the load. The limits were
set before the runs. In the second explosion, Legacy and corrected each logged
one error on the same wall: `WindStructuralLoad.Tick` damaged a wall that was
already destroyed. It is not from the correction and is not fixed.

| Strong reversals per grille | Legacy | Corrected | Recovery |
| --- | --- | --- | --- |
| Quiet 1x, about 10,000 ticks | 724 to 1,111 | 0 to 1 | 0 to 1 |
| Six bedrooms with open vents, outdoor grille | 306 to 667 | 0 to 1 | 0 to 1 |
| Storm, hidden-duct cowl | 150 | 2 | 2 |
| Explosion, from 600 ticks after it | up to 451 | 0 | 0 |
| Tornado, from near its end | 214 to 327 | 0 | 0 |
| 6x, about 10,000 ticks | 564 to 896 | 0 to 1 | not run |
| Median solve time | 4.0 to 4.3 ms | 3.9 to 4.2 ms | 54 to 56 ms |

At 6x Legacy cooled six ducted bedrooms to between -194 and -209 C. With the
correction they stayed within 1 C of their start.

| Limit | Result |
| --- | --- |
| Reversals at most Recovery's plus 1 per grille | Missed once: one grille in the storm, 25 against 4. All solvers turn there with each gust; its peaks were about 1.1 Q against 0.9 Q, on either side of the 1 Q line |
| Room temperature within 2 C of Recovery at the end | Missed for one freezer in the vent layout, -19.3 against -22.9 C. The means of the last 3,000 ticks agree within 1 C in every room. The first runs missed in more rooms, also without ducts, and were repeated once |
| Event peaks at most 10% above the higher of the other two | Missed in the explosion. One grille peaked at 105 against 75 Q and 114 against 91 Q in both runs, cause unknown. In the first run only, another grille was 10.9% over and a small room reached 982 against 119 Pa. The tornado passed |
| No change of its own in rooms without a duct | Passed |
| Median solve time at most 10% above Legacy | Passed |

Not covered: other colonies and vacuum. Pawns act differently in each run, so
the runs are not identical. Why only the old Legacy failed to cool the freezer
in the vent layout is not known.

Logs: `AO_DevTools/artifacts/trial-logs/cmp-*.log`. Harness and scoring:
`AO_DevTools/harness-cmp-20261223`.
