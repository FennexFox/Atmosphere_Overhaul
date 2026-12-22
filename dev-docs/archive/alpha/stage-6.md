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
  closes, so no line covers the jet itself. A longer jet run is still owed.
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
after both cowls were gone. The
fixed build repeated the failing sequence: 5,200 ticks at 1x with the lone
grille, a save and a reload, then the hidden duct fan deconstructed, a save
and a reload. Recovery stayed at 100%, no AO error, mean cut 64 ms after the
first 1,200 ticks.
