# Duct network: topology, impedance and reduced pressure response

> Historical implementation delta (2026-12-08, B04 closure): B04 now verifies actual inter-step generation/lease/receipt identity, ordered affine nonzero F0 and closed/multiple-component responses in R05–R08 SOR24. R08 is fan-stopped, not arbitrary running-fan rebuild. Actual in-solve affine coefficient changes and sky/open/nozzle cases remain open; no general-map acceptance. See [B04 closure / B05 entry](../plan/phase3.5-compatible-deflation/phase-b-dynamic-topology/59-b04-closure-and-b05-handoff.md) and [current gates](../plan/phase3.5-compatible-deflation/02-regression-matrix.md).

Status: source-derived reconstruction, Phase 3.5-0a/b. Scope: frozen native
network preparation and pressure solve in the Phase 3 reference revision.
See [state conventions](01-state-variables.md) and
[pressure operator](02-pressure-operator.md). No production changes.

## 1. Topology is a lumped manifold model

**Implemented.** Duct nodes are keyed by cell and hidden/common layer.
Device nodes replace duplicate nondevice nodes of the same key.
Neighbor lookup joins nodes within the same layer. Flood filling ordinary
(non-fan) nodes creates one `NodeKey` per connected section; those nodes
share the section's pressure unknown. A directional line of adjacent
same-direction fans with valid nonfan nodes at both ends creates a chain
between pressure keys. ChainLength is the number of fans in the line,
not the length of the passive duct route. A chain may return to the same
key. Grilles and cowls attach to keys; graph components are determined
by chain connectivity, independently of atmospheric connectivity.

**Derived.** Increasing the number of passive duct tiles without changing
the key/port/fan graph does not introduce length-proportional resistance
or inertia into this pressure model. Ordinary bends do not contribute
loss coefficients. It is not a distributed compressible pipe solver:
there is no independent pressure-wave propagation or pressure-storage
equation per passive duct tile in Assemble/Factorise.
Geometry and per-node state can still influence input sampling,
rebuild behavior, transport and readouts. Equal topology does not imply
equal numerical state. Do not use apparent tile length as a stiffness proxy.

`KeyCount`, rather than `NodeCount`, is the number of hydraulic unknowns.
The port response is stored in dense component-local blocks sized by
grille count (including closed ports). Duct graph labels, pressure keys,
atmospheric components, enclosures and aggregates are distinct.

## 2. Quantities, signs and constants

| Symbol / field | Interpretation |
| --- | --- |
| pi | key gauge pressure in Pa, relative to ambient |
| s | atmospheric stored gauge pressure in Pa |
| Q | signed standard-volume flow, m^3/s at duct reference conditions |
| Q_grille > 0 | atmospheric port to duct |
| Q_sky > 0 | sky to duct |
| Q_chain > 0 | ChainStart to ChainEnd |
| F | same grille response scaled into atmospheric pressure-equation units |
| Pstd, Tstd | 101325 Pa, 293.15 K (duct reference) |
| Pref | 100000 Pa (atmospheric reference, distinct from Pstd) |
| Rgas, Gamma | 287.05, 1.4 |
| rhoStd | Pstd/(Rgas*Tstd) |
| Area, NodeVolume, CellVolume | 0.5 m^2, 0.5 m^3, 5 m^3 model constants |
| GrilleLoss, GrilleLength | 1.5, 0.5 |
| FanHeadPa, FanMaxFlow | 300 Pa, 1.5 m^3/s at full speed |
| FanSpinUpSeconds | 2 (applied with model dt, not wall clock) |

Duct local density estimate: max(0.005, Pabs/(Rgas*max(20,T_K))).
The local volumetric flow corresponding to standard flow Q is
`Q*rhoStd/rho`. It is not generally equal to Q. Reference pressure is
not actual ambient. A physical room volume interpretation of CellVolume
outside the duct routines is not established.

## 3. Frozen edge constitutive law

**Implemented.** For an active grille, previous flow Q0, earlier flow Qprev,
opening d, local density rho and model dt:

```text
k = GrilleLoss/d^2 * rhoStd^2/(2*rho*Area^2)
I = rhoStd*GrilleLength/(Area*dt)
a0 = max((abs(Q0)+abs(Qprev))/2, MinSpeed*Area*rho/rhoStd)
z = I + k*a0
E = I*Q0 + ram_head
Glin = 1/z
G = Glin*throttle
Q = G*(s_port - pi_key + E)
```

For a wall grille, `ram_head = RamRecovery*rho*0.5*un*abs(un)` with
un the velocity dot grille normal. Floor grilles omit it.
Closed, invalid, blocked and border grilles are excluded.
This is a lagged linear approximation to inertial plus quadratic loss,
not the Newton derivative of Q*abs(Q) at the current solved flow.
Throttling scales conductance (not a hard per-iterate flow clamp).

For a fan chain, k uses `FanBodyLoss*ChainFanCount`; inertia uses
ChainLength. Density is from the two key representative nodes.
Rotor fraction sigma advances once in PrepareStep:

```text
sigma_new = sigma_old + (command - sigma_old)*(1-exp(-dt/2))
Qv = FanSign*Q0*rhoStd/rho
if sigma > 0 and Qv < FanMaxFlow*sigma:
    z += FanHeadPa*sigma/FanMaxFlow*rhoStd/rho
    E += FanSign*FanHeadPa*sigma^2
Qchain = G*(pi_start-pi_end+E)
```

The active branch is selected from Q0, not recomputed during every
atmospheric sweep. Final fan readout evaluates its piecewise linear curve
at resulting Qv: `dp = 300*sigma^2*(1-Qv/(1.5*sigma))` below the free
flow threshold, otherwise zero. Watts = 10 + max(0,dp*Qv)/0.4 when active
and connected. Readout is not an integrated electrical or fluid energy
ledger. Reverse flow can exceed the zero-flow head in this curve.

For cowls, fixed ambient gauge pressure is zero; head combines
SkyWindHeadPa and a buoyancy term
`rhoOut*9.81*CowlStackHeight*(1-Tout/Tin)`.
The edge uses cowl loss and inertia, with `E = I*Q0 - head`.
Positive wind/stack head therefore favors outflow from the duct.
Actual map construction of wind head and sky/device masks remains open.

## 4. Network throttle preparation

The duct choked-flow cap is a standard-volume rate:

```text
Qcap = Cd * P_up_abs * sqrt(Gamma/(Rgas*max(20,T_K)))
       * ChokeFactor * area / rhoStd
```

Cd=0.42, ChokeFactor=0.5787. The upstream pressure and temperature
selection depends on edge type and previously available state.
PredictThrottles solves at stored atmospheric pressures; if a predicted
flow exceeds its cap, it reduces the throttle with a floor 1e-4.
For an enclosure grille, preparation temporarily adds the room
resistance `0.5*dt*Pstd/(CellVolume*enclosureCellCount)` in series.
This is used in the throttle predictor only; RestoreGrilleConductance
removes the extra resistance before final affine response assembly.
It is not a physical duct resistance, nor an implicit room storage
term in the final network solve.

After PrepareStep the linearized edge coefficients are fixed throughout
the atmospheric solve. FinishStep computes a next-step throttle from
the final free-flow estimate, limited to [1e-4,1] and at most twice
the previous throttle. There is no guarantee that intermediate or final
affine flow stays below Qcap for all pressure iterates. Atmospheric
opening choke is a separate mechanism (see nozzle/choke chapter).

The R14-C regression-only impedance divisor changes k and inertia
before assembly, not Y independently. It is guarded for the passive
floor-grille probe with stopped fans/no skies; divisor 1 is normal.

## 5. Nodal system and Schur reduction (derived)

Fix all G, E, active states and topology. Let H be the key-by-grille
incidence/scatter matrix, Gg the diagonal grille conductance, C the
oriented key-by-chain incidence matrix (start +1, end -1), Gc the
chain conductance, J the key-by-sky scatter, Gs the sky conductance.
Here s is a vector of grille gauge pressures in Pa, not one entry per
key. Use E vectors for edge affine heads.

```text
Qg = Gg*(s-H^T*pi+Eg)
Qc = Gc*(C^T*pi+Ec)
Qs = Gs*(Es-J^T*pi)
C*Qc - H*Qg - J*Qs = 0
K = C*Gc*C^T + H*Gg*H^T + J*Gs*J^T
K*pi = H*Gg*s + f
f = H*Gg*Eg + J*Gs*Es - C*Gc*Ec
```

These equations reproduce the signs in Assemble for positive-conductance
branches. Constant-flow J terms in code, if nonzero, are additional RHS
terms; the prepared positive-G model initializes the relevant J to zero.
Self-return chains contribute no nodal divergence. Unanchored hydraulic
components get a numerical pressure reference (`diag += 1` on one key).
Do not interpret this anchor as a physical leak/storage term.
The implementation uses sparse ordered LDL-like factorization and
triangular solves; tiny/nonpositive pivots are floored, and nonfinite
diagonals fail preparation. The following properties assume a valid
unmodified positive-definite anchored K, not success on the floored branch.

Eliminate pi:

```text
Y_Q = Gg - Gg*H^T*K^-1*H*Gg
Q0  = Gg*(Eg-H^T*K^-1*f)
Qg  = Q0 + Y_Q*s
```

PrepareStep obtains each column by solving K with one grille-conductance
RHS and forms the constant vector using the prepared RHS. It does not
construct K^-1 explicitly. EvaluateFlows applies the stored dense blocks.

**Derived properties under the above assumptions.**

- Y_Q is symmetric positive semidefinite (Schur complement of the
  nonnegative edge energy form with key pressure eliminated).
- Without active sky connections, a common pressure shift across all
  active ports of a closed hydraulic component leaves Qg unchanged:
  Y_Q*1 = 0, and sum(Q0) = 0. Multiple disconnected components have
  independent null modes. This is nodal flow balance, not local air
  mass conservation over the split simulation.
- Sky connections can remove this null mode; sum(Qg)+sum(Qs)=0
  for a component satisfying the nodal equations.
- A frozen fan source changes Q0 and, through its active linear branch,
  Gc; positive conductance still admits the above passivity argument.
  This says nothing about nonlinear fan/throttle state transitions.
- One passive key, no sky, with grille conductances g:
  `Y_Q = diag(g) - g*g^T/sum(g)`. For two equal grilles, the effective
  pair conductance is g/2. Adding passive tiles cannot change this
  expression at fixed g and port state.

**Limit:** symmetry/PSD of Y_Q and of the frozen atmospheric coupled
matrix do not imply convergence of a lagged-flow splitting iteration.

## Sources and provenance

All current references are pinned to the Phase 3 revision.
- [constants](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs#L9-L33)
- [topology](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs#L142-L328)
- [preparation and linearization](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs#L437-L589)
- [throttle, nodal assembly and factorization](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs#L598-L750)
- [affine evaluation and finalization](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs#L752-L845)
- [room-resistance prediction and conversion](https://github.com/FennexFox/Atmosphere_Overhaul/blob/ad440484a65bb01577c8d0015dbc2543251298dd/1.6/Source/AtmosphereOverhaul/Simulation/LocalAtmosphereEngine.Ducts.cs#L20-L42)
- [pre-project topology](https://github.com/FennexFox/Atmosphere_Overhaul/blob/8cf4e0a51135a073114ad859d6751949a60caac5/1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs#L190-L268)
- [pre-project affine preparation](https://github.com/FennexFox/Atmosphere_Overhaul/blob/8cf4e0a51135a073114ad859d6751949a60caac5/1.6/Source/AtmosphereOverhaul/Simulation/DuctNetwork.cs#L541-L570)
The pre-project source was independently inspected for ordinary-section
flood-fill, fan-chain length, affine response scaling and the room predictor.
Those specific mechanisms predate the experimental solver. Full semantic
comparison of every modified function remains open.
