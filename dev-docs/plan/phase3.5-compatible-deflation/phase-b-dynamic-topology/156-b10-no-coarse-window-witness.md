# B10-0032 — actual no-coarse window witness

Status: 0031a engineering checkpoint PASS; selected witness collected; numerical HOLD retained. Read [155](155-b10-independent-dispatch-checkpoint.md), [154](154-b10-low-seed-no-coarse.md), [matrix](../02-regression-matrix.md).

## Checkpoint verification

`AO-phase35-b10-0031a-20261210T224314Z-27784a53.zip`, SHA256 `35ff716715beb33a685f0cfe7576ef1a4fcb3e0b626e60c8448fdc3d53bba4a5`: CRC and 97 manifest entries verified; 53 normalized Git postimages match checkpoint plan. Reported all 984 Python (982 PASS/2 SKIP), five managed suites, diagnosis reproduction and two RW17 builds PASS, no Native launches by design. Local commit `aed18893900f20c4086da6480ee9c4c927692c87`; DLL `F16E76B99DD0D83841C682CE1350A58D714959B12840D0314ACC7D52168EE6F9`, MVID `b3b0b270-199e-41d4-86d3-6be1e2ba33a7` identical before/after. 77.579 seconds total. No B/physical closure or push inferred. 0031 runner failure remains historical.

## Specific unresolved question

0030 solve 1 (20/20 Pa) flow defect .91777123 Q is atmospheric-nonport dominated; 200 Pa rejection remains FAIL. `EnsureSorOmegaMap` uses connectivity extent capped by rounded `OmegaSweepFactor*sweeps` (10 for SOR24 with default .4), mean sky coupling and user settings. Actual omega and epoch operands were not exported. Do not change these settings, sweep budget, coarse support, guard/caps, ownership, physical model, or seed. No seed search. One additional Native launch is justified by new observations, not a repeat for a better verdict.

First selected DirectReference, only independent passive no-duct-basis, no joint groups, 250x250, two grilles: detach exact input before each of seven windows via the existing `Detach` function; retain existing window pressure/flow outputs and epoch transitions. Export additive `omega`, `windowWitness`, `epochTransitions` fields in first terminal receipt; other selected receipts unchanged. No new persistent observation state, callback, publication grant, production setting or transport change; no input copies unless selected. Fixed inputs alpha/pn/mask/response from the same terminal receipt and unchanged by existing authority; actual variable X/Z/beta/RHS captured for every window. Bounded witness is seven detached input copies, no arbitrary-map archive. A missing or inconsistent witness is a diagnostic collection failure, not a relaxed gate. A failure before Record retains existing failure evidence, no automatic retry.

Python validates coverage, exact represented coefficient/state continuity, terminal identity and finite omega. Detached Float64 red-black with exact two-port block replays the *frozen observed coefficient history* for actual omega and fixed diagnostic probes 1.6/1.8/1.9, each original 24 sweeps. Report actual vs predicted window flows and max pressure differences, terminal sparse reference. This is not a bitwise Native replay (Float32 arithmetic, guarded updates and endogenous choke history not reproduced), nor an approved new omega or general policy. If actual-map discrepancy is material, do not infer that alternate weights solve the live problem. Use evidence to decide whether a bounded numerical proposal is justified, retaining original screens, cost and negative evidence. No new physical screen.

## Execution

One C v1 R10OpenPassive ordinary direct RhsOnly SOR24, 20/20 Pa, Profile Off, zero warmup, 40 cycles (existing exact protocol), 960 sweeps, no initial/scheduled coarse. Independent terminal references 1/20/40 unchanged; first window capture and four frozen-history probes offline. 994 Python discovery tests expected (992 PASS/2 SKIP); five managed suites and RW17 build/deploy. Estimated 110–155 s inclusive based on 0030 107.105 s / Native 52.028 s, new bounded serialization and Python analysis unmeasured. No commit. Keep active-port numerical HOLD, generalized R01, selected B accounting, integrated A/B, production authorization OPEN; physical HOLD, D NOT RUN, Phase 4 BLOCKED, Legacy default.

## Reviewed result

0032 archive and actual detached replay verified; see [157](157-b10-no-coarse-schedule-screen.md). No Native qualification or omega-policy change.
