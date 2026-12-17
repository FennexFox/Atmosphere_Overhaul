# Fork development notes

Start with the [contribution guide](../CONTRIBUTING.md). Keep new research notes on
develop. Record the tested revision, scenario, result, limitations and next decision.
Include the evidence needed to review a submitted change in its PR.

## Current roadmap and handoff

1. Stage 1 provides the source baseline at `1831b72`. Keep PR #10 review
   changes on stage1/duct-recovery and bring accepted fixes back through
   upstream-ready. Exclude fork default commit `c8931bd` from submissions.
2. Fork setup (steps 3 and 4) enables Recovery for missing settings, preserves
   explicit settings and restores an isolated [trial runner](../Tests/TrialAutorun/README.md).
   The RW1.7 Release build and AffinePortLayout passed. The runner compiled
   separately. Deployment, in-game measurements and full parity remain open.
   Leave the historical runtime harness and experimental build flags archived.
3. **Next, step 5.** Record baseline build and managed suite counts on develop.
   Split AtmosphereMapComponent by responsibility first, then LocalAtmosphereEngine.
   Isolate test readers, simplify the always-direct request and localize notices
   separately. Build and compare tests after each change. Stop on changes to
   behavior, save format or test counts. Preserve 1x Recovery and Legacy at
   higher speeds. No solver changes.
4. **Step 6.** Repeat the full managed matrix and the 3,600-tick 1x comparison
   with matched room and grille samples. Verify the WebGPU path and startup
   log on the test install before attributing differences to code.

Neither [PR #5](https://github.com/h7lu/Atmosphere_Overhaul/pull/5) nor
[PR #10](https://github.com/h7lu/Atmosphere_Overhaul/pull/10) needs to merge
before step 5. Keep the current folder layout. Handle the RW1.7 consolidation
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
