# B10-0121 — equal elapsed vent requests

## Delegated decision under 0099

In [247](247-b10-frame-clock.md) the open requests took effect at ticks
102 and 138 because they followed solve ordinals. Neither the longer
open history nor the shorter one is a matched exposure. Check the
reported reversal, pressure, wind and cooling under equal **request**
ticks first. Legacy is an ordinary-play control, never the numerical
reference. Retain all original solve-indexed results.

In isolated B v4 Normal -B10FrameClock -B10ElapsedVent only, the existing
0:0,10:1,30:0 indices count nominal six-tick slots from 6. Request open
at tick 66, close at 186. Observe the pre-tick deadlines without waiting
or editing. Apply only on the first eligible launch following collection.
Join launch and command receipts to actual synchronized partition state.
Reject missed or superseded edges. Compare held published samples at the
same elapsed tick through tick 240, including the service delays. Do not
interpolate or assume matched source histories or identical active times.

## Launch budget

Two ordinary isolated RW1.7 launches on one DLL, 247 flags, pinned B v4
from fresh disposable copies. Legacy first, then -Solver RhsOnly
-B10BoundedVent -B10MicTimingOnly -B10CycleFault OrdinaryDirectFan.
Stopped fan, no pacing or interval veto. Each 40 updates × 24 sweeps,
zero warmup, six-tick target, 1–2 min from 247, 180 s timeout. Stop on
identity, execution, observation or safety failure. Inspect actual HP
and roof outcomes independently of pressure peaks. A short run without
a hit cannot establish long-term safety. No new pressure references,
model, clock adoption or threshold changes. Do not scale to a longer
run until observed hazards and service mismatches are understood.

## Observed response

Release 4db7d2a, MVID 3ec5ad12-790e-4e70-bb46-2390be3e1840, SHA256
2CE29D825849D412B4E434005C406F2328B7AB2EDF85559766EDD4F6A472CB1F.
Both launches spent. Run audit_b10_elapsed_vent.py LEGACY BOUNDED
--output REPORT. Comparing the last publication at each tick gives 235
matched ticks and 14 shared launch ticks with matching elapsed inputs
in duration only. All commands reached the first eligible launch.

| Observation | Legacy | Bounded |
| --- | ---: | ---: |
| Root | 20261214_014001_995_1cd97bd4dfa54fe28b0df09a6add2b60 | 20261214_014055_358_852f5fef22dc47349b82514286d1f9ee |
| Open launch / publication | 66 / 72 | 72 / 87 |
| Close launch / publication | 186 / 189 | 186 / 192 |
| Published updates through tick 240 | 35 | 23 |
| Source / represented ticks at those updates | 234 / 210 | 234 / 138 |
| Age from launch / sync gap P95 ticks through 240 | 20 / 11 | 35 / 18 |
| Room B worst gauge magnitude Pa through 240 | 2772.99 | 100.00 including seed |
| Room B peak wind m/s through 240 | 2.625 | .062 |
| Room B minimum °C through 240 | 13.705 | 20.498 |
| Full source / represented ticks | 264 / 240 | 348 / 240 |
| Missed slots / TPS | 4 / 60.28 | 18 / 60.17 |
| Main work P95 / max ms | 8.61 / 23.64 | 6.42 / 39.15 |

Both commands were active at 72–185 and both published vents were open
at 87–188. On their intersection (87–185) insideB went from −22.227 to
+26.667 Q with 12 adjacent sign changes in the control. Late excursions
still went from +25.124 to −19.817 Q. Bounded stayed between −.411 and
−.029 Q with zero changes of sign. Room B minima 13.705 and 20.600 °C.
Across 87–188 the B cell gauge envelope was −2736.57 to +1451.68 Pa
versus −13.40 to +5.96 Pa. No extrapolation to equal-input accuracy.
Different service, update age, thermal histories and represented time
remain material. Bounded finished 960 sweeps, 40 collections, no pending
gas at sync. No independent terminal captures in timing mode. Median
worker allocation 33.32 MB after five, sampled managed heap 1.77–3.04 GB
including the game. No frame work stalls above 50 ms in either sample.

Damage enabled, 30-tick check setting. Both started with the same 131
buildings including 87 walls and one door, 30,480 HP and 189 constructed
roof cells. No HP loss, destruction, door or roof changes in continuous
post-wind observations at ticks 7–265 and 7–352 respectively. No dropped
changes. Zero manager readings can be stale. These trajectories establish
neither a damaging Legacy event nor long-run risk or pawn safety.

**Delegated finding.** The lead suppresses the reproduced symptom on
this short ordinary test. It still loses substantial represented time.
Keep the clock unresolved. Challenge cost and recovery before admission.
