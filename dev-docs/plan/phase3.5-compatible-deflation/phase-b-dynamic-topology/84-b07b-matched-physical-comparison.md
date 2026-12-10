# B07b — matched physical comparison

Status (2026-12-09): B07b-0001 historical audit and local patch/tests/build PASS; see [85](85-b07b-scheduler-and-pacing-contract.md) for scheduler audit and pacing proposal. No new Native simulation. Matched physical gate OPEN. This is the limited continuation of the owner-approved strategy in [82](82-b06-bounded-engineering-checkpoint.md) and [83](83-b07a-performance-and-cadence-attribution.md), not a new physics model or Phase 4 entry.

## 1. Frozen evidence and scope

- `AO-phase35-b07a-0001a-20261209T051224Z-0cd1bd02.zip` — SHA256 `7151b1591efe6fc5b80b396946df997355accc40e289cdebf3774528b589298d`, 413 manifest entries verified.
- `AO-phase35-b07c-0005-20261209T062554Z-dc7a9e16.zip` — SHA256 `be3863dd4e22630702ef05347fe19899647b64a53baa829edb8dfa2f57d3887a`, 252 manifest entries verified.

Five completed R10 C v1, 40-cycle, 200/200 Pa, SOR24, six-tick nominal interval, RW17 1.7.5028 rev893 replays. Four baseline arms share one DLL; optimized arm has a different DLL. Recorded initial trajectory, thermo and flow rows and fixture geometry match exactly. Not evidence of equal full internal state or source history. Actual sample tick intersection across all arms: **[1]**. Tick 1 is the arm sample, measurement starts at tick 6. Targets 120, 240, 260 are retrospective exploratory absolute game tick brackets, not predeclared physical gates. The CSV sample ticks are synchronized observation labels, not proven dispatch or transport integration timestamps.

## 2. Observed comparison near game tick 240

| Arm | Before / after tick | Cycle | A mean gauge Pa | A mean T C | A dry-mass proxy delta kg |
| --- | --- | --- | --- | --- | --- |
| legacy | 236 / 242 | 34 / 35 | -253.180 / -260.110 | 20.074 / 20.052 | -0.5711 / -0.5718 |
| coarse | 236 / 242 | 22 / 23 | -2.226 / -10.001 | 20.501 / 20.477 | 0.4461 / 0.4412 |
| affine | 235 / 271 | 7 / 8 | -93.000 / -107.702 | 20.569 / 20.524 | -0.5083 / -0.5169 |
| affine-detail | 235 / 273 | 7 / 8 | -93.018 / -107.716 | 20.569 / 20.524 | -0.5084 / -0.5169 |
| affine-optimized | 235 / 252 | 13 / 14 | -136.884 / -145.800 | 20.445 / 20.417 | -0.5575 / -0.5599 |

The values are actual observations at each side of the target; no interpolation, monotonicity or bound on unobserved states is assumed. More affine cycles occur at approximately the same game time after B07c; the pressure and proxy differences from Legacy shrink in this selected screen. CoupledCoarse shows a much smaller pressure response. This is descriptive, not causal or matched trajectory acceptance. Legacy is a reference for uncoupled behavior, not ground truth for duct-coupled cells. Proxy is computed from observed pressure/temperature; it is not measured dry mass, and instantaneous flow rows do not give integrated accepted transport.

## 3. Reproducible offline audit

`Tests/RuntimeRegression/inspect_b07_cadence.py` reads the two exact archives, verifies complete manifest, result/launcher/fixture/DLL metadata, complete per-cycle and per-region/port samples, monotone and aligned timestamps, and equal initial recorded state. Emits actual adjacent samples, endpoints and limitations for every arm and target. Re-run using the same pinned archive bytes; no game startup. New unit tests check brackets, archive coverage, duplicate and corrupt rows, nonfinite values and tick alignment. Run normal managed/Python checks and RW17 build/deploy for worktree verification; no new Native runs and no commit. Do not require a new simulation or reclassify prior HOLD based on the audit.

## 4. Next increment: establish controlled R10 comparison, not another optimization

Before a new Native run, inspect the existing scheduler and harness to map requested interval, actual dispatch tick, completion and synchronization/queue/transport tick, and producer dt. Determine if an existing isolated regression-only pacing/step mechanism can match both solve schedule and game tick progression; no production scheduler change. Confirm single-owner behavior and that waiting does not change source accumulation or world inputs. If no such mechanism exists, propose a narrowly scoped harness control with explicit review; do not silently modify global settings. Use identical fixture, same newly built DLL across Legacy/CoupledCoarse/Affine, same command/source/climate settings, same actual per-solve clock and logged input history. Record pressure/temperature/vapor/density where needed, actual timestep, source and accepted flow/transport ledgers and sampling stage; do not infer integrated transfer from instantaneous rates or proxy. Keep all existing numerical guards and acceptance thresholds. Separate identical-cycle, identical-game-time and identical-input comparisons; matching one is not sufficient. Fixed-input offline reference can isolate numerical differences when live inputs diverge. No unconditional fallback or altered caps. If physical matching cannot be achieved, report HOLD with the concrete mismatch, not PASS.

Initial future trial budget: up to three R10 arms (Legacy, CoupledCoarse, Affine) 40 cycles each after contract review. NOT RUN, do not launch in 0001. If only two arms are needed, justify reduced scope. Use actual controlled cadence estimates, not historical averaged ticks/cycle for a new pacing mode. Actual Jet only after R10 comparison method works; preserve earlier HOLD, R01 and FanLong issues. No requirement to resolve all Phase D accounting before finishing B, only the existing selected-source/flow gate. No extra simulation without a new testable hypothesis. Phase 4 remains blocked, RW17 primary; RW16 best effort.

## 5. Local verification and next contract

0001 local verification PASS, 0 new Native runs, unchanged DLL. [85](85-b07b-scheduler-and-pacing-contract.md) owns the current source audit, explicit review requirement and proposed controlled R10 pilot. No new gate or change of limits.

**0003 pilot:** see 85 for the reviewed nonblocking pre-tick gate and its reduced evidence scope. No matched physical PASS.

**B07b-0003 review / 0004:** B07b-0003: PreTickV1 clock pilot PASS (3 x 40 cycles, launches 6..240, sync 7..241). Affine versus Legacy uncoupled-region mean gauge differences <= 1.372 Pa and mean temperature differences < 0.000229 C over all 41 recorded samples; ductRoom versus CoupledCoarse mean gauge differences < 0.014 Pa. These are descriptive matched observations, not new tolerances. Full applied source history, same-tick visibility and accepted transport accounting OPEN; retain original physical HOLDs. See [86](86-b07b-matched-observations-and-source-accounting.md). No Phase 4 entry.
