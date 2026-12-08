# 16 — Frozen schedule holdouts (08f)

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

## Scope

Predeclared schedules: (8,16,24), (4,12,20), (5,13,21), (6,12,18). Each uses 24 SOR sweeps and three coarse corrections. All scheduled interventions are offline arithmetic, not native acceptance replays or timing comparisons. The strict gate stays open.

## Evidence

- Native export SHA256: `f3ca9eba35fab86b26e8ea7d1bec9c7181acbc404617d1d4b233321c29f76834`.
- Revision: `d9878ef9e4cf90d7a456c8f956c03c13e19f7bb0`; MVID: `aa295d83-47b8-42a2-a889-0fb42f296dc7`.
- All 123 manifest files verified; three matched clean Legacy/Candidate pairs passed the frozen reference and atmospheric support/correction validators.
- Recursive replay: 48,114 cell outputs matched (144 sweeps and 18 corrections across six runs). NumPy binary32 arithmetic uses separate operations at the original rounding boundaries, with independent rational spot checks at sweeps 1,8,16,24 (7,128 cells); binary64 coarse arithmetic follows the existing replay. Exact dyadic energy-gap comparisons use the captured row weights.
- The original training and all three pressure holdouts share the same operator fingerprint `4e98eccab9aeb2e9836a0281aeb6824d93144f770f552b073e001b1495496a77`. Input fingerprints differ.

## Native-input offline comparisons

| Pressure | Schedule | Gap vs original Legacy | Gap vs matched schedule Legacy | Original PASS | Matched PASS |
|---:|---|---:|---:|---|---|
| 50 | (8, 16, 24) | 3.0508530342e-10 | 3.0508530342e-10 | False | False |
| 50 | (4, 12, 20) | -1.1254818896e-04 | -8.2657973919e-10 | True | True |
| 50 | (5, 13, 21) | -1.1185760919e-04 | -1.6972673780e-09 | True | True |
| 50 | (6, 12, 18) | -9.9358239473e-05 | -1.0527876155e-09 | True | True |
| 400 | (8, 16, 24) | 2.5563742192e-07 | 2.5563742192e-07 | False | False |
| 400 | (4, 12, 20) | -7.0550129813e-03 | 1.0407962348e-07 | True | False |
| 400 | (5, 13, 21) | -7.0180178476e-03 | 6.9156652017e-08 | True | False |
| 400 | (6, 12, 18) | -6.2141451829e-03 | -2.1050183906e-08 | True | True |
| 800 | (8, 16, 24) | 8.1850833430e-07 | 8.1850833430e-07 | False | False |
| 800 | (4, 12, 20) | -2.8179912859e-02 | -1.5390158235e-07 | True | True |
| 800 | (5, 13, 21) | -2.8033719467e-02 | -8.2355390702e-08 | True | True |
| 800 | (6, 12, 18) | -2.4817146959e-02 | -5.1755357891e-08 | True | True |

The three alternatives beat the original Legacy schedule on all three initial pressures. In particular (4,12,20) reduces energy error by ~76.2–76.3%. But (4,12,20) and (5,13,21) fail the matched-schedule sign at 400 Pa. The fixed schedule is not a general dominance guarantee. The predeclared four artificial SPD systems also contain a counterexample to (4,12,20) versus original Legacy. All 24 native-input offline combinations have zero observed sweep or correction ascents.

## Next independent-operator holdout

Collect **Legacy-only** FrozenPressure evidence at C geometries (11,13,11,1) and (10,14,17,1), both with 200 Pa lobe and duct inputs. Each preserves the 297-cell isolated support (2*w*h + length*width). This avoids relaxing the native FrozenCoupled default geometry guard. Verify actual Native PackedSor history and replay the original endpoint before evaluating candidate arithmetic on that operator. Require distinct fingerprints from each other and the training operator; reject missing runs or incompatible capture. Candidate acceptance on these new geometries is not established by this experiment.

Run `python Tests/RuntimeRegression/audit_schedule_holdout.py --native-root <extracted export>` for the pressure holdout or `--geometry-root <extracted export>` for the predeclared new geometry holdout. No C# changes or new solver defaults are included.

The strict Legacy energy non-regression gate remains open until the selected schedule is implemented and validated natively; numerical superiority across arbitrary operators is not established. No timing, physical accuracy, duct-wide or multicycle guarantees are implied.

## Independent geometry results and offline phase disposition

- Geometry export SHA256: `dbe8a0c2c52b924d923c29fe3e9dfcbfe41b00590345e91ae445eeb91c1886db`.
- Same clean build as pressure holdouts. Both completed, with 40 manifest files verified. The export contains only the two measurement runs, not the preparation runs. The mixed base-save hash warning is expected for independent geometries; the audit permits only the exact manifest-derived warning in geometry mode and checks each launcher base identity. All other warnings remain fatal.
- C1 (11,13,11,1): 13 aggregates. C2 (10,14,17,1): 19 aggregates. Both have 297 cells, complete history (51 stages), and 8,019 recursive Native Legacy cell outputs reproduced each, including exact rational spot checks at four sweeps. The previous 16-aggregate Python cap is preserved by default and explicitly extended to 19 only for these two geometry holdouts. Native C# `RestrictedAtmosphericCorrection.Propose` bounds aggregate count by cell count, not 16. No Native scope guard is changed.
- Operator hashes: C1 `88fedebf57aea60f59c793bca06804fa9a50b63785e23918fc3b9c4773b12947`; C2 `9c54485e2dc7ab5b20f012d318e5d5f882f561a853d666c24eda674c2f7089fe`. Cell layouts and aggregate sizes differ independently of absolute cell indices.

| Geometry | Schedule | Gap vs original Legacy | Gap vs matched Legacy |
|---|---|---:|---:|
| C1 | (8,16,24) | +1.8777417991e-08 | +1.8777417991e-08 |
| C1 | (4,12,20) | -8.7645604454e-04 | -3.2853422228e-09 |
| C1 | (5,13,21) | -8.7539741782e-04 | -1.1227430414e-08 |
| C1 | (6,12,18) | -1.0602400340e-03 | +7.4942160870e-09 |
| C2 | (8,16,24) | -1.9483232339e-07 | -1.9483232339e-07 |
| C2 | (4,12,20) | -3.7978106264e-03 | -1.0653910382e-07 |
| C2 | (5,13,21) | -2.9339984262e-03 | -1.4816737781e-07 |
| C2 | (6,12,18) | -3.1582872147e-03 | -1.6745424755e-07 |

Across the 16 geometry-input offline paths, no observed sweep or correction energy ascent (384 sweeps, 48 corrections). Only Legacy was executed natively on the new geometries; Candidate paths are unconditional arithmetic interventions, not native support/admission/rollback evidence.

### Decision

Advance (4,12,20) as the first *experimental* Native schedule, not a production default. It wins against original Legacy on all six actual frozen inputs (training plus five holdouts), and 3/4 synthetic inputs; its same-schedule result is 5/6 on actual frozen inputs and 4/4 on synthetic inputs. The 400 Pa matched comparison and the weak-face synthetic counterexample remain explicit failures. It has the best worst-case relative improvement across the two geometry holdouts among the three alternatives (approximately 37.54%, vs 29.00% and 31.22%). This selection is empirical and not a dominance guarantee. All three alternatives use the same 24+3 work counts, not proven equal wall-clock cost. A schedule-only optimization benefits Legacy too; do not attribute that improvement exclusively to MultiAggregate.

Close the offline exploration work package, not the strict Legacy gate. Next implement opt-in Native scheduled correction in the supported frozen domain, retaining original Legacy dispatch and default schedule; require original baseline and experimental Candidate from one clean build with identical operator/initial pressure/omega, complete history and actual correction acceptance/rollback records. Validate energy signs against unchanged Legacy and separately report matched schedule arithmetic; preserve strict original gate. Then consider extending the native frozen support contract to new geometry explicitly, and validate runtime MultiAggregate A/B/C with its own coupled paths and Jacobi budgets before any default change. No performance or physical accuracy claim is made here. E4 is separate.
