# B03b — first low-pressure projection rejection and diagnostics

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

## 0017 runtime disposition (2026-12-08 KST)

Evidence: `AO-phase35-b03b-live-projection-20261207T235341Z-dqdpx90y.zip`
SHA-256 `ae3af6f9fe2659b60da152daa33bcf8e2d048c3738b1be301ff6669efa9b1678`.
Outer manifest 16/16 and inner runtime manifest 25/25 verified. All five
before/after source snapshot files byte-identical; reported 37 expected blob
identities and 20/20 staged core source identities matched the expected list.
RW17 1.7.5028 rev893, build exit 0, five existing warnings, zero errors,
.NET SDK 10.0.404 and ref pack 10.0.15. Build 2026-12-07T23:53:28.3253923Z;
AO MVID `fc32fde1-8b61-4876-b61f-2338d3276444`, SHA-256
`c4ab66b089394484d9c95d8e73b68a7dfca6159ce5859565de387b942bec8cab`.
No assembly bytes or isolated Player.log in evidence.

Only the first Legacy24 arm started. Run
`20261208_085342_134_487cf9f8b90e4c6eb500f71554db587b`.
Initial trajectory: duct room 35 cells +1 Pa, A/B 144 cells each +/-800 Pa,
corridor nine cells 0 Pa; all 21 C, reported initial regional wind zero.
Ambient 2000 Pa, eight duct nodes all 2000 Pa, NodeAmount 0.5 each,
reported zero flow history and unit throttle. Prepare ownership marker present.

Native exception in `B03bLiveCheckSample`, stage 1 sweep 1:
`standard flow guard stage=1 sweep=1 q=0.35362223199327986`.
Magnitude 3.53622 times the frozen 0.1 m3/s standard-flow stop bound.
The guard examines exact, working, then recorded arrays, but this exception
alone does not identify the triggering channel or port. No claim about its
cause, later choke transitions, or actual transport velocity. MatrixTrace
one solve started, zero completed solves and zero corrections. No success
observation or deliberate-stop marker. Missing stop marker was a secondary
Python exception, not the native cause.

Quarantine reports expectedStop=false, hadPrepared=true, hadRecorded=false,
noPendingDuctGas=true, clearedDucts=true, normalSynchronizationSkipped=true,
completedCycle=false. Run aborted simulation_failed, measured 0/1; launcher
closed isolated client on validation failure. Bundle INCOMPLETE, remaining
three arms NOT RUN; candidate NOT RUN. This is evidence of first-sweep guard
and quarantine behavior, not projection or physical acceptance.

## 0018 diagnostic increment

Retain the 0017 request and every numerical limit. Before throwing on a
live sample guard, serialize the complete offending sample into the existing
observer buffer; atomically export it as `b03b-live-rejected-prefix.bin`
without a success trailer. No extra solve/update/transport is performed.
The normal completed observer file remains exclusive to completed projections.
If export fails, preserve guard message and reject the arm. A failure before
sample serialization or a nonfinite/corrupt prefix may still prevent independent
replay; raw evidence and rejection remain distinct from a successful run.

Independent prefix reader checks schema, identity, cadence, affine flows,
represented state continuity and replay of any preceding updates, verifies
that the prefix terminates at a violating sample and does not continue after
a preceding guard violation. Reports signed exact/working/recorded standard
flows per port, initial and offending pressure, pn, row coefficients and RHS,
neighbor pressure/face weights, Y/F0/scales, violating channel and residual.
Compare finite standard-flow rejection to native message. No relaxation of
thresholds; `INCOMPLETE` and nonzero exit remain on rejection. The first arm
still stops the matrix. Existing historical evidence is not retroactively
claimed to contain a prefix. CLI reports native rejection before checking the
success marker; wrapper saves diagnostic JSON if independently validated.

Python 59/59 PASS (five new rejection-prefix tests); C# compile and Native
re-run NOT RUN. Next: inspect first offending port/flow and initial-to-sweep
pressure change; determine if the original low-ambient input needs adjustment
or a separately justified projection-only bound. Do not raise the existing
limit based solely on a rejected value. No transport, dynamic candidate,
Phase C reopening, source relocation, or automatic commit.
