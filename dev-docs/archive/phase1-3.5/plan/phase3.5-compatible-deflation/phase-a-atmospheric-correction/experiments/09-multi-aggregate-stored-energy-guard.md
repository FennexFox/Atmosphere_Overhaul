# 07c follow-up: energy-safe stored coarse correction (experimental)

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

Source base: 07c expanded regression plus guard-parity follow-up (uncommitted
on b1b4d58). This is a new numerical change, not just instrumentation. The
production default and the flag-off CoupledCoarse path remain unchanged.

## Observed failure

A Jacobi23, 40 cycles, MVID feba27fd-9dcd-48db-b7f0-28bf33053a45:
solve 30/sweep 8, one 35-cell group. Exact energy of the ordinary rounded
full step is +2.773234080966934e-10, despite projected residual decreasing
from 7.905422466002177e-6 to 6.994077e-11. The same build's A SOR24 passed.
Retain both original runs as evidence; do not overwrite or reclassify them.

## Contract

For ExperimentalMultiAggregateBasis only, evaluate the full-cell midpoint
residual energy change (including every affine duct port, even duplicates)
after the trial and before committing Fs. Double compensated summation is a
runtime guard, not an exact arithmetic proof. Require finite, nonpositive
energy and strictly decreasing projected norm. For an energy-increasing full
first trial, restore the snapshot, quantize each Galerkin shift to the nearest
even multiple of a conservative common float32 spacing covering both old and
ideal endpoints, and require exact representability of every shifted cell.
Check the pressure cap, norm and energy again. Record Accepted with reason
`uniform_storage_step` and actual uniform shifts. Failed trials still restore
pressure; no rejected trial commits Fs. Ordinary backtracking remains; it
cannot obtain the full-step trace exception if it accepts a partial step.

The independent rational audit retains ordinary full-step nearest-even proof
and unchanged residual/energy gates. For the explicit alternate path it
proves the ordinary full step would increase energy, exact uniform target
identity, representability, quantization bound, and nonpositive exact energy.
The bound is now the appropriate half-grid for this path only, not the old
per-cell half-ULP. Component and unrefined 1e-6 gates stay unchanged; the
long C scalar gate is not relaxed. Cross-check retained diagnostic shifts and
cell counts. Report uniform cells/corrections separately. No other accepted
storage reason is allowed.

## Verification / pending gates

- Native source-linked two-cell regression reproduces rounded energy ascent,
  checks fallback, flow commit and nonrepresentable binade-crossing rejection.
- Python tests cover ascent, alternate proof, forged reason, wrong shift,
  rounding-grid boundaries, and sampled diagnostic linkage.
- Offline counterfactual of the observed 35-cell correction passes the new
  exact audit: energy -2.954525107680495e-10, residual 7.524930379756805e-11.
  This is not a new runtime trajectory. Old Jacobi evidence must still fail.
- Run C# harness and rebuild/deploy; replay A SOR24 and Jacobi23 first.
- If both pass, run B/C short candidate and matched controls, then C long.
  Any material rejection/partial step or residual violation remains a failure.
- The new full-cell guard adds work/allocations in the experimental path;
  profile before considering production use. No new phase closure or R14-C
  stiffness claim. Phase 3.5-A accumulated-roundoff and Phase 4 gates remain.

## Runner

Opt-in CloseOnValidationFailure only closes the process launched by the
runner after isolation/identity handshake and completed export, gracefully.
Incomplete or unverified clients remain open; matrix stops if one remains.
No automatic kill on failure. Default manual diagnostic behavior unchanged.
