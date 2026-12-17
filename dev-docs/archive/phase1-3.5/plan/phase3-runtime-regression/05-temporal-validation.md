# R13 — controlled temporal compatibility results

> Historical phase record. Preserve its actual results, FAIL/NOT RUN entries and original procedure. For current disposition and next work, see the [Phase 3.5 handoff](../phase3.5-compatible-deflation/01-progress-and-handoff.md).

Date: 2026-12-06. Gate: **PASS, bounded compatibility only**.
No numerical algorithm change or general temporal physical validity is claimed.

## Reproduction and provenance

Prepared C v1, R09 (closed grilles) and R10 (open grilles), Legacy and
CoupledCoarse, with and without `-TemporalProbe`. See
[procedure](05-temporal-compatibility.md). All numerical runs used Profile Off,
zero warmup, six-tick configured primary interval and 24 primary sweeps.
The probe manufactures detection at the interior port, not a physical
pressure/heat/momentum source.

- Source HEAD: `2057f772acd41f9d12494423ed7deed292443edd` plus the staged
  Commit 05 changes. Source HEAD alone does not identify the tested binary.
- AO assembly MVID: `b81c4f02-0a72-4677-80df-414312c1773e`.
- Prepared save SHA-256:
  `66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D`.
- Evidence archives: `ao-regression-All-20261206-161405-616.zip`
  (eight 10-cycle runs, 176 original files);
  `ao-regression-All-20261206-161953-569.zip` (four 40-cycle runs, 90 original
  files). The latter's manifest hashes and sizes were independently checked.
  Archives are external evidence, not claimed to be committed here.
- Manifest records `validatorStatus: not_recorded`; the following verdict is
  based on independent review of the raw artifacts, not captured launcher
  exit codes. Local C# and Python unit test output is not part of the archives.

## Initial matrix

All eight combinations completed 10/10 cycles (80 primary cycles total).
R09 tested inactive duct dispatch; R10 tested active duct dispatch. Legacy
and inactive CoupledCoarse used the legacy path. Active CoupledCoarse
completed 60 corrections across the two R10 runs. The four probes showed
actual temporal core overlap at the designated interior grille.

## Final active-duct matrix

All runs R10, 40/40 measured primary solves; all 24 sweeps. Every matrix
trace had 120 correction records (sweeps 8, 16, 24) and zero trace errors.
Both CoupledCoarse runs accepted all 120 corrections each, with no skip,
reject or error. Final exact/recorded flow gaps were zero in CoupledCoarse.

| Mode | Probe | Run ID | Dispatch |
| --- | --- | --- | --- |
| Legacy | Off | `20261206_161636_341_8cd2f9c881d34af8bd6df47763c59239` | PackedSor |
| Legacy | On | `20261206_161724_586_0a3fe9128c8347b192aac4ab88bfdd85` | PackedSor |
| CoupledCoarse | Off | `20261206_161815_493_ea61bd92742a4ba89907dc6b0b728bb7` | CoupledCoarseSor |
| CoupledCoarse | On | `20261206_161906_530_31ea4a8dc0e5477eb989b114c7334b48` | CoupledCoarseSor |

| Metric | Legacy Off | Legacy On | Coupled Off | Coupled On |
| --- | ---: | ---: | ---: | ---: |
| Peak recorded absolute port flow (standard m3/s) | 1.502649 | 1.547376 | 1.501024 | 1.545701 |
| Final absolute port flow (standard m3/s) | 0.074511 | 0.027529 | 0.073053 | 0.027729 |
| Duct room final mean gauge pressure (Pa) | 0.521961 | 0.846752 | 0.455765 | 0.811603 |
| Peak absolute fixture gauge pressure (Pa) | 244.999 | 258.024 | 200.000 | 200.000 |
| Peak fixture region wind (m/s) | 0.576699 | 0.576699 | 6.935770 | 6.935770 |
| Minimum fixture region temperature (C) | 19.8911 | 19.7835 | 19.8766 | 20.0711 |
| Maximum accepted projected residual L2 | N/A | N/A | 1.04362e-8 | 3.08096e-9 |
| Nonducted A+B+corridor dry mass proxy change (kg) | +0.036477 | +0.039937 | +2.815091 | +2.759265 |
| Main-thread measurement end tick | 272 | 314 | 291 | 272 |

The maximum port flow rises approximately 3% with the probe in both modes;
the measured peak fixture wind does not increase in either mode. No new
runaway response attributable to CoupledCoarse was observed in these windows.
The previously identified nonducted-region difference remains present;
the mass proxy is not a conservation measurement.

## Temporal observation

| Metric | Legacy On | Coupled On |
| --- | ---: | ---: |
| Events | 387 | 369 |
| Active cells | 210 | 210 |
| Fine steps | 109 | 91 |
| Fine interval histogram (1/2/3 ticks) | 7/7/95 | 3/3/85 |
| Fine elapsed ticks | 306 | 264 |
| Fine publication events | 78 | 78 |
| Detection / merge / global projection / rebase / synchronization | 40 each | 40 each |
| Last physical synchronization tick | 312 | 270 |
| Maximum sampled patch wind (m/s) | 2.90333 | 2.92048 |
| Minimum sampled patch temperature (C) | 4.07996 | 4.07996 |

All 756 events were retained, sequential, with zero reported capture errors,
drops or nonfinite sampled state. Every event observed active geometry
`43718c0789bc42d1`, target region 3 (core), target cell 2578 on a 250x250
map, and no global fallback. Fine intervals tile the time from initial
domain tick 6 to the last synchronization. Detection may precede the
domain's advance to its target tick; merge, projection, rebase and
synchronization ticks matched the actual domain clock. The global stage
sequence was complete and ordered in every cycle. Patch wind/temperature
extrema refer to the entire sampled patch including outside fixture regions.
Raw patch pressure is not a Pa quantity.

## Limits and next steps

- Equal measured primary cycles are not equal elapsed physical time; do
  not use the differing fine-step counts as evidence of speedup, or infer
  exact physical equivalence from endpoint differences.
- Manufactured persistent core overlap only. Natural detection, retirement,
  topology expansion, port boundary crossings and global subcycling remain
  unverified. The observation schema supports later extension, not a claim
  that these paths have been validated.
- Published snapshots are sampled; no full intra-iteration residual,
  boundary flux or mass/energy inventory is established.
- Preserve the R10/R11 excluded/nonducted findings and R14-C failure for
  Phase 3.5. No escalation of the stiff-port probe is authorized by this PASS.
- Next: matched repeated performance windows with numerical/observation
  diagnostics off, then consolidated Phase 3 scenario report. Before future
  temporal refactoring, capture stronger pre-change reference evidence.
- Build-generated tracked `obj/` files and untracked cache artifacts are
  not part of Commit 05; stage only intended source/tests/docs.
