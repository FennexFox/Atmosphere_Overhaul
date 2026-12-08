# Phase 3.5-A: frozen coarse arithmetic replay (08c)

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

## Contract

This is a Python-only evidence audit. No production solver, dispatch, settings,
acceptance threshold or native execution behavior changes. Use the same clean
08a frozen pair and the 08a/08b validators as prerequisites. The isolated C
support consists of 297 cells, 11 aggregates, positive uniform storage, no sky,
no open crossing face or duct port, and no nozzle pumps in the default fixture.
The audit is intentionally limited to that support and the fixed 24-sweep path.

Legacy `DeflateEnclosures` accumulates storage residuals in aggregate BFS order,
then adds interaggregate faces individually and runs 24 double-precision GS
passes. The enclosure correction uses the rounded aggregate shifts, not the
rounded intermediate pressure. Both shifts are binary32 and are added in two
separate stores. Candidate `RestrictedAtmosphericCorrection.Propose` accumulates
cell residuals in sorted row order and groups off-diagonal faces by aggregate.
Its 24 GS passes and constant correction use binary64 shifts. It computes the
constant from the actual rounded intermediate pressures. The final proposal is
rounded once more. Candidate acceptance/support and energy diagnostics are
validated independently by the previous frozen validators before replay.

The replay uses binary64 Python scalar operations (separate operations, no FMA)
and explicit binary32 round-to-nearest-even stores. SOR uses the existing exact
rational binary32 implementation. Aggregate BFS is reconstructed from the
complete captured positive faces and verified membership. Each path starts from
its recorded *initial* pressure only; all 24 sweeps and 3 coarse stages feed
into subsequent steps without resetting to recorded intermediate states. Each
boundary and final endpoint is compared exactly (numeric float equality, signed
zero not distinguished). Candidate's recorded binary64 shifts and constant are
also compared exactly. This proves consistency of the observed isolated pressure
trace with these arithmetic models, not native backend identification, a
universal rounding-only proof, or a full duct/map replay.

## Results on 08a evidence

Revision `d52abf771b25bfe0aa0adc366f941a53bf8caef6`, MVID
`aa295d83-47b8-42a2-a889-0fb42f296dc7`.
Legacy run `20261207_123934_349_9deb10d001184fe09b604bd4b53ec529`;
Candidate run `20261207_124019_745_6c6820633b3c4fcc86fde8c5ba5352d0`.

- 48 SOR sweeps / 14,256 cell outputs match.
- 6 coarse stages / 1,782 cell outputs match.
- Both 297-cell endpoints match with no intermediate restart.
- Candidate's three sets of 11 aggregate shifts and three constants match.
- Exact gap remains positive: `67584662426476400553/618970019642690137449562112`
  (approximately 1.0918891106469207e-7 solver energy units).
- Strict Legacy energy non-regression remains **FAIL**. Propagation bound and
  pressure replay pass; neither waives that gate.

## Offline crossed arithmetic experiment

Starting with the same initial rows and omega, execute both SOR arithmetic
models with both coarse arithmetic models. These are counterfactual scheduled
arithmetic replays, not native runs or acceptance-gate proofs for mixed paths.
Compare exact dyadic final energy differences against PackedSor + Legacy.

| SOR | Coarse | Energy gap | Max pressure difference (Pa) |
| --- | --- | ---: | ---: |
| PackedSor | Legacy | 0 | 0 |
| PackedSor | Candidate | +4.260331343500808e-8 | 1.4305115598745084e-5 |
| Sor | Legacy | +1.1443114671681836e-7 | 2.2888184957992134e-5 |
| Sor | Candidate | +1.0918891106469207e-7 | 2.574920807774115e-5 |

The two observed paths are reproduced; changing SOR arithmetic alone does not
eliminate the positive gap. The two arithmetic interventions interact and
cannot be interpreted as independent additive rounding errors. The coarse
implementations also differ in accumulation/representation and constant-mode
calculation. No blanket causal attribution to final storage is warranted.

## Verification and next decision

Run `python -m unittest discover -s Tests/RuntimeRegression -v` (322 tests,
including 8 new) and `python -m unittest discover -s Tests/CoupledPressure -v`
(11 tests). Run `python Tests/RuntimeRegression/audit_coarse_arithmetic.py
<legacy-root> <candidate-root>` on the extracted original 08a evidence. The
JSON reports strict gate status separately from audit consistency. No new game
run is required for this change. Neither a production PackedSor substitution
nor a relaxation of the strict energy gate is justified by these results.
Next investigate a precision-controlled shared arithmetic experiment and an
explicit numerical improvement, with an exact endpoint energy comparison.
Any implementation change must be tested natively before advancing to E4.
