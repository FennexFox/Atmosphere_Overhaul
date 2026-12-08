# Phase 3.5-A — 08a results and 08b restricted SOR arithmetic audit

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

## Evidence

- Build revision `d52abf771b25bfe0aa0adc366f941a53bf8caef6`, MVID `aa295d83-47b8-42a2-a889-0fb42f296dc7`.
- Legacy `20261207_123934_349_9deb10d001184fe09b604bd4b53ec529`; Candidate `20261207_124019_745_6c6820633b3c4fcc86fde8c5ba5352d0`.
- Both completed one fixed frozen solve on the same 297-cell isolated C support. 41 archived file lengths and SHA256 values verified.
- `audit_roundoff_history.py` passed. 51 stage records per path, 24 sweeps and three corrections. Common input/omega and fixed operator checks passed.
- Exact endpoint energy gap `67584662426476400553/618970019642690137449562112` (+1.0918891106469207e-7); this exactly reproduces the 06a gap. Strict Legacy energy gate remains **FAIL**.
- Pair energy norm observed upper 8.55933904714686e-6; propagation bound 5.190644239521086e-4; energy envelope 2.332557519007764e-3. These are a posteriori bounds on observed implementation defects, not rounding-only bounds.
- Local defect norm sums: Legacy sweep 2.0375382037984206e-4, correction 1.8382609562047847e-6; Candidate sweep 3.126897476151281e-4, correction 7.825950009336632e-7.

## Independent SOR arithmetic check

Legacy dispatched PackedSor, Candidate CoupledCoarseSor. `audit_sor_arithmetic.py` models the source expression order with explicit rational nearest-even binary32 rounding after every arithmetic operation. Packed coefficients are formed with rounded omega/diagonal and multiplied by the face or constant terms. Unpacked SOR forms the Gauss-Seidel value then the relaxed update. Both use red then black and the captured fixed isolated stencil. The auditor runs the existing pair certificate first and verifies every sweep starting from its own observed input; zero mismatches required. Numeric binary32 equality does not distinguish signed zero. No claim about identifying which native backend executed or checking all intermediate values.

Actual evidence: 7128/7128 cell-sweep outputs agree per path (14256/14256 overall); all 48 sweeps match. Six new manufactured tests and existing suites passed in the analysis environment (314 RuntimeRegression, 11 CoupledPressure tests). No native changes or new game runs are required for this observational increment.

## Outstanding gate

Exact sweep replay is consistent with rounding/operation-order explanations for the sweep defects, but does not reproduce the six coarse corrections or establish rounding-only attribution of the complete solve. The positive exact endpoint gap is not waived. Next investigate the independent native coarse arithmetic replay (legacy shift cast/constant shift/apply ordering vs candidate detached proposal), then run a controlled same-sweep-path comparison if needed to isolate the effect of coarse policy. A common-path diagnostic is not a replacement for the original Legacy comparison. No change to acceptance tolerances, dispatch, solver defaults, or E4 scope is made here.
