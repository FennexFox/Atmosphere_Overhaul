# B02 managed verification — accepted within manufactured scope

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: PASS (6/6 source-linked managed cases), 2026-12-07. B03 entry
permitted. Native B gates remain NOT RUN; C remains closed. No production
promotion, no new physical acceptance threshold, no new game DLL or fixture.
The predeclared [B02 contract](02-coefficient-epoch-contract.md) is unchanged.

## Evidence and provenance

- Archive `20261207T092623Z-mvz_5fcq.zip`, SHA256
  `2515a6c78700e53aa08699489d4753087c24afb7c523eb95684f8071e626f2f8`.
  Independently checked all 15/15 manifest lengths/hashes and exact archive
  membership (plus manifest itself).
- Local branch `feat/phase35-a-atmospheric-correction`, HEAD
  `25d426748a186b31340371a352b255503da33969`, B01/B02 accumulated uncommitted
  changes. Six reported normalized Git blob hashes agree with reconstructed B01/B02
  files; the unchanged C core agrees with the previously fetched remote
  blob identity (seven identities matched in total). In particular:
  `GuardedPortBlock.cs` `8462225585afb250657e25b3af0a8594dc3e7e01`,
  `DynamicOperatorEpoch.cs` `41b2962f0b5c3233712216f825a48068f1cc4b09`,
  managed `Cases.cs` `6c27324409cc46830264b69b5165e53485167f8a`.
- Before/after source snapshots identical; staged source diff empty;
  unstaged source diff SHA256
  `b29adf07ee8771f59993c6ba9da9be7048c77c99e099a114469c6394b6473ff1`.
  Diff digests independently checked. Untracked source hashes and path
  list unchanged. Newly listed status entries are all managed bin/obj
  products. Existing unrelated untracked `tatus --short` is retained in
  status, not a B source or proposed commit path.
- .NET SDK 10.0.404, Windows x64. Run start/end UTC
  `2026-12-07T09:26:23.480308+00:00` / `2026-12-07T09:26:27.176467+00:00`.
  Managed test DLL SHA256 as recorded by the local runner:
  `10944dfa467a1fb663b342a360569329cc103312911e049c33800be44c0bd400`.
  DLL bytes and MVID not included; this hash is developer-runner evidence,
  not independently recomputed. No independent .NET execution in review.

## Execution and disposition

```powershell
dotnet run --project Tests/DynamicOperatorEpoch/DynamicOperatorEpoch.Tests.csproj -c Release
```

Exit code 0. Observed expected output (one final marker):

```text
transition Jacobi face/RHS epoch=2
transition Jacobi sky epoch=2
transition SOR face/RHS epoch=2
transition SOR sky epoch=2
6/6 B02 managed epoch cases passed
```

Two CS0649 warnings concern the source-linked frozen core's unassigned
`Evaluate` and `CertifyCombinedDominance` fields; the test uses their default
values, with no Native evaluator or combined-dominance extension. They do
not invalidate this managed gate. The two identity/rejection cases are
covered by the final suite count; individual assertion traces are not
serialized. Keep the independent 4/4 Python preview as separate evidence.
No new Native update, topology, nozzle, rollback or convergence claim.

## B03 next increment and boundary

Implement a bounded, separate dynamic adapter; preserve the verified C
path and old coupled/Legacy dispatch. Start with passive/no-nozzle actual
coefficient transitions. Freeze a candidate protocol before Native trials:
actual choke multiplier/base/represented rows at each stage; one owner of
pressure, coefficient, flow and record state; new operator lease after
changes; rebuild factors and projection with fresh residual; explicit
8/16/final correction cadence rather than one unconditional final
correction per sweep. Resolve the last-update policy before execution;
never record pressure against a newly mutated operator without validating
its accepted state. Verify the suspected reset mismatch against actual
native ordering, not just the B02 manufactured negative control.

Add independent reference checks and rejection/rollback evidence for
mutated coefficients and after Record. No new nozzle/fan enablement or
stiffness escalation in this increment. Freeze scenario limits against
matched pre-change baselines before candidate trials. Do not mark B Native
PASS, repeat C closure, alter Legacy default or promote production.

Proposed commit split for review only: B01 audit documentation; B02 epoch
source and managed tests (including preview); B02 validation documentation.
The two shared handoff/README files span B01/B02 and should be staged by
logical hunk or included in the final documentation commit. Exclude all
bin/obj, unrelated untracked files and evidence ZIPs. No automatic commit.
