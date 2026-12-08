# B03b — Native nominal no-op verification (0039)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

## Evidence and provenance

Reviewed developer-run archive `AO-phase35-b03b-nominal-no-op-20261208T030823Z-dqmk6hty.zip`.
SHA-256 `7272209d9999cb641fbfdd212fdc4eec2c7a7b80a2a88c0b2ad1a4aa9f2dd45c`.
Base revision `29632fd7a93382f42420e8267a0ded770829ab80`, RW 1.7.5028 rev893.
AO MVID `ce850c05-7ade-45bb-b1bd-0237213f9695`; DLL SHA-256
`0f3476ce42a77598681cfdb3acd963003e347acef0c282acff677b79ae3b31c8`. Build manifest exit 0, errors 0, five
warnings. Outer manifest 20/20, inner manifest 54/54, expected source
identities 51/51 and staged build-source identities 24/24 match 0038.
Before/after source JSON, status, staged/unstaged diffs and untracked
inventory are bytewise identical; snapshot digests checked. Independent
Python regression suite 141/141 PASS. Independent replay of the actual
Native candidate export exactly reproduces the aggregate and both arm
reports. Raw DLL/save bytes and managed stdout not in the archive.

## Prior rejected nominal trials and correction

0037's two nominal attempts stopped before PrepareStep with
`B03b live pilot: pre-prepare ownership/state changed`. The nominal seed
and node initialization used 90883.6484375 Pa but the owned-map ambient
refresh still returned the low-pressure constant. 0038 switched that
return to the shared expected ambient selector and added a source-wiring
regression. Ordinary map pressure calculation and all solver/gate
parameters remain unchanged. Do not reinterpret the rejected trials as
successful projection or transport evidence.

## Actual nominal controls

Same initial represented operator and pressure/flow state, ambient
90883.6484375 Pa, C 12x12 rooms, 9x1 corridor, duct seed +1 Pa,
lobe difference 200 Pa. Both coarse ON, actual six coefficient updates,
seven solve windows and terminal probe. Separate unsplit fixed-operator
reference uses the same relaxation and Native affine evaluator.

| Measurement | SOR24 | WeightedJacobi23 |
| --- | ---: | ---: |
| Sweep count | 24 | 23 |
| Updates changing X/Z/beta/rhs/mx/mz/ms | 0 | 0 |
| Final epoch | 1 | 1 |
| Terminal reported change | 0 | 0 |
| Terminal multiplier drift | 0 | 0 |
| RMS unscaled residual (Pa-equivalent) | 0.036048468608039 | 0.0184881736207755 |
| Maximum unscaled residual (Pa-equivalent) | 0.683128096403664 | 0.998541708493576 |
| Fixed-reference pressure/flow bitwise match | PASS | PASS |
| Quality gates / Record / representation | PASS | PASS |
| Completed cycles / transport authorization | 0 / false | 0 / false |

Both first updates reset the candidate cache without any represented
coefficient change; this is not a new epoch. All seven weighted full-field
boundaries match independent replay. Native fixed-reference residual
comparison is part of the accepted reference proof; the external inspector
recomputes residuals and checks the pressure/flow digests, not a separately
implemented unsplit Native SOR solver.

Shared initial digest `c1963927684ab4b05c5188d581c19219eda4c7bf713d4e46e948d6d26425329f`.
SOR reference pressure/flow SHA-256:
`a1d3d7dba6872c1d3e4a02d22b325f4c9dc418aee32c50ca2158807b04a6ac7d` /
`180aaa3cf2fb14a0022b67010a3c9c59426185ef87abf6f642421154fba343de`.
Weighted reference pressure/flow SHA-256:
`4a15261195fa2159aaee0a3e9ed96ae2e8feadb56a9f35976c33c5476a4e13f0` /
`0f2d0c25355d8f52e9ef3fe6929915d1d8e1f3d5a35e547ea0a7999d945d0082`.

## Disposition and closure boundary

Accept both nominal no-op controls. All scoped B03b experiment gates
are satisfied: 0024/0032 Native projection, 0026/0034 scoped rollback,
0029/0036 bounded transport, and 0039 nominal equivalence. Original
unit Jacobi23 remains HOLD; no production approval or default change.
No live RHS/Z/sky transition coverage, topology mutation, nonzero F0,
open/sky/nozzle transport, long-term stability, physical accuracy,
tracer conservation, full-step rollback or performance claim follows.

Enter **closure review**, not final closure or B04. User additionally
requires a repository-wide document audit and update, standalone
technical summary and handoff, and cleanup of B03b temporary files and
structures. Preserve reviewable evidence and a reproducing revision
before removing any one-shot paths; keep reusable tests and maintain
regression safety. Separate functional changes, evidence and cleanup
commits. Post-cleanup build/regression and explicit scope review are
required before closing B03b. C stays closed; Legacy remains default;
source relocation remains independent; B04/B05/B06 and D not started.
