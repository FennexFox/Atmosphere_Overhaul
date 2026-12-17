# B06-0009 — bounded B v4 affine vent and short fan controls

Read [72](72-b06-b-vent-controls.md), [59](59-b04-closure-and-b05-handoff.md),
[71](71-b06-aggregate-assembly-contract.md). 0008 ordinary control batch
complete. New explicit `B06VentAffine` request, wire `v3-b06-vent`, evidence
`b06-vent-v1`. No change to production defaults, represented equations,
coarse Galerkin, sweep budget, R10 protocol, or old B04 v1/v2 admissions.
Use existing B v4 pinned bytes, 200/200 Pa, SOR24, 40 cycles, no warmup,
Profile Off, stationary door/grilles/duct. Existing 2000 Pa/40 Q scratch,
4 Q terminal hard envelopes and fixed 1.65 omega from accepted B04.
Existing joint basis (duct-connected sealed enclosure indicator, eligible
A enclosure indicator); do not generalize R10 aggregate policy to ported
regions without evidence. Require actual three duct groups (35,35,15 or
31 cells) and four open floor ports, one network/fan, 42 nodes, no sky/nozzle.
Opening the interior vent must include the whole 31-cell support and exclude
bathroom from independent A support. Reclosing restores the separate 15-cell
A support. Verify each solve's membership, exact Record, generation and queue,
all 24 frame receipts and six update boundaries, corrections 8/16/24.

Execute independent arms in this order: ordinary CoupledCoarse fan ramp
(control, trace), affine Closed (vent 0:0), Open (0:1), Cycle (0:0,10:1,30:0),
FanRamp (closed vent, fan 0:0,8:10,16:50,24:100,32:0); other arms fan 0:0.
This is R02-style and short R03/R04 smoke only, NOT full staged equilibrium,
R01, original B v3 save, running-fan duct rebuild, or general R13/R14.
Each run independent. Stop on launch/incomplete/structural error; preserve
well-formed quality HOLDs and continue independent arms. No retry or tuning.

Predeclared selected solves 1/10/11/30/31/40: direct sparse reference from
actual represented matrix (not Legacy truth), use existing accepted B04 R06
quality limits (RMS/max pressure error 1/16 Pa, normalized RMS/max residual
.001/.04 Pa, flow error .01 Q) for all four arms as a deliberately strict
first screen, not universal tolerances. On selected terminal rows also
require max absolute signed projected residual over duct groups <=1e-4
solver units, using the represented float32 diagonal; distinct from historic
post-correction trace norm. Capture actual pressure/response and all frames;
no claim of per-correction independent full reference. Trajectory review
screen: 2000 Pa, 8 m/s, 17–24 C, 4 Q (existing B04 source envelope and
bounded wind/thermal/flow screens); report >500 Pa separately, no physical
truth claim. Compare static open with 0008 CoupledCoarse/Legacy controls;
short ramp compared to same-build ordinary ramp, unequal ticks. Retain
R10 and actual Jet physical HOLD regardless of outcome. D accounting,
A integrated acceptance, R01, longer R03/R04, affine temporal, deferred
powered Jacobi, general cap/overflow policy and final cleanup OPEN.

Expected 5 Native runs/200 cycles, 1 ordinary trace (120 corrections),
4 affine runs (160 Record/queue pairs, 3840 frames, 480 correction attempts,
960 update boundaries), 24 direct references. ~45–60 s control, ~60–100 s
per affine run, total ~5–8 min including shared build/tests and reference.
No commit/push. Windows C# and Native tests pending.

## Reviewed disposition

0009 completed all five arms. Closed/FanRamp PASS, Open/Cycle reference HOLD
at the first open solve; all four trajectory and selected projected screens
PASS. Preserve the original limits and evidence. See [74](74-b06-b-vent-aggregate.md)
for review and bounded refinement.
