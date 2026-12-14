# Duct transport and accounting boundaries

> B10 development delta: ordinary scheduled gas collection suppresses indirect duct drain; successful local collection consumes its pending duct queue before completion. Two isolated ordinary faults and 40 nominal collections verify that boundary, not all overlaps or full species/energy accounting. No transport-law or cap change. See [137](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/137-b10-execution-boundary-checkpoint.md).

> B09-0020/0026 update: [110](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/110-b09-high-pressure-checkpoint.md) records 1600 Pa and 4000 Pa nonzero tracer bridge-law checks, including 4000 Pa 40-cycle decay. First-cycle external thermal content underdelivery is retained; not full mass/energy conservation. Existing transport laws unchanged; no physical approval.

> Historical B09-0017 audit: [106 — high-flow transport](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/106-b09-high-flow-transport-audit.md). 600/1600 Pa bounded Record/queue evidence; 1600 Pa SelectedV1 thermal readback but zero gas writes. 4000 Pa detached numerical witness only. Existing junction mixing, local tracer withdrawal and scalar spread have distinct accounting boundaries; no physical approval or transport-law change.

> Historical implementation delta (2026-12-08, B04 closure): B03b passive one-cycle transport and B04 SOR24 160 active Record/Finish queue handoffs are verified in their separate bounded scopes. R08 rebuild is fan-stopped. This is not proof of main-thread gas consumption, general tracer/energy conservation, sky or real nozzle transport. See [B04 closure / B05 entry](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md) and [current gates](../plan/phase3.5-compatible-deflation/02-regression-matrix.md).

Status: initial pressure-to-transport trace, not full gas/thermal
conservation audit. Separate the native pressure/standard-flow convention,
scalar mixing model, and gas manager's own state accounting.

## 1. Hydraulic finalization

`Record` copies FRecorded and PortEvalUnits.
`FinishStep` resolves the same prepared key system at recorded port
pressures, calculates grille Q from FRecorded/FPerQ, calculates chain
and sky Q from the resolved key pressures, updates throttle histories
and fan readouts. NodePressureAbs = max(0,ambient+keyGauge);
fan-interior node pressure is interpolated between endpoint nodes.
A mismatch between recorded flow and recorded pressure can therefore
make the flow used for grille exchange inconsistent with the chain/sky
flow used in the same transport step. The original Legacy coarse
finalization issue is relevant here.

No independent pressure-storage solve per NodeAmount was found in the
hydraulic assembly. NodeAmount is initialized to NodeVolume in the
constructor. Do not infer that all uses throughout save/rebuild/global
code are constant without a complete write-site audit.

## 2. Junction mixing rather than time-resolved duct advection

`Substeps(...)` returns 1 in the inspected source. AdvectWithScratch
accepts `amount`, `dt`, `substeps`; the current kernel forms a dense
KeyCount-by-KeyCount system and does not use amount or substeps in its
mixing equations. For each scalar x, define oriented positive incoming
volumes v=abs(Q)*dt. Incoming grille and sky values are boundary
concentrations; each chain contributes to the receiving key. The
implemented equation is

```text
(sum incoming v + hold)*x_key_new
    - sum incoming chain v*x_upstream_new
    = sum incoming external v*x_external + hold*x_key_old
hold = 1e-6
```

The previous value is the representative KeyNode field. Solve by dense
elimination and back substitution. Outgoing grille scalar content is
`abs(Q)*dt*x_key_new`. All ordinary nodes of a key receive its solved
value; intermediate chain nodes use the upstream key according to flow.

**Derived.** For nonnegative incoming volumes the diagonal minus the
sum of magnitudes of internal offdiagonal coefficients is at least
hold; a uniform field with matching boundary concentrations stays uniform
in exact arithmetic. This is simultaneous network mixing with a small
regularizer, not a plug-flow advection step with finite residence time
based on stored duct volume. A passive section's length does not produce
a transport delay in this kernel. Do not infer actual species or energy
conservation from these mixing equations alone: the hold and post-update
state changes must enter any budget.

## 3. Atmospheric scalar exchange

`FinishDucts` takes temperature (C), vapor, mist and oxygen percentage
plus fractional residual at atmospheric port cells, mixes those fields
using the network kernel, then distributes scalar changes into air cells.

```text
A_cell = CellVolume*max(1000,Pamb+StoredPressureAt(i))/Pstd
mean = sum(A_cell*x)/sum(A_cell) over the legacy enclosure, if present
v = abs(Qgrille)*dt
outflow atmosphere -> duct: delta = v*(mean - x_port)
inflow duct -> atmosphere: delta = v*(x_incoming - mean)
```

For no enclosure use the port value as mean. The amount weight omits
temperature; it is not equivalent to the scalar-advection proxy P/T
nor an exact standard-volume amount derived from rho. The correction
is a mixing/dilution update, not a direct debit of conserved internal
energy or species mass. The enclosure mean is cached for this step.

`DuctSpread` distributes signed content by a breadth-first search
through open faces, approaching a target value; its nominal search
threshold is 48 queued cells (the condition is not a strict maximum
on all enqueue operations). For a remaining amount with an enclosure,
it distributes uniformly as a scalar change using the cached total weight.
Without an enclosure, a remaining amount can be left unapplied.
Vapor/mist positivity and oxygen clipping/quantization can alter content.
A cowl additionally relaxes node and (where linked) air port scalar
values toward ambient as a function of wind, warm stack and dt;
this separate exchange is not the hydraulic net flow. Wall grille
outflow into air can add momentum through a jet, limited by wind speed.

The pressure solve precedes this scalar exchange. In the inspected
`DuctSetField` temperature/vapor writes, no NoteThermalExpansion or
NoteVaporVolume call appears. This is a concrete operator-splitting
audit question: establish whether the pressure change already accounts
for the intended thermal/composition response and whether any subsequent
source closes the budget. Do not add a new thermal source blindly
or assume an omitted source proves a defect.

## 4. Gas manager handoff

After FinishDucts the map component queues a DuctGasStep containing
clones of chain/grille/sky flows, NodeAmount, dt, Substeps, and port
absolute pressures from the engine's stored state. Main-thread gas
transfer is separate from the primary pressure solve.

`MoveDuctGas` reads gas-density state at the intake and estimates removed
quantity from `density*Q*dt/CellVolume*Pstd/max(1000,PortAbs)`.
It caps removal at available density; integer bridge paths retain
fractional take carry. It converts removed quantity to an inlet
concentration by dividing by Q*dt, uses the same mixing kernel, and
adds outlet quantity subject to receiver capacity. Excess give is
retained in carry. Node concentrations can be rescaled by old/new
GasAmountRef before transfer. The density units, bridge-specific
quantization and full gas manager conservation are not yet established.

**Implications for diagnostics:** include gas carry buffers and queued
steps, actual withdrawn/deposited amount, sky terms, clipping, and
the pressure representation associated with the recorded flow.
Do not equate requested Q*dt with transported species mass or compare
worker-stage state to main-thread state without a synchronization
boundary. Gas, moisture and oxygen accounting are separate routines.

## 5. Proposed independent verification

- Manufactured uniform scalar mixing: constant preservation with
  nonzero flows and sky input, closed circulation, zero-flow isolated key.
- Small analytical two-key mixing system: compare matrix/solution and
  outlet content, including finite hold.
- Pressure-only amount audit: compare h*Q*dt with Q*dt under varied a;
  separately measure P/T, not just this proxy.
- Stage-resolved real replay: frozen network KCL residual; recorded
  affine Q consistency; post-store pressure; scalar exchange before/
  after, queued gas step and completed main-thread gas transfer.
- Test finite inventories, target/cap clipping, carry and pending
  amounts before defining a physical conservation verdict.

This is a verification specification, not a change to transport models.

## Sources
- [hydraulic recording and finalization](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs#L777-L845)
- [network mixing kernel](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs#L849-L948)
- [atmospheric scalar exchange and cowl/jet processing](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Ducts.cs#L140-L258)
- [amount weight, field writes and spread](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Ducts.cs#L266-L354)
- [gas handoff](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/RimWorld/AtmosphereMapComponent.Ducts.cs#L391-L421)
- [gas transfer](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Gases/AtmosphereGasManager.Ducts.cs#L65-L142)
- [pre-project mixing kernel](https://github.com/FennexFox/Atmosphere_Overhaul/blob/8cf4e0a51135a073114ad859d6751949a60caac5/1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs#L831-L930)
