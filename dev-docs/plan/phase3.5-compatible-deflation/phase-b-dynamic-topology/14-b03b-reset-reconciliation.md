# B03b — bounded choke reset reconciliation

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

> Historical protocol: the Native `--manufactured-choke` entry and override
> have been retired by [0042](42-b03b-regression-isolation.md). Reproduce the
> original experiment from the pre-cleanup checkpoint, not the current launcher.
> The reset fix and offline evidence readers remain.

## Contract and scope

Record 13 confirmed a stale represented operator after forced candidate cache
invalidation. Preserve that evidence as historical wire v1. This increment
changes the shared native choke update, not the cap law, solver selection,
coarse schedule, sweep budget or live stiffness divisor. The existing B03b
candidate rejection of nonunit reset is intentionally unchanged. C remains
closed, Legacy stays default. New RW17 compilation and native replay NOT RUN.

On a stamp mismatch (including a negative enclosure stamp), reconcile the
current represented operator **before** EnsureChokeCandidates discards the
old factors. Scan interior owner cells in row-major order, X then Z then sky;
this includes retained factors whose faces are absent from the new candidate
list. Every multiplier less than 1 gets its represented face or sky beta
restored to the current step base. For each face, use the actual represented
float32 delta df = base - face; if nonzero, update the existing RHS with the
same signed float32 stores and boundary convention as UpdateChoke:

- owner i: rhs[i] -= df * (0.5f * (v[i] + v[nb])) / h;
- neighbour nb: rhs[nb] += the same delta only for the existing interior test;
- sky: restore beta, no face-velocity RHS term.

Do not reconstruct unrelated RHS terms or assume a bitwise inverse of prior
rounded stores. Return the maximum relative factor recovery (1-old)/old
and ordinary subsequent update change. A nonunit reset thus signals repack
in the existing PackedSor path, even if the subsequent update rechokes the
same face. Unit reset leaves represented arrays untouched; a matching stamp
adds no full scan. This assumes the existing step-owned base and velocity
inputs remain valid. Rebuilding topology/base geometry within a solve, stale
unit factors inherited from other causes, actual packed cache behaviour on
natural topology events and arbitrary live candidate reset are not certified.
The scan is O(Size) only on invalidation; actual performance is NOT RUN.

## Frozen positive control

Same C save, game, four one-cycle nominal arms and detached synthetic inputs
as record 12/13. Keep the initial choke and recovery acceptance unchanged.
Force invalidation at neutral pressure as before, but now require a positive
change signal, unit factors, actual base face restored, zero represented
mismatches and RHS reconciliation. The independent wire v2 replay must match
every serialized state and returned change exactly. For this manufactured
case only, enforce |rhs_after - rhs_initial| <= 2^-20 * max(1, |after|,
|initial|) per row, to bound roundoff from sequential stored face corrections.
Retain the bitwise/reference checkpoint restoration checks. This is a
reconciliation control, not a complete pressure or transport solver proof.

Preview from all four archived nominal raw states (not new native results):

| Metric | Historical v1 | Predicted v2 |
|---|---:|---:|
| Target Z face 3037 after reset | 0.019594328478 | 1 |
| Target factor after reset | 1 | 1 |
| Representation mismatches | 4 | 0 |
| Reported change | 0 | 50.03517532348633 |
| Changed represented X/Z/beta/RHS counts | 0/0/0/0 | 2/2/0/3 |
| Maximum RHS difference from initial | not a fixed-path metric | 2.453998604323715e-8 |

Nominal observer wire v2 and manufactured wire v2 are distinguished from v1;
the updated inspector preserves historical v1 negative-control acceptance.
The new launch script requires v2 resetReconciled=true, not historical v1.
No acceptance thresholds in the existing physical regression matrix change.

## Verification and next gate

Python baseline 7/7, observer 15/15, manufactured 12/12 PASS. Added controls:
removed face/sky membership, overlapping signed RHS terms, boundary handling
and re-choke, unit reset no-op, v2 manufactured recovery and corrupt RHS
rejection. Original v1 full manufactured archive independently replayed with
all four historical defect dispositions unchanged. Full-source old/new Choke
blobs computed against the verified remote file plus patch 0012:
`d0427adb8ad0b3d30602d12da8a8669de22bb9de` ->
`b2cc4a725639e30492ae88e4cca9c8aa5e2cddf7`.
Other changed executable/test files reconstructed and old identities matched
record 13. Patch context check is not a full local worktree check. Native
compile, deployment, fixed-path replay, natural topology/packed integration,
low-ambient live fixture and candidate tests remain NOT RUN.

Run `python -m unittest test_b03b_baseline test_b03b_observation test_b03b_manufactured -v`
from Tests/RuntimeRegression, rebuild/deploy via AO_DevTools RW17, then from
repo root run `python .\Tests\RuntimeRegression\run_b03b_baseline.py --fixture-base "$fixtureC" --manufactured-choke`.
Review the resulting Downloads ZIP before authorizing a live candidate or
relaxing the reset guard. Preserve no automatic commit policy.
