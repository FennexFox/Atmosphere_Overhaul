# AO simulation model — source-derived technical reference

Status: historical source-derived model reference (Phase 3.5-0, 2026-12-06).
See the [current handoff](../plan/phase3.5-compatible-deflation/01-progress-and-handoff.md)
for implementation and verification status. The
[B10 source-stage record](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/166-b10-selected-source-stage-ledger.md)
documents the selected source-to-RHS and storage observation protocol and its limits.
Pinned reconstructions below remain the reference for the original equations,
not a current implementation status or a replacement physical model. Dated
implementation deltas in these chapters are historical; do not use them as
current run instructions. No general physical or production approval.

## Scope and provenance

- Pre-native-profiler fork ancestor: `8cf4e0a51135a073114ad859d6751949a60caac5`.
  This is a pre-project source reference, not a claim that it is today's upstream HEAD.
- Phase 3 tested source HEAD: `ad440484a65bb01577c8d0015dbc2543251298dd`.
  The Pilot launcher reports this HEAD, MVID `b81c4f02-0a72-4677-80df-414312c1773e`,
  DLL SHA-256 `7EC4A55DAD2A192D2917566B13D8663DF2449243726EA7A50353EA847945F762`.
  The launcher HEAD alone does not attest to uncommitted build inputs.
- Target: RW 1.7; shared `1.6/Source/AtmosphereOverhaul` tree. No independent
  runtime verification of RW 1.6, planetary weather engine or GPU/Burst binary equivalence.
- Original and current source inspected through pinned GitHub revisions, not
  a full local checkout or build. All line links below are pinned.

Use the following labels throughout:
- **Implemented**: source-observed behavior at the specified revision.
- **Derived**: algebraic consequence under explicit assumptions.
- **Intended**: only where documented by upstream; do not infer author intent
  from a plausible physical explanation.
- **Proposed / Open**: future design or unverified property.

## Document map

| Chapter | State |
| --- | --- |
| [01 — State variables and units](01-state-variables.md) | Initial local-engine reference |
| [02 — Pressure operator and coarse correction](02-pressure-operator.md) | Initial frozen-equation derivation |
| [03 — Execution and time integration](03-execution-order.md) | Initial primary-path map |
| [04 — Ground, roof and wall exchange](04-ground-and-wall-energy.md) | Thermal reservoirs, pair exchange, delayed leak ledger |
| [05 — Thermodynamic coupling and conservation](05-thermodynamics.md) | Initial thermal-ledger and scalar-budget analysis |
| [06 — Atmospheric transport](06-atmospheric-transport.md) | Scalar/gas diffusion and budget distinctions |
| [06 — Duct transport and accounting](06-duct-transport.md) | Initial mixing and gas handoff trace |
| [07 — Boundary geometry](07-boundary-geometry.md) | Mask/face/vent geometry and edge rules |
| [08a — Duct network](08-duct-network.md) | Frozen hydraulic model and Schur response |
| [08b — Duct coupling](08-duct-coupling.md) | Unit audit, coarse support and iteration stability |
| [08c — Nozzle and choke](08-nozzle-and-choke.md) | Pressure-side operators |
| [08d — Air movers, jets, shafts and forcing](08-air-movers-and-forcing.md) | Device source/transport timing and reservoir interactions |
| [09 — Temporal integration](09-temporal-integration.md) | Fine operator, time scaling, merge/rebase and ledger limits |
| [10 — Planetary weather and map coupling](10-planetary-weather-and-map-coupling.md) | Selected global equations, frame publication, clocks and ambient boundary |
| [11 — Integrated model audit](11-integrated-model-audit.md) | Consolidated disposition and scoped invariants |
| [12 — Local producers and ledgers](12-local-source-and-ledger-contract.md) | Source family inventory and stage balance conventions |
| [13 — Verification contract](13-verification-contract.md) | Proposed frozen operator and stage-budget capture, reference and gates |
| [Integrated manufactured checks](checks/check_integrated_model.py) | Restricted correction, support and balance counterexamples |
| [Phase 3.5-A design](../plan/phase3.5-compatible-deflation/phase-a-atmospheric-correction/design/01-phase35-a-design.md) | Restricted atmospheric correction and test matrix |
| [Phase 3.5-C/B/D gates](../plan/phase3.5-compatible-deflation/02-regression-matrix.md) | Sequenced follow-up decisions and verification |
| [Independent manufactured checks](checks/check_duct_model.py) | Algebraic tests, not source-linked/runtime tests |
| [Ground and transport manufactured checks](checks/check_ground_transport.py) | Scoped identities and counterexamples; not source-linked tests |
| [Temporal and device manufactured checks](checks/check_temporal_sources.py) | Scoped time/source identities and counterexamples; not source-linked tests |
| [Planetary boundary manufactured checks](checks/check_planetary_boundary.py) | Coordinate, inventory, quantization and reference-shift identities; not GPU tests |
| [Phase 3.5-0 master plan](../plan/phase3-model-analysis/00-master-plan.md) | Historical static closure; [current plan](../plan/phase3.5-compatible-deflation/00-master-plan.md) |

The third increment covers local ground/roof/wall exchange, ordinary scalar
and gas transport, and mask/face/edge geometry. The fourth covers ordinary
air movers, conditioned jets, shafts, representative direct forcing,
temporal-domain equations, time scaling, synchronization and global
local-map subcycling. The fifth increment covers selected planetary state,
hydrostatic equations, acceptance guards, frame publication and local
boundary coupling, and an initial integrated finding disposition.
Sixth increment completes a scoped local producer inventory, audit
disposition, verification specification and restricted A design.
Full planetary physics, shader parity, exhaustive producer/call-site
audits and generated backend parity remain deferred. At that static milestone, Native capture, source-linked checks and live
baseline were NOT RUN. Subsequent A/C/B03b/B04/B05/B06 evidence is recorded in the current
Phase 3.5 plan; no blanket physical conservation claim follows.

## Central distinction

AO's local compressible path is a pressure projection with a storage term,
sequential scalar transport and thermodynamic adjustments. This is an
implementation description, not identification with the conservative
compressible Navier–Stokes equations. The pressure equation, its numerical
solver, and the subsequent state/transport updates are different objects.
Small projected residuals cannot establish physical mass or energy conservation.

The shared code has several preexisting mechanisms intended at the implementation
level to adjust aggregate scalar budgets. They are not a full-domain finite-volume
conservation proof. Establish the actual model invariants before changing them.

## Provenance comparison

A recursive Git-tree blob comparison between the two pinned revisions found
byte-identical `AtmosphereField.cs`, `AtmosphereThermodynamicKernel.cs`,
`AtmosphereTuningManager.cs`, `LocalAtmosphereEngine.Transport.cs`,
`LocalAtmosphereEngine.AirMovers.cs`, `LocalAtmosphereEngine.WallLeak.cs`,
`LocalAtmosphereEngine.Vents.cs`, `LocalAtmosphereEngine.Burst.generated.cs`,
`TemporalPatchDomain.cs` and `AtmosphereColorUtility.cs`.

`LocalAtmosphereEngine.cs`, `Compressible.cs`, `Enclosures.cs`, `Ducts.cs`,
`DuctNetwork.cs`, `PackedSor.cs`, `Nozzles.cs`, `Choke.cs`,
`AtmosphereMapComponent.cs` and `TemporalPatchManager.cs` differ.
The third increment additionally compared Git-tree blobs: `AtmosphereGasManager.cs`,
`MapObstacleMaskBuilder.cs`, `WallLeakBuilder.cs`, `AtmosphereGroundEnergyKernel.cs`,
its generated Burst ground kernel, and `GroundMaterialTable.cs` are also
byte-identical between the pinned revisions.
Fourth-increment blob comparison also confirms identical
`AtmosphereMapComponent.AirMovers.cs`, `AirMoverTransport.cs`, `JetTransport.cs`,
`LocalAtmosphereEngine.Shafts.cs`, `LocalForcing.cs`, `PatchExchangeLedger.cs`,
`TemporalPatchSubstepSchedule.cs` and `TemporalPatchTopology.cs`.
Fifth-increment comparison found 84 selected planetary source/resource blobs
under shared GlobalEngine and the planetary Simulation/Global, RimWorld/Global
C# directories plus GlobalAtmosphereInterface identical (excluding obj/bin).
The listed unchanged files establish identical source bytes, not identical
runtime behavior: their inputs, callers and execution order can differ.
The pressure setup coefficient formulas, thermal expansion formula and
legacy enclosure shift denominator were additionally checked directly in
both revisions. A full semantic diff of every modified file remains open.

Keep this reference independent from experimental implementation plans.
When changing an equation or its ordering, record the revision, old/new
equation, expected invariant, and regression evidence.
