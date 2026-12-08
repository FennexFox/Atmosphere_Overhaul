# B03b — Native coefficient transaction, integration increment

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: implementation prepared, managed regression and game compilation NOT RUN,
Native NOT RUN. Base remote HEAD `29632fd7a93382f42420e8267a0ded770829ab80`;
B03a 12/12 accepted. Local tree inaccessible (connector HTTP 429), patch check
on exact reconstructed B03a source and remote dispatch/document contexts only.
No C reopen, changed matrix disposition, default promotion or automatic commit.

## Narrow dispatch and mutation boundary

The new `AO_REGRESSION_DYNAMIC_PORT=1` route is separate from C and ordinary
coupled/Legacy routes, selected at the existing post-setup pressure solve boundary.
Requires explicit B03b-v1 protocol, marker, first sampled RhsOnly solve, prepared
nominal two-port C Default stationary geometry, passive fans, no duct skies,
no nozzle, no multi-aggregate or competing probe, divisor 1, 23/24 fixed sweeps,
4/8 update/correction cadence and individually supplied pressure/flow safety
limits no greater than the C core's hard caps. These are restrictions, not
approval of any runtime pressure seeds or envelope. No launcher change yet;
DO NOT manually arm the flag or launch a candidate before the matched baseline
and evidence protocol are reviewed. The existing launch/manifest checks must
not be bypassed. No default setting changes.

`DynamicGuardedSolve.RunNative` explicitly supplies the observational native
`DuctNetwork.EvaluateFlows` callback for each C window observation, including
initial, pre/post block, SOR half and coarse states. The original Run entry
remains detached-only and still rejects an input Evaluate delegate. C and B02
core files unchanged; B03a core extended, not a new C experiment. Every window
uses its own guarded factor and projection and exact native starting flow.
Native order may differ from dense affine evaluation; retain C's actual
agreement bound and exact native final equality, no tolerance expansion.

`UpdateChoke` is called six times on a copy of scratch pressure, with actual
FaceOpenX/Z, beta, rhs, candidate caches and retained multipliers. Before and
after, assert represented coefficient = base * multiplier exactly. At a stale
candidate stamp, require all retained multipliers to be unit before calling
UpdateChoke: a nonunit reset would invalidate represented rows/RHS and is
rejected, NOT repaired. This confirms an actual state guard, not an observed
Native defect or a general topology solution. No enclosure rebuild inside a
solve: require prepared enclosure/cache stamps. The prepared response, native
port order, open state, component mapping and scale are checked throughout.
DuctPrepareSerial=1 denotes this single prepared transaction only; not a
cross-step generation counter. No concurrent writes or reprepare within a
solve are supported. Support is selected once from the existing native
closed-component rule and kept frozen; absent eligible support means base
coupling only. Group limits, passive F0 guard and other C numerical guards
remain authoritative. A-support/multi-aggregate integration is later work.

Actual updated rows copied back to the detached window adapter are compared at
next update and before recording. Update trace records candidate stamp, reported
change and changed X/Z/beta/rhs/multiplier entries. At final pressure perform
one additional diagnostic UpdateChoke using an inner checkpoint, then restore
its exact pre-probe state in finally; this seventh *probe* is not accepted or
transported, nor a seventh scheduled update. Report drift; no nonlinear terminal
convergence threshold yet. Final accepted epoch retains the B03a schedule.

The outer checkpoint captures pressure read/write identities and bits, working
and recorded flow, recorded port pressures, scratch arrays, record/coarse flags,
last sweep, face/beta/rhs arrays, all six choke multiplier/base arrays, candidate
array identities, candidate stamp and active/any flags. On Update, Scratch or
Record fault (or exception before successful return) restore both mutation sets,
verify contents and identities, remove accepted proof and abort, never fall back
to Legacy. Fixed mask/alpha/pn/omega checked at update/final boundaries. This is
post-setup **solve-local** rollback, not whole-step state recovery: preparation,
SOR map initialization, pre-solve sources and shared post-return finalization
are outside this checkpoint. The caller must stop rejected isolated runs;
no claim that resuming a rejected game tick is safe. Before successful Record,
verify all pressure/record buffers still match the original; then copy accepted
pressure and exact flow, call DuctsEndSolve once and check FRecorded and port
pressure. Later pressure storage and transport remain distinct, unverified.

Evidence schema `ao.dynamic-guarded-port.v1` has per-window represented port
rows, frame and coarse proof, residuals, six actual updates, rolled-back terminal
probe, final flow/ports and epoch. Rejections report reason, fault, completed
update traces, commit/Record flags and restoration disposition (precondition
rejections before checkpoint may have no proof). Independent inspector and
matched fixture/launch manifest binding are still needed before a Native trial;
status accepted in this file is only adapter acceptance, never a B gate PASS.

## Predeclared local compile/managed gate

Run unchanged B03a suite again as adapter interface regression (not C closure)
and new `Tests/DynamicNativeTransaction` source-linked 7-case suite. Require
exact 12/12 B03a and 7/7 B03b markers, exit 0; new suite asserts array identity
and bitwise restoration after simulated Update and Record, terminal checkpoint
restoration, two evaluator cases with independent exact manufactured answer
(56 Jacobi observations, 82 SOR observations), affine rejection and reset
mismatch with rollback. These use manufactured state and evaluator, NOT the
actual LocalAtmosphereEngine partial or game runtime. Also compile the actual
1.7 game project (`1.7/Source/AtmosphereOverhaul.csproj`) with the 1.7 game
references and .NET 10 reference pack, no deployment/launch. The initial
1.6 target was corrected before successful compilation; see the record below.
Collect source revision, diff, hashes, managed outputs, build output and DLL
SHA256. Game assembly MVID and fixture identity needed at subsequent launch.
No automatic commit until evidence reviewed. Build artifacts and ZIP outside
repo; exclude bin/obj from any eventual commits. If compilation or either suite
fails, retain evidence; do not advance to Native trials.

## Next increment after compile/managed gate

Prepare B03b Native protocol and independent inspector, freeze matched
pre-change baseline/fixture identities, method/sweeps, seeds, time/settings,
intermediate and final limits before candidate. First controlled passive
nominal update/no-change case; then meaningful coefficient change and actual
Update/Scratch/Record rollback. Ensure nonzero transition cases really change
represented rows and confirm final probe drift. Record stage-local output and
accepted transport separately. Only then assess B03b closure; B04/B05/R01–R14
and production are not approved by this increment.

## Compile/managed gate disposition (2026-12-07)

19/19 managed and actual 1.7 game compile PASS; see
[07-b03b-rw17-compile-verification.md](07-b03b-rw17-compile-verification.md).
Native runtime remains NOT RUN; the candidate remains unarmed until the
matched baseline and independent inspector protocol are reviewed.
