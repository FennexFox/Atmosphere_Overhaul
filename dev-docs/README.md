# Fork development notes

Start with the [contribution guide](../CONTRIBUTING.md). Keep new research notes on
develop. Record the tested revision, scenario, result, limitations and next decision.
Include the evidence needed to review a submitted change in its PR.

## Current roadmap and handoff

1. Stage 1 provides the source baseline at `1831b72`. Keep PR #10 review
   changes on stage1/duct-recovery and bring accepted fixes back through
   upstream-ready. Exclude fork default commit `c8931bd` from submissions.
2. Fork setup (steps 3 and 4) enables Recovery for missing settings, preserves
   explicit settings and provides a separate [trial runner](../Tests/TrialAutorun/README.md).
   Legacy remains the path above 1x. Leave historical build flags archived.
3. **Step 5 complete on refactor/duct-maintenance.** From develop at
   `21d8f98`, split the map component (`480e6dd`) and local engine (`115addc`),
   isolated diagnostic readers (`49a60a2`), folded the always-direct request
   (`b6d9f69`) and keyed the notices (`261546d`). No layout or save changes.
4. **Step 6 verification, 2026-12-17.** RW1.7 Release built at baseline, after
   each step and on repeat. All 12 managed results matched throughout.
   AffinePortLayout 79 and NativeDuctPreparation 17 (case-insensitive
   pass lines, including group summaries), CoupledPressure 3 groups,
   GuardedPortBlock 29, DynamicGuardedSolve 15, DuctPreparationIdentity 8,
   DynamicOperatorEpoch 6, DynamicNativeTransaction 4, AtmosphericSupport
   51 assertions, ElapsedTime Sources 46, MapAdmission 14 and Transfer 43.
   Sources and Transfer used the game Scribe assemblies.

The final stage-1 smoke log has no room or grille samples. For a matched
comparison, we ran the same external sampler on `21d8f98` and `261546d` with
copies of AO_Trial_Tiia. Both loaded WebGPU/FP32 from root `Native/WebGpu`
and restored Recovery at tick 5,212,987 with no pending cuts.

Both 1x runs advanced from 5,212,988 to 5,216,588 without Recovery faults or
quarantine. All 12 observation ticks matched (252 room and 84 grille
samples, identical keys and room cell counts). Using parity.py, the maximum
difference in mean pressure outside the freezer was 4.5 Pa (guide ~45 Pa).
Freezer pressure min/mean/max went from -324/661/1,457 to -219/475/1,386 Pa,
inside the historical -1,155 to 1,608 Pa span. The largest individual
differences were 1,273 Pa and 4.1 °C in the freezer, and 0.933 Q at a grille.
Neither run recorded cut counts or worker timings, so the historical
590-cut and performance checks remain unverified. Both logs contained the
same 22 startup error lines, including two existing AO_WallFan indicator errors. No new error lines appeared. Local evidence is under
`AO_DevTools/artifacts/duct-maintenance-261546d`.

**Next decision for the owner.** Review the sampled comparison before
integration into develop. If cut or worker parity is required, first establish
an external measurement path. Stop if it needs production instrumentation.
Keep the archive and submission branches unchanged.

Neither [PR #5](https://github.com/h7lu/Atmosphere_Overhaul/pull/5) nor
[PR #10](https://github.com/h7lu/Atmosphere_Overhaul/pull/10) needs to merge
for this refactor. Keep the current folder layout. Handle the RW1.7 consolidation
and WebGPU move separately. Reassess if PR #10 changes substantially or closes.
See the [original plan](archive/phase1-3.5/plan/phase3.5-compatible-deflation/07-post-pr-plan.md)
for the verification matrix. Current branch names and this handoff take precedence.

## Phase 3.5 archive

[Local research snapshot](archive/phase1-3.5/README.md) contains the original
documents and scripts. Historical relative paths may require the original checkout.


These links point to revision 3799027 on archive/phase35-trial-final. Its handoff, commands and
results apply to that checkout. Verify relevant findings on the submission branch.

- [Research index](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/README.md)
- [dev-docs/plan/README.md](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/plan/README.md)
- [shared working rules](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/plan/README.md#shared-working-rules)
- [handoff](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/plan/phase3.5-compatible-deflation/01-progress-and-handoff.md)
- [playability review](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/plan/phase3.5-compatible-deflation/05-playability-review.md)
- [owner decisions](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/plan/phase3.5-compatible-deflation/03-decisions-and-backlog.md#owner-decisions)
- [regression matrix](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/plan/phase3.5-compatible-deflation/02-regression-matrix.md)
- [master plan](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/plan/phase3.5-compatible-deflation/00-master-plan.md)
- [trial readiness](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/plan/phase3.5-compatible-deflation/trial-readiness.md)
