# B03b WeightedJacobi23 Native projection protocol (0031)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

Status: implementation and offline review; new C# build, managed tests and
Native projection NOT RUN. Based on the frozen 0022 contract and 0030 screen.
No production approval, no weighted rollback or transport authorization.

## Configuration and algorithm

- Explicit `GuardedPortBlock.Input.JacobiWeight`, default `1f`. Valid finite
  positive weight <=1; SOR (`Omega != null`) requires exactly 1. The opt-in
  Native adapter allows exactly binary32 `2f/3f` (0.6666666865348816), with
  Jacobi23, isolated normalized C, no faults or transport. No new settings UI.
- Nonport Jacobi smoothing only: `old + weight * (target - old)`. Preserve
  the old direct `target` store for weight 1 and the SOR expression verbatim.
  Do not damp the exact implicit port-cell block or the Galerkin correction.
- Detach and WindowInput both preserve weight. Snapshot includes it; a change
  is `Change.Relaxation`, not Atmosphere/Rhs. The existing within-solve update
  domain restriction rejects a relaxation change; stale leases fail.
- 23 sweeps; updates 4/8/12/16/20/22, coarse 8/16/23, terminal probe 23. All
  0022 quality and safety limits unchanged; same initial normalized inputs,
  response, support and topology. No solver selection change outside the
  bounded opt-in adapter. Existing C uses weight 1 and remains closed.

## Native matrix and independent proof

Use `run_b03b_baseline.py --fixture-base <prepared C> --weighted-jacobi-projection`.
Six independent projection-only runs, all stopped before gradient/transport:

| Arm | Weight | Coarse | Required historical control / new gate |
| --- | ---: | --- | --- |
| SOR24 | 1 | OFF | 0024 canonical binary identical |
| SOR24 | 1 | ON | 0024 canonical binary identical |
| Jacobi23 | 1 | OFF | 0024 canonical binary identical (quality HOLD retained) |
| Jacobi23 | 1 | ON | 0024 canonical binary identical (quality HOLD retained) |
| WeightedJacobi23 | 2/3 | OFF | full pressure replay, existing gates |
| WeightedJacobi23 | 2/3 | ON | full pressure replay, existing gates |

Existing control wire v2 is unchanged. Weighted v3 contains one binary32
weight after base sky coefficients, before the coarse group count. Launcher
records `b03bWeightedJacobi=true`; proof JSON records exact binary64 widening
of the actual binary32 weight. All three must agree. No v3 in old SOR
rollback/transport reference paths. Historical v2 canonical hash excludes
only MVID/run ID (0024 digest-pinned raw payloads). Stop on structural or
control mismatch. Do not treat original Jacobi HOLD as a weighted failure.

`inspect_b03b_weighted.py` uses standard-library binary32 operations to replay
nonport smoothing, respecting separate read/write arrays, masks and ports.
It binds the already independently validated exact block/coarse stores to
the replayed inputs and checks all seven complete boundary arrays bitwise;
all intermediate reconstructed fields must also pass the existing envelope.
It does not assume NumPy or use native solver code. The existing inspector
still independently checks represented rows, energy certificates, actual
choke update, epoch, sweep cadence, affine Record and terminal restoration.

New weighted result reports quality and nonunit coverage separately from
structural collection. Quality RMS <=.95 Pa, maximum <=38 Pa, terminal drift
<=.10. The original Jacobi controls retain their historical quality failure.
Require both weighted arms to pass all gates before considering a subsequent
limited weighted-path rollback/transport confirmation. This increment never
runs such tests; do not promote candidate or change production default.

## Offline review

Original 0024 canonical payloads match 4/4. New independent unit-Jacobi
replay reproduced both original arms at all 14 full pressure boundaries.
Python regression tests: 128/128, including 11 new weight/wire/replay negative
controls. Three new managed cases added (weighted coarse OFF/ON and stale or
invalid relaxation identity); execute with the existing C, epoch and Native
transaction managed suites on the workstation. Exact remote source identities
were checked when deriving the shared-core and launcher hunks; full build
requires workstation references. Do not count detached arithmetic or archive
replay as new Native weighted results.
