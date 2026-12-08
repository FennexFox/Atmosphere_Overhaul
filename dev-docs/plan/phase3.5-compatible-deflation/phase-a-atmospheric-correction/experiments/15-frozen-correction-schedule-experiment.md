# Phase 3.5-A 08e — frozen correction schedule experiment

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

## Scope and method

Use the archived 08a matched C fixture frozen evidence (build revision
`d52abf771b25bfe0aa0adc366f941a53bf8caef6`, MVID
`aa295d83-47b8-42a2-a889-0fb42f296dc7`). The 08c independent replay must
pass before any intervention. Both observed endpoints must be reproduced
for the original (8,16,24) schedule. All alternatives use the same 297
isolated cells, operator, initial iterate, omega, 24 red/black sweeps and
three coarse calls (each with the original 24 aggregate GS passes and
constant correction). No precision, tolerance, or production change.

Eight fixed schedules were evaluated for both original arithmetic paths.
The experiment records exact dyadic energy changes at each operation and
compares final iterates to both the original Legacy endpoint and Legacy
with the same schedule. Equal call counts are not equal wall-clock cost.
Alternative schedules are offline interventions, not native acceptance
replays. The experiment does not alter any runtime gate.

## Results

Energy differences in solver units (negative is better):

| Correction sweeps | Legacy vs original Legacy | Candidate vs original Legacy | Candidate vs matched Legacy |
|---|---:|---:|---:|
| 8,16,24 | 0 | +1.09188911e-7 | +1.09188911e-7 |
| 7,15,23 | -6.93388973e-4 | -6.93311261e-4 | +7.77125004e-8 |
| 6,14,22 | -1.25535121e-3 | -1.25528167e-3 | +6.95336472e-8 |
| 5,13,21 | -1.75945321e-3 | -1.75945697e-3 | -3.75884365e-9 |
| 4,12,20 | -1.76896087e-3 | -1.76896422e-3 | -3.34560589e-9 |
| 8,16,23 | -2.18075971e-4 | -2.17997531e-4 | +7.84403651e-8 |
| 8,16,22 | -3.97263411e-4 | -3.97205159e-4 | +5.82518463e-8 |
| 6,12,18 | -1.55864602e-3 | -1.55865315e-3 | -7.13577817e-9 |

No positive energy changes at the 384 sweep or 48 coarse operations.
All seven alternate Candidate schedules improve over original Legacy;
three also beat same-schedule Legacy. The (4,12,20) schedule gives the
lowest absolute endpoint energy among tested alternatives. Most of its
improvement is shared by Legacy, so it is a scheduling effect, not proof
of Candidate-specific superiority. The (6,12,18) schedule has the most
negative matched-schedule difference, but a worse absolute endpoint.

## Next gates

Keep (4,12,20), (5,13,21) and (6,12,18) as exploratory candidates. Test
on independent frozen operators before choosing a schedule. Compare
both original and schedule-matched Legacy, require no material rejected
corrections or energy ascent, and retain the existing strict signed gate.
The frozen data used here are also the design data, not holdout evidence.
Before native implementation, separately assess duct correction timing,
non-24 sweep budgets, Jacobi tails, existing trace/validator schedules,
and actual performance. Do not change the production correction schedule
or mark the strict runtime gate closed based on this study.

## Reproduction

Run `python Tests/RuntimeRegression/audit_correction_schedule.py <legacy-root> <candidate-root>`
with the original 08a run roots (each containing launcher.json and result/).
The output records exact rational energy gaps and each operation's signed
energy change. Python regression suite: 338 tests passed; coupled-pressure
Python suite: 11 passed. No C# changes or native runtime execution in 08e.
