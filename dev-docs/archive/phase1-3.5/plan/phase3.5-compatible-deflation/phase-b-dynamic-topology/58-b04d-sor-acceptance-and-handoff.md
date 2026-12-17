# B04d — bounded SOR24 acceptance and next-agent handoff (0017)

Status: historical 0017 acceptance boundary, 2026-12-08. Bounded SOR24
implementation and the two Native post-setup rollback gates are accepted.
Committed as `e246a39556c9e65e5a386f563c183d36d6962c79`. For the owner-approved scope disposition and
current next action, read [59](59-b04-closure-and-b05-handoff.md) first.
[45](45-b04-handoff.md) is the historical entry contract; [57](57-b04d-native-sor-review-and-joint-basis.md)
records the chronological experiments. All historical evidence and remaining
master/matrix gates remain applicable; no production promotion.

## Retained execution and evidence

- `LocalAtmosphereEngine.B04Affine.cs` is explicit fixture-bound Native
  dispatch; RhsOnly is only the diagnostic carrier. Existing C/B03b and
  Legacy default stay unchanged. Do not generalize the v2 admission by
  removing fixture, mode or ownership checks.
- Preparation generation/lease/receipt: `DuctPreparationIdentity.cs`,
  `LocalAtmosphereEngine.DuctPreparation.cs`; affine ordered port mapping:
  `AffinePortLayout.cs`; dynamic windows: `AffineDynamicSolve.cs`,
  `DynamicGuardedSolve.cs`; bounded response skew and optional coarse trial
  discard: `GuardedPortBlock.cs`. Keep raw Y/F0 for exact evaluation/Record;
  symmetric correction preconditioner only on the bounded affine path.
- Joint basis uses existing restricted A eligibility and disjoint constant
  indicators; no double correction. Existing 24 sweeps, six updates at
  4/8/12/16/20/23, three coarse attempts at 8/16/24. Explicit trial omega
  1.65 (not a general default), pressure cap 2000 Pa, intermediate Q cap 40,
  final Record Q cap 4, unchanged reference and trajectory gates in [57].
- 0015 active R05/R06/R07/R08 40 cycles each, reference 24/24, 3840 frames,
  480 coarse attempts, no energy skips. R08 is the fan-stopped disconnect/
  reconnect control; R05–07 have powered fans. R09 is the earlier 0010a
  v1 Legacy control (40 cycles), not a new 0015/0016 execution. Epoch 1 in
  0015: inter-step topology tested, actual changing in-solve coefficients
  not newly demonstrated. Max normalized residual in R05 .983794 Pa, near
  1 Pa limit; no arbitrary-map qualification. See 57 for exact metrics.
- 0016 added only explicit fault injection/observation to Native source,
  no normal arithmetic change. R06 first-solve AfterUpdate (one update,
  not Recorded) and AfterRecord (six updates, actual Recorded and receipt)
  both aborted as intended with zero completed cycles; owned pressure,
  Record and coefficients restored, fixed inputs unchanged, lease retired,
  no pending B04 handoff or published Record/queue. Both reports checked
  independently with the retained `Tests/RuntimeRegression/check_b04_rollback.py`.
  Native reports assert restoration; they are not full before/after binary
  state dumps or full simulation-step/gas ledger rollback proofs. No isolated
  Player.log in either export. 88/88 outer, 24/24 inner file hashes per arm;
  40/40 submitted source blobs each, 28 staged-source identities reported
  per build. Same DLL SHA256
  `68A2E64FCC828BA1624FBA50109BADCBF858EB63B601EB909FCF1F363B20ABA8`,
  MVID `0c9661aa-0e32-4b6d-85fa-b52c359518c9`. Managed 94/94 plus A's
  40 support and 22 correction assertions; Python 178/178 (144+24+10).
  Build/deploy reported PASS (0 errors, 5 warnings). Exact 0016 launch
  revision `1b68cd63b3cc05604f18223beb977214dd61d4ca` plus reviewed worktree,
  not the final commit hash.

Evidence archives (external; retain for replay):
- SOR: `AO-phase35-b04d-0015-20261208T105121Z-922ffc94.zip`, SHA256 `29673ae17e4ede3d9dc1c3dceb4fd267db024cbb766e057fa76f4150562590ef`.
- AfterUpdate: `AO-phase35-b04d-0016-AfterUpdate-20261208T110424Z-a56656ca.zip`, SHA256 `fbeabd1943aa5f7139e5644aa563e1c6a672a56c55ef5fc8b938cf4c3673cbaf`.
- AfterRecord: `AO-phase35-b04d-0016-AfterRecord-20261208T110615Z-1bc167f1.zip`, SHA256 `0d9da6bda3781c1bdf4b7ce5b92f90b71948b3cfc34eaa7894294c50ad4df66e`.

0015 DLL SHA256 `045996032DAF5F235DD7AF1D8186CF13D24BC741A7FFC287272464040733C27C`,
MVID `297badfc-b1d4-4c63-a547-984dcb31ffbe`. The reference tool is
`Tests/RuntimeRegression/audit_b04d_reference.py` (offline numpy/scipy),
with original candidate archive and `candidate` mode. To replay the normal
run checker after extracting a nested run archive:

```
python -B Tests/RuntimeRegression/inspect_b04_candidate.py <run-root> R05 --joint-a --source-envelope --fixed-omega
```

Substitute the actual R05–R08 arm. To replay an injected rejection after
extracting its nested run archive:

```
python -B Tests/RuntimeRegression/check_b04_rollback.py <run-root> AfterUpdate 0c9661aa-0e32-4b6d-85fa-b52c359518c9 1b68cd63b3cc05604f18223beb977214dd61d4ca 68A2E64FCC828BA1624FBA50109BADCBF858EB63B601EB909FCF1F363B20ABA8
```

Substitute AfterRecord for the other archive. These are historical replay
commands, not authorization to run arbitrary maps. 0017 adds only current
status docs and the existing rollback checker/tests to the repository;
no new Native source change. Commit the exact verified B04d source and
records, excluding generated build outputs and external evidence ZIPs.

## Remaining decisions and obligations at 0017 (historical)

The owner accepted the deferral in 0018; see [59](59-b04-closure-and-b05-handoff.md). The original 0017 position is retained below.

Powered/dynamic WeightedJacobi23 remains HOLD/NOT RUN; 0014 frozen screen
9/24, not a Native result. Existing managed and passive B03b support is
unchanged. Recommended disposition: explicitly defer powered WeightedJacobi23
qualification until after the SOR critical path, keeping it a recorded gap;
owner scope agreement is still required. Do not label B04 closed, start B05,
relax limits, or tune weighted relaxation solely for parity in the meantime.
After agreement, audit the B04 closure and update master/matrix/backlog and
repository-wide docs; account for the actual-epoch and remaining transport
limits. B05 open/sky/nozzle R11/R12, B06 integrated regressions incl. R01–04
and B v3, and D accounting remain pending. Phase 4/5 remain blocked. General
physical validation, gas consumption/ledger conservation, performance and
common-source relocation are not part of this scoped commit. No push or PR.
