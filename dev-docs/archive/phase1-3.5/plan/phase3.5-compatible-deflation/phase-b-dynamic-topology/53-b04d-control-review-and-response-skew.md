# B04d-control-v1 reviewed; represented response skew (0007)

> Historical B04 experiment record. Status, limits and commands below belong to their recorded trial, not the current next action. See [B04 closure and B05 entry](59-b04-closure-and-b05-handoff.md). Preserve all FAIL/HOLD/NOT RUN evidence.

2026-12-08. Read [control protocol](52-b04c-verification-and-b04d-control-gate.md),
[affine reconstruction](50-b04c-affine-reconstruction.md), [dynamic windows](51-b04c-affine-dynamic-windows.md)
and [B04 handoff](45-b04-handoff.md). This is the next-action override, not a
new acceptance gate or a reopening of C.

## Reviewed evidence

Archive `AO-phase35-b04d-0006-20261208T071150Z-1c7ae76d.zip`, SHA256
`79096407f1bc68d3a4026a659250690dabb2c8b1fc87a6028920877e27cabb26`.
Outer manifest 134/134, 18 nested archives/428 files, 24/24 normalized
source blobs; submitted patch and verification plan equal to distribution.
Second commit reported `1b68cd63b3cc05604f18223beb977214dd61d4ca`, parent
`a6e7ff16d1df6747a6893b5d67f6fa0fe6efc46b`, message `feat: support guarded
affine duct pressure solves` (12 files). Managed/Python and RW17 build/deploy
reported PASS, 0 errors/5 warnings, DLL hash
`652b1412aeb2066e21134cfaf722012633774bd005ca1079194d68ea05e43ec2`, MVID
`fc9f527e-c9d3-4895-8ab6-b4e1612f498a`. DLL and commit object not independently
reconstructed; build execution is developer evidence. Source/pin records
are not proof of a complete independent build.

Reproduce the independent archive review with
`python -B Tests/RuntimeRegression/audit_b04d_controls.py <0006-archive> --output <report.json>`.
This reader is pinned to the exact reviewed archive. It complements, does not
replace, the existing Phase 3 runtime inspectors. Four synthetic unit tests
and the complete archive replay PASS locally (no RW game executed by reviewer).
18/18 arms, 720 completed cycles, 16 traced arms/640 solves/1920 corrections.
R05 support 3->2->3, R06/R07 closed port zero row/column/F0 and accepted
flow, R08 1->2->1 duct components and cross-component zero response, R09
80 Legacy-path `PackedSor` solves despite experimental switch, zero grille
flow. All 640 traced Record-to-synchronized-grille conversions equal the
reported `flows.csv`; CoupledCoarse 320/320 exact final pressure/flow Record;
Legacy has small nonzero exact-vs-recorded flow differences (maximum
1.931e-7 solver units), not a new defect classification. All 960 existing
CoupledCoarse corrections report Accepted. This is evidence review of the
existing paths only, not B04d candidate, gas conservation or quality approval.

## Quantitative screen (existing paths; not thresholds)

Ranges below are the min/max of each arm's extremum across the two existing
solvers and both available methods (R09 SOR only). Gauge pressure, wind and
temperature are sampled fixture regions, not global/intermediate bounds.
Q is standard volume flow m3/s; distinguish synchronized accepted grille
flow from pressure-side exact/working flow at coarse boundaries.

| Case | peak abs gauge Pa | peak wind m/s | minimum temp C | peak accepted Q | peak sampled pressure-side Q |
|---|---:|---:|---:|---:|---:|
| R05 | 261.59–303.74 | 0.436–6.532 | 5.80–16.60 | 1.308–1.602 | 21.060–23.738 |
| R06 | 294.81–312.26 | 0.053–0.089 | 19.72–19.75 | 1.275–1.280 | 21.060–23.738 |
| R07 | 288.76–308.32 | 0.053–0.096 | 19.69–19.74 | 1.275–1.280 | 21.060–23.738 |
| R08 | 200.00–303.49 | 0.058–0.094 | 20.05–20.07 | 1.492–1.511 | 20.598–23.260 |
| R09 | 299.32–300.98 | 0.577 | 19.25–19.27 | 0 | not traced |

R05 CoupledCoarse SOR24 reaches 3.091 m/s and 10.847 C versus Legacy
0.436 m/s and 16.596 C; unit Jacobi23 CoupledCoarse reaches 6.532 m/s and
5.798 C. These are arm extrema, not necessarily the same cycle or cell.
The control disagreement is not proof that either path is physically correct.
The maximum accepted projected residual after a correction is 2.7022e-7
(solver units, not diagonal-scaled Pa). Full-cell/group residual diagnostics
are sampled only on solves 1/10/20/30/40 of CoupledCoarse. No per-window full
A/pressure/RHS arrays, raw choke-update states, or B04 lease evidence are
present. The B03b low-pressure 0.1 m3/s limit is inappropriate here. Do not
turn baseline extrema into physical safety limits by an arbitrary multiplier;
freeze stage-specific candidate envelopes with the additional evidence below.

## Concrete blocker: exact symmetry in existing managed affine solver

Deduplicate the three corrections per solve (the raw Y/F0 is unchanged
throughout each trace's three samples). Actual represented Native responses:

| Case | asymmetric solves (of 160) | nonzero F0 solves (of 160) |
|---|---:|---:|
| R05 | 118 | 160 |
| R06 | 48 | 160 |
| R07 | 39 | 160 |
| R08 | 38 | 156 |
| Total | 243/640 | 636/640 |

Maximum pair difference 2.7755575615628914e-17; maximum pair difference
relative to larger binary64 ULP is 3.0; maximum row absolute skew sum
2.0925101928970236e-17. All inspected pairs retain the expected signs and
closed/disconnected zeros. Exact symmetric-response minimum row sum can
be negative (observed -4.9764879717084654e-17), so Y-only positive
semidefiniteness cannot simply be inferred from the theoretical network.
F0 peak magnitude / FPerQ is 1.2609659531301805 m3/s. Nonzero F0 is distinct
from a changing atmospheric RHS during the solve.

`GuardedPortBlock.SolveAffine` still calls the exact pair equality check
and checks exact assembled block symmetry. `DuctNetwork.PrepareStep`
computes each column by a separate solve of the factored duct system.
The observed tiny mismatch is consistent with floating-point rounding in
that process; no evidence of an asymmetric physical law. The old guard
would reject the 243 preparations if supplied these same raw responses
(other eligibility checks may reject earlier). Do not activate B04 or
modify the already accepted passive C/B03b policy just to bypass it.

## Proposed bounded remedy (not implemented by 0007)

Preserve raw prepared Y, F0, ordered ports, component membership and native
`EvaluateFlows`/Record. Let P scatter ports into atmospheric cells,
B=A+P Y P^T, b=RHS+alpha*pn-P F0, H=(B+B^T)/2 and K=(B-B^T)/2. Raw residual
r=b-Bp remains the physical/numerical target. H is a symmetric part, not
a substitute response for transport. For actual float-stored shift d,

    E_H(p) = 0.5 p^T H p - b^T p
    E_H(p+d)-E_H(p) = -d^T r - d^T Kp + 0.5 d^T B d.

The last equality uses d^T Kd=0. Without the explicit skew term the current
raw-residual energy expression is not an energy change of E_H. The exact
rational reviewer verifies the corresponding duct-only identity at all
1920 actual coarse samples, maximum absolute omitted term
8.627816554924266e-17 (equation energy units). This is algebraic evidence,
not full-field energy or SPD certification. The H quadratic is a diagnostic
certificate, not the solution target for nonsymmetric B; its minimizer
need not equal the raw-system solution.

Implement a B04-only, explicitly selected skew-aware path, preserving
strict old entry points and their results. Start with the existing
symmetric factorization as a correction preconditioner based on H; form
its entries consistently (one computed value per mirrored pair), certify
its stored pivots and exact represented symmetric-part positive row margin
with outward bounds. Include the true raw combined row margin and original
raw sign/finite/closure/component checks. A preconditioner is not a change
of the represented operator. Compute corrections from raw residual and
certify actual rounded stores with the exact skew term enclosed by outward
arithmetic. Apply the same rule to the Galerkin/coarse space, including
port-cell duplication and support mapping. Never average raw Ys, silently
change a recorded flow, certify a negative interval by tolerance, or
reinterpret approximate symmetry as exact. Reject uncertain certificates.
An initial *proposed* input-screen cap of 4 larger ULPs per pair (observed
3, preserve exact structural zeros) is a conservative trial restriction,
not a general physical tolerance; freeze and independently test it before
any managed/native candidate trial. A near-zero skew cap does not prove
SPD, exact descent, raw residual convergence or safe transport. If the
skew-aware correction does not satisfy both raw residual and energy tests,
stop and review rather than tune the cap, introduce fallback or widen scope.

Next implementation: source-linked managed tests using exact symmetric and
asymmetric controls, observed binary64 Y/F0 with independently specified A,
nonzero skew-gradient term, near-roundoff interval rejection, wrong sign/
zero/support/over-cap negatives, duplicate ports and coarse basis, all
23/24 window schedules and rollback. Test real exact asymmetry, not only
manufactured large nonsymmetry. Distinguish detached synthetic A from real
A; then add the minimum B04-only observational capture of represented
full rows, pressure boundaries, topology identity, updates and intermediate
flows before candidate activation. The existing control archive is not that
full capture. Numerical and physical limits remain OPEN; no candidate,
production, R11/R12, general transport changes or new physics authorized.
B04d/B05/B06/D remain NOT RUN; Phase 4 blocked, Legacy default and C closure
unchanged. No new commit for this diagnostic increment alone.
