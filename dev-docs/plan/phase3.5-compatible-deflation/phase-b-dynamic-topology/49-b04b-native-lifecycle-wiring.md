# B04b — Native preparation/solve/Record/Finish wiring (0003)

> Historical B04 experiment record. Status, limits and commands below belong to their recorded trial, not the current next action. See [B04 closure and B05 entry](59-b04-closure-and-b05-handoff.md). Preserve all FAIL/HOLD/NOT RUN evidence.

Date: 2026-12-08. **0002 detached contract accepted; 0003 source-linked bridge
implementation prepared, Native runtime NOT RUN.** Read [47](47-b04a-topology-lifecycle-audit.md),
[48](48-b04b-preparation-identity.md), [45](45-b04-handoff.md), and the
[original B gate](../02-regression-matrix.md#b--dynamic-and-excluded-conditions).

## Accepted 0002 evidence

`AO-phase35-b04b-0002-20261208T062008Z-e9f1d7e1.zip`, SHA256
`f53267153b3fc38b137c7ab1b981c86e181c56555aab7f89e0afb8066072a2a8`.
All 33/33 manifest members verified independently; distributed patch matches,
7/7 actual normalized submitted post-image Git blobs match frozen plan,
reported 27/27 frozen identities and before/after build maps identical.
Developer-run 8/8 preparation, 29/29 C, 6/6 B02, 15/15 B03a and 7/7 B03b
managed cases (65/65), 144/144 Python; RW17 1.7.5028 rev893 Release, SDK
10.0.404, reference pack 10.0.15, zero errors and five historical warnings.
Built/deployed AO SHA256 `B518D65DC0EBF418EC30B66AE0EC736D1E58B737CB989C6C28D32AEC32779941`,
MVID `84ea0ffb-47dc-431e-a7d1-372cee42550b`. Build/DLL identities are
reported, DLL bytes/staged build tree not supplied. No independent .NET or
Python rerun in review. Branch `feat/phase35-b04-dynamic-topology`, HEAD
`15cdc92b225829a8123835649a23ffe63a0e82df`, accumulated 0001/0002 worktree;
no commit. Generated bin/obj are not source changes.

## Scope of 0003

Connect the accepted owner contract to actual Native boundaries, only for
`DynamicGuardedRequested` (existing isolated B03b dynamic request). The
one-shot fixture policy, passive F0 guard, topology limits, numerical sweep
schedule, checkpoints and physical equations remain unchanged. The old
collector's source pins are intentionally not rewritten; this is not an
authorization to run B03b-v1 evidence on changed source. A separate B04
versioned runtime protocol is still needed. No new player-facing setting.

| Boundary | Ownership |
| --- | --- |
| `PrepareDucts` | Existing path uses `PrepareDuctsCore`; opted-in wrapper begins before mutation, publishes only on successful prepared response; failure retires identity. |
| `SolveDynamicGuardedNative` | Outer wrapper acquires actual lease, passes actual generation to local epoch, retires lease on all failures including before inner checkpoint. |
| `checkTopology` | Existing checks retained; add exact prepared response identity, ordered port IDs and air stamp. |
| `DuctsEndSolve` | Existing numerical Record and checks, then mark receipt before injected Record fault. Inner recovery restores actual arrays; outer rejection retires token. |
| `CompleteDuctStepUnsafe` | Normal path detaches engine reference without invalidating receipt; Finish checks and consumes it before physical mutation. |
| `ClearDucts` | Existing quarantine/abandon boundary discards current lease/receipt, then clears engine reference. |

The owner stays engine-local across preparations. Graph identity is an object
reference, not a generation counter. The bridge is invoked under existing
engine ownership, not a synchronization primitive. `CaptureDynamicResponse`
requires prepared response and current enclosure/air stamps; a change after
preparation rejects rather than reconstructs inside a solve. It snapshots
ordered grille IDs/cells and the exact represented raw Y/F0 layout. It does
not certify native factor storage, pressure accuracy, SPD, physical state
rollback, or queued gas ownership. Gas scheduling, `TransferDuctState`, R08
pending/running gas race investigation remain unchanged/open. The Native
checkpoint is still solve-local after setup, not a full preparation rollback.
A failed preparation can have mutated its network; no success lease survives.

`FinishDucts` consumes the receipt before `FinishStep` writes; this does not
restore physical state if Finish throws. The subsequent transport and gas
handoff require separate evidence. Projection-only isolation clears the
receipt via quarantine rather than invoking Finish. An inactive or unsupported
explicit dynamic request still rejects under the old bounded policy; P08
remains open until general B04 dispatch is implemented. No unrestricted use
of the existing adapter is authorized.

## Gate for 0003

Source-linked `Tests/NativeDuctPreparation` compiles the real bridge and
identity helper with minimal engine/network field doubles. W01 repeated
prepare/Record/Finish, W02 prepare rejection and generation, W03 response/air
identity, W04 active replacement and Record rejection, W05 foreign/mutated
Finish and W06 ordinary path no owner allocation. Require 6/6, existing
65/65 managed, 144/144 Python, RW17 fresh build/deploy and exact staged
changed-source blobs. The tests do not execute the real Native caller
transaction or engineLock; actual callsites checked by RW17 compile only.
Do not infer Native approval. Author cannot execute .NET/PowerShell here.

The patch was assembled from exact reviewed Native contexts and full submitted
document bytes, not a full clone. The local script verifies original Git
blobs, derives postimages via an isolated temporary Git index (not the real
staging area), validates against applied worktree and built staged sources,
and retains complete changed source copies. No automatic commit/push.

Next after 0003 review: B04c represented affine reconstruction and layout
validation, including nonzero F0, duplicate/closed ports, multiple components
and support changes. Preserve original powered R05–R07 and stopped-fan R08;
introduce an explicit B04 Native evidence/dispatch protocol before any live
trial. No original numerical gate changed; C closed, A integrated acceptance
OPEN, Legacy default, B04 Native/B05/B06/D NOT RUN, Phase 4 blocked.
