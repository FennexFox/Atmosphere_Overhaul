# B02 — coefficient epoch contract and manufactured transition reference

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: implementation prepared; independent Python fixture preview PASS 4/4;
source-linked managed tests NOT RUN; Native NOT RUN. No solver dispatch or
algorithm change, no C reopening, no production promotion.

## Boundary and provenance

Base remote HEAD `25d426748a186b31340371a352b255503da33969`, with B01
`phase35-b-0001-dynamic-operator-audit.patch` as the accumulated working-tree
predecessor. Remote HEAD was rechecked on 2026-12-07. Local tree remains
unavailable (connector returned HTTP 429). This patch was generated and
checked against reconstructed B01 document contexts and new-file paths;
actual accumulated tree application is pending. No new DLL SHA/MVID or
fixture identity. No generated files or automatic repository commits.

## Contract

`Simulation/DynamicOperatorEpoch.cs` is a B-specific, source-linked diagnostic
building block; it has no native caller in this increment. Each transaction
owns a tracker and an immutable internal copy of represented grid rows
(mask, faces, alpha, beta, pn, rhs), omega, port order and response (Y, F0),
coarse groups, air stamp, duct-prepare serial, grille component/open arrays,
and unit/guard configuration. A first capture issues lease 1; a changed
capture issues a new lease and reports a bit mask of the changed domains.
Repeated equal captures do not advance the epoch. Comparisons are exact
finite numeric equality (positive and negative zero compare equal), not a
hash, relative tolerance or `UpdateChoke` return scalar. The sweep count,
pressure and working flow are not operator identity: recompute residual and
flow for each pressure state even inside a single epoch. An epoch lease does
not certify the cached residual or pressure/flow pair.

`RequireCurrent` rejects both a stale/foreign lease and a represented change
that bypassed observation. A failed capture leaves the current lease and
snapshot unchanged. The class is intentionally conservative: every changed
lease invalidates any associated factor/projected matrix, even for RHS-only
changes that might not require refactorization. Do not cache across solves
or optimize allocation here. This is an observational check, not a lock;
B03 must ensure single ownership between check and use, including native
response callbacks. `Topology.DuctPrepareSerial` is a supplied identity,
not yet a native counter. Nozzle endpoint/footprint/rate-branch identity is
not captured yet: this increment is explicitly passive/no-nozzle only.

`RequireChokeRepresentation` checks actual represented face or beta against
base times retained multiplier at a named stage. It detects the manufactured
reset-without-restore condition even when the arrays used by the solver
remain unchanged. It neither changes the arrays nor proves that the reset
is reached in a particular Native fixture. Use on actual stage-owned arrays
only (not after EndChoke has deliberately restored faces). In B03 the
coefficient transition must be a transaction, including restoring any
mutated choke state/rows on rejection; no native mutation is performed here.

## Managed verification (predeclared manufactured conditions)

`Tests/DynamicOperatorEpoch` links the actual new epoch code and unchanged
C `GuardedPortBlock.cs` without game dependencies. Four transition cases
(Jacobi/SOR x face/RHS or sky-beta) use a 5x5 grid with nine active rows,
fixed boundary coupling, two independent response networks, duplicate
ports and two coarse groups. Each executes one existing frozen C sweep
on either side of an explicitly manufactured change. One-sweep solves
are reference probes, NOT an implementation of the native 8/16/final
cadence. The test reconstructs the dense represented operator independently:
insert each atmospheric edge once, use represented left-associated float32
diagonal, add S Y S^T, and use partial-pivot Gaussian elimination, not the
production Cholesky solver. Verify exact rounded block and coarse stores,
coarse shift within 1e-10 scaled absolute tolerance, nonpositive guarded
stored energy for both actions, exact final affine flow and unchanged
caller pressure/initial-flow arrays. The same held pressure with new RHS
and matrix must differ from the old residual; a stale-matrix dense solve
must differ from the correct correction by >1e-6 solver units (case-specific
negative control, not a runtime acceptance threshold). Reject both an
unobserved update and an old lease, including a final update without a
following sweep. No cross-epoch energy inequality is assumed.

Two additional managed cases exercise metadata/response/support changes
(including same-topology reprepare, closed grille, component map, F0,
remapped port, method and scale), reset mismatch, failed capture, foreign
lease, and the unchanged C core's injected scratch rejection. The F0
capture does not authorize solving nonzero F0; the C guard is unchanged.
Scratch rejection verifies only detached inputs and lease preservation,
not Native rollback of coefficients or post-Record state. Native update,
solve, and Record fault injection remain B03 work.

Run from the repo root after applying B01 and B02 (no deploy or commit):

```powershell
dotnet run --project Tests/DynamicOperatorEpoch/DynamicOperatorEpoch.Tests.csproj -c Release
```

Require exit code 0 and `6/6 B02 managed epoch cases passed`. Record exact
HEAD, staged/unstaged diff and untracked source paths plus complete output.
The existing C suite remains unchanged; no new C closure run is required.
A full game build is not a prerequisite to this isolated managed check.

## Independent Python preview (executed)

`Tests/DynamicOperatorEpoch/preview_reference.py` reconstructs the same
manufactured fixtures using NumPy dense solves and float32 stores. It
checks strict block/coarse descent within each frozen epoch, finite
bounded pressure/flow and the stale-matrix negative control. It is not an
execution of either C# implementation or an outward interval certificate.
The preview was run in the analysis container; output (energy in the
represented quadratic's units, stale error in solver pressure units):

| Method/update | Block energy before/after update | Coarse energy before/after update | Stale matrix correction max error |
| --- | --- | --- | ---: |
| Jacobi face/RHS | -0.16982565 / -0.00447216604 | -0.00867767214 / -0.0000154715244 | 0.00149689416 |
| Jacobi sky | -0.16982565 / -0.000781997464 | -0.00867767214 / -0.0000122782808 | 0.000932245239 |
| SOR face/RHS | -0.18440253 / -0.00621077558 | -0.00650522794 / -0.0000547991645 | 0.00167771704 |
| SOR sky | -0.18440253 / -0.000542687799 | -0.00650522794 / -0.000119728016 | 0.00172475670 |

4/4 preview cases passed. The container has no .NET SDK or game runtime;
no C# compile, managed execution, or Native verification claim. No B gate
or historical disposition in the regression matrix changes.

## Next

After managed evidence review, implement the bounded B03 Native adapter and
actual coefficient update/rollback probes. Before native candidate trials,
freeze the final-update policy and scenario-specific limits using matched
pre-change baselines. Verify actual BeginChoke/EnsureChokeCandidates ordering,
reassemble port and coarse operators with fresh residual at changed epochs,
and bind final exact recording and diagnostics to the accepted final version.
Do not call the frozen core once per native sweep with its unconditional
final coarse action: preserve the existing correction cadence explicitly.
Do not relax the C fixture guards or enable nozzle/fan support by removing
passivity checks. Keep Legacy default; no automatic commit.

## Managed gate disposition (2026-12-07)

The developer-run suite passed 6/6 with exit code 0. See
[03-b02-managed-verification.md](03-b02-managed-verification.md) for
reviewed evidence, source identities and limitations. The frozen criteria
above are unchanged. B03 entry permitted; Native B remains NOT RUN.
