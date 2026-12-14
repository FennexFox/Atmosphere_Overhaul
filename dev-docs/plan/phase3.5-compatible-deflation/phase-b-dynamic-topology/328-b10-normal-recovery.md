# B10-0238 — Normal recovery from the original time origin

Under 0237 test whether the five completed services actually covered all
due time. Zero launches. Keep the six-tick step. Try only two delayed
additive cuts under one stable generation if the archives show omissions.
Stop at a changed input order, missing receipt or mismatch. No authority
to adopt a scheduler.

## Archive audit

Run python -B Tests/RuntimeRegression/audit_b10_normal_recovery.py ROOT
--summary on the five indicated archives. The restore launcher identifies
its capture. Inspect both sides before joining them. Count six ticks per
settled .2 s update and compare against all whole nominal intervals due
since tick zero. Include any full interval due during the worker. Show
the remaining partial interval separately. Keep the original origin
through startup, held controls and reload.

| Archive | Settled ticks / last launch | Last sync | Peak / final outstanding at sync | Final consecutive six-tick launches with sync lag ≤6 |
| --- | ---: | ---: | ---: | ---: |
| [323](323-b10-resume-series.md) held capture + coast | 1140 / 1194 | 1198 | 54 / 54 | 35 |
| [324](324-b10-powered-service.md) EndpointFan | 900 / 984 | 987 | 84 / 84 | 89 |
| 324 StagedFan | 2100 / 2184 | 2186 | 84 / 84 | 34 |
| [325](325-b10-stopped-service.md) stopped vent | 240 / 360 | 364 | 126 / 120 | 3 |
| [327](327-b10-powered-resume.md) capture + R07 | 480 / 594 | 598 | 120 / 114 | 35 |

None recovered by the last receipt. The final regular stretches left
the launch deficits unchanged. R07 already owed 72 ticks at capture
and added 42 on restore. The two restored trial rates logged 293 and
281 ticks respectively. These cursors do not prove a pressure or
transport update per interval. No conclusion about time beyond the
recordings. Four focused clock controls passed, including actual
clearance, missing steps and preserving the balance across phases.

## Detached service

Run python -B Tests/ElapsedTime/Sources/run.py. Link the solver from
[322](322-b10-sealed-gap.md) to [313](313-b10-ordered-inputs.md).
Apply the actual reserved heat to the detached four-cell thermal
fixture before each six-tick step. Check additive heat and moisture
separately with the source fixture. Compare with the ordinary timely
drain including edits at 8 and 14, then new impulses at 22 and 28.
Reserve 12 and 18 on their original ticks. The first worker finishes
at 18 with the receiver busy. Launch at 6/19/21/24/30, collect at
19/21/23/26/32. Outstanding time peaks at 18 ticks. At 32 all 30 due
ticks are committed and two are open. No more than one start per tick.

All five results matched by bits for pressure, temperature, expansion,
signed and gross volumes, accepted thermal content, node temperature,
flows, amount receipt and both source buffers and accumulated fields.
No credit before BoundedDuctCycle.Complete even after simulated amount
installation. A close/reopen with the same endpoint mask but changed
generation retains the reserved input and refuses staging. Independent
review checked timing and receipt scope. No live generation tracking,
species, fault recovery, saving with backlog or speed evidence here.

**Delegated decision.** Keep the detached result as a control. A count
of missed slots alone loses input order, while charging the full launch
gap to wall leakage and again to catch-up steps double counts time.
For a real producer boundary preserve actual observations, including
[312](312-b10-unheld-recovery.md)'s wind edits, and reserve incoming
cells before later offers can merge. Do not replay callbacks or reset
source clocks. Verify ordinary plant, oxygen, mix and point inputs
before considering live scheduling. Preserve capacity refusal and
[319](319-b10-producer-boundary.md)'s future producer limitation.
