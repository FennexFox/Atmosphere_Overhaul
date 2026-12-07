# Phase 3.5-C — guarded implicit base coupling candidate

Status: nominal SOR/Jacobi and Scratch evidence recovered; Record fault
NOT RUN. See recovery disposition below. Authoritative progress and next action:
`../phase3.5-compatible-deflation/00-master-plan.md`. The pre-cleanup nominal
probe (4010e92, MVID 7e88c39c-bcc1-46bf-9ebb-5bf138da73ab) reproduced
94/94 SOR and 79/79 Jacobi pressure stores, plus working flow and unchanged
transport records. The 79 targets/26 halo are not a full-map spectral proof.

## Algorithm and supported scope

Use a detached managed solver for the fixed post-setup atmospheric operator
and passive affine duct response. Hold unique port cells fixed during each
ordinary nonport Jacobi or red/black SOR sweep, then solve the cell-level
principal block of `B = A + S Y S^T` against the current residual. Include
native float-rounded diagonal, actual ordered face weights, alpha*pn and
base RHS; no lagged RHS at the ports. The candidate uses native per-cell
omega. Duplicate grilles map to one pressure DOF. Cholesky with positive
relative pivot and an estimated infinity condition <= 1e10; require exact
response symmetry, passive diagonally dominant Y and positive atmospheric
row storage. Unsupported/uncertain cases fail closed. An outward-rounded
binary64 interval evaluates the actual float32 block-store energy change
against the source terms, not just the rounded assembled matrix. A no-change
store is permitted; a positive/uncertain energy upper bound is rejected.
This only certifies the port update, not the rounded nonport sweep energy.

No new default solver mode. `RhsOnly` plus measurement-owned
`-GuardedPortBlock` invokes the candidate, with coarse corrections disabled.
Only prepared C Default (12x12 lobes, 9x1 corridor), one 200 Pa cycle,
SOR24 or Jacobi23, passive open floor ports in a single two-grille network,
no fans running, no nozzles, no duct sky ports, no other probes, divisor 1.
The managed core supports up to 16 grille ports and 262144 cells; the
native adapter has narrower bounds. Initial/intermediate/final gauge
pressure max 2000 Pa and standard-volume working flow max 200 m3/s in the
native `FPerQ` convention. These provisional *nominal-only* caps are ten
times the 200 Pa seed and over twelve times the nominal initial flow
(~15.67 m3/s); they are not gameplay limits or R14-C limits. Check the
entire field after red/black half passes, Jacobi and port update. Exact
native `EvaluateFlows` is observational and checked against the captured
response. No change to legacy/coarse/terminal paths or physical model.

## Transaction and evidence

Compute all sweeps on scratch storage. Before commit verify native read/
write pressure buffers and working/recorded flows remained bit-identical.
Only after the complete candidate is accepted, copy the final pressure and
exact flow, record once via `DuctsEndSolve`, verify the actual recorded
fields, and capture the ordinary diagnostics. Catch failures and restore
both pressure buffers without swapping, Fs, FRecorded, PortEvalUnits,
recorded flag, sweep count and duct recording scratch state, then throw
before returning to the caller. Scope is the coupled iteration boundary,
not a transaction around all upstream setup or all downstream game work.
No coefficient/pump mutation by this adapter. The transport record is false
on failure; actual native abort and recovery still require the fault tests.

The per-sweep proof includes unique port rows (cell, native diagonal, base
RHS, alpha, pn, beta, four face weights), neighbour values, before/after
stored pressure, exact working flow, energy upper and max envelopes. The
independent Python validator recomputes exact rational residual/energy and
small direct reference (records exact binary32 agreement and requires
agreement within rounding-scale error), checks recorded flow against the
ordinary diagnostic sample, and binds the proof to the actual isolated run.
Reported whole-map maxima are native checks; the compact proof cannot
independently replay all nonport smoothing or full-map residuals. The
existing ordinary `inspect_run.py` validator still gates normal success.

## Local and native acceptance

Run the existing Python and C# suites and the added managed-core project:
`dotnet run --project Tests/GuardedPortBlock/GuardedPortBlock.Tests.csproj -c Release`.
The managed tests cover adjacent and duplicate ports, common-mode response,
synthetic stiff response, sky storage, both sweep methods, invalid operator,
nonfinite/over-limit state, inconsistent affine callback and scratch fault.
The Python tests cover exact stored-energy/direct reference and rejection
records, including corruption. The offline guarded-sweep reference is
retained as a separate comparison, not a native arithmetic replay.

Run `RunRegression.ps1 -FixtureBase <prepared C> -Solver RhsOnly -GuardedPortBlock
-Measure 1 -CloseOnCompletion -CloseOnValidationFailure` for the following
four cases (no MatrixTrace or other probes):

| Case | Extra switches | Required terminal disposition |
| --- | --- | --- |
| SOR24 | none | completed, 24 audited frames |
| Jacobi23 | `-JacobiSweeps 23` | completed, 23 audited frames |
| Scratch fault | `-GuardedPortFault Scratch` | aborted, injected after 2 scratch sweeps, no commit, restored |
| Record fault | `-JacobiSweeps 23 -GuardedPortFault Record` | aborted, injected after final native record, restored, no completed/recorded solve |

Expected abort is validated separately from ordinary success, not a pass
on solver convergence. Require failure terminal record and zero completed
measured cycles. Stop on an unexpected error; preserve all run roots with
`ExportRegression.ps1 -Since <batch start> -AllRuns -IncludeIncomplete`.
No R14-C trial in this increment. Its historical fixture differs (B/B2,
Jacobi23, 1 Pa seeds); separately review guard envelopes and recovery
before permitting divisor 128. No change to the original C gate.

## Nominal recovery disposition (2026-12-07)

Evidence `AO-phase35c-guarded-native-recovery.zip`: 60/60 manifest file
hashes verified, three run roots, source revision
`9fd6663260ae36e6971c716a0af1de712c7646a2`, MVID
`58b01d6d-9c23-4f77-9582-541799680d67`, identical DLL SHA-256
`6F0A1E2EFDD9A52648A03BBC02472BB94CA7343EBAC0D1992A51E42DD0569835`,
identical prepared save SHA-256
`66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D`.
Launcher reports dirty tracked obj files and untracked test bin/obj, not
clean provenance; no source modification is listed in the recorded status.
No isolated Player.log was exported; runtime records, not log inspection,
are the basis for these conclusions.

| Case | Run ID | Re-audit |
| --- | --- | --- |
| SOR24 | `20261207_161350_033_e05263595f534e08b6568b13d5d6d7f1` | PASS, 48/48 direct rounded stores, 24 descents |
| Jacobi23 | `20261207_161442_036_fb64452dbb094d69977b17cb59f90cac` | PASS, 46/46 direct rounded stores, 23 descents |
| Scratch | `20261207_161525_257_9ee8edb3b1c24d0fb661d5a23a139e82` | Expected abort, restored, no commit or recorded/completed solve; corrected validator PASS |
| Record | none | NOT RUN |

Normal arms also pass the ordinary evidence validator. Both report peak
199.999992 Pa and 15.669493 m3/s; no recorded-flow discrepancy. These are
bounded nominal checks, not full-map convergence or transport certification.
The original Scratch validator rejected the four region and two port rows
at cycle zero by incorrectly equating CSV line count with cycle count.
The launcher only closed completed windows on validation error, so the
aborted process remained open, stopped the batch and blocked export. The
recovery patch validates exact initial region/port membership, cycle zero,
baseline tick, CSV schema and finite numeric fields. A positive cycle is
still rejected. Opt-in graceful close on validation failure now also covers
handshake-verified, terminal expected guarded fault windows. It does not
force-kill a failed validation or reclassify an abort as successful solve.
Only Record fault needs another native launch; no native code is changed.
R14-C remains locked pending Record rollback acceptance.
