# B10-0103 — Full Immediate, direct interior and local Immediate

**Owner-requested comparison. Delegated decision under 0099.** Localizing
Immediate reduces work on the archived layouts. Do not promote this version.
Cold feedback missed a required correction and a strong interface exposed
a large residual. The direct method was faster and more accurate on these
archives but exceeded its symbolic budget on both connected roofs. Retain
full Immediate as the control. Legacy stays default. Zero launches.

## Matched scope

Base `dbb4241` plus this change, same unrelated edits as [230](230-b10-interior.md).
Build `Tests/B10NoCoarseSchedule` in Release with `-p:B10StructureTrial=true`.
The comparison flag belongs to that test project only. Use the two archive
cohorts of [231](231-b10-rounded-interior.md) with
`audit_b10_interior.py <runs> --compare`, then add `--powered`. Use
`--compare --smoke --memory` for the two opening inputs and separate
process peaks. The managed test DLL for both complete cohorts and synthetic
cases was `E829B12E21D58E9CD3989BD4816914A2AE0F8AAEB3CF67FA38C8EC0907BC9871`.

Each process loads one start. Hold all represented rows fixed across the
seven windows. Reuse the same DynamicGuardedSolve loop, six update callbacks,
working guards, exact affine evaluator and terminal flow check. Time from
solve entry through validation, including detach, epoch, factor, storage and
window receipts. Warm each once and rotate all three orders. Require identical
pressure and flow on all repeats. Use medians of three, then medians across
cases. Exclude input I/O, report formatting and independent sparse references.
No Record, transport, game clock or synchronization is measured.

- **Full** uses Immediate with 6/6/6/6/6/3/3 GMRES steps, seven guarded
  SOR pairs and existing eligible coarse actions.
- **Direct** uses [231](231-b10-rounded-interior.md), 24 exterior pairs,
  one sparse grid LDLᵀ and one Schur factor per lease. For m distinct
  ports this requires m column solves per factor plus 24 grid and port
  solves, one extra of each on detached R01. Peak 7,914 grid factor entries
  and 69,585 numeric updates. It validates supplied groups without producing
  the original shift witness.
- **Local** reuses the full Arnoldi, raw Y, balanced IC(0), and guard code.
  Restrict directions to all active zero-beta cells plus **all** open port
  cells including positive beta. Keep exterior values in the initial
  residual and zero increments there. Keep the native diagonal, reject
  partial group support and measure the full residual. Follow each projection
  with 3/3/3/3/3/2/0 exterior-only red-black pairs, then the same guarded
  SOR pair as full. Thus 24 exterior and seven whole-nonport pairs counting
  their overlap. The next projection sees the updated boundary.

Both GMRES arms used 36 steps, 43 grid preconditioner applications, 50
products (including seven full residual evaluations), and 0 or 86 projection
products plus one setup product per coarse group. For local, 43 products
apply to just 260–499 nonport rows plus distinct ports. Full uses 57,992–
58,048 active rows. IC(0) introduces no sparse fill. Full-size maps,
vectors, copies and validation remain. A compact implementation would need
another indexing path and its own verification.

## Frozen results

All three passed the applicable independent terminal, flow, regional and
projected checks on all 23 passive/entry and 24 powered starts. Preserve the
late restart, illustrative omega and seed limits of 230. The original
per-input limits vary. These maxima do not define tolerances.

| Arm | Median ms (23 / 24 / all) | Median allocated MB | Max cell error Pa | Max scaled residual Pa | Max flow error Q |
| --- | --- | ---: | ---: | ---: | ---: |
| Full | 78.17 / 78.06 / 78.10 | 54.15 | 5.2124 | .01617 | .010193 |
| Direct | 28.25 / 26.83 / 27.22 | 36.68 | .002505 | .000483 | .00001159 |
| Local | 43.71 / 43.45 / 43.66 | 55.69 | 9.1362 | .08943 | .004028 |

Stored local energy guards remained strict. The independent whole-solve
quadratic decreased on all 29 symmetric starts per arm. The other 18 use
the raw skew residual. Full and local respectively discarded four and one
uncertified coarse proposals unchanged across these frozen cases. Do not
transfer that allowance to the changed-epoch screen. At 0044 open passive
200 Pa solve 1, local had 9.1362 Pa max error against the existing 150 Pa
screen. This exposes a difference even though all three pass.

Separate opening processes peaked at 155.50 / 138.23 / 162.00 MB respectively,
including runtime and input data. These are high-water marks, distinct from
thread allocation. The memory and dynamic DLL 17161297… preceded only
the correction to synthetic interface *reporting*.

## Changed operator and failed controls

Use `audit_b10_changed_epoch.py <0009.zip> <baseline.json> --compare-local
<comparison.json> --interior-epoch <pcg.json> --engine <AtmosphereOverhaul.dll>
<game-root>`. Check engine SHA256
`E264FFD1D8AEED1E2B1FD1E7AE75DBDB78ACCFC0CD7E70FB933EC05CA865F6CD`.
Earlier 0101–0103 invocations mistakenly passed the test DLL as engine and
failed to load LocalAtmosphereEngine. Discard those compiled claims. The
driver now rejects that path and fails closed on compiled mismatch. Corrected
replays verified the compiled law for all nine comparisons and both feedback
arms of [232](232-b10-interior-krylov.md). This is detached invocation only.

| Case | Full | Direct | Local |
| --- | ---: | ---: | ---: |
| Forced historical coefficients, probe limit .02 | FAIL .047613 | FAIL .273207 | FAIL .047600 |
| Cold feedback, probe | 0 | 0 | 0 |
| Resumed feedback, probe | .002557 | .002367 | .002632 |
| Resumed max unscaled residual Pa | .37423 | .000169 | .38234 |
| Resumed single run ms / allocated MB | 128.31 / 77.51 | 77.83 / 43.72 | 86.05 / 79.32 |

Forced rows mix two histories. Cold used one factor, resumed and forced
rebuilt seven times. All terminal residuals passed. Full passed both
feedback screens. Local failed the original cold screen on a skipped last
coarse action. Direct has no shift witness. Dynamic timings omit callback
I/O and Choke, include setup and are single observations.

## Manufactured limits

Run `--compare-roof`. The represented RHS is exact at the manufactured
pressure. The following are solver units, with no synthetic acceptance
threshold. The 250² roof has 59,004 air cells and support posts. Both GMRES
arms produce identical errors with no exterior. On the constant input max
pressure error is .02690 and the terminal residual exceeds its initial
maximum. On the long wave max error is .24746 and max flow error .0000812.
Full/local took 69.73/73.25 ms there. Direct rejected both during symbolic
setup at 16,005,039 updates before pressure publication. Cold rejection
costs of 15.88/3.78 ms and 10.25 MB each are excluded from passing medians.

In a 64² allocation the 44² interior meets the positive-beta grid across
176 geometric faces. Moving the outside port into the local set yields
178 operator interfaces and 1,907 exterior unknowns.

| Strong interface | ms | Allocated MB | Max pressure error | Max residual | Max flow error |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full | 3.91 | 3.23 | .004929 | .000240 | .0000299 |
| Direct | 18.81 | 3.69 | .000569 | .000552 | .000141 |
| Local | 3.08 | 3.34 | .169030 | .126450 | .010662 |

The next bounded question is whether the modified incomplete factor and
a correction that includes strong exterior coupling address both failure
modes without the direct factor's fill. Keep the 47 starts and the changing
operator as controls. Do not extrapolate these timings to gameplay.
