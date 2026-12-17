# B10-0215 — keep one clock through update preparation

Under 0099, check whether StepPreparing can invalidate the scaled
interval without tripping the temporal patch guard. One detached map
matrix, no launches. Require rejection before any source drain or
transport reservation, with stable positive controls.

On 0b43b76 the guard checked eligibility at both boundaries. With
patch activation at 20 ticks, 3, 6 and 12 are individually eligible.
ScaleForInterval uses the configured ratio for TimeStep, while
PrepareTemperatureSources reads the interval again. Starting at tick
6 with interval 6, change only the interval to 3 or 12, or only the
tick to 7 in the subscriber. In an isolated MapAdmission run with a
permissive support budget, all nine combinations reached the drain
sentinel. Passive and powered each reserved transport in all three.
The inactive graph did not reserve transport.

RefreshRuntimeSettings now reports the arguments passed to scaling.
Check them against the scheduling snapshot before the callback and
check the live interval and tick at both launch checks. Independent
review identified the transient scaling case, covered even if the
setting returns to its original value before admission. A disagreement
uses existing launch containment. No retry, rollback of subscriber
effects, time hold or restriction on edits between updates. The first
cycle still uses the configured interval. Later elapsed time still
uses the prior synchronized launch.

Run python -B Tests/ElapsedTime/MapAdmission/run.py. All three routes
reject drift at scaling, before admission and during preparation.
Stable 3, 6 and 12 pass. The linked slice checks arguments and stops
at the source boundary. Its tuning stub does not calculate fields.
It assumes ordinary main-thread sequencing. It does not exercise
worker elapsed time, arbitrary concurrent writes or actual delivery.
The separate Sources suite and all 31 RuntimeRegression groups passed.
Python discovery ran 1,228 tests with two skips and no failures.
RW1.7 Release default and bounded interval opt-in built successfully.
No save format, eligibility, solver, performance or admission credit.
