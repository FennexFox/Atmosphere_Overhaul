# B10-0234 · Ordinary map-owned elapsed opening

## Question

Does the original B v4 vent still stop reversing at equal game time
when the settled map owns the solver, with no solver trace or enforced
wait? [309](309-b10-deferred-reference.md) used a harness selector
and timing observer. [294](294-b10-branch-checkpoint-delivery.md)
used a held map. [324](324-b10-powered-service.md) had the unobserved
worker for ideal powered edits, without an ordinary stopped option.
Retain those results under their actual conditions.

Keep the production admission and command path. Add a separate launcher
switch for the one unheld elapsed case only. Require pinned B v4, all
four grilles open and zero fan momentum on the StoppedFan map. Reuse
the ordinary owner, queue, frame and damage checks from 324. Require
six ticks for the first slot. A pending launch can observe an intervening
command at its first safe tick. Reject superseded commands. Preserve
the old held and timing-only modes and their evidence contracts.

## Native budget under 0099, 0197 and 0231

Two isolated clients maximum on a single opt-in RW1.7 Release DLL
from stage 0234. Start with fresh pinned B v4 fixture copies, 200/200 Pa,
Normal, six ticks, .2 s, no hold or pre-advance. Each arm 40 × 24 paired
sweeps, bounded uses seven windows and six refreshes. Estimate 1–2 min
per launch from 309 and 324, timeout 180 s each. Keep the full clock
including startup and report recurring service from worker seven,
including its incoming gap. This comparison does not extend to
accelerated play or remove the need for sustained evidence.

1. Legacy as in [251](251-b10-elapsed-vent.md), stopped fan,
   -B10FrameClock -B10ElapsedVent, nominal requests at ticks 66/186.
   Verify arm identity, commands, coverage and damage before proceeding.
2. RhsOnly -B10BoundedVent -B10CycleFault OrdinaryDirectFan on the same
   elapsed schedule with -B10MapOwner -B10StoppedService. No MIC timing
   probe or interval gate. Require both admissions, nominal work, the
   actual drained batch and 160 published port joins. Compare the
   common published-open intersection at matched game ticks through
   240 for signed flow, pressure, wind, thermal response and damage.
   Also inspect update age, missed ticks, frame tails and worker cost.
   No new independent pressure or species-total credit.

Stop on identity, admission, command, safety, execution or evidence
failure. Investigate archived bytes before further client work.
No retries for a shorter delay or a more favorable clock.

## Result

Budget closed. Both clients exited 0. RW1.7 1.7.5028 rev893 on
34850a3, MVID a541f3ba-26ff-479e-a988-615fff4e2121, SHA256
C641E7993F307502E61DE3059091EA6AF973BA055592F078D757D1A9321D599D.
Input 989309e065a88de36d89a9541a23462a1734e7a93ec55bccb15a4da510a037dd.
Regenerate with Tests/RuntimeRegression/audit_b10_elapsed_vent.py
on these isolated-regression roots in order and --output FILE.

- 20261214_113349_532_1eae8ed9f0dd49b58bfa3d58c2aac43e
- 20261214_113454_148_f67d21538f4d4fa08c1272b179b3a2db

| Normal, ordinary clock | Legacy | StoppedFan |
| --- | ---: | ---: |
| Open request 66, launched / published | 66 / 68 | 72 / 87 |
| Close request 186, launched / published | 186 / 188 | 192 / 200 |
| Inside B signed flow, ticks 87–185 | −22.227 to +26.666 | −0.411 to −0.029 |
| Adjacent open reversals, same ticks | 12 | 0 |
| B minimum °C, same ticks | 13.705 | 20.609 |
| B gauge range Pa, ticks 6–240 | −2773 to +1452 | −100 to +26 |
| B max wind m/s, ticks 6–240 | 2.625 | 0.062 |
| B minimum °C, ticks 6–240 | 13.705 | 20.483 |
| Bathroom max absolute Pa, ticks 6–240 | 2718 | 127 |
| Published steps by 240 | 35 | 21 |
| Represented / source ticks for all 40 steps | 240 / 264 | 240 / 360 |
| Full TPS, frame work P95 / max ms | 60.21, 6.55 / 30.42 | 60.13, 9.15 / 31.73 |

The common command and published-open intersection is 99 ticks.
Published-only through 187 gives the same reversal counts and minima.
235 elapsed ticks matched, only ten shared launch slots and source
intervals. No observed damage on either arm. No independent pressure
verdict from this comparison. All 160 signed queue values matched the
published ports after drain. The 40 bounded steps used 960 sweeps.
No claim of species conservation from volume flow alone.

After six, 204/252 ticks, one incoming and seven further missed slots
after steps 13–17 and 36. Worker median / P95 / max 70.75 / 143.72 /
289.75 ms, service 83.42 / 150.39 / 300.56 ms, median worker allocation
15,909,748 bytes. Peak sync spacing 20 ticks. No off-slot launches.
Keep the observed improvement in the original symptom and the recurring
Normal deficit together. Neither the early cost nor a favorable clock
can explain away the later misses. No retry or approval of a time hold.

Default and opt-in builds, MapAdmission and all 32 regression window
groups passed. Python discovery ran 1,255 tests with two skips.
