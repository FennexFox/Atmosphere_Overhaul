# B03b — isolated low-pressure projection pilot (implementation)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

2026-12-08. Implements the first **projection-only** increment following
[16](16-b03b-live-input-screen.md). New RW17 compile and Native execution
NOT RUN. Python synthetic suites 54/54 PASS (13 new projection tests).
The accepted v2 detached manufactured archive was independently re-inspected
with the updated observer; its historical result still passes. No candidate,
transport or full-cycle acceptance, production promotion, matrix disposition,
C reopening, B04 entry or automatic commit. Common source relocation deferred.

## Frozen request and scope

Only the verified prepared C save `66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592AF0B5D`
(case-insensitive), RW17 `1.7.5028 rev893`, Default 12x12/9x1, passive two
floor-port network, no fan/nozzle/sky, divisor 1, 0 warmup, one attempted
measurement, 23 Jacobi or 24 SOR sweeps, Legacy or ordinary CoupledCoarse.
Keep the nominal 200/200 Pa runs and detached manufactured mode separate.
Pilot seed: ambient 2000 Pa, duct room +1 Pa, lobes +800/-800 Pa, neutral
corridor/exterior. A pressure reference override is owned by the verified
map replay after the existing MVID/map/save/isolation checks, before
seeding. It is not a setting and is never scribed. A map with this override
must be discarded, not resumed or saved. Only the isolated process is
intended to run this experiment. Node absolute pressure initialized to
2000 Pa; fixed modeled NodeAmount remains 0.5, not a mass rescaling. Check
zero current/prior duct flows and unit throttles at initialization and
immediately before the real PrepareDucts, with the same network object.
No arbitrary pressure-field reseeding outside the fixture.

## Deliberate stop and safety boundaries

A full cycle is not permitted yet. The ordinary solver and exact Record run
on the low-pressure live fields, with normal setup, actual Legacy choke
updates and the ordinary CoupledCoarse comparison. At each observed sweep,
coarse action, initial and final sample, require finite full-field gauge
pressure magnitude <=2000 Pa, active absolute pressure >=1000 Pa, exact,
working and recorded standard volume flow magnitude <=0.1 m3/s, finite
represented operator and base*multiplier consistency. The independent reader
rechecks the actual float32 states, affine response and finite residuals at
sampled stages. These are **new conservative pilot trip limits**, not
physical tolerances, historical R14 limits or proof of safe transport. The
standard flow limit is not a local-volume-flow limit (low density makes the
difference large). Do not increase it simply to get a successful run. No
claim of continuous monitoring inside a single sweep or correction.

After observer export and MatrixTraceEndSolve, throw a dedicated sentinel
before pressure-gradient application, wall leakage, finalization, FinishDucts
and publication. Fail closed also if the solver unexpectedly returns to the
worker. The map-side failed-worker branch skips normal synchronization,
snapshot publication and completion gas transfers, clears the prepared/recorded
network flags and engine/prepared references, and reports the attempted cycle
as failed. Quarantine the map for the rest of the isolated process. Do not
claim whole-cycle rollback: initial/provisional fields and recorded solver
state were mutated in the disposable process. Bootstrap failure after override
also quarantines it. No low-pressure transport is authorized by this patch.

A separate expected-stop disposition is required, not an ordinary completed
window. Verify exact isolation and source identities, manifest entries, seed
rows, seed/prepare/stop/quarantine markers bound to MVID/run ID, raw observation,
ordinary matrix trace and zero measured completed cycles. All four arms must
be reviewed; actual nonunit/RHS changes are reported, not required for archive
collection. Unexpected stops and safety trip failures are INCOMPLETE; retain
logs and evidence, stop subsequent arms. Legacy may show no actual transition
in this changed environment; CoupledCoarse has no iterative choke updates.
Neither a terminal hypothetical update nor detached nonunit evidence counts
as an actual transition. The live input screen is not a prediction of the
new solution.

## Run and review

After applying 0017, run `python .\Tests\RuntimeRegression\test_b03b_live_projection.py -v`
and the prior four Python suites. Rebuild/deploy RW17 through AO_DevTools;
run `python .\Tests\RuntimeRegression\run_b03b_baseline.py --fixture-base "$fixtureC" --live-choke`.
The runner preserves the existing strict source/build/manifest checks and
requires the new full-source identities, clearing unrelated inherited AO
flags. ZIP in Downloads, `AO-phase35-b03b-live-projection-*.zip`.
`LIVE_PROJECTIONS_COLLECTED` means four successful evidence collections with
zero completed cycles, no candidate or transport. The standalone inspector
`inspect_b03b_live.py <archive>` independently replays it. If a bootstrap
or validation failure leaves the isolated client open, inspect it and close
it without saving/resuming; preserve retained run directories. Do not bypass
source checks or use a live colony. Before any full-cycle trial, review real
pressure/flow/nonunit evidence and design local-volume/transport bounds and
failure handling. Do not conflate this with native dynamic candidate rollback.

Source modifications prepared from the exact remote 29632fd full-file
identities and accepted accumulated 0010/0012/0014 changes. Patch application
and whitespace checked against reconstructed context and fully materialized
new/observer/Python files. No local repo, .NET SDK or Windows PowerShell here;
C# compilation, PowerShell execution and game integration remain NOT RUN.
