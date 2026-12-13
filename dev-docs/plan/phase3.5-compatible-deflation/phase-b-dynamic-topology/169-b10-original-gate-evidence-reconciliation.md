# B10-0043 — original gate evidence reconciliation

Status: document-only reconciliation of [164](164-b10-owner-approved-convergence-and-gate-plan.md), using available raw receipts and original contracts. The six historical passive B2/B v1 runs are now raw-audited; no Native run was repeated. Legacy remains default; R01/generalized acceptance, current B10-candidate R02 qualification, integrated A/B, production admission and physical approval remain OPEN/HOLD as specified below; D NOT RUN; Phase 4 BLOCKED. Read [163](163-b10-gate-reconciliation.md), [164](164-b10-owner-approved-convergence-and-gate-plan.md), [165](165-b10-selected-source-use-sites.md), [166](166-b10-selected-source-stage-ledger.md), [126](126-production-admission-recovery-contract.md), [Phase 2 R01–R14](../../phase2-native-duct-pressure/02-regression.md), [Phase 3 bounded closure](../../phase3-runtime-regression/06-validation-closure.md), and [Phase 3 runtime fixture contract](../../phase3-runtime-regression/02-basic-duct-controls.md).

## Gate reconciliation

| Obligation | Original contract | Evidence reconciled | Disposition / smallest remaining action |
|---|---|---|---|
| R01 | One closed room and exterior grille on a common duct; large positive differential decays without reset. Generalized controlled coverage is mandatory; original AO_Test/exact 31-cell case remains excluded by owner decision. | [94](94-b09-r01-decay-contract.md), [110](110-b09-high-pressure-checkpoint.md), [149](149-b10-direct-reference-and-gate-audit.md) and [166](166-b10-selected-source-stage-ledger.md). Bounded actual transport/decay and selected direct references exist at 600/1600/4000 Pa; no higher seed is proposed. | Generalized formal signed terminal decay and actual accepted source/flow accounting within the intended domain remain OPEN. Diagnostic 1% tail and bounded selected numerical references are not acceptance. Reuse existing raw evidence; no historical R01 or FanLong replay. Decide supported domain, late-seed behavior and safe rejection before changing any envelope. |
| R02 | Two then three sealed rooms on the same passive network, exterior open, fan off; verify exact port-to-room membership and bounded room pressure differences/final flow. | Six complete B2/B v1 raw run bundles are present at `%LOCALAPPDATA%\AO-DuctDiagnostics\isolated-regression\20261206_113*`: CoupledCoarse, RhsOnly and Legacy for each layout, all 100 cycles at 200 Pa / 200 Pa, 24 configured sweeps, profile Off, warmup 0. `fixture-base.txt` and the saved base hashes match; `fixture.json`, `flows.csv`, the tracked source diff and sampled diagnostic ports agree on the exact two/three-room membership and open port coordinates. Diagnostics report zero fan count, no nozzle pumps, zero sampled recorded-flow gap and zero sampled port-pressure gap; the trajectory covers every room for cycles 0–100. Full hashes and observed final values are below. | The historical bounded passive-v1 result is now corroborated by raw evidence for the fan-absent layouts. This closes the prior raw-audit gap for those historical fixtures, but does not qualify the later B10 passive candidate path. Keep candidate R02 OPEN until the independent path has equivalent two- and three-room passive topology and flow receipts. The historical save format is one possible source of geometry evidence. The original docs explicitly reserve the fan-installed-but-off case; if it remains in R02 scope, test that configuration separately. Do not count fan stages, vents or other room geometries as substitutes. |
| R03 | Three sealed rooms; 0/10/50/100% fan stages, each 50–100+ solves; expected pressure direction and near-sealed flow response. | [90](90-b08-paced-fanlong-admission.md) documents exact B-v4 350-cycle schedule `0:0,50:10,100:50,150:100,250:0`; archived B08-0003 raw fan/run/fixture/topology/flow/trajectory receipts were inspected. It records Legacy and CoupledCoarse 350/350, active staged B-v4 fan geometry. | The documented schedule covers the requested stage durations (with 10% for 50 cycles); it is not raw proof of passive R02. Preserve the bounded response result and thermal HOLD. Exact original three-room membership should be supported by fixture/topology receipts before asserting geometry identity; no identical FanLong rerun. |
| R04 | After maximum fan differential, switch off and observe 50–100+ solves; recover without sustained oscillation. | Same B08 FanLong evidence has fan off from cycle 250 through 350 (100 cycles); historical report records bounded recovery. | Bounded historical recovery evidence stands; retain physical and source/cadence caveats. No identical replay. |
| Integrated A/B | Original coupled operator and response gates must hold across the intended integrated inputs, not only one fixture or numerical references. | [163](163-b10-gate-reconciliation.md), [149](149-b10-direct-reference-and-gate-audit.md), [164](164-b10-owner-approved-convergence-and-gate-plan.md): fixed-fixture references and historical trajectories exist, while no-coarse cases include structural success followed by numerical failures; selected accounting is partial. | OPEN. Reconcile every original mandatory gate using identity-matched evidence, close material selected source/flow attribution and numerical quality first, then review admission/recovery. No new blanket Cartesian matrix or duplicate trajectory is implied; no fixture success closes integrated A/B. |

## Evidence checked and limits

Read local contracts [Phase 2 02-regression.md](../../phase2-native-duct-pressure/02-regression.md), [Phase 3 02-basic-duct-controls.md](../../phase3-runtime-regression/02-basic-duct-controls.md), and [Phase 3 06-validation-closure.md](../../phase3-runtime-regression/06-validation-closure.md). Read raw members directly from `Downloads/AO-phase35-b08-0003-20261209T101348Z-999994c0.zip` for both B-v4 arms: `result/fixture.json`, `run.json`, `fan.csv`, `flows.csv`, `topology.csv`, `trajectory.csv`, `vent.csv`. Also read raw B10-0025 `runs/20261210_204752_847_9ea4019ba2c54819b2698ce2f93387fb/result/{fixture.json,fan.csv,flows.csv,topology.csv,vent.csv}` and corresponding manifest-listed run metadata. The B10-0041 `r02-document-witnesses.txt` is search output of document claims, not a native receipt. This reconciliation additionally inspected all seven files under `result/` in the six local 20261206 B2/B v1 run folders, their `launcher.json`, `fixture-base.txt`, saved base, and `tracked-diff.txt`. The old raw bundles were present locally despite not appearing in the earlier archive inventory.

### Historical passive v1 receipt audit

The six runs share RimWorld `1.7.5028 rev893`, source revision `b44c45e62aa9dffe8655b42ac39c7861b0aa9ff8`, MVID `b77052d9-ea9b-48a1-8018-f996e83de04d`, DLL SHA-256 `8EB54ED9A668639C614FF4FD1FE2A79E6BC4A442D81FDFED41EA386A9872C4A4`, and captured tracked-diff SHA-256 `4FE1DFFBD48FAED89AB1513732007A08B056EDF43DD1754467B02F3A53A9B200`. The prepared B2 base save is SHA-256 `EB3B805BE4F9889ACB9996D81194DCD68B35518E9B6D9DA9B2FBC0C2A67D158C`; the B base save is `82DC17A332FDEFC785F0BE09B3E6D1426C1325719671126A0389CF4F4BFBE385`. In each case, this matches `launcher.json`, `fixture-base.txt`, and `Saves/ao-regression-base.rws`. Both manifests are `ao.fixture-base.v1`, with nominal 12×12 launcher parameters, fixed 7×5 passive interiors, origin `(89,4)`, and a 250×250 map.

`result/fixture.json` records a 35-cell duct room and 35-cell A room for B2, with no B room or corridor; B adds a distinct 35-cell B room. The captured fixture-source hunk in `tracked-diff.txt` places the rooms at local x=3..9, z=3..7 / 13..17 / 23..27. Its port definitions and every-cycle `flows.csv` coordinates map as follows:

| Port | Local coordinate | World coordinate | Enclosure / role |
|---|---:|---:|---|
| `inside` | (7,5) | (96,9) | 35-cell duct room |
| `outside` | (14,5) | (103,9) | Exterior |
| `insideA` | (7,15) | (96,19) | Sealed room A |
| `insideB` | (7,25) | (96,29) | Sealed room B; B only |

Thus B2 has three open grilles (two indoor and one exterior), while B has four (three indoor and one exterior), on one duct component. The 11 coupled samples per arm show 24 nodes for B2 and 40 for B. Legacy records the same fixture and flow coordinates with no per-solve component count. The fixture v1 geometry has no fan or cowl; all coupled diagnostic samples additionally record `fanCount=0`, empty fan speeds, zero nozzle pumps, and open ports. This is the fan-absent passive case, not the later fan-installed-but-off case.

Every run contains a completed 100/100 window with 101 trajectory rows per room (cycle 0 plus cycles 1–100) and 101 flow rows per port. Across all six runs the maximum absolute room gauge recorded was 200 Pa; maximum room-mean spread was 100 Pa for B2 and 300 Pa for B. Final room means ranged from −1.5997 to −1.2490 Pa. Sampled CoupledCoarse/RhsOnly evidence covers 11 solves, reports 100 completed / zero failed / zero invalid samples, and has maximum recorded-flow and port-pressure gaps of 0. Legacy has 100 `PackedSor` samples and a finite per-cycle trajectory, but no comparable coupled residual or exact-flow-gap diagnostic; the existing inspector emits that warning. These are bounded finite-window observations, not physical mass or energy certificates.

### B10-0057 follow-up on historical membership

At 15f0204 plus the updated audit_passive_r02_batch.py, all six pinned receipts passed. All 22 CoupledCoarse samples have one common duct, distinct enclosure identifiers, an open exterior and selected interior ports. Each of 66 correction records contains exactly the corresponding set of 35-cell rooms. RhsOnly has no group identity. The seven historical result files do not contain the prepared response or operator epoch needed to certify Immediate. No new game execution.

Current B2 v2 and B v4 move the exterior to (105,9) and add a fan. B v4 also partitions the third room. Keep current schema checks intact. A candidate replay needs explicit v1 save identity, fan-absent geometry and separate multiport working-only eligibility. Capture prepared response and support with the existing direct reference observer, verify pressure and exact flow against the multiport sparse reference, and join Record to applied flow. Do not borrow the R01 two-port seed exception.

Final cycle port flows in m³/s are `inside / outside / insideA / insideB` (B2 omits `insideB`):

| Layout | Solver | Final room means (duct room / A / B), Pa | Final port flows, m³/s |
|---|---|---|---|
| B2 | CoupledCoarse | −1.2824 / −1.2698 / — | −0.066498 / +0.133735 / −0.067237 / — |
| B2 | RhsOnly | −1.2490 / −1.2508 / — | −0.062319 / +0.131797 / −0.069478 / — |
| B2 | Legacy | −1.2742 / −1.2615 / — | −0.066618 / +0.133978 / −0.067360 / — |
| B | CoupledCoarse | −1.5954 / −1.5830 / −1.5576 | −0.066597 / +0.202833 / −0.067371 / −0.068865 |
| B | RhsOnly | −1.5932 / −1.5949 / −1.5997 | −0.061957 / +0.212892 / −0.069166 / −0.081770 |
| B | Legacy | −1.5876 / −1.5750 / −1.5493 | −0.066571 / +0.202768 / −0.067349 / −0.068847 |

The batch checker computes each `result-manifest` fingerprint as SHA-256 over the UTF-8 concatenation of sorted `filename<TAB>member-SHA256<LF>` lines for the seven exact result files (`evidence.json`, `fixture.json`, `flows.csv`, `mods.txt`, `progress.tsv`, `run.json`, `trajectory.csv`). Launcher and result-manifest hashes are:

| Run suffix | Layout / solver | `launcher.json` SHA-256 | `result/` manifest SHA-256 |
|---|---|---|---|
| `113151_318_ca50961e` | B2 / CoupledCoarse | `80266DA5732FDE67CAB4D55E1C2A79D7941D3A047EFD1B2327A7AB5DCEDB2ADC` | `925436D5B012D386AAFC5F0AA4520862DD7CE15764B3AEEC2E7717ACDB3A4851` |
| `113243_591_91d4b411` | B2 / RhsOnly | `57229E325EEE21BA37A459A8E5D92F3C40382F56C57686127410024D3682FA19` | `89AB70101D9E523093B3DD7C531B8C1CEC8ABBFA627C24F25067BA3402E3271F` |
| `113335_644_3065a985` | B2 / Legacy | `0C8D676196546D72BEA11081644DA80DDE5CFD371FD4A2A7A36F65072CCBB345` | `735219DA13306D9474711E5420F2504BBEC6ECEA69BD5D317EEDCCC062AF89C7` |
| `113433_044_c5ec827a` | B / CoupledCoarse | `4797ABCBF406653C1207BAEEDBC51AABE1CEDF761CEA4B5C3E53F3AF34547C93` | `27776FE5D5BC7EAA46899B50C5BE4C9EA0DAB2186611F501E163FFCBFA2FCA19` |
| `113525_373_7e1d124e` | B / RhsOnly | `38A80186294E6F16A2A7F524666050E62148B517288CAA6C3EE6CFBB971A35D8` | `B10CCF0DCB78719AA7BE4299CEA53A5E7564CEDDEE47D0E7E51C09308F2D304B` |
| `113618_302_5ab84c0f` | B / Legacy | `9E40814201E061244500186596CBA35006DB1AC20796353B2D4380F08648EB50` | `954E5115E6858D32BFA071267DB5573FFDEE046EF85E84E5A082E0544177375F` |

The `fixture.json` hashes are identical within each layout: B2 `99A2963A85E1AD91AC4C8528F31DB5CBABE57FE316D5DBB3B2EB701D578C6B19`, B `759F77EE13E197C508C55967AF4CBFF34FAB15A7EEEA58196AB99E6DE04F8AE1`. `mods.txt` is identical across all six (`47E2F2BF63A1C52726DB38078A454958A6EC307D8FF69666DB997DC836BEB5B3`). Run-member hashes can be printed with `--member-hashes`.

## Checks run

Ran [audit_passive_r02_batch.py](../../../../Tests/RuntimeRegression/audit_passive_r02_batch.py) against the six local run folders. It verified the complete B2/B × CoupledCoarse/RhsOnly/Legacy matrix, prepared-save hashes, fixture-v1 room counts, exact port-coordinate/trajectory/flow coverage, passive sampled diagnostics, per-member SHA-256 inventory, and cross-run build/diff identity. It then invoked the existing [inspect_run.py](../../../../Tests/RuntimeRegression/inspect_run.py) with the matching launcher, fixture, seed pressures and MVID for each raw result: all six report `PASS: evidence consistency only`; the two Legacy runs also report the expected “no comparable coupled residual or exact-flow-gap diagnostic” warning. No build, test suite, or Native run was performed.

The key distinctions are:

- **Test coverage:** the six B2/B v1 passive raw runs corroborate the historical bounded test claim and exact membership for those fan-absent geometries. They predate and do not exercise the B10 prepared passive kernel/independent transaction. R03/R04 fan stage-duration coverage is documented and corroborated by B-v4 raw evidence, with its own fixture scope.
- **Resource bounds:** current caps and fixture-specific admission are implementation limits, not physical limits or proof of arbitrary topology eligibility. See [126](126-production-admission-recovery-contract.md). Do not relax caps to manufacture coverage.
- **Eligibility:** exact component/port/enclosure membership, current prepared response/epoch, and actual coarse eligibility must be checked for the proposed domain. Fixture names and room counts are insufficient.
- **Physical acceptance:** numerical reference or fan response success does not close pressure, flow, temperature, energy, or integrated nonregression HOLDs. Preserve the recorded thermal and transient concerns.
- **Recovery:** local solve rollback or isolated quarantine is not full-cycle restoration. Unsupported-before-mutation, solve-local restored, partial/unknown after mutation, and unsettled worker outcomes remain distinct; no same-cycle fallback/retry is authorized by [126](126-production-admission-recovery-contract.md).

## Generalized R01 and production entry

The historical affine terminal inside-minus-outside pressure series support decay on the tested C-v1 layouts. The following figures use the first actual terminal difference and the largest absolute difference among the last five solves. The nominal seed is a fixture setting. A room-mean gauge series samples a different quantity.

| Seed | First terminal difference | Largest absolute difference in final five | Historical source |
| --- | ---: | ---: | --- |
| 600 Pa | 58.574 Pa | 0.12164 Pa | [94](94-b09-r01-decay-contract.md) |
| 1600 Pa | 157.147 Pa | 0.22753 Pa | [102](102-b09-4000-fixed-operator-feasibility.md) |
| 4000 Pa | 515.620 Pa | 0.43825 Pa | [110](110-b09-high-pressure-checkpoint.md) |

At 1600 Pa, the series reached −37.979 Pa before settling. At 4000 Pa, it reached −4.821 Pa. The 1% tail screen was retrospective. Numerical admission needs a supported state and a safe rejection for unsupported initial or late seeds. Physical acceptance still needs a disposition for the original transient screens and source/transport coverage under comparable forcing. The 20/200 Pa open-room studies in [168](168-b10-fixed-operator-convergence.md) have different boundaries from this sealed-room R01 contract.

The current managed budget caps include 262144 grid cells, 16 compact ports, 64 block cells, 16 coarse groups and 4096 coarse support cells. These bound selected allocations. Input shape, actual response and port layout, operator margins, seed pressure and flow, topology identity and the owner at Record and Finish each need separate checks. The tested Krylov shortcut requires a bipartite graph and positive pivots. The 36-step fixed-budget experiment brings additional grid-sized workspace and elapsed time. Neither the existing caps nor these two seed runs establish a gameplay time or memory budget. Before cycle mutation an unsupported domain can be rejected. After partial transport or an unsettled worker, quarantine contains the fault. Recovery requires a separately demonstrated whole-cycle restoration or safe ownership boundary. [126](126-production-admission-recovery-contract.md)

## Execution boundary

Documentation and offline raw-receipt audit only. No Native replay, fan/R01 rerun, build, or test suite was run for this reconciliation. No runtime, numerical, physical, resource-bound, eligibility, or recovery policy changed. Do not interpret this document as B10 candidate acceptance, production enablement, or a gate waiver. Preserve historical failures, bounded PASS claims, and their separate raw-evidence limits.
