# Commit 02 — Basic duct controls (in progress)

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

## Scope

RimWorld 1.7 only; shared 1.6 source layout retained. No default solver,
numerical algorithm, persistence or tuning change in the Legacy trace follow-up.
Legacy Off now records actual pressure solve dispatch and sweep counts at the
synchronized completed-cycle boundary. The trace is per engine, only enabled
for isolated Legacy numerical windows, and detached on finish/cancel. Existing
coupled diagnostics and profile schemas stay unchanged. A worker captures the
trace identity at solve entry; the main thread only reads after synchronization.
A missing/extra solve or wrong path/sweep count fails the window. The checker
also binds trace ticks to trajectory ticks. No comparable Legacy residual or
final pressure/flow-gap metric is claimed.

## Initial matched exploratory A runs (2026-12-06)

Source revision `b44c45e62aa9dffe8655b42ac39c7861b0aa9ff8`, loaded MVID
`740bd156-7bec-4d90-8637-917e704191bc`, assembly SHA256
`F66610F5D478DA1E96ADF0D3ED17C52F68A561585ED48E938BE543498CB92F79`.
Both copied baseline hashes independently verified:
`8F55E37F4D2216410BD22175AAE4865474390B58D4C65CCE8DB269D5842A4358`.
200 Pa, 35-cell prepared A, Off, 0 warmup, 100 cycles, 24 configured sweeps.
Launcher and evidence checker passed independently for both archived runs.

| Mode | Run prefix | End tick | First abs(mean gauge) <=20 / 10 / 2 Pa | Peak recorded wind m/s |
|---|---|---:|---|---:|
| CoupledCoarse | 105301 | 703 | 2 / 3 / 4 | 0.0624331 |
| RhsOnly | 105357 | 667 | 32 / 36 / 42 | 0.547039 |

These are first crossings, not sustained-settling criteria; thresholds were
chosen in exploratory analysis. Tick schedules differ. Single runs establish
neither reproducibility nor physical accuracy; no Legacy comparison yet.
The same source save can be reused after the instrumentation build, but use
matched new binaries for formal three-way comparisons.

## Next verification

1. Run both linked C# and Python suites, build and deploy 1.7. Smoke Legacy
   at 200 Pa/20 cycles with supervision. Inspect dispatch, sweep count, actual
   trajectory and topology. Existing numerical abort guards (absolute gauge
   >20 kPa, wind >50 m/s, nonfinite fixture state or invalid topology) are
   provisional, checked after synchronized cycles, not a guarantee against
   damage or instability within a cycle. Cancel manually if necessary.
2. If bounded, run fresh 200 Pa/100-cycle Legacy, RhsOnly and CoupledCoarse
   under the same binary, same saved bytes, tuning and instrumentation. Record
   actual sweep budgets (adaptive paths may differ), temperature, pressure
   range and signed flows. Keep aborted evidence and do not convert it to PASS.
3. Only after reviewing low-load results, consider 4 kPa controls; supervise
   Legacy and stop destructive runs early. Do not batch unsafe trials. Report
   first crossing and sustained recovery separately, with predeclared thresholds.
4. B/multiple rooms and scripted fan/grille/door/topology events remain to be
   implemented. R01–R14 formal verdicts and physical tolerances remain open.


## Matched three-way A controls (after Legacy trace follow-up)

2026-12-06, source HEAD `b44c45e62aa9dffe8655b42ac39c7861b0aa9ff8` plus
staged Legacy trace follow-up; loaded MVID `ff212a74-523a-487f-bf12-cd023b716ea1`.
All six 100-cycle windows used 24 configured sweeps, Off, no warmup, the
same prepared A bytes (SHA256 above). Legacy PackedSor, coupled paths SOR.
Rechecked actual copied-save SHA256 and all six complete datasets with the
expanded fixture checker. Exact archived source diff post-image blob hashes
matched the local reconstruction (excluding generated files).

| Seed Pa | Mode | Run prefix | End tick | First crossing 90/95/99% | End mean Pa | Peak room range Pa | Peak wind m/s |
|---:|---|---|---:|---|---:|---:|---:|
| 200 | Legacy | 110617 | 643 | 2/3/4 | -2.143 | 0.622 | 0.04074 |
| 200 | RhsOnly | 110720 | 631 | 32/36/42 | -2.109 | 8.066 | 0.54704 |
| 200 | CoupledCoarse | 110811 | 655 | 2/3/4 | -2.171 | 1.099 | 0.06243 |
| 4000 | Legacy | 111355 | 655 | 2/2/3 | -1.939 | 12.019 | 0.78566 |
| 4000 | RhsOnly | 111302 | 673 | >100/>100/>100 | 968.290 | 123.990 | 8.41148 |
| 4000 | CoupledCoarse | 111205 | 637 | 2/2/3 | -2.410 | 21.045 | 1.22860 |

Pressure range is max minus min within the room, then maximum across captured
cycles. Both coarse runs accepted 300/300 corrections. First crossings are
exploratory metrics, not universal physical acceptance thresholds; the 200 Pa
99% range is not sustained through the final sample. All windows completed;
Legacy runaway NOT reproduced in this simple passive geometry. CoupledCoarse
preserves rapid mean recovery but shows larger peak spatial ranges and wind
than Legacy; lower spatial range alone is not evidence of a more accurate
solution. RhsOnly is much slower at the same configured sweep budget. No
matched Legacy equation residual, high-iteration reference, repetition or
Player.log for the six archived windows; no performance parity claim. The
historical 31-cell reproducer remains NOT RUN; these are 35-cell R01-style
controls. Do not promote the default solver based on these observations.

## Historical passive B2/B v1 control

B2 adds one independent sealed 7x5 room to A, B adds two. Shared visible
under-wall duct trunk at local x=13, with branches at z=5/15/25 and fixed
exterior grille at (14,5). Room interiors are x=3..9, z=3..7/13..17/23..27;
indoor grilles at (7,5)/(7,15)/(7,25). B2 omits the last room and branch.
No fan or cowl installed, all grilles open. Distinct atmospheric components
but one duct component; verify exact node coordinates and visible layers.
Neutral prepared save is reused per mode, same descriptor version as A/C.
A, B2, B and C remain distinct manifest names. Default replay seeds room
pressures +200/+100/-100 Pa and exterior 0 Pa; B2 omits negative room.
The two-room case therefore has a different initial perturbation distribution
from B; compare solvers within each fixture, not raw recovery across geometries.

The v1 procedure was to run linked tests and rebuild on 1.7, prepare B2 and B, then
CoupledCoarse smoke at 200 Pa/20 cycles each. On success, run three solver
paths at 200 Pa/100 cycles on both bases; check individual room pressure/flow,
component identity and aborts. R02 passive geometry is a candidate control,
not the complete fan-installed-but-off case. Fan head/spin-up, powered state,
opening/closing, and disconnect/reconnect event timing still require an
independent implementation and review. No numerical solver changes here.


## Fan-equipped B2/B v2 (implementation; runtime pending)

The passive v1 controls completed on both geometries (20-cycle smoke and
three 100-cycle solver runs each at 200 Pa). They did not reproduce Legacy
runaway. Preserve those archives and base saves; do not reinterpret them as
fan-off results. Version 2 replaces the active B2/B geometry, not the old
files: exterior grille moves from (14,5) to (16,5), plain duct at (14,5),
east-facing `AO_DuctFan` at (15,5), original trunk x=13 retained. All rooms
exhaust through that fan; no bypass around it. One connected fan chain, exact
node set and sealed room membership are required. A/C geometry stays v1.

Use an ideal electrical supply at the normal launch boundary (not a real
RimWorld grid). The native AO fan power state/effective speed, spin-up,
pressure head, resistance and flow are exercised, not electrical reliability.
The run refuses changed network identity so a topology rebuild cannot silently
reset spin mid-sequence. Profile Off only; old A/C timing remains available.

Initial smoke: B2/B fan-off 20 cycles; B 70 cycles with `0:0,10:100,40:0`.
Then compare all three modes using fresh copies of each prepared base. For
B use 350 cycles with `0:0,50:10,100:50,150:100,250:0` after smoke succeeds.
Check the independently logged schedule, native rotor spin, signed chain
flow, fan head/watts and all room pressure/temperature/wind trajectories.
The last phase observes spin-down and pressure recovery. No arbitrary pressure
reset between stages. Bounds and response direction require physical review;
zero command does not imply instantaneous zero rotor speed or chain flow.
Stage lengths are proposed test choices, not evidence of steady state. Extend
or repeat if necessary. R02–R04 not yet assigned PASS. Dynamic grille/door/
network events are separate follow-up work. Background execution is enabled
for isolated clients; actual focus/timing behavior still needs runtime check.

## Targeted Legacy reproducer investigation (next evidence gate)

The passive A/B2/B and fan schedule smoke controls did not reproduce the
original instability; do not infer that topological similarity means numerical
operator equivalence. The original AO_Test save was reported to still exhibit
instability with the default Legacy dispatch. Compare its actual prepared duct
component/chain graph and pressure coefficients with B rather than inferring
connections from overlapping map coordinates. In particular, Legacy already
includes a duct-response block at aggregate level; its subsequent enclosure
shift divides by the atmospheric enclosure weight after subtracting duct flow.
The bounded coarse matrix trace records both stages and the exact coupled
reference projection, without changing either solver. Collect matched Legacy
and CoupledCoarse traces in the original and B. Inspect flow amplification,
recorded-flow mismatch, port stiffness and the idealized enclosure-only
response ratio. The latter is not a full-iteration stability proof. Do not
promote a candidate explanation to a confirmed cause without runtime evidence.
Defer new event fixtures until this comparison is reviewed. See the runtime
harness README for manual and automated capture procedures. No new physical
verdict is implied by implementing this diagnostic.


## Minimal reproducer: manual B partition evidence (2026-12-06)

The user partitioned B v2's third room with four walls and an ordinary vent.
The existing duct graph stayed at one component, 42 nodes and four floor
ports. Actual port (31,29) changed from a 15-cell enclosure (closed) to a
31-cell enclosure (open). All four manual traces use assembly MVID
`f9fecca6-318f-4fb3-a902-ac1562d0813b`, 40 solves / 120 corrections, zero
trace errors, and 99% fan command. The new inspector was run against the
uploaded JSON files; the following figures describe the recorded window.

| Trace file suffix | Mode / vent | Post projected L2 max | Amplified corrections* | Final exact/recorded gap (std m3/s) |
|---|---|---:|---:|---:|
| `2051_20261206_041147_509` | Legacy open | 25.331984 | 78/120 | 211.38005 |
| `2223_20261206_041329_649` | Legacy closed | 2.881394e-7 | 0/120 | 1.767845e-6 |
| `1817_20261206_041834_639` | CoupledCoarse open | 3.073013e-7 | 0/120 | 0 |
| `2038_20261206_041501_652` | CoupledCoarse closed (additional control) | 2.733210e-7 | 0/120 | 0 |

*Amplification threshold: post projected L2 > max(1e-6, 1.001 * pre projected L2).
Legacy open also amplified the enclosure-stage residual in 120/120 corrections
by this threshold. Opening the ordinary vent lets the separate aggregates
share an enclosure, leaving nonzero aggregate-stage residual for the Legacy
enclosure correction that omits the duct response from its denominator.
The manual windows differ in initial pressure/linearization state and are
not matched benchmark samples; projected residual is not the full cellwise
residual. The smallest possible reproducer and fan-off reproduction are not
proved. The observed geometry suffices to reproduce the problem.

## B v3 scheduled interior vent (implementation, runtime pending)

The active B geometry becomes a 15 + 1 + 15 third room with a vanilla Vent,
while B2 v2 and A/C v1 remain replayable. Historical B v2 controls remain
archived. The new baseline has the vent closed; a replay seeds the requested
initial topology, with both third-room halves sharing the negative seed.
`VentSchedule` uses the same completed-cycle convention as `FanSchedule`.
Every launch/completion validates actual component and aggregate membership;
vent events do not replace the duct network. Evidence includes `vent.csv`,
separate bathroom trajectory, and optional bounded matrix trace checked
against the launcher schedule. New flow abort guard is provisional.

Gate order: (1) prepare B v3, (2) CoupledCoarse 20-cycle fan-off smoke in
both topologies, (3) static Legacy closed/open and CoupledCoarse open under
matched 40-cycle fan ramp, (4) short close/open/close trace for both solvers,
(5) longer matched trajectory controls, including fan-off and a repeated
run. Review abort evidence separately from successful-window consistency.
Do not count this as R06/R07 (duct grille) or R08 (duct graph changes).
No change to production solver math, and no runtime or C# compile claim yet.


## B v3 runtime evidence and Phase 3.5 follow-up (2026-12-06)

Archived `isolated-regression(9).zip` and `(10).zip` contain two 40-cycle
scheduled interior-vent runs and four 40-cycle static fan-off runs,
respectively. All six pass the existing evidence/fixture/launcher inspector
on the archived artifacts. Source diff for the four fan-off runs has
SHA-256 `5072f5a9ad7d1bee84676019e69deb765cae5032165f5c2b0e3e4ffe8113c378`,
MVID `0f8d45c1-c8ee-40f6-8d37-770dea87b1b1`. Open ordinary vent reproduces
Legacy enclosure residual amplification even with fan stopped. These are
not R05–R08: ordinary vent changes air connectivity but not the duct graph.

Unrelated sealed-region follow-up: in closed-vent, fan-off B v3 runs
`20261206_133921_628_ce4c37092d74495395155e6e73f14171` (Legacy) and
`20261206_133746_357_2fab126d9eae47edbbef86c16b8c316e` (CoupledCoarse),
15-cell bathroom mean gauge pressure begins at -100 Pa and finishes at
-201.946714 and -101.194720 Pa, respectively, at cycle 40. First cycle
-101.290802 vs -100.014642 Pa; final minimum temperature 20.515669 vs
20.630791 C. Preserve these baseline trajectories for Phase 3.5; this is
an observed solver-dependent drift, not proof of mass nonconservation.
Collect total absolute pressure/density, volume, mean temperature and
mass/energy fluxes, and a comparable full local residual; check thermal
response and isolated no-duct reference before diagnosing a separate defect.

## B v4 dynamic topology (implementation; validation pending)

See RuntimeRegression README for schedules and gates. R05 opens and closes
a real exterior door; R06/R07 toggle indoor/exterior duct grilles under
fan command 100%; R08 destroys and restores one middle duct at fan command
0, isolating production network rebuild from fan spin reset. All events
happen at synchronized cycle boundaries. Checks verify actual component
partitions, zero closed-port flow, and optional matrix response. R08 uses
normal state transfer; no conservation or running-fan coverage is claimed.
### Commit 02 validation closure (2026-12-06)

B v3: `isolated-regression(9).zip` (two dynamic vent runs) and
`isolated-regression(10).zip` (four fan-off open/closed runs), MVID
`0f8d45c1-c8ee-40f6-8d37-770dea87b1b1`. All six completed 40 cycles and
120 corrections each. The fan-off open Legacy run reached projected residual
21.448948; its CoupledCoarse counterpart stayed below 2.132e-8. Dynamic
opening/closing reproduced Legacy residual growth (maximum 4.362312),
while CoupledCoarse stayed below 2.758e-7. Thus forced fan flow is not
necessary for the reproduced defect. A Legacy instability reproduction
is a positive diagnostic control, not a numerical solver pass.

B v4: `isolated-regression(20261206-050040).zip` (CoupledCoarse) and
`isolated-regression(20261206-050313).zip` (Legacy), MVID
`dfee358c-8be0-4817-8e3b-c012910028bb`. Both solvers completed all four
40-cycle runs, 120 corrections each, with matched schedules. R05–R08 pass
short-window topology and numerical checks (internal vent closed).

| Scenario | Legacy max projected L2 | CoupledCoarse max projected L2 |
|---|---:|---:|
| R05 | 2.906e-7 | 2.320e-7 |
| R06 | 2.630e-7 | 2.356e-7 |
| R07 | 2.284e-7 | 2.643e-7 |
| R08 | 5.499e-8 | 4.985e-8 |

All 14 B v3/v4 archived runs independently revalidated against the
launcher, fixture trajectories, evidence and matrix trace. This verifies
consistency, not a full physical verdict. R01 remains conditional; R02–R08
are short-window passes under the tested conditions. Do not infer mass or
energy conservation, running-fan network rebuild, long-term stability or
performance equivalence. In R05 the two paths have markedly different
opening transients (maximum wind about 0.398 vs 2.663 m/s, minimum temperature
16.76 vs 11.83 C); neither is established as physically correct. In the
fan-off closed control the unducted bathroom drifted from -100 to -201.947
Pa (Legacy) versus -101.195 Pa (CoupledCoarse). Temperature and mass effects
are not isolated. Keep these as Phase 3.5 investigation items.

Commit boundary: close Commit 02 with these reviewed controls, then use a
separate commit for R09–R12 and another for R13–R14. Longer/repeated recovery
and physical/thermal accounting remain open. Do not mark Phase 3 complete.
