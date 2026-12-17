# B09 — high-pressure feasibility audit (0006)

Status: static audit; owner approved an A-first, conditional-B strategy after
0005. Approval is for investigation, not altered caps, physical acceptance,
coverage reduction, new Native high-pressure runs or production promotion.
Read [94](94-b09-r01-decay-contract.md), [92](92-b08-bounded-checkpoint.md)
and the original [matrix](../02-regression-matrix.md). Legacy default, RW17
primary; generalized R01 and integrated A/B OPEN, D NOT RUN, Phase 4 BLOCKED.

## 1. Provenance and limits

0005 local evidence PASS, 11/11 manifest entries; 200 historical cycles
rechecked, no new Native execution. The source audit uses the B09-0001
inventory plus the B09-0003 checkpoint and the exact 0005 document images.
The 0006 runner pins the inspected source/document contents against the local
checkpoint; no new raw Native evidence is claimed. Pressure envelope is
absolute magnitude of *gauge* pressure at every checked cell, not endpoint
difference or absolute thermodynamic pressure.

| Limit | Original rationale | Present enforcement |
|---|---|---|
| 2000 Pa / 200 Q core | [C25](../phase-c-base-coupling/design/25-guarded-implicit-port-candidate.md): provisional nominal-only caps, 10x 200 Pa seed, >12x ~15.67 Q initial flow; not gameplay limits | `GuardedPortBlock.MaxPa/MaxQ`, configuration validation and `Observe` |
| 500 Pa / 40 Q / 4 Q B04 | first trial; [57](57-b04d-native-sor-review-and-joint-basis.md) records source-consistent >500 Pa direct solution and explicit bounded move to existing 2000 Pa | `AffineAdmission`, scoped B04 request |
| 20 Q scratch / 6 Q Record B05 | [62](62-b05b-sky-open-first-trial.md): ~3x 6.56 Q setup; above 4.535 Q Open flow to retain diagnosis | `AffineAdmission`, `B04Affine` Input and terminal exact flow guard |
| 64 Q scratch B08 | isolated 600 Pa seed ~47.00848 Q, first-solve only, separate detached/live permissions | [91](91-b08-r01-admission-audit.md), v8/v9 exact fixture identity |

These numeric ceilings are empirical execution guards, not derived stability
or transport theorems. Keep them until a reviewed replacement contract exists.
`Observe` checks finite full pressure, native and affine working Q, and
agreement; `Validate` bounds configuration. SPD/response/energy/epoch guards
are independent, not substitutes for transport safety. Record checks exact
terminal port Q before publication; higher core MaxQ is not authorization.
The caps are part of dynamic epoch identity and must not change unnoticed.

## 2. Gameplay reachability: static evidence, not observed frequency

Source paths below are relative to `1.6/Source/AtmosphereOverhaul` (shared RW17
build). Exact audited contents are pinned in the 0006 evidence plan.

- Thermal/vapor: `Simulation/LocalAtmosphereEngine.Compressible.cs`,
  `NoteThermalExpansion`, `NoteVaporVolume`, `AddThermalExpansionSources`;
  roofed temperature deltas also arrive from `LocalAtmosphereEngine.cs` and
  `.WallLeak.cs`. Source scale at fixed volume is approximately
  absolutePressure * deltaT / componentMeanKelvin. At 101325 Pa and 294 K,
  600/1600/2000/4000 Pa correspond to ~1.74/4.64/5.80/11.61 K. These are
  isolated source-scale estimates, NOT actual endpoint deltas, bounds or
  frequency: leaks, flow, volume, ambient, sources and subsequent solves
  matter. B04 R06 direct reference and thermal ledger in 57 provide observed
  evidence of source-driven >500 Pa, not a 4000 Pa gameplay observation.
- Vacuum/landing: `RimWorld/AtmosphereMapComponent.Vacuum.cs` calls
  `SeedCellAir` for vacuum initialization and ship landing; landing pressure
  interpolates halfway from captured ship pressure toward ambient. These
  paths can represent gauge beyond 2000 Pa; actual topology and eligibility
  at solve time are not established. Do not classify all high gauge as
  previous divergence. `SeedCellAir`, `AddStoredPressurePa` and
  `StoreCompressiblePressure` clamp stored gauge to [-ambient,
  19*max(ambient,standard)] rather than +/-2000 Pa. This is a storage range,
  not proof of model accuracy or permission to use it as a solver ceiling.
- Fan/jet: `Simulation/DuctNetwork.cs` has 300 Pa nominal fan head,
  sigma-squared source and chain accumulation; `AtmosphereMapComponent.AirMovers.cs`
  couples air-mover pressure/volume sources. Multiple sources and topology
  can change the endpoint differential; single-fan head is not a global
  pressure bound. Do not infer a 4000 Pa realized fan pressure from this.
- Explosion: `LocalAtmosphereEngine.AddExplosionPressureResidue` in
  compressible mode adds converted deltas to stored pressure; this is a
  distinct transient source. No explosion fixture or redesign in this
  increment. Topology changes may expose existing differences, not create
  a specified pressure by themselves.

Static result: ordinary model inputs are not globally bounded by the
experimental 2000 Pa envelope. Frequency, duration, sign, simultaneous
active duct coupling, and feasible admission by topology remain unmeasured.
Do not exclude 1600/4000 solely because R01 seeds were manufactured. No
new gameplay frequency claim or broader physics study is required yet.

## 3. Minimal A feasibility: distinguish three bottlenecks

- 600 Pa: actual v9 first scratch 47.00848 Q, final 4.58912 Q; subsequent
  scratch <=3.91136 Q and Record <=0.78221 Q. Existing evidence establishes
  a bounded experiment only. First try a same-operator initial iterate or
  mathematically justified scratch policy, with no physical state reset.
- 1600 Pa: historical Coarse/Legacy first terminal 12.31/12.32 Q. Better
  initialization cannot make a genuinely larger represented terminal flow
  meet 6 Q. Need exact represented reference and actual transfer safety
  review before a Record change. No candidate at 1600 is qualified.
- 4000 Pa: if a cell retains that gauge at admission, current core rejects
  before sweeps. A change in initial *scratch* iterate is not permission
  to conceal invalid physical input. Frozen 600 Pa differential response
  (~0.07834747 Q/Pa) gives illustrative initial flows ~125.36 Q at 1600
  and ~313.39 Q at 4000 if everything else remains frozen. Not actual
  1600/4000 predictions: conductance, choke, history and operator can change;
  endpoint differential and cell gauge are distinct. Do not raise MaxQ from
  extrapolation or assume 4000 needs the same response.

Transport audit: `DuctNetwork.Record` copies flows/port units; `FinishStep`
reconstructs flow, throttle and node pressure; `AdvectWithScratch` uses
`Q*dt` in an implicit mixing system (`Substeps` currently returns 1).
`FinishDucts`/`DuctSpread` use pressure-dependent cell amount, field mixing,
finite spread and enclosure residual handling, with clamps for some fields.
This is not a simple explicit donor-cell CFL rule; neither a blanket
`Q*dt <= NodeAmount` assertion nor unlimited Q is justified by this source.
Check exact accepted transport, effective storage, positivity, finite values,
source attribution and pressure/flow/thermal consistency before widening
Record. Existing selected ledger gap remains OPEN. Do not change transport
or time integration in the exploratory step.

## 4. Owner-approved staged A-first / conditional B decision

A-first: hold existing equation, constitutive/transport law, scheduler,
physical time integration, topology/epoch identity, Record/Finish contract,
rollback and no-duct behavior fixed. Explore a better scratch initial
iterate (retain true stored pn/RHS and pressure state), bounded scratch
admission with justified finite/operator/energy checks, and direct-reference
comparison. Consider pressure and Record changes only after separate
source/reference and transport evidence and explicit scoped approval. Do not
remove or weaken finite, SPD, response, energy or rollback checks. No blind
cap escalation, clamping of represented pressure/flow to pass, mid-run reset,
new default, or silent Legacy fallback. A numerically different initial
iterate must be assessed for epoch trajectory, not just frozen convergence.

B09-0007 next: existing frozen 600 Pa represented rows and historical 1600
controls first; determine which raw fields are available, test original
reference reproduction, then compare bounded initial-iterate approaches
without altering pn/RHS, and classify unsupported evidence. A derived
terminal series alone cannot validate a frozen operator. Use at most the
existing saved data; no Native launch unless a separate contract is approved.
Document the incremental pressure/flow envelope and transport evidence gaps.
Avoid re-running unchanged 600 Pa or FanLong.

Stop A for a condition if the justified solution needs new governing
physics, constitutive/transport laws, global time integration, mass/energy
representation, or broad reimplementation/requalification of existing
phases. First failure alone is not a stop; neither is missing evidence proof
of impossibility. Report alternatives, evidence and missing checks; request
owner review before any scope/coverage change. Mixed outcome permitted:
e.g. minimal A at one level and B at another. Conditional B then defines
supported domain using pressure, conductance/flow, topology and certificates,
plus a safe admission/recovery policy outside it; no assumed safe Legacy or
permanent rollback loop. Original R01 coverage remains mandatory OPEN until
explicit disposition. Preserve historical HOLDs; proposed terminal diagnostic
in 94 remains nonbinding, not physical approval. Prioritize selected
source/flow accounting after feasibility; no generic ledger redesign.

0006 is docs and pinned static audit only; 0 simulations/cycles/ticks, no
build/deploy, no commit. No production changes. Handoff must not treat
this strategy as approval of any new cap or Native high-pressure run.

## 0006 local review / 0007 offline screen

0006 evidence `AO-phase35-b09-0006-20261209T130812Z-2a872481.zip`:
12/12 manifest PASS, 16 source pins reported PASS, seven document images,
0.646 s, zero Native; no cap, coverage or physical disposition change.
Follow [96](96-b09-frozen-initialization-screen.md) for the predeclared
fixed-operator screen. Numerical initial-iterate candidates only; no
Native admission or production fallback.
