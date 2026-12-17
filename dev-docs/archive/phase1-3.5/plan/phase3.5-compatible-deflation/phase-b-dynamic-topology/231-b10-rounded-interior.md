# B10-0101 — Choosing a local update before storage

**Delegated numerical choice under [0099](../03-decisions-and-backlog.md#owner-decisions).**
Keep the continuous-direction comparison for further testing. Retain
[230](230-b10-interior.md)'s failures. No solver admission or new
unchanged-store policy. Zero launches.

## Design and counterexamples

At `16837fa` plus this change, with the same dirty exclusions, restore
working observations after both exterior colors. On the 24 powered inputs,
a single scalar pass on a rejected proposal still failed four times.
Testing for one unit roundoff of backward error on every row before
correction left nine rejections. Stop both.

An entry-scale heuristic based on the diagonal norm of the residual
passed the 47 frozen inputs but missed 9 and 7 exact R14-C slice stores.
Independent review also found a decisive weak common mode. Two cells at 1
with unit coupling, storage 2⁻²³ and RHS 2⁻²⁵ need 1.25. A scalar sweep
rounds back to 1. A small local gradient cannot select the update reliably.

Instead compute the coupled direction d before storing anything. For a
symmetric strictly dominant represented local matrix B with diagonal D,
B ≤ 2D in quadratic forms. At a true minimizer the energy gain is rᵀd/2
and rounding by e costs at most eᵀDe. Compare these estimates from the
direction and actual prospective binary32 rounding error. When the gain
does not dominate and at least one store would change, perform a complete
cyclic scalar minimization on the original local state. Check pressure
and all intermediate changed-port flows. Otherwise store the block update.
Keep skew and detached initial corrections on the block path.

One update only. The selector is an estimate. Require the unchanged interval
energy test or raw skew guard on actual stores. Never reattempt a rejected
step. Managed checks cover the weak common mode, double rounding at a
midpoint, and a transient port overshoot masked by the final port values.
Both rejections leave caller fields intact.

## Detached results

Reproduce with [230](230-b10-interior.md)'s commands and
`audit_b10_interior_stiff.py <isolated-regression-root>`.
Same .NET 10 Release numerical source, powered DLL 1b8c05f0…, passive and
stiffness DLL 13fb74fb… after adding manufactured tests. The final reporting
change also labels coordinate updates on dynamic windows.

| Inputs | Passed | Scalar sweeps | Peak error Pa | Peak scaled residual Pa | Peak error Q |
| --- | ---: | ---: | ---: | ---: | ---: |
| Passive and detached entry | 23/23 | 29 | .002505 | .000483 | .00001159 |
| R05–08 | 24/24 | 110 | .000382 | .000178 | .00000387 |

One-factor median costs 33.20 and 33.63 ms, about 1.59 MB allocated each.
Powered and passive measurements used separate batches. Passive timing
overlapped the changing-epoch audit. Seven rebuilt windows cost 105–110 ms
before live callbacks, collection or synchronization. The archived forced
probe still **fails** at .273207. Cold and resumed independent feedback probes
were 0 and .0023672 respectively. The original compiled check mistakenly
loaded the test DLL and failed. The corrected [233](233-b10-local-comparison.md)
direct replay verifies the compiled law. This leaves the same live gaps as 230.

[Historical C](../02-regression-matrix.md#historical-c-comparison) retained
only a slice. Pin the four outside neighbors at their captured sweep-eight
values, fold their contribution into the RHS, and keep 85 enclosure rows
and the exterior grille. Both divisor 1 and 128 matched 86/86 independent
rounded stores. Peak pressure error below 9e−8 Pa, flow error below
1.9e−6 Q. Original failures and both historical integrated controls were
rechecked. Full-map R14-C with the new method remains unverified.

## Resource boundary

The direct sparse update still cannot cover connected roofs. Even a 248²
interior with posts every five cells and twelve port exclusions needs about
13.45 million lower entries and 1.56 billion updates in grid order. A
temporary nested dissection count gave 2.14 million and 115 million.
Both exceed the [230](230-b10-interior.md) limits. Do not truncate support.
Test a linear-storage correction with the same raw residual and acceptance
against known failures and a connected roof. Require measured cost and
reject any material loss. Do not launch on frozen evidence.
