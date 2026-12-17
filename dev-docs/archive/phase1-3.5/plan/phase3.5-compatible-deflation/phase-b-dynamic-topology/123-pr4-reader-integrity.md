# PR #4 — bounded evidence-reader integrity (Review-0007)

Review-0006 PASS: 185/185 manifest, 32/32 postimages, Python 901 PASS/2 SKIP, five Managed suites, R11Open 40/40, v13 tracer 1/1. MVID `f8825fdd-2e60-49d1-a912-ba8cc709266d`; PR comment 7573928198. No Native I/O fault injection. The queue handoff fails closed only for the existing evidence path; no production rollback claim.

## Review dispositions in this batch

Accept the following non-inline findings after checking the current reader and producer contracts. These checks validate evidence identity/domain/coverage, not physical acceptance.

- Jet rollback: positivity and bitwise comparisons use finite represented binary32 rates (subnormals remain valid); null proposals are rejected explicitly. Jet and B06 aggregate rollback both reject completed thermo.csv rows, retaining optional or seed-only tables.
- Pacing: bound the pre-tick range before materializing it, using the existing 6-tick schedule; require the declared measurement target, completed count and target_reached reason.
- Selected accounting: reject missing/duplicate CSV headers, compare queue dt with the projection-use dt (relative 1e-7 serialization tolerance), reject a gas take without positive intake. Header-only gas receipts remain valid if no visits were expected.
- Legacy Jet: bind solver path and pressure scale pair within each witnessed cycle; permit legitimate variation between cycles. Both paced Jet arms must bind launcher MVID to loaded run MVID.
- Tracer: both single and repeat checks require unique enqueue ports; repeat thermal residuals are ordered by cycle and require each cycle exactly once.
- Projection: bounded read of CAP + 4-byte magic + 1 overflow byte, JSON Record units equal binary header units, skipped correction's port pressures equal post-block pressure in header order. Keep existing binary trailer and numerical checks.

## Verification and boundaries

Fifteen new unittest groups exercise malformed evidence and legitimate controls. Reuse immutable original archive bytes: Review-0005 projection and Legacy Jet; Review-0004a accounting; Review-0006 tracer; B09-0025 repeat. Replay relevant readers, not new Native simulations. A source-free patch must rebuild/deploy the identical Review-0006 DLL and MVID. Managed tests may be reused only after identity verification. This does not retrospectively upgrade historical evidence, alter numerical limits, require fresh physical experiments, or establish full conservation. Existing tests skipped by the owner's environment are not new PASS results.

## Remaining review work

Other non-inline findings still need individual disposition: B04/B05 candidate coverage and finite samples; R10 control ticks/residual domain; FanLong tables, port identities and finite values; standalone projection fixture scope; historical cadence and timing capture identity; passive RHS history, rollback outcome schema, control/Jet identity and monotonic clocks; archive identity/output protection; frozen/admission/control seed witnesses; other runtime marker I/O and redundant compact-flow work; remaining Managed test-quality observations. Review original comments for precise claims; some overlap and may be false positives. Do not silently discard them or expand physics scope. Legacy default; Integrated A/B and generalized R01 OPEN; physical HOLD; Phase D NOT RUN; Phase 4 BLOCKED. No commit/push until the logical review checkpoint.
