# B10-0006 — Initial state admission and joint support planning (prepared)

## B10-0005 verified

Archive `AO-phase35-b10-0005-20261210T051654Z-1d7f19bf.zip`, SHA256
`f2af3660e33035fdd89605a225527ddbfddbd6e2b1ac35ad2081cf355a19aa06`;
CRC and 167/167 manifest entries verified. 35 pins and 31 cumulative postimages
reported matching. 938 Python PASS / 2 SKIP, five Managed suites (including
resource-bound and Native preparation groups), RW17 Release build/deploy PASS.
DLL SHA256 `A511FDE6AFCAF42AD146168EED078CECF57A9B8FA4FAA11AEE3522CF71F72FEB`,
MVID `e92b35bd-9e9e-4e42-b46f-b53a965ae002`. One nominal 200 Pa paced R10
40/40 cycles, 240 producer ticks, 960 sweeps; direct/reference/regional and
limited physical screens PASS. Native 59.551 s, whole package 115.536 s.
No generalized admission or physical approval.

**0006 actual: PASS** (nominal and detached); see [132](132-b10-affine-dispatch-scope.md) for verified evidence and next boundary.

## State-dependent entry contract

Use the actual represented initial pressure field, supplied compact native
flow and F(p)=F0+Yp (same affine arithmetic as the existing core). In the
existing DynamicGuardedSolve affine entry, after resource/shape and schedule
checks and before Detach, validate finite positive scales and configured
limits. Check every pressure cell (not just ports), and both flow magnitudes.
The typed SeedEnvelopeException identifies quantity, cell/compact port index,
actual and allowed magnitude. Nonfinite state and malformed inputs still
reject separately. No evaluator or update callback on this rejection. Keep
all existing core Observe/evaluator/initial equality, row/factor, SPD,
energy/residual and terminal law guards. The preflight does not certify them.

Working versus coarse-seed-only is based on actual state, not solve ordinal.
No new authority is granted by the classification. Existing explicit
initializeCoarse is required for the existing seed observation allowance;
without it, the working envelope is the only permitted entry. The historical
ordinary coarse seed allows only configured pressure and core MaxQ; the
separately authenticated v12/v13 high-seed first window alone may observe
4500 Pa/400Q. Same observation-limit function as Observe, no cap change.
All adopted iterates remain in configured working limits. Initial coarse
still has the original passive two-port/SOR scope and numerical certificates;
no automatic selection, enlarged seed, fallback or new Record authorization.
The historic regression ordinal-based authority remains in its own adapter.
A generic production initialization policy remains OPEN.

## Earlier support and graph planning

BuildJointAggregateBasis counts both complete support families (group and
member count) before singleton membership sets and list construction. Counts
use long; all membership/partition/ordering checks remain. Never truncate,
repartition or omit a support to fit the existing cap. Upstream Native
classification/partition creation still allocates before this seam.

Audit at b0434ce8: AtmosphereMapComponent.Ducts.cs:153–249 prepares/rebuilds the
shared graph, including TransferDuctState, before worker preparation. The
DuctNetwork constructor:285–350 builds component membership, packed-response
size sum(count_c^2), then min-degree fill; :396–416 allocates node/chain/response
storage. These costs depend on actual topology, not merely number of active
ports; packed offsets use int arithmetic. Native graph serves ordinary Legacy
and other modes. Do NOT impose affine caps on that constructor or drop a graph
to fit them. A pre-mutation owner must first select an explicitly authorized
route, then plan the shared topology and resource budget; general graph fill,
metadata, candidate support generation and checked packing are unresolved.
The current rejection occurs after Native setup, so no safe fallback follows.

## Verification and next boundary

Full Python and five Managed suites, including two new AffinePortLayout test
groups (entry boundary values, both flow sources, nonfinite data, no callbacks
on actual rejection, preserved lease; joint support bounds before membership).
RW17 Release build/deploy once. Two existing native arms on the same DLL:
ordinary 200 Pa paced affine R10 40 cycles, and the previously authorized
4000 Pa v12 detached high-seed witness (one solve, 24 sweeps, 0 completed
cycles, no Record/Finish/transport; target remains 40 per original protocol).
Use original nominal and detached validators, including terminal reference
screen and lease restoration. No new high-pressure experiment, no tracer or
repeat transport, no repeated fault arms. Stop on failure; no commit.

Next: integrate a per-step authority/route owner before any source or graph
mutation; extract diagnostic-independent numerical admission from the real
affine transaction without inventing a second solver. Revisit general graph
cost planning at that boundary. Do not keep adding speculative preflight
helpers without connecting actual authority. Production recovery, generalized
R01 and integrated A/B OPEN; Legacy default; physical HOLD; D NOT RUN;
Phase 4 BLOCKED. No source relocation or change to physics.
