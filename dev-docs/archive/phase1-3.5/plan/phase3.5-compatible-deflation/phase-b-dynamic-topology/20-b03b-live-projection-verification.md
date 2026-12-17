# B03b normalized low-ambient Native projection verification (0020)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

## Disposition: LIVE_PROJECTIONS_ONLY

Accept the normalized 0019 projection-only evidence, not a completed cycle
or a dynamic candidate/production acceptance. No change to solver, limits,
stiffness, serialization, source placement, or Phase C disposition.

Archive `AO-phase35-b03b-live-projection-20261208T000909Z-cp_09h80.zip`,
SHA256 `1ce2abdc0464ccf15e49cb1c69fbda0e3859b0ae66293293397e0981d5e976b7`.
Outer manifest 24/24, inner manifest 108/108 verified including membership,
size and SHA256; all five pre/post snapshot files byte-identical. HEAD
`29632fd7a93382f42420e8267a0ded770829ab80`, dirty working tree; 37 reported
expected blobs and 20 reported staged build-source identities agree with
bundle checks. Eight local inspector/test Git blob identities verified;
14 available untracked source/document SHA256 values independently match
(including Windows newline normalization as applicable). Python 63/63 PASS
in review environment. Independent `inspect_b03b_live.py` re-execution
passes and exactly reproduces combined and per-arm summaries. Original DLL,
save bytes and isolated Player.log absent; reported build/loaded identities
are not a byte-level re-verification of the DLL/save.

RW17 `1.7.5028 rev893`, SDK 10.0.404, ref pack 10.0.15, Release build exit 0,
5 previously observed warnings, 0 errors, built 2026-12-08T00:09:05.8623033Z.
AO MVID `072cc711-5465-4bd7-becd-2ee7f6a8a43d`, DLL SHA256
`326925831c6ff778fef81e4293bf4dbbb4de765b98ef12a4344811a0a2235773`.
Same fixture SHA256 `66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`.

## Actual inputs and stopping semantics

All four arms: 250x250, 57992 active residual rows, ambient 2000 Pa,
35-cell duct room +1 Pa, 144-cell lobes +800/-800 Pa, 9-cell corridor 0 Pa.
323 nonzero seeds, 62177 zero cells, 62167 background cells normalized;
prior background range [-13.90625,0] Pa. Full initial pn/pressure matches
independent geometry. Passive ports 2578/2585, dt 0.20000000298023224,
PaPerUnit 12, FPerQ 0.101325, Y diagonal 0.09526268907502328,
off-diagonal negative same value, F0 zero, divisor 1. Initial residual RMS
6.644404397310391 Pa, max 800.0000071414779 Pa. Initial exact standard Q
0.07834746557852171 m3/s. Four terminal windows aborted/simulation_failed
with measurementCompleted=0 by design, recorded flow and complete matrix
trace, stop after MatrixTrace before gradient; quarantine markers confirm
expected stop, cleared duct references, no pending duct gas, normal
synchronization skipped. Each arm has 3 correction records at 8/16/final.
Do not treat these as four successful physical cycles or physical stability.

## Observed solver results

| Metric | Legacy PackedSor24 | CoupledCoarseSor24 | Legacy Jacobi23 | CoupledCoarseJacobi23 |
|---|---:|---:|---:|---:|
| Peak absolute gauge Pa | 800.001801 | 800.001984 | 800.000061 | 800.000061 |
| Peak exact standard Q m3/s | 0.083386242 | 0.079304969 | 0.078347466 | 0.078347466 |
| Peak working standard Q m3/s | 0.083394467 | 0.078347466 | 0.078347466 | 0.078347466 |
| Final recorded abs standard Q m3/s | 0.007594085 | 0.007585960 | 0.007364110 | 0.007371218 |
| Final max abs gauge Pa | 545.386826 | 762.387589 | 560.009354 | 799.993835 |
| Final lobe A-B mean difference Pa | 1069.882773 | 1480.128097 | 1107.795311 | 1581.951849 |
| Final residual RMS Pa | 0.020832417 | 0.288350050 | 0.531112174 | 0.917283262 |
| Final residual max Pa | 2.052874046 | 5.382342308 | 19.016497835 | 37.752380399 |

Lobe means recomputed directly over the fixed fixture A/B cells from
final raw pressure arrays. Residuals evaluated on each arm's own represented
operator; different coefficient epochs are not a common energy or residual
comparison, nor is Legacy a reference solution. All observation samples
satisfy unchanged 2000 Pa gauge, 1000 Pa minimum absolute active pressure,
0.1 m3/s standard-flow guards. No gradient, wind, temperature or transport
trajectory measured after projection. Do not import these bounds into a
full-cycle physical acceptance gate.

## Actual choke transitions and limitations

Legacy24: updates at 4/8/12/16/20/24, one X face (5842, x92 z23),
initial nonunit multiplier 0.04451988264918327, minimum across those
updates 0.01228822860866785, final 0.012586072087287903.
Legacy23: updates at 4/8/12/16/20/23, three X faces (5835,5842,5844,
x85/92/94 z23); first update factors 0.04436125606298447,
0.047655392438173294, 0.026563148945569992; minimum across updates
0.020646270364522934. Final factors 0.03272068873047829,
0.04493340104818344, 0.022841552272439003. Every update independently
replayed exactly; no representation mismatch. Unit cache reset on first
update only. Positive Legacy24 changes imply the existing PackedPack
condition is met, not a direct instrumentation count of repacks. No Z,
sky beta or RHS change. No actual topology transition or nonunit reset.
CoupledCoarse both arms have zero iterative choke updates by design;
terminal hypothetical update zero for both, not evidence of convergence
of a nonlinear dynamic solver. Legacy terminal hypothetical changes
remain nonzero: maximum multiplier drift 0.0002046162262558937 (SOR24)
and 0.002811707556247711 (Jacobi23), reported relative change
0.016257353127002716 and 0.08593057096004486 respectively. Terminal
probe restores coefficient/cache/pressure/flow state bitwise. Do not
claim nonlinear fixed point or treat terminal hypothetical as committed.

## Next gate (not implemented)

Before full-cycle low-ambient baseline, audit pressure-gradient/jet limits,
wall leakage, duct FinishStep, Advect, gas pending/consumer semantics and
standard-to-actual volume conversion at low absolute pressure. Derive
separate pretransport checks from actual accepted flows and represented
content/volumes, not merely standard Q or comparison with Legacy. Define
whether staged detached completion is required to inspect chain flows
before Advect; do not raise existing projection safety limits. Retain
quarantine on rejection and historical nominal/negative controls. Freeze
criteria before candidate experiments; nonzero RHS live transition,
actual topology change/nonunit reset and candidate fault paths remain
unverified. Candidate NOT RUN, full cycle NOT RUN, no B04 entry, C closed,
Legacy default, common C# relocation deferred as a separate refactor.
