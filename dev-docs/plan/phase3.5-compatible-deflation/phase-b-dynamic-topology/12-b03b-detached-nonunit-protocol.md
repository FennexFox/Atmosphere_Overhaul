# B03b — detached native nonunit transition protocol

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

> Historical protocol: the Native `--manufactured-choke` entry and override
> have been retired by [0042](42-b03b-regression-isolation.md). Reproduce the
> original experiment from the pre-cleanup checkpoint, not the current launcher.
> The reset fix and offline evidence readers remain.

## Scope and prerequisites

Increment after 11-b03b-native-observation-verification.md. Nominal C remains
an existing-solver no-op control, with the same historical save, game version,
200 Pa seeds, 0 warmup, one measured cycle, Legacy/CoupledCoarse SOR24/Jacobi23.
The native dynamic candidate is NOT RUN; do not change limits, solver default,
production choke formula, matrix disposition, or closed Phase C.

This increment deliberately chooses the detached manufactured branch first,
not a new low-ambient live simulation fixture. The actual native choke update
body is shared with production. The original UpdateChoke entry passes null
input overrides, leaving the existing formula, cache reset and loop order
unchanged. The probe passes synthetic pressure, ambient, velocity, temperature
and cloned beta/RHS; it never installs these synthetic fields or changes the
actual ambient. Native faces, multiplier arrays and candidate cache are the
real mutation set inside a checkpoint. Restore their original identities and
bits even if the probe fails. The existing nominal terminal Record and
subsequent transport use only the original measured fields. This is neither a
new pressure solve nor a whole-cycle rollback experiment.

The separate opt-in `B03bManufactured` requires `B03bObserve`. The existing
observer validates request/scope before a solve. The new probe runs after
nominal terminal restore, before the final observation sample, only on the
single isolated measured cycle. Existing observer binary schema is unchanged.
A separate bounded `b03b-manufactured.bin` captures before/after represented
arrays, candidate stamps, actual change return and restored state. The
independent inspector binds it to the nominal binary's final restored state,
MVID, run ID, request and original header. The native checkpoint additionally
checks live pressure, velocity, temperature, recorded/working duct flow and
fixed-input state. No claim of complete map/tick identity is made.

## Frozen manufactured input and expected sequence

Select the first interior enclosed active face with represented conductance
at least 0.5, both endpoints interior, neither a grille port, in row-major
order, X before Z. Start only from an exactly represented unit-multiplier
state. Keep native dt, h, k, conversion, and base coefficients. Synthetic
ambient 2000 Pa, gauge depression -1000 Pa at downstream cell only; all other
gauge values zero. Temperature 20 C everywhere. Velocity 1 m/s at both target
endpoints in the selected axis, zero otherwise. There are no synthetic sky
holes. Pressure ratio is 0.5 with upstream absolute pressure >1000 Pa. Both
pressure ratio and uncapped demand are satisfied; pressure/velocity vectors
are local inputs, not physical fixture seed changes.

1. Nonunit update with synthetic depression: target multiplier >1e-4 and
   <0.1, actual face and RHS change, base*multiplier consistency retained.
2. Recovery: set all scratch pressures to zero, keep synthetic velocity.
   Target multiplier exactly doubles (binary32), still <0.2; signed RHS
   partially recovers, represented coefficients consistent.
3. Negative control: explicitly invalidate `chokeCandidateStamp` to int.MinValue
   while represented factors remain nonunit. Repeat the neutral update.
   Existing reset clears multipliers but leaves previously reduced face
   conductances/RHS. Expect reported relative change zero, at least one
   represented mismatch, no X/Z/beta/RHS change during reset. This is a
   manufactured cache invalidation, not a demonstrated live topology event.
4. Restore checkpoint; require exact bitwise array and reference identity,
   unchanged nominal final sample and fixed inputs. The stale representation
   must never reach transport or a candidate solver. Independent audit must
   match native array results (including float32 stores) and restore state.

If the reset negative control does not reproduce, stop and investigate; do not
silently change expected results. This protocol intentionally exercises the
known suspected defect; it does not fix it or prove its live occurrence.

## Reference preview before Native execution

Independent Python replay using the original four accepted observer binaries
from `AO-phase35-b03b-observation-20261207T224020Z-3lzrqz9w.zip` (same SHA256
as record 11), captured terminal state, and frozen synthetic inputs. All
four select face code 3037, Z, cell 1518 -> 1768 (250 x 250), base 1.
All predict identical numeric transitions:

| Step | Target multiplier | Actual target face | RHS at 1518 | RHS at 1768 | Returned change | Mismatch count |
|---|---:|---:|---:|---:|---:|---:|
| Initial | 1 | 1 | 0.000007366436 | 0.000007366436 | — | 0 |
| Nonunit | 0.009797164239 | 0.009797164239 | 0.990210235119 | -0.495182752609 | 0.990202844143 | 0 |
| Recovery | 0.019594328478 | 0.019594328478 | 0.980413079262 | -0.490372896194 | 1 | 0 |
| Forced reset | 1 | 0.019594328478 | 0.980413079262 | -0.490372896194 | 0 | 4 |

Four face changes (two X, two Z), three RHS stores per first/recovery step;
zero beta/multiplierSky changes. The CoupledCoarse initial candidate stamp
requires a harmless unit reset, while Legacy has already built its cache.
These are reference predictions, NOT native nonunit measurements. The
inspector replays native before/after state rather than accepting a summary.
Compare native nominal observations against record 11 again after rebuilding.

## Verification and developer execution

Python baseline 7/7, observer 11/11, manufactured 10/10 PASS in reconstructed
review context; four archived inputs previewed above. New RW17 compile and
all native manufactured experiments NOT RUN. Local worktree not accessible;
reviewed existing full source identities where available and exact remote
Choke hunk (full before/after blob IDs independently computed). Do not claim
managed compilation or native success from these tests.

Apply patch 0012 after 0011. Run `python Tests/RuntimeRegression/test_b03b_manufactured.py -v`,
plus existing baseline/observation suites. Rebuild/deploy with existing
AO_DevTools RW17 process; actual build copy source identities must match.
`python .\Tests\RuntimeRegression\run_b03b_baseline.py --fixture-base "$fixtureC" --manufactured-choke`
collects the existing four arms, with manufactured opt-in and independent
per-arm and bundle checks. The output archive defaults to Downloads; expected
status MANUFACTURED_COLLECTED. Do not commit until reviewed. Subsequent
increment: review real nonunit/reset/restoration evidence, then design the
separate live low-ambient fixture, native candidate gates and fault tests.
