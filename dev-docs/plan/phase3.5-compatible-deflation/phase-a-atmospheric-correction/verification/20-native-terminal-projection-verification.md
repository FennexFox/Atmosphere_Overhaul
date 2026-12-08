# 08j: native terminal projection verification

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

## Evidence and verdict

`AO-0008i-native-terminal.zip`: 8/8 runs, 166/166 listed files verified,
no manifest warnings. Clean revision `f271df4530c09fbdec9967d76e0cd16b3ea5920d`,
assembly MVID `90e05286-8516-48b5-bc7a-ba381bfe4ef7`, one common prepared
C Default fixture. The predeclared (200,200) and (800,800) Pa seed pairs
both contain all four arms. Run `audit_native_terminal.py <export root>`;
all gates passed on the original archive and on the strengthened audit.
The unique isolated native replay accounts for 64,746 cell-stage outputs
(8 x 297 x 27 + 2 x 297 terminal outputs). This is not a replay of every
full-map or coupled sweep. In both pairs, all 51 preterminal isolated
pressure stages and all eight preterminal coupled snapshots are identical
between post-smoothing and terminal arms. Both terminal projections actually
applied in each run. Final affine flow and recording checks pass.

| Seed Pa | Isolated legacy E | Isolated terminal E | Duct baseline E | Duct terminal E | Duct baseline pressure RMS Pa | Duct terminal pressure RMS Pa |
|---:|---:|---:|---:|---:|---:|---:|
| 200 | 0.002319582171180054 | 0.0005506179427039384 | 9.518278939839601e-7 | 5.9834171635269924e-9 | 0.008559431345296001 | 0.0005378369118703975 |
| 800 | 0.03694626372941983 | 0.008766350694285668 | 1.6229823570378242e-5 | 1.4159410549096573e-7 | 0.035351783840277026 | 0.0026600122331612813 |

Exact stored energy gaps of terminal projection (not total solver gap):

| Seed Pa | Isolated | Conditional duct |
|---:|---:|---:|
| 200 | -1.1551945288148683e-11 | -4.803010229190835e-8 |
| 800 | -1.7619518231660275e-10 | -1.4802286098797688e-6 |

All four actual uniform shifts pass the dyadic storage certificate and
absolute signed-residual non-ascent. Duct residual RMS relative to baseline
falls from 4.1633502373938805e-4 to 3.6120208569454215e-5 (200 Pa), and
from 1.7187818112549158e-3 to 1.75547358521217e-4 (800 Pa). It increases
relative to post-smoothing alone, so the terminal projection does not
improve every norm. At 800 Pa absolute signed residual after terminal is
2.0297892628093962e-8 versus baseline 5.1163950298693806e-9 (not a strict
baseline signed residual gate). Each conditional duct reference holds its
own final external port pressure fixed. No full coupled conservation claim.

## Scope and next design gate

Close the restricted C Default SOR24 terminal experiment only. Do not
promote the new cadence to default. Additional projection is extra work;
identical counts of sweeps and coarse GS corrections do not establish equal
wall-clock cost. The frozen helper is capture-driven, limited to two regions,
not suitable for production hot-path use as-is. The third atmospheric region
and exterior port remain outside the projected supports.

For runtime expansion, first derive a bounded terminal proposal from the
current support classifier and coupled matrix (not frozen cell IDs). For
multiple coupled regions use the Galerkin constant-mode system Z^T A Z,
including the cross-port Y terms, or certified sequential block updates
with refreshed residuals; independently shifting interacting regions from a
stale RHS is not in general jointly energy-nonincreasing. Retain existing
storage guard, transaction/rollback semantics, exact final-flow recording,
and separate status accounting for terminal vs scheduled corrections.
Unsupported supports must retain prior behavior; no implicit Jacobi23
schedule change. Distinguish solver work from diagnostic capture (E4).
Use 07c/07d matched multi-aggregate control and existing R09/R10/R11/R12
fixtures to verify activation, skips, topology and energy safety; add longer
runs and physical/transport tests before promoting a default. A separate
same-build timing comparison without matrix/frozen trace is required.

This changes Python audit and documentation only. Four tests strengthen the
full preterminal history identity check; both projection application flags
are required for this fixed experiment. No additional native run is required
for this audit update. RuntimeRegression 371/371 and CoupledPressure 12/12
Python tests passed. C# compilation was not repeated for this audit-only
change.
