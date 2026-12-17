# 129 — B10-0004 live cycle failure containment

Status: prepared, NOT RUN. Legacy default. Generalized R01 and integrated A/B
OPEN; physical HOLD, D NOT RUN, Phase 4 BLOCKED. No new numerical limits,
solver selection, production recovery, or high-pressure arm.

## 0003a evidence review

`AO-phase35-b10-0003a-20261210T045318Z-1ce291c7.zip`, SHA256
`9fa94bc4fa9ca82cf759c9ea842054dbd3d71c4912aa626ceb9262d4a4088425`.
936 Python PASS / 2 SKIP, five Managed suites, 22/22 RuntimeRegression,
RW17 Release build/deploy and two nominal paced R10 arms 40 each PASS.
Loaded MVID `d7252998-13e5-4ea8-9c89-9edd49d4c8f3`.
Both clocks reached 241, 240 producer ticks each; affine original numerical,
regional and physical screens PASS. 48.035 s Legacy, 57.029 s affine; total
153.3 s. No claim of full physical approval. Prior 18 cumulative paths are
revalidated without reapplying earlier patches. Streaming launcher stdout
and stderr with byte-preserving log and immediate flush restores the previous
warmup/measurement progress; no C# progress changes.

## Scope and why

The 0003 nominal tests do not exercise actual fault containment. Reuse exact
C v1 R10 200 Pa affine (v6-r10-aggregate) PreTickV1 authentication. Add a
single explicitly selected isolated fault probe with two stage values; no new
geometry, pressure protocol or production setting. The existing pre-tick
status gate previously replaced a worker exception with a generic assertion;
preserve the original exception after settlement, before collection. Existing
non-paced paths unchanged. The probe selection is copied into the worker
at launch, never read from the environment during the solve.

* AfterQueue: throw immediately after actual Finish/thermal/queue publication
  (before worker snapshot). Expect Task Faulted, quarantine at tick_gate,
  queue still pending, zero completed/synchronized cycles, no next solve.
* AfterDrain: throw after actual CompleteDuctsMainThread (including drain)
  and before completedSteps / synchronization / temporal gas completion.
  Expect worker RanToCompletion, quarantine at paced_collection, queue empty,
  zero completed/synchronized cycles, no next solve. Gas state is already
  mutated; queue empty is NOT a complete gas ledger or proof of restoration.

In both cases require exact original cause in bootstrap and terminal failure
reports, settled-only inspection, retained Task reference status, unchanged
completion count, no observed sync, and exactly generation-1 Record/queued
receipts. Failures are expected aborted trials, never solver success. The
launcher only treats these exact validated aborts as expected, waits for final
run.json, and closes only its handshake-verified settled client gracefully;
no forced kill or retry on unexpected failure. A missing result or mismatched
receipt stops the batch and leaves client open. No live-worker timeout,
partial gas-species write, real save/reload or production checkpoint recovery
is proved. This is a bounded regression-only probe, not permission to
promote the fence or a generic failure-injection framework.

## Verification

Full Python discovery and five Managed suites, one RW17 Release build/deploy.
Three existing fixture launches on the same DLL: nominal affine R10 40 cycles
(240 producer ticks, original gates), AfterQueue and AfterDrain each one
attempted solve (24 sweeps each), zero completed fault cycles. Actual tick
counts for fault runs from evidence; no retries, no commits. Expected total
42 attempted solves / 1008 sweeps, 40 completed cycles. Preserve original
source-linked tests; add validator positive and negative tests. Follow-up:
review evidence then address actual operator/topology/resource admission,
not more fault variants unless needed to resolve a concrete boundary gap.
