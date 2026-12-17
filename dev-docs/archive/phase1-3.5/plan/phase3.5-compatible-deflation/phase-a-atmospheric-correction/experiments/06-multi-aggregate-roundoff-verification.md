# Phase 3.5-A: 0007b projected-residual verification revision

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

## Historical result (do not relabel)

Native revision `18f504b8d11de46adca869da427e818a58a2debb`,
MVID `a0c9d150-689b-4d15-8c2f-11e37d81b9f1`, prepared B v4 replay.
Evidence ZIP `ao-regression-All-20261207-101903-212.zip`,
SHA-256 `dcbd23ae6d1e8b26077f6bbd2eb75caf63b330f425c150472dca1e94e672b044`.
Control `20261207_101709_283_0c70b4e5f1ca42de9d9d499b94865d4b`; refined `20261207_101800_487_b31acb96f7884c6f9553288afd47406d`.

The refined run completed 40 measurement cycles, but the original launcher
failed `inspect_run.py` (client left open). Original four errors, reproduced
using the unmodified `check_diagnostics.py`:

```
FAIL: summary projected residual: 3.819713028145338e-06, limit 1e-06
FAIL: solve 20: projected residual: 3.2494522843276706e-06, limit 1e-06
FAIL: solve 30: projected residual: 1.0757498372900044e-06, limit 1e-06
FAIL: solve 30: projected residual: 3.819713028145338e-06, limit 1e-06
```

This is a new verification revision, not a retroactive claim that 0007a passed.
Do not modify raw evidence, its launcher manifest, or the historical verdict.

## Gate and scope

`1e-6` was an empirical projected-residual limit for component-constant bases.
Splitting the component introduces internal face differences into separate
projected residuals; float32 storage errors then need not cancel per basis.
Do not replace the limit with a larger constant.

Keep the existing raw limit for unrefined corrections and standalone
`check_diagnostics.py`. In a matching, original-root, prepared B v4
CoupledCoarse/Off/24-sweep/40-cycle MultiAggregate run, require:

* Existing independent stencil, matrix, energy, port and rollback checks.
* Complete 120-record schedule; exact prescribed partition and no nozzles.
* Interpret captured IEEE coefficients and pressure values as exact rationals.
  Assemble H = Z^T B, g = Z^T b, C = H Z with fixed outside pressure.
  Solve C s = g - H p exactly. For every accepted step, every stored q must
  be nearest float32 to p + Z s (ties to even). This restricted audit proves
  full steps; it does not excuse arbitrary relaxed or capped steps.
* Local radius u_i is half the larger adjacent float32 spacing at q_i.
  Exact r_after = g - H q must satisfy |r_after| <= |H| u componentwise.
  The reported norm must fit the same bound plus the existing 1e-10 per
  group trace-consistency allowance.
* Sum signed residuals by original air-mover component. Its L2 norm must
  remain <= 1e-6 for all accepted steps, independently and in the trace.
* Bind all raw accepted trace norms to the diagnostic summary maximum,
  outcome counts, and retained sample identities, norms and group residuals.
  No missing/partial audit can substitute for the old scalar check.
* Match final group details by (component, aggregate), not component alone.

No solver, native code, correction schedule, or numerical acceptance tolerance
is changed. The rational proof runs only in the offline Python checker; no
simulation-cycle cost is added. It is bounded to the existing B replay's
at most 101 selected cells and 5 groups, not a general-purpose exact solver.
The separate legacy-versus-atmospheric final energy/roundoff propagation
gate from 0004 remains HOLD; this audit is not a proof of long-run stability,
physical validity, or an accumulated pressure error bound.

## Revalidation on the original 0007a archive

Using the revised independent audit and diagnostic validator:
- 120/120 corrections audited; 60 refined.
- 11,160/11,160 pressure values equal exact nearest-float32 full steps.
- 34 raw norms exceed the historical limit; maximum 3.819713028145338e-06.
- Maximum component norm 2.511122914303338e-07.
- Maximum local storage-roundoff norm bound 4.79292500435268e-06.
- Maximum energy change -6.383622571047336e-11 (all nonpositive).
- Both control and refined archives pass the actual revised diagnostics,
  matrix trace, vent transition and runtime atmospheric inspectors.
- The old diagnostic gate still produces the four errors above without
  a complete independently verified audit.

Run the full integrated CLI against the retained original run directories
with their original launcher MVID after applying this validator-only patch.
Do not rebuild the DLL solely for revalidation.
