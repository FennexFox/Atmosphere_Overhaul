# Phase 3.5-A increment 0003 — restricted atmospheric support

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

Status: implementation candidate, native build and runtime NOT RUN at patch
authoring. Baseline: local E1b `e286831d086e221c4c80c99a828a836bac588e66`.
This increment does not apply any pressure correction or change defaults.

## Classifier contract

The pure source-linked `RestrictedAtmosphericSupport.Classify` reads the
actual enclosure and aggregate ranges, reverse maps, masks, coefficients,
physical pre-vent, vent-adjusted pre-choke, and effective face weights,
all grille cells (even closed or duplicate), nozzle endpoints and inlet
footprints (even zero request), and the actual coupled group map. Native
ranges and reverse maps must be mutually complete, disjoint and valid.
Each aggregate must belong to exactly one enclosure. Malformed global
inputs throw; the observation session records failure, not convergence.

Only complete connected, interior roofed enclosures with positive uniform
alpha, zero beta, finite states and finite positive float row diagonal,
no crossing face in any of the three face arrays, and no device or coupled
group overlap are eligible. Shared face slots imply symmetry of the
effective row graph. The initial cap is 4096 cells per enclosure, with an
explicit `cell_limit` reason. This is a conservative engineering limit,
not a model constant. Decisions return detached sorted full cell and
aggregate lists. Re-evaluation does not rely on cached membership stamps.

## Native observation

Under the existing explicit FrozenCoupled capture only, snapshot physical
faces before vent/choke and run the classifier at each actual coupled
correction entry, using the existing actual native system and groups.
No new observer is attached when capture is disabled. No call to rebuild
enclosures or a separate coupled basis is introduced. The E1b sidecar
gets an additive `supportAudit` field at each `before` snapshot. It
reports all enclosure IDs and reasons and full lists for the declared
isolated fixture component. This evidence is required by the separate
`inspect_atmospheric_support.py` CLI; old E1b archives are intentionally
not PASS under that new CLI. Other eligible enclosures are not asserted
to be validated by the fixture. No new schema semantics are imposed on
the existing coupled inspector.

The C Default fixture must select exactly its 297 A/B/corridor cells,
11 actual aggregates for the current geometry, and reject the 35-cell
duct enclosure. A successful runtime check requires the existing E1a/E1b
validators and the new audit validator. Check all 8,16,24 sweep entries.

## Local verification

Run the new source-linked C# project and Python tests, then rebuild and
run one C Default CoupledCoarse, FrozenPressure + FrozenCoupled, one-cycle
replay. Run `python Tests/RuntimeRegression/inspect_atmospheric_support.py
<run-root>` before exporting. Preserve failure evidence. This diagnostic
test alone does not exercise native dynamic topology, nozzles, or
closed-grille scenarios; manufactured tests cover their exclusion inputs.
No full-map reference or physical budget claim is made.

## Next increment

After source-linked and native audits pass, integrate the restricted
atmospheric correction as an opt-in variant. Use actual physical,
pre-choke and effective faces from the same solve; classify at a current
operator version and handle the no-coupled-basis case explicitly.
Do not assume the current observation adapter is a production hook:
it only runs where an actual E1b basis exists. Define fail-closed
behavior for invalid input, dynamic coefficient changes, and any
unavailable device membership before enabling writes. Assemble the
aggregate Galerkin system and sequential constant-mode correction,
validate actual float energy and signed residual, and retain both
original solver modes. No algorithm changes in this patch.
