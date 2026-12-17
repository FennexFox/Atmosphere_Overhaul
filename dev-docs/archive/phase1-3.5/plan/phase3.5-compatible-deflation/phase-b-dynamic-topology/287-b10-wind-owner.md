# B10-0177 — target wind after launch

Independent review of [286](286-b10-restored-owners.md) found the worker
re-reading mutable source targets and elapsed stamps after the launch
lock. A same-tick move could redirect accepted work. Unregistration
could drop it. Conversely, an interval already flushed into the incoming
velocity queue could leave a positive stamp for a new command.

In the isolated bounded route capture only tick minus LastAppliedTick,
the original cell, clamped target and blend in registry order. The
worker receives a single-use local object, including the empty case.
Consume after explosion velocity and before local forcing at the prior
application site. Never read the registry on this path. Check finite
elapsed rate products and combined pending, queued and continuous
temperature and moisture additions before draining. This guards the
input cut, not all subsequent field arithmetic or unbounded API inputs.

Tests/ElapsedTime/Sources linked the real enqueues, selected drains,
rate edits and target operations. Original (4,−2) at .5 per tick for
two ticks took (0,2) to (3,−1) after a move. The next target applied
once after unregister. Same-tick flush, no recapture, empty, alias,
repeat, order, clamp and elapsed and summed overflow cases passed.
Field arrays and Unity math were substitutes. All eight groups passed,
as did MapAdmission, Support, 31 runtime groups, both preparations and
both RW1.7 builds. Python 1,200 with two skips. No client launch.
No pressure model, scheduling, default or save policy change.
