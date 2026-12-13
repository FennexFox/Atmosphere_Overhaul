# B10-0110 — fixed powered commands and strict stores

## Budget before launch under 0099

[239](239-b10-dispatch.md) changed selection and command binding.
[214](214-b10-powered-transitions.md) recorded a strict store failure
at R06 solve 19. Historical Immediate and detached controls cannot verify
live compact flow, rebuilds or queue joins on the bounded backend.

At most three serial isolated RW1.7 launches, R06 first, then R05 and R07
only after the previous execution and numerical checks pass. Use the
[238](238-b10-bounded-cadence.md) pinned B v4 200/200 Pa base, checksum and
ordinary clock, Off profile, zero warmup, one replay per arm. Fresh Release
with B10ImmediateIntegration, B10StructureTrial, B10InteriorIntegration
and B10BoundedDirect, no interval switch. Budget 40 synchronized cycles,
24 guarded sweeps each, 960 per arm, 1–2 minutes each based on 238,
180 s timeout. No floor discard, timing-only, pacing or speed probe.

Use RunRegression.ps1 with -Fixture B -Solver RhsOnly -B10BoundedPowered
-B10CycleFault OrdinaryDirectFan -Measure 40 -FanSchedule '0:100'.
Pin the temporary game, matching manifest and prepared base. Add only
the command below to the ordinary defaults.

| Arm | Change at completed steps 10 and 30 |
| --- | --- |
| R06 | -GrillePort insideA -GrilleSchedule '0:1,10:0,30:1' |
| R05 | -DoorSchedule '0:0,10:1,30:0' |
| R07 | -GrillePort outside -GrilleSchedule '0:1,10:0,30:1' |

Use inspect_b10_immediate_powered.py ROOT ARM --bounded --output SUMMARY.
Check actual fan, supports, effective openings, working limits, closed
flows, independent references and projected groups at 1/10/11/30/31/40,
Record, Finish/queue and synchronization. Report source gaps separately.
Stop on identity, execution or numerical failure or a new unexplained
physical outlier. Preserve prior physical HOLD and investigate its scope
before continuing if it recurs. A queued amount is not accepted delivery.
