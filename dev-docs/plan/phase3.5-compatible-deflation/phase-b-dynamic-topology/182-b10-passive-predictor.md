# B10-0050 · Passive predictor integration

Base 9f6e774, 2026-12-12. Existing generated changes and RuntimeRegression README edits excluded. [181](181-b10-predictor-integration.md) tested the guarded kernel. This increment passes the explicit request through the passive affine layout, compact evaluator and terminal full-flow check. The default remains ExistingMap. An unavailable predictor or conflicting schedule rejects without a fallback.

Release Tests/AffinePortLayout passed with the source-linked predictor. The five-grille control includes duplicate incidence, two components and a closed grille. With and without coarse groups it completed six updates and ten SOR sweeps, recorded nonzero factor and Krylov work, matched independently evaluated full flows exactly and retained the original pressure. A simultaneous staged request rejected. SOR24 controls passed. Release Tests/DynamicGuardedSolve passed 15/15 and test_phase35_b_layout.py passed 11/11.

RW1.7 Release builds used SDK 10.0.404, .NET reference pack 10.0.15 and Krafs 1.7.4995-unstable, isolated output. SHA256 default 1A6E39D722480EC6622B20C4F68948CE667D8651D1A1F4FFA80B5363356D1378 (five warnings), B10PredictorIntegration=true 5A0AC55541AB1F982BB5ED9F291CFD2D7E23EFC913AA3C7E50049093546F9393 (two warnings on incremental build).

No game selection or Native launch. Next wire explicit regression selection through Compressible and PassiveAffine, checking the schedule and actual work before Record. Retain the six callback positions independently of actual sweeps. Verify rollback and accepted transport before claiming live qualification. Runtime and memory remain unmeasured here.
