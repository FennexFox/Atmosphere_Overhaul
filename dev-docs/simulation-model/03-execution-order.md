# Primary execution order and time integration

> B10 development delta: ordinary local/patch/gas collection retains unconsumed handles and quarantines settled failure rather than retrying partial work. Local success owns duct queue drain; save-entry rejection is not full save cancellation or recovery. The execution-order equations below remain a historical pinned model. See [137](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/137-b10-execution-boundary-checkpoint.md).

> Historical implementation delta (2026-12-08, B04 closure): B03b and B04 are bounded measurement paths after pressure setup, before gradient/transport. B04 acquires the current preparation lease, performs six updates and guarded windows, records exact final flow, then consumes the matching receipt at Finish. AfterUpdate/AfterRecord rejection restores the post-setup mutation set, not the whole step. Main-thread gas consumption remains a separate gate. See [B04 closure / B05 entry](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md) and [current gates](../plan/phase3.5-compatible-deflation/02-regression-matrix.md).

**Implemented**, initial map for ordinary compressible primary simulation.
Source revision `ad440484a65bb01577c8d0015dbc2543251298dd`.

## Step ordering

The map scheduler prepares sources and connectivity, then starts a task.
A completed global cycle is not a game tick. A task may run across nominal
launch boundaries; observed game-tick intervals can differ from configured
intervals. Distinguish launch tick, synchronized game tick and numerical dt.

Ordinary primary path (simplified; source-dependent branches retained):

```text
prepare sources / temporal detection and catch-up / prepare air movers
  worker under engineLock:
    ApplyGroundEnergy; LocalForcing.BeforeStep
    ExcludeOwnedSources
    ApplyTemperatureDeltas; ApplyMoistureDeltas; ApplyDivergenceDeltas
    AdvanceProvisional
      UpdatePressureMode
      DiffuseVelocity; AdvectVelocity; ApplyCoriolis
      optional explosion-residue diffusion/damping
      BeginScalarConservation
      LimitScalarTraceToWalls
      AdvectScalar(Temperature, Moisture, Mist); AdvectOxygen
      RestoreWindAfterScalarTransport
      EndScalarConservation
      DiffuseScalar(Temperature, Moisture); DiffuseOxygen
      BeginPhaseChangeCapture
      UpdateHumidityAndThermodynamics; ClampThermodynamicFields
      EndPhaseChangeCapture
    [if temporal domain active: MergeBeforeGlobalProjection]
    ApplyAirMovers; shaft sources; ApplyJetTransport
    [isolated fixture nozzle only where opted in]
    PrepareDuctStep
    ProjectAndFinalize
      refresh sealed rooms; pressure oddity sources
      thermal expansion + pending wall leakage sources
      Project: pressure solve, velocity gradient, wall-normal cancellation
      StoreCompressiblePressure (including adiabatic adjustment); EndChoke
      DampVelocity; boundary sponge; EnforceBoundaries
      ApplyThermodynamicPressureBaseline
      explosion-residue velocity effect; EnforceBoundaries
      wind/vent limits; choked jets; pressure oddity realization
    ApplyWallLeakage(elapsedTicks)
    CompleteJetTransport; CompleteDuctStep
    explosion/target-wind sources; LocalForcing.AfterSolve; shafts
    temporal rebase; engine snapshot publish; temporal after-publish
  main-thread completion:
    optional refreshed mask/region holds
    notify gas snapshot; complete air-mover gas transfers; CompleteDuctsMainThread
    temporal gas snapshot/advance; completion count
```

This is an ordered composition, not a proof of a particular splitting
accuracy order. Some postprocessing changes fields after the pressure
equation has been solved. The published and synchronized states may differ
because main-thread holds/topology operations and gas work occur later.

Source:
[map worker](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L2340-L2435),
[main-thread completion](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.cs#L2491-L2538),
[provisional/finalize](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L206-L271),
[snapshot](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.cs#L497-L508).

## Time scaling

`AtmosphereTuningManager.ScaleForInterval` clones base settings and scales
TimeStep by the ratio of requested interval to source interval, with floors.
It scales the pressure iteration budget; SOR has a special budget rule
(1.5 times base iterations at ratio <= 0.45, otherwise base iterations).
It also forces `EnableTemporalPatches = 0` when compressible pressure is enabled.

The R13 isolated probe deliberately overrides the latter behavior for
compatibility testing. A passing R13 probe is not evidence that ordinary
compressible gameplay enables temporal patches.

Source:
[scaled settings](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/AtmosphereTuningManager.cs#L297-L313);
[R13 compatibility procedure](../plan/phase3-runtime-regression/05-temporal-compatibility.md).

The numerical TimeStep is a model parameter; its equality with SI seconds
or actual game elapsed time has not been demonstrated. Several stages receive
actual elapsed ticks while others receive scaled settings. Audit every
conversion and source accumulator before asserting global time conservation.

## Observation contract implications

Use existing [simulation-validation](../simulation-validation/README.md)
framework rather than building a second logging architecture. In a future
instrumentation increment, identify the following state transitions separately:

| Boundary | Purpose |
| --- | --- |
| pre-provisional / post-scalar correction | verify scoped scalar budgets |
| immediately before pressure solve | capture frozen coefficients and source ledger |
| post-solve / pre-storage | algebraic residual and signed source balance |
| post-store / post-adiabatic | thermal/pressure update effect |
| post-transport / synchronized | actual transport and boundary contributions |

Record stage, field representation, simulated interval, stable cell support,
and measurement units. Keep numerical diagnostics off for timing baselines.
No new instrumentation is implemented in this document increment.

See chapters 04, 06, 08d, 09, 10 and 12 for subsequent static analysis
of these paths. Detailed stage-resolved runtime budgets, exhaustive
producer call sites, gas-task timing and dt versus actual elapsed-time
verification remain open; chapter 13 specifies the first captures.
