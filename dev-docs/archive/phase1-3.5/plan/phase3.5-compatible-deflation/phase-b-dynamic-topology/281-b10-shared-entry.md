# B10-0170 — shared detached entry

The bounded worker ordinarily starts from WorkingOnly. The first
controlled R01 and specific R02 entries in [263](263-b10-bounded-r01.md)
and [259](259-b10-bounded-r02.md) still use GridOnlyGmres before their
first sweep. Keep that calculation and Immediate comparison intact
while removing the RW1.7 project link into Tests. The shared source in
Simulation is conditional on AO_B10_GMRES. Test projects now link to
it. GridPcg and its comparison symbol stay in Tests.

No Native launch. Release metadata showed neither GridOnlyGmres nor
InteriorFactor in default, only the former in Immediate and both in
the bounded interval build. Zero errors and 6/6/5 warnings respectively.
Both preparation and layout variants, 31 runtime groups, the dynamic
schedule, native transaction, epoch and bounded interior checks passed.
ElapsedTime built. Python discovery 1197 with two skips.

Replayed [243](243-b10-bounded-stores.md)'s four frozen inputs with
the bounded structure build. Compared the complete JSON including
decoded floating-point bits against the archived bounded runs.
Only ms and bytes differed. No claim of a new trajectory or admission.
The historic disposable cost builds also needed fresh insertion sites
after the scoped update, row-validation extraction and local branch.
Both staged variants compiled. No repeat of the timing experiments.

This removes a build dependency. Existing regression setup, command
selection limits, save and timing decisions remain separate.
