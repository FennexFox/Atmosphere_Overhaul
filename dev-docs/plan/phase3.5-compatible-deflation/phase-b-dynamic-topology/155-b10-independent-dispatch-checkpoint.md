# B10-0031 — bounded independent-dispatch engineering checkpoint

Status: 0030 evidence reviewed; checkpoint local commit and rebuild PASS in 0031a. See [156](156-b10-no-coarse-window-witness.md) for observed checkpoint identity and next selected witness. This is not B closure, production authorization, or PR readiness. Read [126](126-production-admission-recovery-contract.md), [137](137-b10-execution-boundary-checkpoint.md), [149](149-b10-direct-reference-and-gate-audit.md), [153](153-b10-active-port-no-coarse.md), [154](154-b10-low-seed-no-coarse.md) and [matrix](../02-regression-matrix.md).

## 0030 observed

Archive `AO-phase35-b10-0030-20261210T222614Z-e5731c00.zip`, SHA256 `65eee5e50b293b320db194ca10b5ca3ae9920fea932810ffcd09bc34809979e3`; CRC, 123 manifest entries, 52 normalized Git postimages independently verified. Python 982 PASS / 2 SKIP, five managed suites, RW17 build/deploy reported PASS. DLL `F16E76B99DD0D83841C682CE1350A58D714959B12840D0314ACC7D52168EE6F9`, MVID `b3b0b270-199e-41d4-86d3-6be1e2ba33a7`. 20/20 Pa isolated C R10OpenPassive: 40/40 synchronized coupled SOR24, 960 sweeps, start/end ticks 6/528, zero duct and joint groups, zero corrections, two active ports, exact Record/queue/drain, 52.028 s Native, 107.105 s total. Max absolute window Q .99914346; max gauge 20 Pa, wind 1.05251 m/s, min/max T 11.03132/21 C, physical HOLD. Run completion PASS is not qualification: `HOLD_NO_COARSE_OR_REFERENCE`. The 0029 200/200 Pa pre-Record FAIL remains FAIL, its actual Q/operator unknown. No extrapolation of 0030 to that case.

| Solve | RMS/max pressure error (Pa) | RMS/max normalized residual (Pa) | Max flow error (Q) | Screen |
| --- | --- | --- | --- | --- |
| 1 | .829535 / 12.937629 | .00334922 / .160749 | .91777123 | FAIL |
| 20 | .505591 / 8.697016 | .00103465 / .020293 | .00319462 | PASS |
| 40 | .170705 / 3.162379 | .00031765 / .007889 | .00376721 | PASS |

The predeclared R11Open diagnostic screen (6.7/150/.034/1.75/.1) remains unchanged. Independent sparse reconstruction of 57,997 active represented rows per snapshot reproduces all five reported metrics. Terminal affine flow is correct for stored pressure; the pressure field is not the exact solution. At solve 1, stored port gauge 12.793316/.366212 Pa vs reference .625550/-.087439 Pa; actual Q .973632 vs .055861. Port-row normalized residuals 6.04e-7/-9.62e-9 Pa. Adjoint decomposition: with Bp=b, r=b-Bp, g=port-0 response gradient in Q and B^T z=g, signed flow error is -z^T r. Port rows contribute -5.10e-7 Q, nonport rows +.91777174 Q. Hence the observed defect is dominated by atmospheric residual, not an incorrect terminal duct law or port block algebra. This does not prove the cause of the 200 Pa rejection or nonlinear coefficient histories.

A detached frozen-terminal continuation (start at actual solve-1 terminal pressure, double-precision red-black updates on nonport cells followed by exact two-port block, no coarse, fixed coefficients, no production guards/epoch changes) yields the following max flow error in Q. The native omega map was not archived; these two fixed omegas are diagnostic probes, NOT a native replay or proposed setting.

| Additional sweeps | omega 1.0 | omega 1.9 |
| --- | ---: | ---: |
| 1 | .910392 | .888767 |
| 24 | .772131 | .087220 |
| 96 | .463089 | .00001814 |
| 384 | .059947 | 4.58e-12 |

Finite-budget atmospheric convergence is a demonstrated issue on the frozen operator. No global omega change, extra live sweeps, new coarse support, caps, new seed or physical change is authorized. Do not make a no-coarse test pass by turning coarse on. A future numerical proposal must distinguish local residual from flow-sensitive error, inspect the actual omega map/epoch sequence, predeclare cost and guard envelope, and preserve C/A/B reference and ownership contracts. Prefer source-linked/detached verification first, then one targeted Native experiment only if it answers a specific question. Do not use low seed hunting or identical R10 replays.

## B10 checkpoint and remaining gates

0014–0030 completed a bounded independent candidate execution/admission/ownership work unit, including passive, sky, open, fan/vent and real Jet direct dispatch, contained failure, state-selected high-seed initialization, selected sparse references, inactive selection and selected R10/wall accounting. Negative evidence is part of the checkpoint. The independent path is not a public production option. Record only the 52 verified cumulative changes and this documentation increment; generated obj/bin/Assemblies drift is excluded, never mass-stage or reset it. No push, PR or merge. Full repository-wide documentation/temporary structure audit is still required before a PR or phase closure.

| Obligation | Disposition / next bounded action |
| --- | --- |
| Active-port no-coarse | Structural execution PASS for 20 Pa, numerical HOLD; 200 Pa FAIL. Investigate finite-budget atmospheric convergence as separate numerical work, no more seed search. |
| Generalized R01 | Bounded 600/1600/4000 evidence retained, general topology/late seed admission OPEN. |
| Selected B source/flow accounting | R10 ordinary and wall production/delayed represented consumption, historical paced/tracer and Jet receipts retained. Complete selected accepted-source/flow terms and unexplained transients not established; reconcile specific material gaps against original B gate before B closure, not new generic ledger. |
| A/B integration and physical | OPEN/HOLD; preserve original topology/transition and physical screens, FanLong and Jet temperature HOLD, no new run just to repeat them. |
| Production | Closed: arbitrary-map envelope/resource bound, unsupported-state policy and safe recovery remain OPEN. Legacy default; no automatic fallback. |
| D / Phase 4 | D NOT RUN; full staged physical accounting (D04/D06/D09 etc.) remains separate, Phase 4 BLOCKED. |

## Local verification plan

Documentation only in 0031; no algorithm or test changes. Reproduce the three references and frozen-terminal diagnosis from the pinned 0030 archive using the standalone bundle script (not a runtime dependency). Reuse all 984 Python discovery tests (982 PASS / 2 SKIP expected), five managed suites and RW17 build/deploy; require 0030 assembly SHA256/MVID before committing. Stage exactly the cumulative set with verified blobs, verify no unrelated non-generated drift, and create a single bounded engineering checkpoint commit only after checks. Rebuild/deploy from the committed revision, require build manifest and unchanged assembly identity; if postcommit verification fails, report commit and failure without automatic reset. Zero Native launches/zero game cycles: no code or fixture change, no repeat required; existing run evidence remains pinned. Preserve evidence on failure. Estimated 45–80 seconds based on 0030 Python 12.361 s, managed total 7.438 s, build 14.368 s, two builds plus verification/archiving; actual wall time unmeasured. No claim of B, A/B or physical closure.
