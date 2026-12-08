# B03b — live coefficient transition input screen

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

2026-12-08. Input selection only. No change to C#, Native runner, live
fixture, acceptance gates, source paths or candidate dispatch.

## Reproducible evidence and method

Use `Tests/RuntimeRegression/screen_b03b_live.py` on the accepted v2 bundle
`AO-phase35-b03b-manufactured-20261207T231413Z-yf5siwh3.zip`.
SHA256 `08ef255b2356cc705a47d62cafc57f3b94d955efdc64e8d9e431d37160ce9013`.
Launch HEAD `29632fd7a93382f42420e8267a0ded770829ab80` plus accumulated
changes; AO MVID `df6c10f5-d483-401b-b32e-318007834240`. Save SHA256
`66b7e4f32d1ccbb551b5ee71f099701c84c7a99950fea5e7654b037592af0b5d`.
The existing v2 manufactured inspector is run first, verifying the outer
and inner manifests, source identities/snapshots, nominal raw observer
records, detached reset/recovery and restoration proof. Both independent
replay and saved summaries must agree. Seven new screen unit tests PASS;
existing baseline/observation/manufactured suites 34/34 PASS (41 total).

The screen changes only the ambient input and scales the archived binary32
pressure vector. Base coefficients, recorded velocity and temperature,
pre-update multiplier/cache state, solver settings and topology stay fixed.
Each probe independently starts from its corresponding *nominal* state,
not from the prior counterfactual result. Legacy uses its six actual
choke-call pressure samples plus terminal sample; CoupledCoarse uses the
terminal sample and hypothetical candidate checkpoints after sweeps 4, 8,
12, 16, 20 and penultimate, after scheduled coarse actions. At hypothetical
checkpoints terminal velocity/temperature is reused, not separately
measured at those checkpoints. These are neither coupled pressure solves
nor a new transport trajectory.

Grid: ambient {1500,2000,3000,4000} Pa; pressure multiplier {1,2,4,6,8}.
Reject if any archived sample scaled into that condition has absolute
pressure below 1000 Pa or gauge magnitude above 2000 Pa. These are screen
exclusions, **not new live acceptance or stability bounds**. 18/20 eligible
per arm. Sole condition with nonunit signals in both Legacy schedules and
both hypothetical CoupledCoarse schedules: 2000 Pa, scale 8. Across arms
scaled max gauge magnitude 1639.154663 Pa, min absolute 1199.744995 Pa.

| Arm | First checkpoint | Changed X faces | Minimum multiplier | RHS changed |
|---|---:|---:|---:|---:|
| Legacy SOR24 | 4 | 1 | 0.0445233211 | 0 |
| CoupledCoarse SOR24 (hypothetical) | 4 | 1 | 0.0445233211 | 0 |
| Legacy Jacobi23 | 4 | 3 | 0.0265632980 | 0 |
| CoupledCoarse Jacobi23 (hypothetical) | 4 | 3 | 0.0265632980 | 0 |

Jacobi23 Legacy also signals at 8 (one X face); hypothetical coupled
Jacobi23 signals at 8/12/16/20/22. SOR24 no other nonunit signal. Joint
coefficient/RHS screen is negative in all four arms. A separate extraction
of the selected condition found X-face owner cells 5835, 5842, 5844
((85,23), (92,23), (94,23) on 250-wide map). Fixture origin (71,5): the
faces lie at A/corridor/B interfaces or within the corridor; not the
separate duct room. Do not infer that these indices transfer to a new map.

## Live fixture design, still pending implementation and execution

First proposed pilot is C Default geometry, same historical save, isolated
one cycle, 0 warmup, 2000 Pa ambient, lobe pressure difference 1600 Pa
(A +800, B -800), duct-room seed 1 Pa (not 1600). Exterior/corridor neutral.
This is a **new** request, not a measured or predicted full trajectory. Low
duct-room seed reduces unrelated duct loading while retaining a passive
prepared two-port network; it must be assessed from new native data. The
full-field counterfactual scaled both duct/lobe seeds, and cannot certify
the decoupled pilot. Include normal-ambient same-seed control if needed.
Do not alter the nominal 200 Pa controls or any historical R14 limits.

Audit (remote 29632fd source): `AtmosphereMapComponent.ComputeAmbientSurfacePressure`
(around 84–102) obtains pressure from climate/elevation; `PreparePendingFieldDeltasUnsafe`
(around 2919) writes it each launch. One-shot mutation of engine ambient
would be overwritten. The isolated fixture must explicitly own a bounded
ambient override, activate after save/map/MVID/isolation checks and before
fixture seeding, verify before prepare/solve/transport, and not persist to
ordinary saves, other maps or production settings. `InitializeFixtureAir`
(around 451–485) seeds absolute pressure using the current engine ambient;
ensure consistent pressure reference and positive absolute pressures on the
whole active field, not just fixture lobes. Use existing isolation/paused
replay ownership; reject conflicting probes or unbounded runs.

`DuctNetwork` constructor (406) initializes node absolute pressure to Pstd
and NodeAmount to fixed NodeVolume. `PrepareStep` (468–530) uses grille and
node absolute pressures to form density, losses and caps. `TransferDuctState`
(AtmosphereMapComponent.Ducts.cs 273–306) copies gas/temperature and flows,
not absolute node pressure. Rebuild alone therefore does not create a
consistent low-pressure network. Initialize low-pressure node absolute
pressures and verify zero prior flow/previous-flow history before PrepareStep;
record actual prepared response and pressure/density assumptions. NodeAmount
is a fixed modeled amount/volume in the present advection implementation;
do not blindly scale it as if it were an independent ideal-gas mass ledger.
`FinishDucts` (LocalAtmosphereEngine.Ducts.cs 140–235) consumes recorded flows
and advects scalars. Standard-volume flow and local-volume flow are not
interchangeable at low density. Do not use scaled archived affine flows as a
bound. Verify a separately designed fail-closed pretransport safety guard
and abort evidence before permitting the low-pressure pilot to complete a
cycle. Check all actual sweep/coarse pressure, exact/working/recorded flow,
absolute pressure, represented operator, finite residuals and transport
inputs. Retain aborted runs. A post-run observer alone is not a safety guard.

Order: implement/compile the isolated fixture ownership and safety guards;
measure Legacy and ordinary CoupledCoarse (SOR24/Jacobi23) on the same
request; validate raw records and actual nonunit transitions. If no signal,
record no-op and design a separate bounded forcing, not an unreviewed limit
increase. Independently test nonzero RHS transitions (e.g. separately
controlled provisional velocity), rather than require them from this zero-
velocity signal. Only after matched real baselines and independently
predeclared candidate limits may candidate/fault paths be armed. Keep the
nonunit-reset guard. Candidate, live topology, sky and nonunit packed repack
remain NOT RUN. C remains closed and Legacy default; no automatic commits.
Common source relocation deferred outside Phase 3.5, per user decision.
