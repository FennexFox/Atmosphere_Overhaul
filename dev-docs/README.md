# Fork development notes

Start with the [contribution guide](../CONTRIBUTING.md). Keep new research notes on
develop. Record the tested revision, scenario, result, limitations and next decision.
Include the evidence needed to review a submitted change in its PR.

## Handoff (2026-12-17)

[Fork PR #7](https://github.com/FennexFox/Atmosphere_Overhaul/pull/7) merged
into develop at `7d4a5ff`. Steps 5 and 6 are complete. From the sampled build at
`261546d` to the merge, only this index and `.graphifyignore` changed. Cut counts
and worker timings remain unverified. If required later, check external
measurement first and stop before adding production instrumentation.

**Next decision: upstream support for RimWorld 1.6.**
[Upstream PR #5](https://github.com/h7lu/Atmosphere_Overhaul/pull/5)
is open at `33bfabd` and already proposes both the WebGPU move and a
1.7-only layout. Its first commit (`8cf4e0a`) separates the WebGPU move
if both versions must remain supported. Develop already loads WebGPU from
the mod root and still builds 1.7 from 1.6 sources.

The owner expects the upstream maintainer back in January 2027. Plan
independent fork work in the meantime. Recheck both PRs on feedback or
at the end of January. Silence during the absence is expected.

Keep the split layout until upstream merges a layout change. Then compare
the merged tree with develop, checking project and test paths, version
metadata, conditional Compat loading and native library lookup before
porting. If upstream declines or the proposal is still open at that review, return
any fork-only change to the owner. Reassess if
[PR #10](https://github.com/h7lu/Atmosphere_Overhaul/pull/10) closes or
changes substantially. It remains open at `1831b72`.

## Fork setup and PR #7 evidence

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

## Historical research

Use the [Phase 1-3.5 research index](https://github.com/FennexFox/Atmosphere_Overhaul/blob/3799027c5ddc3d13b507646a1e7eb750652c1e4f/dev-docs/README.md)
on `archive/phase35-trial-final` for historical decisions, evidence and
scripts. All 450 archived Markdown files matched that revision by relative
path and Git blob ID before removal from develop. Historical instructions
apply only to that checkout.
