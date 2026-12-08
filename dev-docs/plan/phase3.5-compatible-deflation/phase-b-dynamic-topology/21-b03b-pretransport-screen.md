# B03b pretransport screen and staged Native gate contract (0021)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

## Scope and provenance

This is a read-only numerical screen of the exact accepted 0020 archive
`AO-phase35-b03b-live-projection-20261208T000909Z-cp_09h80.zip`, SHA256
`1ce2abdc0464ccf15e49cb1c69fbda0e3859b0ae66293293397e0981d5e976b7`.
`screen_b03b_pretransport.py` accepts only this digest, verifies both manifests
(24 outer/108 inner files), checks request/normalization/stop/quarantine
markers, parses raw terminal inputs and restored represented operator/record.
Default replay disposition reuses the independently accepted 0020 raw replay
for this immutable archive; optional `--reverify` repeats it. The optional
full replay was attempted in the review environment but exceeded its execution
budget; this increment does not claim a fresh full replay. No change to C#,
launcher, existing proof inspectors or projection limits. No game run needed.
New report schema `ao.b03b-pretransport-screen.v1`, disposition
`PRETRANSPORT_SCREEN_ONLY`, no completed cycle, transport/candidate false.

## Source audit

References are the pinned Phase B base HEAD `29632fd7a93382f42420e8267a0ded770829ab80`
plus the cumulative 0006–0020 working tree (the latter includes the verified
isolation hooks). Current stop is after `MatrixTraceEndSolve`, BEFORE
`UpdateVentConductance`, `RecordChokedJets`, `Project` gradient or store.
`LocalAtmosphereEngine.cs` (base 1115–1188 and `ProjectAndFinalize`): weighted
face gradient, velocity buffers, one-sided wall cancellation, pressure store,
then `EndChoke` restores base faces. Finalize damps velocity, applies boundary
sponge, thermal pressure baseline, explosion residue, wind clamp, vent clamp,
choked jet imprint, pressure oddity realization. Do not assume gradient alone
is final wind or that clamp proves physical accuracy. `Compressible.cs`
`StoreCompressiblePressure` clamps absolute pressure at zero, computes
adiabatic temperature change, clears source/thermal ledger; compare before/after
stored pressure and temperature instead of silently accepting clamps.
`Choke.cs` `RecordChokedJets` evaluates committed multiplier/face only; raw
face target = k*f*abs(phi)*Pstd/Pup/dt, Pup floored at 1000 Pa. Hypothetical
terminal probe must not be used as committed conductance. `ImprintChokedJets`
uses configured cap (fallback 90 m/s), neighborhood radius and velocity cap.
`Vents.cs` `UpdateVentConductance` writes vent conductance for later use, not
represented current face arrays. Preserve this order in native preview.

`WallLeak.cs:38+`: applies heat exchange and vapor/oxygen redistribution, and
queues signed pressure-equivalent wallLeakVolume for the next projection;
its standard-pressure-normalized share is not the same as local ideal gas
inventory fraction. Need actual pairs, coefficients, elapsed ticks, before/
after fields and pending ledger. Separate from duct pressure flow.

`DuctNetwork.cs:437–587,780–844,850–949`: PrepareStep uses old port/node absolute
pressure and temperature; FinishStep solves internal key pressures with recorded
port units and writes chain/grille/sky Q, throttle/history, node pressures and
Prepared=false. Only recorded grille Q is recoverable from current archive;
Y/F0 alone is not a complete internal network state. Chain flows/key pressure
and throttle cannot be certified from port flow alone. AdvectWithScratch uses
signed standard Q*dt, directional mixing, diagonal incoming volume + 1e-6 hold;
`amount` and `substeps` parameters are not used by that matrix assembly. The
constructor sets NodeAmount=NodeVolume=.5; this is a model storage/reference
value, not measured low-pressure inventory. Do not silently substitute the
ideal-gas node amount or change production model during this work.

`LocalAtmosphereEngine.Ducts.cs:145–235,268–345`: FinishDucts calls FinishStep
before Advect, then DuctSpread mixes heat/vapor/mist/oxygen using model cell
amount `5*max(1000,ambient+storedGauge)/Pstd`, enclosure means, bounded visit
and enclosure remainder handling; outside-enclosure remainder may be dropped.
Actual content conservation cannot be inferred from the pressure record.
Floor grilles skip directional duct jets. `AtmosphereMapComponent.Ducts.cs`
`CompleteDuctStepUnsafe` then enqueues DuctGasStep (chain/grille flows, dt,
amount, PortAbs), and `CompleteDuctsMainThread` drains pending when idle.
`AtmosphereGasManager.Ducts.cs` `MoveDuctGas` removes donor gas by density times
`q*dt/5*Pstd/max(1000,PortAbs)`, clamps by availability, floors bridge gas
with carry, mixes duct content and caps receiver with carry. Gas ledger must
include carry and reference amount rescale; distinguish requested removal,
actual removal, delivered content and unallocated content. No proof from
flow balance alone. In isolated preview never enqueue this batch.

## Raw-derived screening results (not measured postprojection physics)

| Arm | Scalar pre-cancel/undamped max wind (m/s) | Max raw face jet target (m/s) | Max final abs standard Q (m3/s) | Max ideal-gas port Q (m3/s) | Max model cell exchange fraction |
|---|---:|---:|---:|---:|---:|
| Legacy SOR24 | 3.920604 | 82.240685 | .007594085 | .386024865 | .015390213 |
| CoupledCoarse SOR24 | 21.282639 | 0 | .007585960 | .385611924 | .015373749 |
| Legacy Jacobi23 | 3.687227 | 87.084427 | .007364110 | .374330242 | .014923945 |
| CoupledCoarse Jacobi23 | 23.362057 | 0 | .007371218 | .374691637 | .014938354 |

Use final recorded Q (FRecorded/FPerQ), not peak or working flow. Port gauge
is final raw p*PaPerUnit; temperature from terminal pre-probe input. Actual
post-store/post-wall-leak pressure/temperature absent. Ideal-gas conversion
`|Qstd|*Pstd/Pabs*(T/293.15)` differs from model gas removal fraction
`max(Qstd,0)*dt*Pstd/(5*Pabs)` (temperature omitted by code). Report two-way
model exchange fraction with abs Q separately; only positive Q is a donor.
Port surface speed proxy = ideal Q/.5 m2. Standard volume divided by fixed
NodeVolume is also reported, but is NOT physical node turnover. The 0.1
standard Q limit at 1000 Pa, dt .2, corresponds to 40.53% cell exchange,
not 10%; do not confuse these limits. Max raw jet targets can differ from
actual post-cap/imprinted wind; CoupledCoarse has zero committed choke jets,
not proof of benign air flow. Scalar gradient is before wall cancellation,
boundary/damping/jet/clamp; no claim of Burst bitwise identity.

## Predeclared next Native gate contract (proposal, NOT integrated)

Use a distinct opt-in one-shot preview, same exact normalized C save, four
arms, fixed 23/24 sweeps, divisor 1, same projection checks. Never resume
the 0020 quarantined map. Do not extend old stop marker semantics or treat
preview as completed cycle. Preserve old projection-only route and negative
controls. Suggested stages, all require exclusive worker ownership, matching
network/port identity, unchanged source/build and no pending duct gas:

1. After complete projection evidence, permit only actual ProjectAndFinalize
   on disposable isolated state. Capture pre/post gradient, raw jet targets,
   configured cap/damping, velocity/temp/stored pressure/face arrays, pressure
   clamps and thermal ledger. Require all finite, 1000 Pa minimum active abs
   pressure, absolute gauge <=2000 Pa and existing configured wind cap with
   explicitly rounded comparison. Report raw targets separately; do not cap
   or tune solver or modify existing settings to force a pass. Record actual
   topology and nozzles, no new forcing. Reject unexpected mutation/dispatch.
2. Capture wall leak pairs and before/after field and pending volume ledger
   (actual elapsed ticks); run only in isolated preview, no game/snapshot
   publish. Verify local signed ledger, absolute pressure, finite temperature,
   vapor/mist nonnegative, oxygen in [0,100] before any duct content exchange.
3. Perform actual FinishStep once, before Advect. Capture pre/post prepared,
   recorded units, port/key/chain mapping and all signed Q, node pressure/T,
   amount, throttle, flow history. Verify recorded port flow identity and
   unchanged port standard Q guard; finite node fields and positive amount;
   no sky/fan/nozzle, min absolute node/port pressure >=1000 Pa, gauge bound
   unchanged. Recompute key balance per key with proposed numerical check
   `abs(balance)<=1e-12+1e-9*sum(abs(incident Q))` standard m3/s, not merely
   global inlet=outlet. Freeze this check before preview, report rejection
   rather than adjusting after results. `mixing_certificate` independently
   constructs exact directional mixing matrix and checks strict positive
   dominance margin and finite positive elimination pivots for <=64 keys.
   This is a synthetic-tested reference, not yet fed actual key/chain arrays.
4. Before any Advect, independently compute requested donor removal and
   absolute model cell exchange fraction for actual final pressures. Proposed
   conservative one-shot diagnostic cap <=0.10 per cell per step (including
   sum over repeated ports); retain .1 m3/s existing projection guard. This
   fraction is an engineering screening limit for the isolated pilot, not
   a universal physical/stability bound. All four terminal proxies meet it,
   but actual post-finalize/FinishStep port fractions remain unknown.
   Stop with a NEW dedicated preview marker; do not call Advect, DuctSpread,
   gas enqueue/drain, normal synchronization or publish. On any failure
   preserve stage/reason, quarantine, clear references and do not continue.
   No rollback guarantee for the disposable map, no partial production use.
5. Only after preview evidence and content ledger acceptance rules are reviewed
   can isolated full-cycle transport be considered. Verify requested/actual
   donor, receiver, carry, thermal/water/O2/gas content including clamps and
   discarded remainder. No physical acceptance from finite mixing or small
   port fractions. Existing candidate NOT RUN and Phase C closed.

## Verification and reproducibility

13 new Python unit tests (including directed mixer, invalid/nonfinite input,
local imbalance despite balanced ports, scalar gradient, committed jet vs
hypothetical, wrong archive); full Python suite 76/76 PASS. Raw extraction and
all four pretransport summaries computed from exact accepted archive in
review environment; immutable SHA and manifests rechecked. Optional full
replay timed out here; previous 0020 full replay disposition unchanged.
No C# compile/runtime claim, no physical transport or candidate acceptance.
