# B03b closure report — 2026-12-08 (0043)

> Historical B03b closure snapshot. For subsequent B04 disposition and current next work see [59](59-b04-closure-and-b05-handoff.md).

**Disposition: CLOSED within the bounded B03b verification contract.** This
accepts the measured candidate and cleanup, not the original whole B gate,
production deployment, a physical-model correction, or Phase 4 entry. Commit
reviewed 0042 cleanup and these documents before beginning B04. Legacy remains
the default; C and E4 remain closed. B04–B06 and D are NOT RUN.

## Goal and outcome

The [B03a schedule](04-b03a-windowed-epoch-schedule.md) and
[0022 gate](22-b03b-candidate-projection-gate.md) required a real Native
fixed-topology solve with coherent represented coefficients, implicit port
block, eligible coarse projection, exact epoch/terminal flow identity, scoped
rollback, limited actual transport and a nominal no-op control. The low-pressure
fixture is a stimulus for the existing choke path, not a new environmental
feature. All these gates are satisfied for SOR24 and explicit WeightedJacobi23.
The original unit-weight Jacobi23 passes structural checks but remains HOLD
on numerical quality. The final [technical summary](44-b03b-technical-summary.md)
and [handoff](45-b04-handoff.md) supersede experimental next-action text.

| Gate | Accepted evidence | Limits |
| --- | --- | --- |
| Native operator and epoch | [24](24-b03b-native-candidate-verification.md), [32](32-b03b-weighted-jacobi-verification.md) | Six actual X updates; fixed passive two-port topology, F0 zero; epoch 7. |
| Terminal/Record | same binary proofs; actual evaluated/recorded flow agrees | Restored diagnostic probe; not nonlinear convergence proof. |
| Numerical quality | SOR24 and Weighted23, coarse OFF/ON PASS | Unit Jacobi23 HOLD; no threshold or sweep-budget change. |
| Native rollback | [26](26-b03b-native-rollback-verification.md), [34](34-b03b-weighted-jacobi-rollback-verification.md), [42](42-b03b-regression-isolation.md) | Each method 3/3 coarse-ON; after setup, not whole step; 37 array slots/11 scalars with reference and bitwise checks. |
| Actual transport | [29](29-b03b-native-transport-verification.md), [36](36-b03b-weighted-jacobi-transport-verification.md) | Four arms, one cycle each; passive single mixing key. |
| Nominal no-op | [39](39-b03b-nominal-no-op-verification.md) | Both coarse-ON: six no-op updates, epoch 1, terminal zero, fixed reference bitwise. |
| Cleanup | [42](42-b03b-regression-isolation.md) and evidence below | 0041 six arms and 0042 six arms; previous reports unchanged excluding run IDs. |

## Final post-cleanup evidence

Pre-cleanup code/evidence checkpoint `b5d346c7fcc18dfc6fb76513a9f3e79d6496e252`.
0041 split candidate evidence handling (accepted and committed). Final
0042 launch HEAD `3d4697b1984377d0611f53eee74175b263793015` on
`feat/phase35-a-atmospheric-correction`, with uncommitted reviewed 0042 changes.
This is NOT the final cleanup or closure commit hash. All three archives have
identical before/after source snapshots, source-diff digests and untracked
inventory; same 50/50 expected source and 23/23 staged build-source blobs.
Build reports RW 1.7.5028 rev893, Release, SDK 10.0.404, ref pack 10.0.15,
exit 0, errors 0, five existing warnings. AO DLL SHA-256
`46c7ecdc29fc49c5ebf95dbbc486710f1ef24186ebe902f6103cdfbf6661aebf`,
MVID `2ca86445-9497-4813-8d48-5ef59758e1ec`.
Prepared C save SHA-256
`66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`.

| Archive filename | SHA-256 | Outer / inner manifest | Result |
| --- | --- | --- | --- |
| `AO-phase35-b03b-candidate-transport-20261208T034532Z-subs_m2k.zip` | `4feacad5dd466a14083f3007e848a6b69cde99abdee1cc9d3cff6a983a07ee88` | 22 / 93 | 3/3 |
| `AO-phase35-b03b-weighted-jacobi-transport-20261208T034856Z-you61hf5.zip` | `5c25002763c3df97f36a10cbec895fc5b727bdbcbe72d10eb98d1a8550c54759` | 18 / 31 | 1/1 |
| `AO-phase35-b03b-nominal-no-op-20261208T035019Z-f2sd3sh6.zip` | `b6d92a3638c516dce108cd365d897be69359a115162ab3f4bf663a541881c78b` | 20 / 54 | 2/2 |

Independent `inspect_export` (transport) and `inspect_candidate_export`
reproduce the submitted JSON exactly. Comparison against 0029/0036/0039
reports matches every field except run ID. 60/60 outer and 178/178 nested
members pass hash/size checks. Re-ran ten B03b Python modules on the exported
source after exact 0042 patch: 144/144 PASS. Prior 0041 independently reviewed
weighted faults remain applicable because 0042 did not alter transaction or
rollback implementation. No second manufactured or fault campaign is claimed.
Original DLL/save bytes, managed stdout and whole independent C# rebuild are
not available in the review bundle. Build/runtime identity declarations are
consistent with actual collected evidence; no RW16 Native acceptance.

## Quantitative result (unchanged by cleanup)

Low-pressure fixture coarse ON, RMS/max unscaled Pa-equivalent residual and
restored terminal probe relative change:

| Method | RMS | Max | Drift | Screen |
| --- | ---: | ---: | ---: | --- |
| SOR24 | 0.053475780 | 3.149381 | 0.000938401 | PASS |
| Unit Jacobi23 | 0.737979179 | 68.127295 | 0.219184205 | HOLD |
| WeightedJacobi23 | 0.062062444 | 6.182291 | 0.050766673 | PASS |

Frozen 0022 ceilings: SOR (0.30, 5.5, 0.02), Jacobi (0.95, 38, 0.10).
Both coarse OFF variants have the same quality disposition. No live RHS,
Z or sky-beta changes in the accepted dynamic candidate. The nominal
controls (ambient 90883.6484375 Pa) yield epoch 1 and RMS/max respectively
0.036048469/0.683128096 (SOR) and 0.018488174/0.998541708 (Weighted).

| One-cycle arm | Final peak wind m/s | Final A-B mean difference Pa | Standard grille Q magnitude m3/s |
| --- | ---: | ---: | ---: |
| Legacy24 | 81.165237 | 1069.882773 | 0.007594085 |
| CoupledCoarse24 | 21.279882 | 1480.128098 | 0.007585960 |
| Dynamic SOR24 ON | 82.562263 | 1539.720638 | 0.007585167 |
| Weighted23 ON | 83.874352 | 1595.181397 | 0.007227594 |

Initial difference 1600 Pa. Legacy, SOR and Weighted exceed the historical
50 m/s regional guard; retain this disclosure. The previously frozen 120
m/s configured cap is met. Maximum exchange fraction below 1.54%; all pending
gas consumed, independent Advect errors <= 7.11e-15. No gas concentration
fields in the weighted test. These are transport-compatibility results, not
proof of physical accuracy, pressure decay quality or species conservation.
The extremely slow weighted pressure relaxation is an explicit unresolved
physical observation for later scoped accounting/trajectory work.

## Defects and decisions retained

- Stale choke stamp reset left nonunit represented faces and signed RHS
  inconsistent; [manufactured evidence](13-b03b-detached-nonunit-verification.md)
  and [0014 reconciliation](14-b03b-reset-reconciliation.md) retained.
- Save pressure codec zero round-trip contaminated the low-pressure seed;
  [0019 fixture-only normalization](19-b03b-live-background-pressure.md),
  not a production codec change. Initial rejected flow remains historical FAIL.
- 0027 transport completed but existing fixture regional guard aborted its
  report; [0028 reconciliation](28-b03b-transport-region-guard.md) retained
  the previously frozen envelope and explicitly reports the old guard exceedance.
- Unit Jacobi high-frequency corridor error; [0030 screen](30-b03b-jacobi-smoothing-screen.md)
  supported weighting over moving terminal update. Native 2/3 result verified.
- 0037 nominal ambient refresh returned the old low-pressure constant;
  0038 fixed shared expected ambient selector; [0039](39-b03b-nominal-no-op-verification.md)
  records two rejected pre-prepare attempts and accepted retry.
- 0041/0042 separate evidence, remove the one-shot Native override and isolate
  reusable regression partials. Historical offline evidence readers retained.

## Not established / next boundary

No live topology change, general affine F0, multiple networks/duplicate
ports in Native, open/sky/nozzle or temporal extension, longer pressure decay,
full source/energy/species budget, universal optimum smoother, performance
parity, arbitrary save safety, production solver selection or whole-step
rollback. Detached/source-linked manufactured RHS/sky evidence does not close
live coverage. A bounded PASS cannot replace generalized R01 or B04–B06/D.
Continue only from the [standalone handoff](45-b04-handoff.md) after commits.
