# B10-0005 — Affine resource preflight (prepared)

## Prior evidence

B10-0004 submission `AO-phase35-b10-0004-20261210T050519Z-e93ba20a.zip`:
223/223 manifest entries verified; 938 Python PASS / 2 SKIP, five managed
suites, RW17 Release deployment PASS (MVID `f0a1076c-f3c4-4f6d-9e8c-88d35f597bc9`).
40 nominal affine R10 cycles and two intended first-cycle aborts, 1008
reported sweeps, 251 producer ticks, 199.969 seconds. AfterQueue: faulted
local task, pending gas retained; AfterDrain: successful worker, queue empty.
Both: first exception preserved, settled, zero completed/observed/synced,
ContainPartialCycle. This is isolated containment, not rollback or gameplay
recovery. No additional failure fixtures are proposed here.

## Scope

Use actual input sizes instead of fixture names or ordinal as resource
criteria. Existing full-grille and compact-port limits are both 16 (not
interchangeable); duplicate active port cells count once in the block. Grid
262144, block 64 distinct cells, coarse 16 groups / 4096 members. No cap
increases, truncation, approximate substitution, or new physical thresholds.
The packed response bound follows from valid component packing; it is not a
new policy. Zero-grille / no active response remains a separate dispatch
problem; no successful solve is authorized here.

* `PrepareDynamicDucts`: before `PrepareStep` on currently requested affine
  paths only, check grid and full grille cap when core would prepare. After
  preparation, check packed response before lease publication. Native graph
  construction, earlier map preparation and provisional atmosphere mutations
  still precede this boundary. Rejecting here is not cycle-safe fallback.
* `AffinePortLayout` and `AffineDynamicSolve`: reject excessive or impossible
  packed response sizes before response cloning. Full component metadata may
  contain empty components; no new cap is placed on that dimension.
* `DynamicGuardedSolve.RunAffine`: validate actual array shapes and existing
  resource budgets before Detach and epoch snapshots; distinct block cells,
  coarse member count without overflow. Typed ResourceLimitException includes
  kind, actual and limit. Malformed inputs remain separate exceptions. This
  is a necessary condition, not acceptance; core row, factor, energy,
  terminal law and lease checks remain mandatory and unchanged. Passive and
  ordinary Legacy dispatch unchanged. No production authority granted.

Remaining gaps: early native graph construction/response allocation budget,
component metadata and aggregate candidate construction costs, state-based
initialization policy, numerical/physical acceptance outside existing trials,
independent production authority and safe failure/recovery policy. Generalized
R01 and integrated A/B OPEN; physical HOLD; D NOT RUN; Phase 4 BLOCKED.

## Verification

Existing five managed suites plus new AffinePortLayout resource tests: exact
caps, overflow-safe grid count, full vs compact grille count, impossible
packing, distinct block-cell union, group/cell cap, no update or evaluator on
rejected actual adapter calls, lease/caller pressure unchanged. Source-linked Native preparation checks
pre-PrepareStep and pre-publication rejection, no retained lease or consumed
generation. Exact-cap
helper checks do not assert operator validity. Full Python discovery, RW17
Release build/deploy, one existing nominal 200 Pa paced affine R10 40-cycle
run with original validators. 40 cycles / 240 producer ticks / 960 sweeps.
Do not rerun unchanged fault arms. No commit. Verify before moving to early
native resource planning and generic numerical selection. No new fixture.

## B10-0005 actual result

PASS: 167/167 manifest entries, 938 Python PASS / 2 SKIP, five Managed suites, RW17 Release and 40/40 nominal paced cycles (240 ticks, 960 sweeps); original numerical/regional/limited physical screens PASS. See [131](131-b10-initial-state-admission.md) for archive identity and next scope. No production or physical approval.
