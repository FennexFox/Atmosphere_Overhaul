# B10-0100 — Coupled interior and exterior sweeps

**Delegated decision under [0099](../03-decisions-and-backlog.md#owner-decisions).
Reject unconditional nearest rounding.** The first coupled solve passed all
23 passive and high-seed replays. Nine of 24 powered starts hit the strict
stored-energy guard. Zero launches. Keep Immediate as the integration reference.

## Method and scope

Base `c3f2b51` plus this change on feat/phase35-production-admission.
Same dirty exclusions as [229](229-b10-vent-repair.md). Shared code extracts
the existing row and condition checks for reuse. The new solver is test-only.

- A preliminary double sparse solve on ports and rows below 1% relative
  grounding after each four sweeps missed both vent starts. The excluded
  opening at 1.478% had peak scaled residuals 1.902 and 1.146 Pa. Stop.
- Use **all** active zero-beta interior rows and all distinct port cells,
  regardless of coarse eligibility. Smooth the complement red then black.
  At each of 24 sweeps solve the local residual with the represented diagonal,
  sparse grid LDLᵀ, and the port Schur complement. Both support and cadence
  changed. Retain raw Y/F0 in residual and exact flow. Check actual binary32
  stores by interval energy for symmetry or raw local residual for skew.
  Validate existing coarse groups where supplied. This changes the iteration.
  It does not reproduce the old constant shifts.
- Bound symbolic fill before numeric allocation at 1,048,576 lower entries
  and 16 million numeric updates. A fully selected 250² grid exceeds this
  budget. No eligibility reduction is approved. Resource coverage remains open.

## Same-start results

Run Release `Tests/B10NoCoarseSchedule` with `--interior-checks` for the
dense one-step reference, duplicate ports, fixed rows, stale leases and
resource rejection. Run `Tests/RuntimeRegression/audit_b10_interior.py`
on the isolated-regression root, then with `--powered`. Check pinned receipts,
independent sparse references, actual flow, working and terminal bounds,
and applicable regional and projected limits. Managed DLL SHA256
`4947317CD20535B3E75B5E2D916103DE4C1A7E0967B8569ABDF67B767544F397`.

| Inputs | Passed | Peak error Pa | Peak scaled residual Pa | Peak error Q | Median ms / allocated B |
| --- | ---: | ---: | ---: | ---: | ---: |
| Vent 12, open passive 6, late restart, nominal, R01 3 | 23/23 | .002505 | .000483 | .00001159 | 18.41 / 1,583,544 |
| R05–08 six each | 15/24 | .000382 | .000178 | .00000123 | 17.55 / 1,583,184 |

Completed results only. One warmup and median of three per input on .NET 10,
one factor per frozen solve. First cohort peak 7,914 factor entries and
69,585 updates. [171](171-b10-general-convergence.md) distinguishes actual
starts from the 0037 terminal restart and nominal 0025 illustration with
omega 1.65. R01 WorkingOnly rejected each raw seed. A detached first local
correction before smoothing gave 58.91/164.66/539.73 Pa and 4.63/12.36/29.88 Q
for 600/1600/4000 Pa. This establishes no startup authority.

All powered archive controls passed. Positive upper bounds from 3.93e−13
to 7.16e−12 at sweeps 9–22 reject R05 solves 10/40, R06 10/11/30/31,
R07 10/31 and R08 31. No ascent accepted or port-floor permission extended.

## Changed operator

Run `audit_b10_changed_epoch.py <0009.zip> <reference.json> --interior-epoch
<epoch.json> --engine <AtmosphereOverhaul.dll> <game-root>`. The original changed-epoch
and Immediate feedback controls passed. Seven windows, six updates and 24
sweeps per arm. The installed e264ffd… Choke law agreed with feedback at
the candidate's pressures. No game callback.

| Arm | Epochs | Final RMS / max Pa, unscaled residual | Discarded Choke change | Window sum ms |
| --- | ---: | ---: | ---: | ---: |
| Forced historical rows | 7 | .00000741 / .000144 | **FAIL .273207 > .02** | 80.16 |
| Cold feedback | 1 | .00000636 / .0000345 | 0 | 76.79 |
| Post-Choke feedback | 7 | .00000396 / .000135 | .002367 | 81.01 |

The forced arm mixes two histories. Cold gives no changed-operator credit.
The resumed arm rejected all six stale and unobserved changes each. Coverage
of all 495 group rows does not verify the original shift witness. Single
runs rebuilt all seven factors and allocated 18,581,840 B per arm. Outer
epoch observation, Choke, transport and synchronization are excluded.
Neither timing series establishes gameplay feasibility.

Next test a bounded energy-aware store on the same powered inputs. Retain
the strict acceptance guard, reject unverified stores and stop if any
failure persists. No change to production, thresholds or support.
