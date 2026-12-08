# Phase 3.5-A — 07c/07d runtime numerical regression evidence

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

Date: 2026-12-07. Status: **scoped runtime numerical/evidence gate passed; physical and release gates remain open.**

## Provenance

- Repository base revision: `b1b4d58c70dbb3addf299186f81a97aaf6a399f1`, with 07c + guard-parity + stored-energy-guard edits present (dirty build, not a clean commit identity).
- Assembly MVID: `aaf8620e-db85-4f52-9a05-27bdb816a099`.
- Assembly SHA256: `F779982D37C4BD9A61D0516CAE01AAB4095669C38AE997E588544BDDF8FE9192`.
- Game: 1.7.5028 rev893. Candidate and control launch requests match pairwise except `multiAggregate` (true vs absent); both have atmospheric correction enabled. R09 dispatch is Legacy despite the requested coupled mode. Three different prepared fixture saves are expected; each pair matches its own base hash.
- Revalidated against the supplied source snapshot with the stored-energy-guard patch applied. `inspect_run.py` 38/38 exit 0; `inspect_matrix_trace.py` 34/34 exit 0 (two R09 and two long windows intentionally lack full trace). Verified 872/872 manifest-listed file hashes and sizes, with no extra ZIP members other than manifest. All 38 manifests completed with target reached. Export validatorStatus is not_recorded; this report is an offline revalidation, not a launcher exit ledger.
- Python suites rerun: RuntimeRegression 298/298, CoupledPressure 11/11. C# source-linked test execution was not available in the audit environment; verify local 9/9 CoupledPressure groups including StoredEnergyFallback, and 11/11 RuntimeRegression groups before finalizing commits.

Archive hashes (SHA256):
- `AO-0007c-short-candidate.zip`: `e895ecea2a12e2cc3301c53ccd603136deb0b33a474469532310a8ee20016b0d`
- `AO-0007c-long-and-control.zip`: `b3afbc8a8fc3164c3fde5170a160d7cca2c28202ee6bbd5d876de9d1eeebdf6d`
- `AO-0007c-paired-comparison.csv`: `f91e7c5192f51e43dfc5b6966f40df0574acda7f416751a23ed834d0b7f959fe`

## Results

- 18 short cases per variant, 40 cycles each; one C Default 500-cycle case per variant. Total 2,440 measured cycles.
- Candidate short: 2,040 coarse correction records in 17 full traces; 1,559 accepted, one rejected (C-R11Sky, unchanged state, negligible projected residual), 480 expected skipped (R11Open/R12). R09 is separately validated as inactive dispatch. 180 refined corrections; one 35-cell uniform-storage fallback (A-Jacobi23). Maximum accepted raw projected residual 3.6604662e-6; maximum component projected residual 2.7974795e-7, within 1e-6; independent storage-roundoff gate passed. All audited accepted energy changes nonpositive. Prior A-Jacobi23 rounded-energy ascent (solve 30 sweep 8) remains a recorded failure of the pre-guard build, not a pass. New runtime uniform fallback is not necessarily the identical iteration.
- Long C Default: both 500/500, 1,500 accepted coarse corrections, zero rejections/errors, max accepted projected residual 1.0436183195405846e-8, strict 1e-6 gate (no exception), min relaxation 1, 51 retained samples, zero sampled recorded flow/pressure gap. Candidate atmospheric corrections are separately 2,997 accepted region operations and 3 energy-increase rejections; control 3,000 accepted and zero rejected. These are not coarse correction rejections. Long evidence is sampled and unrefined; no full-cell exact energy proof or long refined support claimed.

## Paired trajectory comparison (descriptive, not a physical acceptance gate)

Pairs are aligned by measurement cycle and fixture region/port, including cycle zero. All corresponding region cell counts and port identities match. Game ticks differ, so these are not matched elapsed-time/source-history experiments. Maximum absolute differences below are calculated over exported rows, not cellwise pressure fields. Temperature column combines min/max temperature summaries; wind is regional maximum; Q is recorded standard-volume flow. No new physical threshold is retroactively imposed.

| Case | max tick difference | max mean gauge difference (Pa) | max temperature-extrema difference (C) | max regional peak-wind difference (m/s) | max flow difference (m3/s) |
|---|---:|---:|---:|---:|---:|
| A-SOR24 | 31 | 0.801007 | 0.0727367 | 0.000833946 | 0.0535071 |
| A-Jacobi23 | 13 | 0.620474 | 0.0466633 | 0.010608 | 0.0269084 |
| B-Default | 37 | 20.5812 | 0.125599 | 0.00295236 | 0.11332 |
| B-OriginalVent | 49 | 23.3414 | 0.166414 | 0.339575 | 0.145902 |
| B-GeneralVent | 20 | 34.993 | 0.0912571 | 0.341829 | 0.126553 |
| B-Door | 27 | 14.6498 | 0.120316 | 0.00555315 | 0.134308 |
| B-GrilleInside | 16 | 7.36772 | 0.0914173 | 0.00187529 | 0.103357 |
| B-GrilleOutside | 13 | 6.84492 | 0.0705967 | 0.00162996 | 0.0969975 |
| B-Duct | 22 | 13.8913 | 0.0978508 | 0.0037248 | 0.115049 |
| B-VentDoor | 46 | 102.625 | 0.236507 | 0.744042 | 0.276915 |
| C-Default | 2 | 0.0232719 | 8.01086e-05 | 1.65232e-05 | 0.000209991 |
| C-R09 | 7 | 3.36229 | 0.0317822 | 0.000787084 | 0 |
| C-R10 | 19 | 4.99255 | 0.089941 | 0.00190996 | 0.0618298 |
| C-R11Sky | 20 | 5.40819 | 0.0898552 | 0.00183833 | 0.0569663 |
| C-R11Open | 45 | 11.64 | 0.158384 | 0.00425244 | 0.00395365 |
| C-R12Inlet | 38 | 10.7127 | 0.147551 | 0.0036139 | 0.00442102 |
| C-R12Outlet | 9 | 1.66798 | 0.0451412 | 0.00159941 | 0.00255213 |
| C-R12Zero | 22 | 5.16145 | 0.0845985 | 0.00185078 | 0.00342826 |
| C-Long | 50 | 14.1519 | 0.192663 | 0.00180558 | 0.0628923 |

Full paired CSV includes run IDs, RMS differences, peak magnitudes and coarse diagnostics. Largest mean pressure difference is B-VentDoor (102.63 Pa), which also has the largest regional max-wind difference (0.74404 m/s). B-OriginalVent and B-GeneralVent show higher peak regional wind with the candidate, while B-VentDoor shows lower peak regional wind. Do not interpret these as isolated algorithm effects given the tick mismatch (including inactive R09).

## B-OriginalVent conditional reference (separate frozen per-run systems)

The original independent detailed B validator passed for both variants: 40 conditional SPD systems, 440 stages. At cycle 11 (first open cycle), pressure RMS error against each run's own conditional direct reference: candidate 0.0001617819238477994 Pa vs control 26.573772407482995 Pa. At cycle 12: 0.023624165798820422 vs 3.21970232925221 Pa. Maximum observed open-vent speed in detailed trace: 3.064225435256958 vs 5.794203281402588 m/s. This is different from the region-only peak wind metric above. Strong evidence of reduced conditional linear-solve error in the tested transition; not identical frozen operators across variants, and not proof of physical flow correctness.

## Disposition and follow-up

- 07c expanded regression and 07d stored-energy guard scoped runtime verification passed. Preserve as separate implementation commits; retain this report and paired CSV as evidence. No production default change. The original pre-guard failure must remain visible.
- Remaining Phase 3.5-A Legacy accumulated-roundoff comparison is OPEN. Control here is CoupledCoarse + atmospheric correction without multiAggregate, not the Legacy frozen reference comparison. Final-store envelope alone is not a propagation bound. Existing `compare_atmospheric_roundoff.py` requires clean builds, identical frozen initial operator and explicit Legacy/candidate dispatch. Do not reuse dirty runtime evidence as that gate.
- Investigate B-VentDoor and other trajectory differences with matched elapsed ticks/source histories in Phase 3.5-B/D; no physical regression/accuracy sign-off from these runs. Long refined and generalized production eligibility are not established.
- Separate expensive diagnostic capture and numerical operations before E4 profiling; do not infer solver speed from wall-clock regression timing. R14-C stiffness, C/B/D gates and Phase 4 compatibility/release review remain open. No escalation or production enablement.
