# B03b — WeightedJacobi23 Native projection verification (0032)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

## Evidence and provenance

Reviewed developer-run archive `AO-phase35-b03b-weighted-jacobi-projection-20261208T021321Z-xhr2e7jv.zip`.
SHA-256 `642d99c254aa1cd88a80d0c61faa14bba3b6d70265226287619a43916013063a`.
Base revision `29632fd7a93382f42420e8267a0ded770829ab80`, RW 1.7.5028 rev893.
AO MVID `427233fc-0d85-481f-8a7d-09962b18c83f`; deployed DLL SHA-256
`37a6055afa96c9854b999715b995af0d7bce53ecd1bdc9ee21c3f105ed21b482`.
Build manifest: exit 0, errors 0, five existing warnings. Outer manifest
28/28 files, inner manifest 162/162 files; source identities 51/51,
staged build-source identities 24/24. Before/after source snapshots, tracked
and staged diffs, and untracked inventory match bytewise. Python regression
suite independently rerun 128/128 PASS. Replayed all six Native binary arms
using the 0031 independent inspector; recomputed report equals the supplied
`candidate-metrics.json` exactly.

## Accepted results

| Arm | Coarse | RMS (Pa-equivalent) | Max (Pa-equivalent) | Terminal relative change | Quality |
| --- | --- | ---: | ---: | ---: | --- |
| SOR24 | OFF | 0.0534761087822 | 3.14938096300 | 0.000938401091844 | PASS |
| SOR24 | ON | 0.0534757798502 | 3.14938096300 | 0.000938401091844 | PASS |
| Unit Jacobi23 | OFF | 0.737979177504 | 68.1272947930 | 0.219184204936 | HOLD |
| Unit Jacobi23 | ON | 0.737979178957 | 68.1272947930 | 0.219184204936 | HOLD |
| WeightedJacobi23 | OFF | 0.0620623296278 | 6.18229142641 | 0.0507666729391 | PASS |
| WeightedJacobi23 | ON | 0.0620624436876 | 6.18229142641 | 0.0507666729391 | PASS |

All six pass structural verification; four historical controls reproduce
0024 canonical v2 payloads exactly. Original Jacobi HOLD is retained, not
reclassified as PASS. Weighted weight is the represented binary32 value
0.6666666865348816. Both weighted v3 runs pass full-field independent
smoothing replay at all seven boundaries (14/14 total), direct block/coarse
energy and row checks, represented coefficient replay, exact final affine
Record and terminal state restoration. Both have six actual updates, each
changing three X faces/multipliers; final epoch 7, zero representation
mismatches. No live RHS, Z or sky-beta changes in these runs. 23 sweeps,
53/56 Native flow evaluations (OFF/ON), zero completed simulation cycles.
Quality gates remain RMS <=0.95 Pa, max <=38 Pa, drift <=0.10. The results
agree with 0030 detached predictions to the displayed precision; no schedule,
coarse support or tolerance change is required. The terminal probe is a
restored diagnostic, not an additional committed epoch.

## Frozen weighted projection references

Canonical SHA-256 covers v3 magic/version and the entire remaining payload
except execution MVID/run ID strings (same exclusion as 0024 v2 controls).
Retain these digests for the subsequent bounded weighted-path confirmation:

| Coarse | Canonical projection SHA-256 | Native evaluations |
| --- | --- | ---: |
| OFF | `d4793794985f0a22c1f2d27e579c0c67fde903fac06f713abb065a3ea83c0661` | 53 |
| ON | `8f93f1273cba0201608cd85e19573d340d80b034f2d1af0d23f7e397f73d816c` | 56 |

Recorded solver-unit flows (+/-) 0.007811928982101264 (OFF),
0.0007323359349056467 (ON). These are not physical standard-volume flow
rates until divided by FPerQ. Raw v3 binary SHA-256 OFF
`d4820d1062157f5a38327f39e8af538fe7922f7ad2184750c4d0b23a0e7f5ff7`, ON
`ea54cf35a8528e0b121351e29de6e958df50b1b58f019ef7a65d521d5fedce90`.

## Disposition and next increment

Accept WeightedJacobi23 Native projection/quality gate for this fixture,
both coarse variants. SOR24 approval unchanged. B03b remains open: next
reuse the existing rollback harness for weighted coarse ON Update4,
Scratch8, Record23, matching actual weighted success prefixes; then a
limited weighted coarse ON one-cycle transport confirmation bound to the
accepted v3 projection. Freeze expected evaluation counts from the existing
schedule (9 at Update4, 19 at Scratch8, 56 at Record23); independently
verify these against the success prefix before running. Reuse 0027/0028
physical gates, preserve historical 50 m/s exceedance reporting, and do not
expand into general transport redesign. Retain the outstanding nominal
no-op Native candidate control and closure review; no B04 entry yet.

This is projection-only evidence, not weighted rollback, transport,
performance or production approval. The archive does not contain raw DLL
or save bytes or managed stdout; no independent rerun of managed tests or
game compilation here. Existing detached RHS/reset proof is separate from
live X-only coverage. No C reopening, Legacy default switch, or common C#
source relocation; no automatic commit.
