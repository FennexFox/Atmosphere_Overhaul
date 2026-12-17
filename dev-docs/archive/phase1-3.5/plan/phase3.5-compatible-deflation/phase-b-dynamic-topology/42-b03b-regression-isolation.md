# B03b — verified evidence separation and regression isolation (0041–0042)

Status: historical cleanup protocol; 0041 and 0042 Native regression accepted.
See [0043 closure](43-b03b-closure.md) for final evidence and disposition.
The original planned gate below is retained for provenance. No production authorization.

## Accepted post-0041 evidence

Verified checkpoint HEAD `b5d346c7fcc18dfc6fb76513a9f3e79d6496e252`;
branch `feat/phase35-a-atmospheric-correction`; 0041 working-tree changes
were included in the actual build. Game 1.7.5028 rev893, SDK 10.0.404,
reference pack 10.0.15, DLL SHA256
`914d4c3189f7b4aebade335f00cbe17e8550aa9877ee098cc52a16a84115f40f`,
MVID `bda93a4b-15db-4b60-8c53-073b76a21cb6`. Build reported zero errors,
five existing warnings. All 617 exported text source/document member hashes
and normalized Git blobs match; 129 document-like members, no omissions
within exporter selection. The export excludes binary assets and generated
files and is not a complete Git checkout. All three runtime archives have
51 expected blobs and 24 build-source blobs matching the reviewed sources.

| Mode | Archive filename | SHA256 | Outer/inner member checks | Native arms |
|---|---|---|---|---|
| Nominal | `AO-phase35-b03b-nominal-no-op-20261208T032821Z-vgmx4rrm.zip` | `5b17772434d4016f90112bbb771a98d66c367618514684407ad2e6f8655e035c` | 20/54 | 2/2 |
| Weighted rollback | `AO-phase35-b03b-weighted-jacobi-rollback-20261208T033056Z-61krf99z.zip` | `c049ede46b3e033a357c2e8064dc46babd272dc5efe7d926fbcdbf582c13cab3` | 22/81 | 3/3 |
| Weighted transport | `AO-phase35-b03b-weighted-jacobi-transport-20261208T033316Z-yi2kytpn.zip` | `35357dd4ed58cc3584e377f16dab3001a8b641c6bc3e61731cc60b1729e4717e` | 18/31 | 1/1 |

Independent inspectors reproduce the three submitted JSON reports exactly.
Comparison to 0039, 0034 and 0036 respectively: every report field except run
ID is identical. This accepts 0041 separation, not a new numerical result.
Raw DLL/save and managed stdout are not included in these archives.

## 0042 retained versus retired

- Delete the compiled `LocalAtmosphereEngine.B03bManufactured.cs` one-shot
  manufactured probe. Remove the `UpdateChokeWithInputs` override entry;
  the previous normal caller supplied four null overrides, now read the
  same ambient/velocity/temperature directly. Preserve `ReconcileChokeReset`,
  signed RHS restoration, actual multiplier/face updates and all math.
- Retire `--manufactured-choke` and `-B03bManufactured`; retain the reserved
  environment field at `0`, reject a nonzero request rather than silently
  running another mode. Historical JSON parsers and synthetic controls
  remain able to replay 0013/0015. Reproduce the Native probe on the
  verified checkpoint above, not on the current launcher.
- Move seven remaining compiled B03b regression partials under
  `1.6/Source/AtmosphereOverhaul/Regression/B03b/`. Both projects use recursive
  source inclusion, but actual build staging must be checked. No namespace,
  wire, numerical or lifecycle change. Six moved files byte-identical after
  LF normalization; observer only removes retired entry and rejects stale
  request. Do not conflate this with shared 1.6/1.7 source relocation.
- Retain offline historical screens, independent inspectors and tests as
  reproducibility infrastructure, not active feature implementations. The
  pretransport screen contains shared reference code used by the current
  transport inspector. Retain the observer for matched Legacy/CoupledCoarse
  transport arms. Do not delete those dependencies blindly.
- Keep `DynamicGuardedSolve`, `DynamicOperatorEpoch`, `DynamicStateCheckpoint`,
  `GuardedPortBlock` and the Native transaction adapter. Its two-port passive
  fixture scope and experiment hooks remain explicit, not a production API.
  Generalizing the Native adapter is B04/B05 work, not a cleanup shortcut.

## Post-cleanup gate

Run managed GuardedPortBlock, DynamicOperatorEpoch, DynamicGuardedSolve and
DynamicNativeTransaction suites and all ten B03b Python modules. 144/144
Python tests pass in the exported-source review; three new controls check
retired launch, override and regression file layout. Build/deploy RW17,
verify fresh manifest and all expected source/DLL hashes, and ensure the
retired and old relocated files do not exist in build staging. Verify
`--candidate-transport` (three matched SOR24 arms),
`--weighted-jacobi-transport` (one approved candidate) and `--nominal-no-op`
(two arms). Require previous canonical projection digests, identical
numerical reports apart from runtime identities, and original limits.
No new fault campaign required by this removal: 0041 verified Weighted
faults and rollback implementation is unchanged by 0042. The older reset
probe remains historical; do not claim a new manufactured Native result.

This was the 0042 pre-result boundary. The six-arm post-cleanup Native gate
is now accepted in [0043 closure](43-b03b-closure.md); follow the [B04 handoff](45-b04-handoff.md)
only after closure commits. Preserve historical FAIL/NOT RUN and HOLD dispositions.
