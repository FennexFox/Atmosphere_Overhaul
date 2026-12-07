# Phase 3.5 — progress and handoff

Status snapshot: 2026-12-07. Read this file, the [master plan](00-master-plan.md),
and the [regression matrix](02-regression-matrix.md) before changing solver code.

## Revision and evidence identities

- Origin `feat/phase35-a-atmospheric-correction` was last observed at
  `e70aad125435fd2f174712deca6de2d3def732fa` (cleaned counterpart of
  `4010e92d8f2f5767f4d6efcc3f80ee4a7998542c`). The latter native first-sweep
  experiment remains valid for the identical checked source/validator blobs.
- User local guarded implementation launch revision
  `9fd6663260ae36e6971c716a0af1de712c7646a2`; recorded dirty status comprised
  build-generated bin/obj. Last clean tested revision
  `36fe3cce189109c0834c823b0155692ad9607f96` (Record fault).
  DLL MVID `58b01d6d-9c23-4f77-9582-541799680d67`, SHA256
  `6F0A1E2EFDD9A52648A03BBC02472BB94CA7343EBAC0D1992A51E42DD0569835`
  identical for all four nominal/fault arms; prepared C save SHA256
  `66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D`.
  `AO-phase35c-guarded-native-recovery.zip` and
  `AO-phase35c-guarded-record-fault.zip`: 80/80 hashes, nominal 94/94
  rounded port stores, 47/47 block descents, both injected rollback records accepted.
  No independent whole-map dump or Player.log in those archives.
- E4: `29cd98bbdefb6c214df98849f6f0f2a46b54a5d2`, 19/19 runs; see
  [results](evidence/E4/22-e4-performance-results.md). E4 is closed.

## Current status / next action

Phase 3.5-C is COMPLETE within the agreed frozen passive scope as of
2026-12-07. Developer-reported source-linked managed run: 29/29 passed,
including eight independent full-system no-coarse reference cases. See
[27](phase-c-base-coupling/experiments/27-c-closure.md) for the reported
numeric output and unchanged acceptance criteria. No further C runs are
required by the agreed gates. Next: commit the verified C implementation
and tests separately from the documentation closure, excluding generated
bin/obj, then begin B by auditing the dynamic coefficient and topology
update order. B runtime gates remain NOT RUN. Keep Legacy default and
production promotion blocked. The final commit identity is not yet known.

## C implementation and experiment history

- First guarded R14-C control: clean launch revision
  `78ebc91f9da84d997006ca5f74ebbb59d6287fb7`, DLL MVID
  `807d4e1e-6327-4fb2-98e4-cabfa58bc3a1`, SHA256
  `DAB8C09A74C66BE6754FAE7AE52B1E8977F4293C5123CCCFDD5B5CA96C601207`.
  `AO-phase35c-guarded-r14c.zip`, 23/23 manifest file sizes and hashes match.
  Historical B v4 save, divisor 1, Jacobi23, aborted/simulation_failed:
  `R14-C final pressure/flow envelope`. Native evidence reports restored,
  commitStarted=false, no recorded flow, zero completed solves/cycles.
  The earlier four nominal/rollback results are unchanged. Divisor 128 NOT RUN.
- Failure occurred after detached Solve and historical stiffness checks returned;
  the intermediate limits and block-energy checks did not reject. Actual final
  pressure/flow and residual values were not serialized by the old failure path.
  Do not infer which final condition failed or that the full-grid residual
  decreased. No isolated Player.log in the archive.
- Diagnostic replay `AO-phase35c-r14c-control-diagnostic.zip`, run
  `20261207_170330_613_0d309b7bb32d40b1abe0f8baf5c70786`, clean launch revision
  `e9eadd04279d04c13722a7187ed1bb5aad79d78b`, MVID
  `08dd0a1f-60e5-472f-97b3-391ae0dd3ce8`, DLL SHA256
  `76B30BC74190F59C9FBCBA6B34C98F28D5C0EE2B256C186F72ECD0871940CC90`.
  23/23 hashes. Historical save/request matched. Again aborted before commit,
  restored reported, no transport/recorded flow, zero completed cycles.
  All 92 port stores exactly match the independent rational reference;
  23/23 port block energy changes strictly negative. Initial/final full-map
  max pressure 13.9062495/13.9057231 Pa, initial/final flow 0.1252349/0.1186503
  m3/s, peak intermediate 0.1902927 m3/s. Both final gates FAIL, residual gate
  PASS (RMS 0.2835965 -> 0.0703260 Pa, 58047 active interior rows).
  The prior 5 Pa regional bound was incorrectly imposed on the whole field;
  the initial full field already exceeds it. Do not reinterpret this as PASS.
- Integrated candidate `native-component-rounded-galerkin-v1`: implementation
  increment, Native NOT RUN. Reuses native eligible closed duct-component
  membership (no multi-aggregate refinement), builds a Galerkin operator from
  the **same represented float32 row diagonal** as the implicit port smoother,
  refreshes exact affine flows, and applies corrections on detached pressure
  at sweeps 8/16/23. Checks actual stored energy with outward intervals and
  post-correction global pressure/flow bounds. The independent checker rebuilds
  the projected matrix and residual from captured cell rows and compares the
  stored result and energy. Fixture-region membership is taken from the same
  native region lists used by the trajectory sampler. Keep the whole-map 16 Pa
  and regional 5 Pa bounds distinct; final flow 0.05 and regional wind 0.2
  unchanged. B guarded replay selects this candidate; prior B no-coarse evidence
  remains a failed historical reference (the no-coarse managed core and nominal
  C path remain unchanged). Do not treat coarse success as proof of independent
  base convergence. Reconstructed Python suite: RuntimeRegression 438/438,
  CoupledPressure 12/12; guarded inspector 38/38 included in RuntimeRegression.
  Four earlier C nominal/fault archives retain their dispositions; prior B
  rejected scratch audit still 92/92 rounded stores and 23/23 block descents,
  and its normal completion gate still rejects. Full C# build and Native
  execution are NOT RUN in this environment.
- Integrated Native result: `AO-phase35c-guarded-r14c-integrated.zip`,
  46/46 sizes and hashes verified; both inspect_guarded_port and inspect_run
  independently rerun and passed. Launch HEAD `78ebc91f9da84d997006ca5f74ebbb59d6287fb7`
  with recorded staged/unstaged source and documentation changes plus bin/obj.
  MVID `cb084483-ff5c-4654-8872-383197e5af1d`, DLL SHA256
  `C80F4742F842FE5FF603C492630256FE483AF6C35D4CC45A5261EB5755BD9B0E`.
  Both runs share historical B v4 save and binary; divisor 1 and 128 each
  completed one Jacobi23 cycle with three accepted coarse corrections.
  Combined 184/184 exact rounded port stores, 46/46 port block descents,
  6/6 coarse descents. Peak intermediate flow 0.190293 / 16.030073 m3/s;
  final recorded flow 0.00858149 / 0.00263267 m3/s; final regional absolute
  pressure 1.218355 / 1.238492 Pa; regional max wind 0.000741505 / 0.0362455 m/s.
  All predeclared bounded gates passed. See [26](phase-c-base-coupling/experiments/26-r14-c-bounded-protocol.md).
  No higher live divisor; no isolated Player.log; dirty status is recorded,
  but complete dirty diff is not contained in the export.
- User-approved scope amendment: `AO_Test` and exact 31-cell historical
  replay are OUT OF SCOPE throughout the project. Keep generalized R01,
  B v3 and all other controlled regressions. Do not transfer the original
  save requirement to B, D or final review.
- Final C closure protocol (executed successfully; see current status): run the existing source-linked GuardedPortBlock managed
  test project with eight added full nine-row dense-reference cases (29
  total). No solver source or fixture change in this increment. The new
  cases have no coarse basis, cover SOR24/Jacobi23, passive single port,
  stiff common-mode null, duplicate ports, and two independent networks
  with a manufactured beta/reservoir term. See [27](phase-c-base-coupling/experiments/27-c-closure.md).
  Native R14-C and earlier nominal/fault replays are not repeated. If all
  managed tests pass, record output and close C within its frozen passive
  scope, then start B. Actual native open/sky/nozzle and dynamic coefficient
  integration remain B; generalized R01 and full R01–R14 disposition remain
  B/D. Do not claim the original save was fixed or all production gates pass.
  No automatic commit or build/deploy is needed for this test/docs-only increment.

## Update discipline

Each logical increment records source revision, build identity, exact request,
expected and observed disposition, artifact names and limits here or in the
linked detailed record. Update the matrix only on evidence. Preserve old
failures even when superseded; separate planned, implemented, locally tested,
Native tested, reviewed, and production-ready. Keep ZIPs/logs outside the repo.

### Commit discipline (user decision, 2026-12-07)

Do not commit automatically after applying a patch or after an experiment passes.
Apply patches against the actual accumulated working tree, test/build/run, and
record the HEAD, staged and unstaged source diff (including untracked source
files where relevant), DLL SHA256/MVID and fixture identity. A dirty tree is
not itself a failure; build/launch provenance checks must still agree. Do not
bypass manifest checks. At a logical validation boundary propose a commit
split for the user's review, preserving experiment evidence and source history.

## B01 static audit (2026-12-07)

Remote HEAD observed `25d426748a186b31340371a352b255503da33969`, parent
`62379944e7fe47256dddb215a9cae0973972e43b`: C implementation/tests and
closure documentation already separated. Local worktree not inspected.
See [B01 audit](phase-b-dynamic-topology/01-dynamic-operator-audit.md) for
coefficient, topology, nozzle and transport ownership findings and the next
bounded reference/instrumentation increment. No solver change, build, new
DLL/fixture identity or runtime execution; B Native gates remain NOT RUN.
C remains closed; no matrix disposition change, no automatic commit.

## B02 coefficient epoch contract (2026-12-07)

Remote HEAD still `25d426748a186b31340371a352b255503da33969`; patch assumes
B01 already applied. [B02 contract and reference](phase-b-dynamic-topology/02-coefficient-epoch-contract.md)
adds a diagnostic-only epoch/lease checker and a separate source-linked
managed suite (four coefficient transition probes plus two identity/fault
cases). Independent Python fixture preview 4/4 PASS; managed 6-case suite
NOT RUN (no .NET in analysis container). No Native caller, solver change,
DLL/fixture identity, Native evidence or matrix disposition change. Local
worktree unavailable; apply to actual accumulated tree and run the managed
suite before reviewing B03. C remains closed; no automatic commit.

## B02 managed acceptance (2026-12-07)

Developer-run source-linked suite 6/6 PASS, exit 0; four transition
lines report epoch 2. Evidence `20261207T092623Z-mvz_5fcq.zip`: 15/15
manifest checks, seven frozen blob identities, identical before/after
source snapshots. Local HEAD `25d426748a186b31340371a352b255503da33969`
with accumulated B01/B02 source/docs changes. See [B02 verification](phase-b-dynamic-topology/03-b02-managed-verification.md)
for DLL hash, exact request, warnings, provenance limits and proposed
commit split. B03 may begin with bounded passive/no-nozzle dynamic
coefficient integration. Native B remains NOT RUN; C remains closed.
No automatic commit, no matrix disposition or production change.

## B03a detached epoch schedule (2026-12-07)

Remote HEAD `a538d538f8b1c18d3ee3e3797cfb0d3a4831db00` after B02 closure.
[Windowed schedule and reference](phase-b-dynamic-topology/04-b03a-windowed-epoch-schedule.md)
adds a new detached adapter and source-linked 12-case suite; C and B02
core files unchanged. Explicit candidate schedule: intermediate updates
after completed 4/8/12/16/20 (after any scheduled coarse action), final
update before last sweep, coarse only 8/16/final, unchanged 23/24 budget.
Independent exact-rational preview 4/4 PASS; managed and Native NOT RUN.
B03b must integrate actual choke update, ownership, Record and rollback,
with matched baseline limits before Native trials. Local worktree not
inspected; no game build/deploy, new DLL/fixture identity, commit or matrix
change. C remains closed and Legacy remains default.

## B03a managed acceptance (2026-12-07)

Developer-run source-linked suite 12/12 PASS, exit 0; all four dynamic
cases report final epoch 3 and all four frozen controls pass. Evidence
`20261207T094742Z-i6lpoanj.zip`: 15/15 manifest checks, seven frozen blob
identities, identical before/after source snapshots. Local HEAD
`a538d538f8b1c18d3ee3e3797cfb0d3a4831db00` with accumulated B03a patch.
See [B03a verification](phase-b-dynamic-topology/05-b03a-managed-verification.md).
B03b may begin; Native choke/Record transaction and rollback are not yet
implemented or tested. No C reopening, Legacy change, matrix disposition,
production promotion or automatic commit.
