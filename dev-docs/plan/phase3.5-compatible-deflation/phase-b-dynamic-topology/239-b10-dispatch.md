# B10-0109 — independent bounded selection

## Delegated implementation under 0099

[238](238-b10-bounded-cadence.md) selected through a regression trace.
Separate permission to request the route from the backend choice during
a cycle. No change to Legacy or ordinary opt-in defaults.

- The isolated issuer supplies an immutable request. The selector sees
  capabilities and limits. It assesses registry and graph before consuming
  sources, returns inactive without a solver lease when applicable, and
  reports rejection to the issuer. Never switch after mutation.
- Capture the backend on AffineDispatch and retain it on graph binding.
  Limit bounded selection to the existing WorkingOnly passive and fan
  envelopes, 20/6 and 40/4 Q respectively. Exclude sky, Jet, detached high
  seeds and diagnostic protocols from this route. Preserve their prior
  paths and outstanding gates.
- Capture powered fan and ordered grille IDs and the effective open mask
  by value. Recheck at binding, after preparation on the main thread and
  against the prepared openings. Reject stale identities even if counts
  still agree. A stopped request must not infer zero spin from zero target.
- The worker selects the bounded algorithm and port evaluator from its
  dispatch. Direct and MIC have separate work checks. Require strict
  stores with no Immediate-only retention. Preserve callbacks, actual
  final flow, Record ownership, Finish matching and containment. Existing
  observers still check their own fixture contracts.

## Verification boundary

Base 2e0e4e0 plus these changes. Run NativeDuctPreparation and AffinePortLayout
in Release with and without `-p:B10BoundedDispatchTest=true`. Dispatch tests
use a stub graph. The source-linked kernel exercises trace-free passive
and powered inputs including a connected closed grille, duplicate incidence,
terminal evaluation and injected failures. RuntimeRegression checks ordered
commands and source ordering. These tests do not exercise live edits,
queue acceptance, a user-facing activation path, or whole-cycle recovery.
The development issuer remains isolated. No game launches here.

Both Release RW1.7 variants built, six default and five opt-in warnings.
Both variants of the two managed projects passed, as did 28 regression
groups and Python discovery (1,059 tests, two skips). Independent review
identified a callback gap. Recheck the bound graph after StepPreparing
before draining inputs and again after preparing the launch. Guard source
order in tests. This does not yet prove live edit recovery. Reject a dirty
established fan graph on this development route pending identity transfer
evidence. Do not treat loss of the fan as inactive selection.
