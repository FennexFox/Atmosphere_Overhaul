# B04d bounded response roundoff compatibility (0008)

> Historical B04 experiment record. Status, limits and commands below belong to their recorded trial, not the current next action. See [B04 closure and B05 entry](59-b04-closure-and-b05-handoff.md). Preserve all FAIL/HOLD/NOT RUN evidence.

2026-12-08. Current next action; read [53 control review](53-b04d-control-review-and-response-skew.md),
[52 control gate](52-b04c-verification-and-b04d-control-gate.md), [45 handoff](45-b04-handoff.md)
and the master plan. The project goal review directed the simplest measured
compatibility fix, not a general nonsymmetric solver or a new research gate.
0007's archive audit and exact rational identity are retained as historical
analysis. Its proposed per-correction skew interval certificate is superseded
by this bounded trial, **not implemented**. C/B03b policy remains strict.

## Scope and implementation

- No change to prepared `Ys`, `F0s`, native factorization, port/graph order,
  coefficient schedule, Record/Finish, transport, production dispatch or physics.
- Only `GuardedPortBlock.SolveAffine` (explicit B04 entry) accepts unequal
  finite, strictly negative response pairs within four adjacent binary64
  representable values. Structural zeros/signs remain exact. Observed maximum
  is three bit steps over the 640 deduplicated control samples. Four is a
  preregistered narrow trial screen (one step beyond observed), not a general
  error guarantee, and may not be widened after seeing candidate failures.
- For actual skew or assembly-order asymmetry in the affine path, construct
  the symmetric part of the *small assembled correction matrix* by mirroring
  one pair average. The coarse matrix is assembled in both directions before
  mirroring. The raw Y is never averaged; compute all residuals/flows using
  raw Y/F0 and the actual represented atmospheric diagonal. Row and (if raw
  skew) column positive margins bound the symmetric part; retain existing
  atmospheric storage checks, pivots, port condition estimate, envelope checks,
  actual native affine comparison, detached execution and transaction rejection.
  No new fallback or retry. The exact-symmetric/strict branch uses the existing
  stored energy guard and identical assembly order.
- For the near-symmetric branch, independently recompute raw local residuals
  before/after the actual float32 store, including every port's affine term.
  Use singleton rows for block and group sums for coarse. Let `R0,R1` be their
  infinity norms and `S0,S1` the maximum projected-row sums of absolute
  equation terms. Trial requirement `R1 <= max(0.5*R0, 8*2^-24*max(S0,S1))`.
  The half factor checks material contraction for a direct local correction;
  the floor allows ordinary float storage roundoff at a nearly solved row.
  This is a conservative empirical local screen, not a proof of forward error,
  global convergence, exact energy descent or physical conservation. Actual
  pressure and flow envelopes still apply. If the screen rejects, stop and
  review evidence rather than widen constants automatically. A no-op with a
  large residual is not accepted. It does not impose monotonic global residual
  at each smoothing sweep. Approximate frames set `ResidualGuardUsed` and
  report raw local before/after/limit; the corresponding energy fields are NaN
  (not applicable), never a fake energy PASS. Any future exporter must branch
  on that flag, not serialize NaN as an energy certificate.
- All existing passive and B04c exact tests are mandatory regressions. No
  Native candidate armed and no new B04 acceptance claim in this increment.

## Bounded source-linked tests

Extend the existing AffinePortLayout test executable, no new test framework:
K01 SOR24, K02 WeightedJacobi23 (each coarse off/on, 7 windows/6 updates,
raw dense reference and exact terminal full flow); K03 duplicate cell/closed
port and coarse projection; K04 4-step acceptance, 5-step/zero/sign rejection,
strict passive rejection, misleading evaluator rejection by raw residual
screen, injected fault and detached caller preservation. Use raw observed
binary64 Y/F0 from `R06-UnitJacobi23-CoupledCoarse-20261208_162109_870_a2dc63b1fbf743cda4f7cad82dd8bf27.zip`, solve 31, sweep 8
(R06 after reopen; four active ports). Atmospheric A, port cells and dynamic
changes in K01/K02 are **manufactured**, not Native full-row replay. 0006 archive
SHA256 `79096407f1bc68d3a4026a659250690dabb2c8b1fc87a6028920877e27cabb26`. Expected 93 managed groups (89 existing + 4),
144 historical B03b Python tests plus 4 audit tests. Actual C# execution and
RW17 build/deploy require the developer environment. Do not infer Native PASS.

## Next action / scope stop

After managed/build approval, move directly to minimal Native affine adapter
and versioned B04 observation protocol. Obtain the needed actual represented
rows, initial/terminal pressure and flow, support and topology identity at
selected existing scenario boundaries; freeze stage-specific numerical and
physical envelopes from matched controls plus independent reference before
arming the candidate. Reuse existing trace/inspector and rollback machinery
where possible. Do not add general skew energy proofs, repeated control
matrices, a new pressure codec, new physics, or performance work. R05–R09
SOR first, then bounded WeightedJacobi23; keep UnitJacobi23 HOLD. B04d/B05/B06/D
and A integrated gate remain open, Phase 4 blocked, Legacy default. 0007/0008
are one uncommitted increment toward Native B04d; no independent commit yet.
