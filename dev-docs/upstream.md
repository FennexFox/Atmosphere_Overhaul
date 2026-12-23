# Upstream coordination and dependencies

**Upstream coordination.** Existing issues cover [pressure instability](https://github.com/h7lu/Atmosphere_Overhaul/issues/2)
and [elapsed ticks](https://github.com/h7lu/Atmosphere_Overhaul/issues/8).
Added ambiguous saves and displacement to [the topology discussion](https://github.com/h7lu/Atmosphere_Overhaul/issues/9#issuecomment-7828362919).
Asked about [device accounting](https://github.com/h7lu/Atmosphere_Overhaul/issues/11),
[wall fan configuration](https://github.com/h7lu/Atmosphere_Overhaul/issues/12)
and [oxygen mixing order](https://github.com/h7lu/Atmosphere_Overhaul/issues/13).
The 4 to 1 displacement example is from the fork candidate. Upstream
behavior and maintainer intent are separate from fork decisions.

## Corrected Legacy proposal

[Upstream PR #16](https://github.com/h7lu/Atmosphere_Overhaul/pull/16)
(2026-12-23) proposes only the [corrected Legacy](ducts.md#legacy-room-correction),
one commit from branch `fix/duct-room-correction` (`1066617`) on upstream main
`ecb798d`. It replaces PR #10, the Recovery proposal, which is closed. Branch
`stage1/duct-recovery` is kept. The conclusion of the research is on
[issue #2](https://github.com/h7lu/Atmosphere_Overhaul/issues/2#issuecomment-7981920453).

Checked in game on RimWorld 1.7 against `ecb798d`, one 1x run per layout on
copies of Tiia: strong reversals per grille fell from 250-508 to 0-2 in quiet
play and from up to 363 to 0 with open vents, at the same solve time. Not
checked on this branch: 1.6 (no game DLLs), 2x and faster, save and reload.
Logs: `AO_DevTools/artifacts/trial-logs/cmp-uq-*.log` and `cmp-uv-*.log`.

## Upstream dependencies (parked)

**RimWorld 1.6 support and package layout.**
[Upstream PR #5](https://github.com/h7lu/Atmosphere_Overhaul/pull/5)
is open at `33bfabd` and already proposes both the WebGPU move and a
1.7-only layout. Its first commit (`8cf4e0a`) separates the WebGPU move
if both versions must remain supported. Develop already loads WebGPU from
the mod root and still builds 1.7 from 1.6 sources.

The owner expects the upstream maintainer back in January 2027. Plan
independent fork work in the meantime. Recheck PR #5 and #16 on feedback or
at the end of January. Silence during the absence is expected.

Keep the split layout until upstream merges a layout change. Then compare
the merged tree with develop, checking project and test paths, version
metadata, conditional Compat loading and native library lookup before
porting. If upstream declines or the proposal is still open at that review, return
any fork-only change to the owner.
