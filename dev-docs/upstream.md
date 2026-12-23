# Upstream coordination and dependencies

**Upstream coordination.** Existing issues cover [pressure instability](https://github.com/h7lu/Atmosphere_Overhaul/issues/2)
and [elapsed ticks](https://github.com/h7lu/Atmosphere_Overhaul/issues/8).
Added ambiguous saves and displacement to [the topology discussion](https://github.com/h7lu/Atmosphere_Overhaul/issues/9#issuecomment-7828362919).
Asked about [device accounting](https://github.com/h7lu/Atmosphere_Overhaul/issues/11),
[wall fan configuration](https://github.com/h7lu/Atmosphere_Overhaul/issues/12)
and [oxygen mixing order](https://github.com/h7lu/Atmosphere_Overhaul/issues/13).
The 4 to 1 displacement example is from the fork candidate. Upstream
behavior and maintainer intent are separate from fork decisions.

## Upstream dependencies (parked)

**RimWorld 1.6 support and package layout.**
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
changes substantially. #10 is the Recovery proposal, a draft on hold since
2026-12-23 ([comment](https://github.com/h7lu/Atmosphere_Overhaul/pull/10#issuecomment-7976709074)).
The owner decided the same day to propose only the
[corrected Legacy](ducts.md#legacy-room-correction) instead, from branch
`fix/duct-room-correction` on upstream main, and to close #10 once that PR is open.
