# B10-0229 — can a longer step replace two ordinary steps?

Delegated under 0099 and 0191. Numerical screen and sealed time
counterexample only. No launches, change to game time, speed policy
or supported commands. [321](321-b10-prepared-timing.md) finds a
service shortfall even when omitting whole stages. Avoid changing
the interval on cost evidence alone.

## Full-field frozen check

Keep [220](220-b10-full-map-capacity.md)'s cold 12-tick refusal.
Initial 41.612695 Q already exceeds 40 Q before the first correction.
It cannot be counted as a timing sample. No new cold run or seed exception.

At e9a479d rerun Tests/ElapsedTime/audit_capacity.audit on its pinned
warm Immediate history. Use its actual 250² prepared rows at 1 (six
ticks, 12 Pa/unit) and 8/9, 16/17, 24/25, 32/33 and 40 (twelve ticks,
6 Pa/unit). All four grilles open, six unchanged transitions. Local
ao229/ramp.py calls audit_b10_interior.compare with the [320](320-b10-window-cost.md)
DLL, mic=True, pn start, archived omega, original ductGroups for
the duct projection and coarseGroups for the aggregate projection.
Use FanRamp's per-metric minimum of B06 and R05 for these inputs and
40 Q working / 4 Q terminal. Preserve the direct terminal law and
reference solve. No rescaling a six-tick operator.

All ten passed those numerical checks. One direct factor, 264 coupled
rows and 17,983 work units, 24 corrections per start. Initial control
25.04699 Q, terminal peak 1.49197 Q. On the nine longer starts maximum
pressure error .00010862 Pa, normalized residual .00003499 Pa and
flow error .00000456 Q or less. Max absolute projection below 2.91e-7.
No ramp admission, elapsed trajectory, new regional, terminal delivery
or running-cost credit. Missing full state precludes independently
preparing two shorter intervals from these exports.

## Same input, elapsed comparison

Run the new opt-in test from the repository root.

~~~powershell
dotnet run --project Tests/ElapsedTime -c Release -p:B10BoundedElapsed=true -- --bounded-gap
~~~

Use the four roofed cells in [219](219-b10-elapsed-time.md), actual
PrepareStep at each dt, no Immediate floor. Two six-tick steps stopped.
Command full speed at tick 12. Compare 6+6 against 12 to tick 24.
No intervening edit. Each solve checks raw flow, stored guards, an
independent residual bound, Record and Finish and applies the existing
thermal adapter. The first exploratory harness expected a direct
factor in error. InteriorFactor.Fits requires a nonempty nonport grid.
Require the actual port-only MIC choice. No eligibility change.

| From tick 12 | Two ordinary | One longer |
| --- | ---: | ---: |
| Port index 1 midpoint Q | −.000026338 | no sample |
| End Q | +.000532512 | +.000424704 |
| Signed volume at 1 | .000101235 | .000169882 |
| Accepted temperature content at 2 | .000423774 | .000640370 |
| Absolute pending thermal input | .000027667 | .000055447 |

Identical elapsed spin within 1e-7. The small reversal is not a
runaway. Independent NumPy solves of the four double rows using
float32 alpha, pn and RHS gave −.000026610 then +.000532431 Q, versus
+.000424934 Q merged. The sign change survives the independent check.
The measured content uses the existing model units, not joules.
Across 129 solves from constant full starts at 0/6/12/24/48 and
start/stop commands at 6/12/24/48, max direct pressure discrepancy
below .00000443 Pa and flow discrepancy below .000000741 Q. Reuse
the single warm start as a regression. Original default, --deadline
and --boundary passed unchanged.

The larger step changes actual transfer and leaves different input
for the next step even without an internal command. Stop treating
merging as equivalent. [312](312-b10-unheld-recovery.md)'s target
and [313](313-b10-ordered-inputs.md)'s capacity failures remain.
Independent review confirmed the ownership and preparation limits.
Continue with ordinary six-tick semantics.
