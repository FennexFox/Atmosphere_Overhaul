# B09-0008 — detached managed coarse initialization probe

Read [96](96-b09-frozen-initialization-screen.md), [95](95-b09-high-pressure-feasibility.md), [94](94-b09-r01-decay-contract.md). Owner-approved A-first feasibility; no production or coverage amendment.

## Hypothesis and bounds

Test whether the existing stored binary32 coarse correction has a
nonpositive outward binary64 interval energy upper bound on the exact
600 Pa pre-sweep witness, and whether the existing managed frozen SOR
completes 24 sweeps. A package-local temporary copy of the SHA-pinned
GuardedPortBlock source is instrumented; no repository C# or build
artifact is modified, no game process is launched. Use its actual
operator validation, factor, ApplyCoarse interval machinery, normal
post-proposal Observe, and normal fine/block/coarse schedule.

The initial *unaccepted diagnostic seed* is inspected with existing core
absolute 200Q ceiling instead of experiment 20Q, solely inside the
instrumented copy. Pressure remains 2000 Pa even for the seed, and
stored-flow equality, finite checks and affine agreement remain mandatory.
This is an explicit probe-only guard order experiment, not a change to
runtime cap or permission to use 200Q in runtime. Reject missing basis or
nonexact/unsupported scope. Proposal must have nonpositive interval
energy and pass ordinary 2000 Pa/20Q; no clipping or correction of
physical pressure, pn, RHS, Y or other caller inputs. No skip of an
uncertain initial energy. Ordinary later coarse skip policy unchanged.
Existing Observe is not a real Native evaluator here: the callback
recomputes the affine expression in managed arithmetic. No epoch/choke
updates or actual Record/queue/transport. Terminal 6Q is only a screen.

## Cases

- Actual 600 Pa witness: ordinary negative control; coarse-only probe.
- Synthetic fixed-operator scaling of 600 Pa pressure, pn and RHS by
  1600/600 and 4000/600, rounded to binary32; recompute stored seed flow
  using fixed Y and zero F0. Not a real 1600/4000 map or reference; never
  use as acceptance evidence. 4000 must fail initial pressure envelope.
- Negative controls: changed stored flow, inconsistent evaluator,
  absent coarse basis. Must reject, and input arrays remain unchanged.

Report managed interval upper bound, initial and observed working maxima,
terminal pressure/flow/residual, actual sweeps and coarse/block skip
counts. A managed candidate rejection is a finding, not a harness PASS
for the candidate. Negative-control mismatch is a harness failure. If
600 completes, compare against 0007 (within 0.01Q terminal and 0.2Pa
maximum pressure as a diagnostic consistency check only); native/epoch
adapter integration requires separate reviewed implementation. 1600
Record screen and actual selected transport accounting remain open;
4000 true stored pressure cap is not bypassed by an improved iterate.

## Execution

Requires existing .NET 10 SDK, Python, exact B08-0006 and B09-0007
archives. Run isolated package-local managed project, 7 cases total,
up to 48 completed frozen sweeps, zero new Native cycles/ticks. Verify
prior manifest, exact witness hash, source and document images before
execution; write full tool output and copied source diff to evidence.
Apply docs patch only after harness execution/negative controls succeed.
No persistent phase-specific test, solver edit, game build/deploy or
commit. All original gates remain: generalized R01 and A/B OPEN, physical
HOLDs retained, D NOT RUN, Phase 4 BLOCKED, Legacy default.

## 0008 local evidence

`AO-phase35-b09-0008-20261209T131927Z-a087b8ac.zip`, 17/17 manifest entries
verified; 4.983 s, 7 diagnostic cases, 48 frozen sweeps, no Native.
Actual 600 Pa coarse-only proposal interval energy upper -174.466029675;
initial/peak/terminal 4.622393/4.622510/4.590050 Q, maximum residual
0.003171434 Pa. Synthetic 1600 Pa upper -1240.647380369; initial/peak/
terminal 12.326380/12.326696/12.240133 Q, residual 0.008452508 Pa:
ordinary 20Q scratch passes, 6Q terminal screen fails. Scaled 4000 Pa
rejects initial pressure, and ordinary 600, stored-flow mismatch,
evaluator disagreement and absent basis reject as expected. No coarse
or block skips on completed cases. No actual Native evaluator, epoch
transition, Record, queue or physical acceptance. Next [98](98-b09-dynamic-initialization-probe.md).
