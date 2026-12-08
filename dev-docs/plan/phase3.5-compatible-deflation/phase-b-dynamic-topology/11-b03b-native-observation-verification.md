# B03b — Native observation verification (2026-12-08)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

## Disposition

RW17 build/deploy and the four instrumented existing-solver nominal C
controls completed. Observation collection/replay PASS, not physical or
candidate acceptance. This fixture is a **no-op choke control**. No real
nonunit coefficient transition, candidate dispatch or candidate rollback
has been exercised. Do not reopen C, alter Legacy default, promote B,
change the regression matrix, or enter B04.

## Evidence and identity

- Archive `AO-phase35-b03b-observation-20261207T224020Z-3lzrqz9w.zip`,
  SHA256 `30d8e3ef89b1fefa54c73f8f3800cc5c48148be400ccf37676ccbc1b1c5e2a5c`.
  Outer manifest 25/25; nested runtime manifest 88/88, exact membership,
  sizes and hashes checked independently. Four raw observer files retained.
- Launch HEAD `29632fd7a93382f42420e8267a0ded770829ab80` with accumulated
  B03b changes, all five before/after snapshot files byte-identical.
  Build copy records 13/13 source blobs matching expected snapshot.
  Actual DLL bytes and all compiler inputs are not in the archive.
- RW `1.7.5028 rev893`, SDK `10.0.404`, reference pack `10.0.15`, Release.
  Build manifest exit 0, five existing warnings, zero errors, built
  `2026-12-07T22:40:16.0401360Z` (2026-12-08 KST).
  AO MVID `98e2592f-572d-414b-bfb7-1a8d89d123a9`, SHA256
  `5F3889B54E10DFE059D1F5923B25EA20D7884E7F671F4E7FC8DA7FEB827D5DB5`.
  Prepared C save SHA256
  `66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D`.
- Reconstructed both Python inspectors and tests from patches 0008/0010;
  four inspector/test blob identities match the snapshot. Synthetic 7/7 +
  11/11 PASS. Independent `inspect_b03b_observation.py` rerun on the entire
  archive PASS, exactly matches combined and per-arm summaries. Existing
  run/matrix validators passed in launcher logs, not separately rerun here.
  No isolated Player.log in any arm. Previous preflight failure with stale
  build remains NOT RUN, not a runtime failure.

## Matched numerical observations

One cycle, 200 Pa duct and lobe seeds, zero warmup, Profile Off, nominal C,
250 x 250 grid, 57,992 active residual rows. Pressure maxima cover sampled
whole-grid setup/sweep/correction/final boundaries, not all internal stages.
All common baseline metrics match the earlier uninstrumented controls
exactly (excluding run IDs); this is not a bitwise comparison of all fields.

| Solver | Sweeps | Samples | Peak abs Pa | Final abs Pa | Final RMS Pa | Final max residual Pa | Final Q m3/s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Legacy | 24 | 29 | 204.894310 | 26.971424 | 0.011385903 | 0.975521 | 1.502648507 |
| CoupledCoarse | 24 | 29 | 199.999992 | 95.395145 | 0.036076169 | 0.683128 | 1.501023647 |
| Legacy | 23 | 28 | 199.999992 | 28.038526 | 0.303019013 | 2.721685 | 1.509203725 |
| CoupledCoarse | 23 | 28 | 199.999992 | 100.011314 | 0.314661720 | 4.721088 | 1.509380906 |

Initial RMS 1.428232802 and max residual 100.001707482 Pa-equivalent;
peak exact/working Q 15.669493452 m3/s (initial) in all arms. All 12 coarse
corrections occur at 8/16/final. After correction at sweep 8, whole-grid
peak abs pressure L/C = 40.98494/100.03187 Pa (SOR24),
37.67797/100.00472 Pa (Jacobi23). SOR Legacy's peak occurs before that
correction. Residual is represented row residual times Pa/unit, not direct
pressure solution error. Legacy's lower RMS and smaller final max pressure
are observations, not an independent physical truth criterion.

## Choke update and terminal probe

Legacy executed 6 actual calls per arm, CoupledCoarse 0; all four terminal
probes executed and the captured state and pressure/flow restored bitwise.
12 actual + 4 hypothetical updates independently reproduced. All seven
represented/multiplier array change counts zero; relative update, drift,
representation mismatch counts all zero. All terminal hypothetical
residuals equal final residuals. Initial candidate cache reset occurs at
Legacy sweep 4 or CoupledCoarse terminal probe; no stale nonunit reset
exercised. No evidence of a reset defect here, and no proof of its absence.

Additional scan of raw update inputs: ambient 90883.6484375 Pa, h=1,
dt=0.20000000298023224, toPa=12.000000953674316, k=0.4000000059604645,
Cd=0.41999998688697815. Each update has 894 eligible face candidates and
zero sky holes. Minimum downstream/upstream absolute pressure ratio by
arm across its actual/terminal calls: Legacy24 0.9997407172, Coupled24
0.9998239131, Legacy23 0.9995871633, Coupled23 0.9997942655. None of
14,304 evaluated face instances enters the <=0.9 pressure-ratio branch
(upstream >1000 Pa). Thus no-op is expected for this pressure regime;
a candidate cache reset alone is not a numeric coefficient epoch change.

## Next bounded increment (design required, not authorization)

Keep the same C nominal control for eventual candidate no-op verification.
Design a separate fixed-topology passive face-transition experiment that
actually enters the native pressure-ratio branch and has requested flux
above the native cap, with a nonzero velocity contribution so signed RHS
changes can be observed. Near 90.9 kPa ambient, a reservoir-relative
pressure drop of about 9.1 kPa (or rise of about 10.1 kPa) is needed even
for branch entry, before the flux-cap condition. Do not simply raise the
existing nominal pressure limit or change the production choke threshold.
A bounded low-ambient manufactured fixture or detached native invocation
is an option to assess against existing support and envelope constraints;
it is not yet a validated fixture. Separate coefficient-transition and
recovery/reset controls from whole-step transport evidence. Predeclare
fixture identity, independent reference, expected nonunit update and
represented face/RHS changes, rollback checks and separate safety/final
physical limits before running a candidate. Sky/nozzle and topology
changes remain later B scope. No tolerance relaxation based on candidate
outcomes. Independent transport ledger and full candidate sweep proof
are still missing. No automatic commit; source relocation remains after
B03b closure.
