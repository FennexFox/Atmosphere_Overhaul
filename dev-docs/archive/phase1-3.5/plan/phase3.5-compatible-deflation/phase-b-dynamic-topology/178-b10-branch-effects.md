# B10-0047 — What changes in play when choke histories diverge?

The [0046 comparison](176-b10-feedback-branches.md) found two stationary pressure fields. The relevant decision is whether switching schedules changes an existing game effect. Stop once the mechanism, magnitude and independent control are established. Do not infer a physically unique solution or tune the choke threshold.

## Measured effect

The X face at 5842 → 5843 belongs to a 297-cell roofed enclosure, fully open in the base geometry. Neither passive floor grille is in this enclosure. The face quantity from 0046 drives RecordChokedJets only on the choked branch. It is **not** a volume sent through DuctNetwork or the separate nozzle JetTransport. Pressure gradient and adiabatic storage precede restoration of the physical openings. ImprintChokedJets raises wind after damping and clamping. The next provisional step diffuses and advects velocity before wall-limited scalar tracing.

| State | Standard grille volume magnitude per step, m³ | Corridor peak before → after imprint, m/s | Next velocity peak, m/s | Max / mean absolute imprint effect on next temperature, °C |
| --- | ---: | ---: | ---: | ---: |
| 0029 historical control | .0015170334 | 4.344 → 82.562 | 8.960 | 1.393 / .01368 |
| 0009 SOR24 | .0015170334 | 4.337 → 82.580 | 8.958 | 1.397 / .01375 |
| Immediate G36 + 7 | .0015180115 | 4.763 → 4.763 | 4.757 | 0 / 0 |
| Predictor G36 + 10 | .0015173509 | 4.167 → 81.089 | 9.148 | 1.238 / .01269 |
| Cold stationary | .0015173642 | 4.603 → 4.603 | 4.598 | 0 / 0 |
| Choked stationary | .0015173642 | 3.939 → 82.485 | 8.975 | .835 / .01010 |

The choked cases directly changed eight wind cells. The two direct plateaus give the same duct volume, with equal and opposite grilles. The largest schedule-to-control variation in that volume is below 0.065%. Each one-step FinishDucts changed one temperature cell by about .044 °C and none in the corridor. The effect on gameplay is a localized wind impulse with a much smaller room-average thermal effect. A large temperature change at a single advected cell is possible. There is no claim about pawn or item movement. Preserve the historical 50 m/s corridor screen excursions and the 120 m/s cap. [0029](29-b03b-native-transport-verification.md) also observed different wind outcomes across solvers.

## What was observed and reconstructed

- The pinned 0009 projection stops after Record. The [driver](../../../../Tests/RuntimeRegression/audit_b10_changed_epoch.py) sends its own stored states, including the stationary continuations, to a separate [RW1.7 component process](../../../../Tests/B10NoCoarseSchedule/ChokeOracle.cs). Each process rebuilds the enclosure and neutral eight-node, one-key passive network. Require exact enclosure masks, raw Y, F0 and scales before EvaluateFlows → Record → FinishDucts. Check GrilleQ and one-key outlet content independently with the existing mixing hold. The compiled Advect and DuctSpread writes are actual component outputs on reconstructed inputs. The harness never continues a stopped live transaction.
- Use the scalar Project gradient with represented faces, compiled wall cancellation, storage, EndChoke, damping, velocity cap and jet imprint. Bare floor damping mask .001 follows MapObstacleMaskBuilder. The constructor default 1 failed the historical comparison by .359 m/s. The corrected control reproduced **all 297** stored pressures and both velocity components exactly, including the 82.5622635 m/s jet. Its single-step accepted grille flow and substeps also matched. The historical operator has different coarse support, so use its own field. The archived final temperature differs from the reconstruction by up to .03571 °C. The archive lacks the complete source, wall, thermal and forcing history. Reconstructed temperatures use the measured pre-gradient field and pressure storage without unrecorded source corrections. Default node temperature and passive floor geometry are controlled inputs.
- For the next transport stage, compare the same post-storage, post-duct temperature with pre- and post-imprint wind. Use the archived final temperature for the historical control. Apply compiled velocity diffusion and advection, scalar conservation, wall trace limit, temperature advection and conservation correction. Use interval-scaled RW1.7 defaults for 0.2 s, no external wind forcing. No-imprint controls agreed exactly. This is a paired sensitivity test, not an observed second game tick, a conservative face-volume ledger, or a full energy budget. No gas queue, biological effects, other sources or repeated feedback cycles are claimed.
- Six 0044 no-coarse starts (20/200 Pa, solves 1/20/40) passed existing five accuracy checks and terminal magnitude in both schedules with shared workspace. Worst pressure max / scaled row max / flow error were 4.388 Pa / .01617 Pa / .010193 Q immediate and 9.609 Pa / .05830 Pa / .003125 Q predictor. A predictor preserves the initial SOR4 event and is the compatibility control for comparisons. Its larger pressure error and [cost](179-b10-scratch-cost.md) are real. There is no mandate to generate a jet on arbitrary inputs.

The B question of why wind differs on this witness is answered. Do not repeat a wind-only game trial or alter the model. Live work accounting, callback and transaction qualification remain distinct, as do other B fixtures and their selected accounting.

## Reproduction

Source base 0563494. Use the deployed RW1.7 research DLL SHA-256 `e264ffd1d8aeed1e2b1fd1e7ae75dbdb78accfc0cd7e70fb933ec05ca865f6cd`. The older 0046 local binary lacks PrepareDuctsCore. The optional 0029 control consumes the pinned projection and two transport binaries in the original result directory. See [176](176-b10-feedback-branches.md) for the 0009 archive and general comparison command.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:AO_TEST_HARMONY = "$HOME/.nuget/packages/lib.harmony/2.3.6/lib/net9.0/0Harmony.dll"
$game = 'C:/Program Files (x86)/Steam/steamapps/common/RimWorld'
$old = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression/20261208_104455_551_91b1e62c9482446db4113d5c8127f019/result"
dotnet build Tests/B10NoCoarseSchedule -c Release
python Tests/RuntimeRegression/audit_b10_changed_epoch.py (Get-Item ~/Downloads/AO-phase35-b10-0009-*.zip).FullName "$env:TEMP/ao47-ref.json" --compare-feedback "$env:TEMP/ao47-feedback.json" --engine "$game/Mods/Atmosphere_Overhaul_Dev/1.7/Assemblies/AtmosphereOverhaul.dll" $game --effects --transport-control $old
```
