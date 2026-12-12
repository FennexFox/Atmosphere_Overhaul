# B10-0045 — source-linked convergence comparison

**Research candidate.** Use restarted GMRES with an atmospheric IC(0) factor. On admitted groups, project through the actual coarse matrix before and after the same grid solve. The [detached comparison](171-b10-general-convergence.md) explains why both the port-only extension and a uniform grid-only replacement were insufficient. The candidate is test-only. The production algorithm and its work budget require owner review.

## Fixed operators

The [Python driver](../../../../Tests/RuntimeRegression/audit_b10_general_convergence.py) authenticates and compacts the open members of each real response. The [managed runner](../../../../Tests/B10NoCoarseSchedule/GridReplay.cs) links the existing resource, seed, port and epoch code. Its topology IDs are local to this replay. It projects only on exported support, uses the unchanged matrix and F0, stores each accepted restart in binary32 and independently checks the resulting pressure and flow. Guarded sweep trials also call the source port block after both SOR colors. All 14 reference comparisons passed the five corresponding frozen screens. Every exported aggregate residual tested was below 0.0001. The comparison checks terminal magnitudes against the original 4 Q B-v4 or 6 Q C-v1 limits. This has no Record authority.

| Starts and work | Maximum observed error or imbalance |
| --- | --- |
| Six 0044 open-passive setups, 36 steps in 12-step blocks, zero SOR | Pressure max 2.572 Pa, scaled row max 0.00450 Pa, flow error 0.01116 Q |
| Same starts, 6/6/6/6/6/3/3 Krylov steps with one guarded sweep per block | Pressure max 4.388 Pa, scaled row max 0.01617 Pa, flow error 0.01020 Q |
| Eight 0025 frozen setup states with one, two or four open ports, 12 balanced steps | Pressure max 0.00578 Pa, scaled row max 0.00128 Pa, flow error 0.000041 Q, group imbalance 0.000024 |

The 200 Pa initial open state reached 15.6695 Q at setup under the 20 Q working guard. The four-port setup reached 25.05 Q under the 40 Q working guard. The tighter terminal limits apply after correction. The high 4000 Pa special initialization stays outside this managed comparison. The 0025 runs start at pn on final coefficients, bypassing prior history for this fixed comparison. They do not qualify aggregate partition provenance, initial coarse treatment, regional A metrics, triggered choke changes, source ownership or subsequent transport.

## Cost and eligibility

One local Release replay, with fresh processes per receipt and timing inside the runner, gave median setup/solve times of 11.5/91.4 ms for grid G36 and 15.4/51.5 ms for balanced G12. The seven-sweep open-path comparison took a median 164 ms after setup. The changed-operator control took 158 ms vs 255 ms for balanced G36 plus seven guarded sweeps. These include validation, JIT and test overhead and do not establish frame-time feasibility. Shorter SOR accounting alone overstates savings.

The [kernel](../../../../Tests/B10NoCoarseSchedule/GeneralizedGmres.cs) uses two orthogonalization passes, 468 dot products for three full blocks plus normalization. G36 performs 42 matrix products including true-residual checks and 39 grid solves. A balanced G12 uses 40 matrix products plus one per group at setup, 13 grid solves and 26 small triangular-solve pairs. This deliberately simple implementation trades two extra stencil products per application for bounded storage. With seven windows and 36 total steps the balanced arm costs up to 136 products (36 + 14 restart/residual + 86 projection products) plus up to 112 setup products at 16 groups, 43 grid solves and seven guarded sweeps. A sparse representation of BZ and ZᵀB as in the detached comparison can reduce this overhead. The test allocates fresh scratch per restart. At the grid cap, a 13-vector basis, four grid factor/diagonal arrays, two projection arrays and solution/work vectors alone total about 42 MiB, before indices, temporary vectors, epoch snapshots and the live transaction. Peak allocation and GC remain unqualified.

The epoch owner validates support, operator, response and policy identity. A no-change boundary reuses the factor. Any new lease in this runner forces a rebuild. A pure RHS update could reuse the mathematical factor after verified rebinding and a fresh residual. Changes to B or Z invalidate projected data. Arnoldi vectors are internal directions. Stored endpoints and exact affine flow pass working guards before reuse. No full-replacement arm provides a substitute certificate for the original guarded port update, and the seven-sweep schedule has no live work-reporting contract. See [changed-epoch replay](174-b10-changed-epoch-replay.md) for the decision on live qualification.

## Reproduce

```powershell
dotnet build Tests/B10NoCoarseSchedule -c Release
$env:OPENBLAS_NUM_THREADS = "1"
python Tests/RuntimeRegression/audit_b10_general_convergence.py "$HOME/Downloads" "$env:TEMP/b10-general-managed.json" --managed
```

The Release build completed with zero errors and warnings. RuntimeRegression ran 1004 tests with two skips. No production source or deployed DLL participates in the new candidate.
