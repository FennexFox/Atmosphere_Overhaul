# B10-0045 — general fixed-operator comparison

**Carry grid-only IC(0) with restarted GMRES into guarded replay.** Use the same atmospheric factor across port layouts. Balance it on eligible coarse support. Omitting this support failed on setup-pressure tests. Production selection is pending. Independent reference error, admissibility of intermediate states, actual epoch callbacks, and physical closure are separate checks.

## Inputs and comparison

Run from the repository root with Python, NumPy and SciPy. The output contains one record per receipt/starting condition, including actual matrix applications, setup and solve times, pressure and flow extrema, direct-reference errors and the maximum absolute sum of unscaled residuals over exported coarse groups.

```powershell
$env:OPENBLAS_NUM_THREADS = "1"
python Tests/RuntimeRegression/audit_b10_general_convergence.py "$HOME/Downloads" "$env:TEMP/b10-general.json"
```

The program authenticates the five outer ZIPs (0025, 0030, 0032, 0037, 0044) and their member manifests. It reconstructs the stored left-associative float32 diagonal, shared atmospheric faces and fixed boundary contributions. On free cells the actual matrix is `B = A + S Y Sᵀ` and the RHS is `rhs + alpha × pn − S F0`. Here A is the atmospheric stencil and S scatters compact open port values into grid rows. Packed component offsets, membership order, inactive ports and repeated target cells can be represented by this assembly. The same Y and F0 evaluate terminal flow. Every archived terminal is checked against recorded flow, and each sparse direct solution against the represented residual (<1e−8 Pa). The benchmark uses passive affine inputs only.

* 0030 and 0037 supply terminal-correction problems. 0032 also supplies an actual initial window at solve 1. These include the poorly converged later staged solve and nonzero F0. The 0032 and 0044 first controls duplicate the same initial problem.
* 0044 supplies three actual control starts at 20 Pa. At 200 Pa, the first stored window already includes the old 36-step starter. The setup source copies pn into pressure and clears the border before beginning the duct solve. All three controls reproduce that seed exactly. On each 200 Pa receipt, replaying the **old** port-inclusive starter from pn reproduces the archived first-window input within 0.00000072 Pa. This recovers six usable pre-starter states without a new launch. Later 200 Pa states belong to the old candidate trajectory.
* 0025 supplies two R10 seed levels (200/4000 Pa), R11Sky with one open port, and six Default VentCycle snapshots with four ports before/during/after topology changes (five or six coarse groups). For these receipts compare both terminal correction and setup pressure against the **final fixed operator**. Neither reconstructs an evolving solve, initial coarse projection or the subsequent transport trajectory.

For each matrix, test Jacobi scaling and IC(0) of **A alone**. A couples four-neighbour grid cells. Adjacent grid vertices share no lower neighbour, so in natural order the incomplete Cholesky update uses west and south factors and one positive finite pivot per cell. This property of A persists when ports form triangles, coincide or share a cell with other operators. The solve still applies the full B. A third GMRES preconditioner adds a Woodbury correction to grid IC using one preconditioned scatter column per open port and a small dense factorization of I + Y SᵀP⁻¹S. It requires no inverse of the possibly singular Y.

The smallest strict row-dominance margin of the symmetric part was 0.000299921. With positive diagonal this certifies positive definiteness of that part on the observed matrices. The maximum represented asymmetry was 2.776e−17. PCG was tested only on exactly symmetric B with this certificate and a positive diagonal or positive-pivot IC preconditioner. GMRES uses the actual nonsymmetrized B for every multiplication. Three restart blocks of up to 12 steps bound basis storage.

## Accuracy and budget

All values below use the same direct reference and float32 terminal pressure. For G36 alone, the maximum first-solve pressure error was 0.598 Pa (20 Pa seed) and 2.571 Pa (200 Pa seed). The corresponding maximum scaled residuals were 0.00239 and 0.00450 Pa.

| Method | First-solve flow error at 20 / 200 Pa (Q) | Decision for managed replay |
| --- | --- | --- |
| Ordinary SOR24 | 0.91777 / rejected before Record in 0029 | Keep existing reference and guard |
| Diagonal GMRES36 | 0.18716 / 4.1725 | Fails first flow screen at both seeds |
| Grid IC-PCG36 | 0.0000256 / 0.00000539 | Efficient SPD comparator. Exact symmetry fails on some real later inputs |
| Grid IC-GMRES12 | 0.01186 / 0.44868 | Short budget fails at 200 Pa |
| Grid IC-GMRES36, full SOR replacement | 0.01115 / 0.01100 | Advance single general path to source-linked tests |
| Grid and port corrected GMRES36 | 0.01126 / 0.01114 | Extra port setup and storage give no material first-solve gain |
| Historical port-inclusive GMRES36 plus SOR24 | 0.00734 / 0.00713 | Existing bounded Native evidence, specialized starter and full additional sweep budget |

Grid IC-GMRES36 alone gave solve 20/40 flow errors of 0.003742/0.000972 Q at 20 Pa and 0.001298/0.000171 Q at 200 Pa. The staged 0037 solve 40 corrected from 254 Pa maximum pressure error to 0.994 Pa, with 0.0224 Q remaining flow error. Terminal flow error can increase at a larger Krylov budget even as the pressure field improves. On the 0025 terminal corrections, G36 brought the largest absolute projected group residual to 2.45e−5. Regional screens, coarse opportunities, energy acceptance and state provenance remain necessary.

## Cost, reuse and safety

For 36 steps, SciPy recorded 40 operator and 40 preconditioner calls in GMRES including initialization and residual recomputations, versus 37/36 in PCG. GMRES uses 234 orthogonalization dot products plus normalization and vector updates. Typical single-thread detached solve times on the six 0044 states were 22 ms for diagonal GMRES, 60 ms for grid IC-PCG, 75 ms for grid IC-GMRES and 88 ms with the port correction. The Python grid setup took roughly 87 ms, and the small port setup added roughly 4 ms at the observed counts. These single-run timings include callback checks and SciPy overhead. They are unsuitable as frame-time budgets. The original source-linked SOR24 control measured about 93–94 ms in 0044.

For n grid cells, m=12 and k compact ports, grid setup/storage scale as O(n), each application costs O(n + k²), and orthogonalization costs O(n m²) per restart block. A full-grid double basis alone is 6.5 MB on the 250² grid and 26 MiB at the existing 262144-cell ceiling, before factor, input, output and transaction storage. The optional compact correction consumes up to another 32 MiB at 16 ports and the cell ceiling, plus k triangular solves and a small dense solve at setup. Bounds for 16 ports, 64 block cells and coarse size predate this experiment and do not establish a gameplay allocation or frame-time budget.

A cached grid factor requires identical active indices, faces and represented diagonal. Y, F0 and RHS changes do not mathematically invalidate that factor. Every changed equation or adopted coarse correction requires recomputing the true residual before using a Krylov basis. A change in support or atmospheric coefficients requires compatible new factors. Rebuilding conservatively is valid. Reuse across solves needs a generation-owned identity, signed/finite pivots, bounded scratch with explicit lifetime, and post-rounding exact flow. Solves with six changed boundaries can require seven setups if correction runs at every epoch. Recorded GMRES pressure/flow peaks only cover the initial state and restart endpoints; PCG samples every iterate. Source-linked guards must cover all published intermediate states. Residual alone cannot grant admission.

Use [the scalar delivery audit and original gate checklist](172-b10-duct-mixing-and-remaining-gates.md) alongside these numerical comparisons. Both a valid working-state envelope and a stricter terminal transport limit apply where required. Preserve the pre-mutation rejection and post-mutation containment boundary.

## Coarse support changes the conclusion

The 24 receipts yield 33 starting conditions. Starting near the old terminal hid slow enclosure modes. From setup pressure against frozen final rows, grid-only GMRES36 missed the R10 nominal flow screen (0.2146 Q error vs 0.001) and the first four-port VentCycle screen (0.5363 Q vs 0.01). Maximum group imbalances were 0.09441 and 0.06470 against 0.0001.

Use the exported group indicators Z, E = ZᵀBZ and the same approximate inverse P⁻¹ from grid IC. For each residual r compute q = E⁻¹Zᵀr, v = P⁻¹(r − BZq), return v + Z(q − E⁻¹ZᵀBv). With no groups this reduces to P⁻¹r. This linear preconditioner uses B with its actual skew. The eligibility decision and scheduled guarded coarse updates remain separate. Across nine frozen setup tests, 12 balanced steps put the worst flow error below 0.000043 Q and worst group imbalance below 0.000024. The 4000 Pa state is algebraic evidence only and would exceed ordinary working limits. Keep its original special initialization policy.

Build the Release test and append `--managed` to the command above. See [managed comparison](173-b10-managed-convergence.md) and [changing-epoch replay](174-b10-changed-epoch-replay.md).
