# B03a managed verification — accepted within detached scope

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: PASS, 12/12 source-linked managed cases, 2026-12-07. B03b entry
permitted. B03 itself is not closed; Native B remains NOT RUN. C remains
closed. No production promotion, game DLL or fixture identity, changed
runtime threshold or regression matrix disposition.

## Evidence and provenance

- Archive `20261207T094742Z-i6lpoanj.zip`, SHA256
  `12d01b8a5ff0b06186c9ed1dbf1d8668372c52e1cc06c6fbf5f9435c6d8ef557`.
  All 15 manifest sizes/hashes and exact archive membership independently
  verified. Before/after source snapshots match, including all three source
  diff/path-list digests. Staged source diff empty; unstaged source diff
  SHA256 `420e8538752edb7d777b5d5b63228cfa5733d9e5be9a55cb347441a202879cb2`.
- Branch `feat/phase35-a-atmospheric-correction`, HEAD
  `a538d538f8b1c18d3ee3e3797cfb0d3a4831db00`, with accumulated B03a patch 0004 uncommitted.
  Five new-file normalized Git blob identities independently recomputed
  from patch 0004; remaining two identities agree with reviewed B02 evidence
  and the prior remote source identities. All seven match the frozen runner
  expectations. Core identities unchanged:
  `GuardedPortBlock.cs` `8462225585afb250657e25b3af0a8594dc3e7e01`,
  `DynamicOperatorEpoch.cs` `41b2962f0b5c3233712216f825a48068f1cc4b09`.
  B03a `DynamicGuardedSolve.cs` `02c7aee19683a34ef2ba2ef844a843cabb33979f`,
  test `Cases.cs` `3bae1899a8187c1631a120dde7016eca8f393a8e`.
  New status entries are exclusively test bin/obj products; exclude them.
- Windows x64, .NET SDK 10.0.404. UTC run start/end
  `2026-12-07T09:47:42.028195+00:00` / `2026-12-07T09:47:45.497393+00:00`.
  Managed DLL SHA256 as reported by the runner:
  `810d7d67a26ebf0d8b4e907237ea2ce102fb72467ca52ffb7c3d5623b457eef7`.
  DLL bytes and MVID are not in the archive, so the DLL hash is not
  independently recomputed. No independent managed execution in review.

## Managed execution

```powershell
dotnet run --project Tests/DynamicGuardedSolve/DynamicGuardedSolve.Tests.csproj -c Release
```

Exit code 0, no warnings or errors in captured output:

```text
frozen Jacobi23 coarse=False PASS
dynamic Jacobi23 coarse=False epochs=3 PASS
frozen Jacobi23 coarse=True PASS
dynamic Jacobi23 coarse=True epochs=3 PASS
frozen SOR24 coarse=False PASS
dynamic SOR24 coarse=False epochs=3 PASS
frozen SOR24 coarse=True PASS
dynamic SOR24 coarse=True epochs=3 PASS
fault AfterUpdate PASS
fault AfterWindow PASS
fault BeforeReturn PASS
invalid update PASS
12/12 B03a dynamic schedule cases passed
```

The frozen controls check bitwise equality of the tested pressure, flow,
residual and frame arrays against the existing C solver. Dynamic cases
verify represented rows and exact manufactured stores, epoch 3 at the
last sweep, no-op updates and 8/16/final coarse cadence (or no coarse).
The three fault modes and invalid-update case verify scratch rejection
with unchanged caller state, not Native coefficient/cache or Record
rollback. No claim of nonlinear convergence, actual choke response,
transport acceptance or runtime stability. Independent exact-rational
preview remains separate 4/4 evidence. No change to predeclared criteria.

## B03b entry and next gate

Proceed with separate measurement-owned Native adapter for passive/no-nozzle
coefficient transitions; preserve C and Legacy paths. Use actual
BeginChoke/EnsureChokeCandidates/UpdateChoke arrays to test reset ordering,
not a manufactured negative control alone. Resolve/reset before setup or
restore consistent represented rows and RHS under a B-only transaction;
no silent physics change. Snapshot the actual mutation set, verify Native
affine evaluator agreement on each relevant state, preserve the accepted
final coefficient/pressure/flow epoch and test post-Record fault rollback.
No within-solve topology changes, nonzero F0, active fans or nozzle support
in this increment. Freeze fixture-specific limits using matched controls
before candidate trials; do not reuse C R14 limits by default. The candidate
schedule in 04 is unchanged, but its actual transient response and terminal
nonlinear consistency remain open. No additional C closure run.

Propose a B03a implementation/test commit and separate documentation/evidence
commit for user review; shared handoff/README changes can go in the latter.
Do not stage generated bin/obj or evidence ZIPs; no automatic commit.
