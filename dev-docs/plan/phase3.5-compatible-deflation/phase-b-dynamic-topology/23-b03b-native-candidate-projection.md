# B03b — Native dynamic candidate projection protocol

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: implementation and offline tests; RW17 compile, Native candidate,
Native fault injection and transport NOT RUN. 0022 criteria unchanged.

## Scope and dispatch

Use `run_b03b_baseline.py --fixture-base <prepared C> --candidate-projection`.
Four isolated RhsOnly dispatches (24 SOR / 23 Jacobi, coarse off/on), each
with the exact accepted normalized 0020 fixture and one requested cycle.
Only explicit candidate + owned low-pressure pilot enables the adapter.
MatrixTrace and nominal B03b observer are disabled for these arms; they
remain unchanged for the baseline. Use the existing B03a schedule and
`DynamicGuardedSolve.RunNative`; C block/coarse mathematics unchanged.
After the actual Record, stop before gradient/transport and quarantine.
A deliberate zero-cycle abort is projection evidence, not cycle success.
Fault switches are not authorized by this protocol. Stop on the first
failed arm; retain evidence and do not retry with relaxed guards.

## Evidence and audit

The distinct candidate wire captures frozen inputs/response/support,
initial pressure/flow, real Native UpdateChoke pre/post states and inputs
at all six boundaries, the terminal diagnostic update and restored state,
and actual final pressure, working/exact/recorded flow and recorded ports.
The adapter's existing JSON contains each window lease/rows/frames, energy
bounds and residuals. Check the immutable live inputs and topology during
solve, all evaluated pressures and exact flow limits, and publish proof
only after the Record checks. A thrown solve must restore the adapter's
owned transaction and discard incomplete proof; this is not a substitute
for the separately required Native fault tests.

The offline inspector matches initial normalized 0020 inputs, replays the
actual coefficient updates independently, checks epoch renewal only on
represented-row changes, and reconstructs port/coarse matrices using exact
rational arithmetic. Check actual float32 port/coarse stores and nonpositive
stored energy, window boundary continuity and residuals, final epoch and
Record identity, and terminal probe restoration. The full-grid residual is
recomputed at window boundaries. Distinguish C's diagonal-scaled residual
from the 0020 Pa-equivalent unscaled residual used in the frozen quality
screen. This is not independent bitwise replay of every nonport smoothing
store. No physical transport acceptance is implied.

`CANDIDATE_PROJECTIONS_COLLECTED` means four structural projection proofs
were collected; `qualityPassed` and `nonunitCoverage` are separate flags.
A false flag requires review before closure or transport; do not alter the
0022 bounds after observing results. Candidate projection is followed by
actual Update/Scratch/Record rollback tests and limited transport checks.
No new general low-pressure safety/transport subsystem, no C reopen, no
production default change or common-source relocation.

## Verification

Python 86/86 PASS in reconstructed analysis checkout (10 new numerical
controls, 76 prior tests). Native compile and game execution require the
local RW17 build/deploy. Existing source hashes and launcher/fixture full
remote preimages were checked when generating the patch; local patch
application verification uses reconstructed source/context, not the
user's worktree. No automatic commit or push.
