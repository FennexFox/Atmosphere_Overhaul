# B09-0009 — detached dynamic adapter initialization probe

**B09-0010 current:** [99-b09-native-initial-coarse-trial.md](99-b09-native-initial-coarse-trial.md). 0009 managed diagnostic PASS; bounded Native candidate pending; no cap/physical/production approval. Restriction rationale review is required, not arbitrary-limit preservation.

Read [97](97-b09-managed-initialization-probe.md), [95](95-b09-high-pressure-feasibility.md), [94](94-b09-r01-decay-contract.md). The owner approved bounded A-first feasibility, not a cap or coverage change.

## Integration issue and hypothesis

The existing DynamicGuardedSolve first window ends at sweep 4. Its
WindowInput intentionally has no coarse groups except at global 8, 16,
24. Merely transplanting the 0008 frozen probe into that window either
loses the initialization basis or adds an unintended correction at 4.
In a temporary source copy only, supply the existing full basis to the
first window for one strict initial coarse proposal, then disable the
window-local scheduled coarse action. Keep the epoch's original basis,
configuration and cadence unchanged. All later windows use unmodified
SolveAffine. No extra sweep, no alternate operator or physical reset.
The unaccepted seed inspection uses the same temporary 200Q absolute
core ceiling as 0008; pressure is still 2000 Pa. The proposed iterate
and every subsequent observed stage must satisfy ordinary 20Q. No guard
is changed in the repository or game DLL.

Use AffineDynamicSolve, DynamicGuardedSolve, DynamicOperatorEpoch,
AffinePortLayout and DuctPreparationIdentity from pinned source, with a
manufactured two-open-port packed response representing the exact frozen
Y/F0. Evaluator computes the represented law, not DuctNetwork.EvaluateFlows.
Lease ownership is a managed object, not a live map. Source arrays remain
unchanged; lease is rejected/retired on every exit. No publication path.

## Predeclared cases

- Ordinary 600 Pa: reject initial 20Q before any update.
- 600 Pa with initialization: six no-op updates, seven windows, one
  initialization, regular coarse at 8/16/24 only, unchanged epoch.
  Compare terminal to 0008 within 0.01Q and 0.2Pa; diagnostic only.
- 600 Pa with one manufactured RHS change at sweep 4: verify one changed
  epoch, six updates, identical cadence, ordinary observed envelope.
  This is not the actual choke/source callback.
- Synthetic 1600 Pa scaled frozen input with no-op updates: report
  terminal 6Q screen separately; not actual 1600 Pa admission.
- Fault after first update: verify rejection and caller invariance;
  managed lease retired, not a Native rollback proof.

Report completed windows/sweeps, initial interval energy, observed
scratch maxima, final pressure/flow, residual, epoch changes, exact
update and correction cadence, evaluator call count. Candidate rejection
is a finding, not an acceptance; unexpected negative-control behavior
is harness failure. Maximum 76 executed sweeps across five cases (three
24-sweep candidates plus four before injected fault), zero Native.

Only temporary copied source instrumentation and documentation. No
production change, game build/deploy or commit. Native integration is
next only if this diagnostic supports it; retain the first-only 64Q
historical protocol and its evidence without rewriting its meaning.
1600 Record accounting and actual 4000 envelope remain separate.
A/B and generalized R01 OPEN, physical HOLDs retained, D NOT RUN,
Phase 4 BLOCKED, Legacy default.
