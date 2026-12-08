# 08i: opt-in terminal constant projection experiment

> Historical design/experiment snapshot; the [current Phase 3.5 handoff](../../01-progress-and-handoff.md) owns live status and subsequent entry gates. Do not reinterpret historical failures or repeat closed gates without a new defect.

`-FrozenTerminalProjection` requires `-FrozenPostSmooth`, which already requires
restricted frozen C Default SOR24, coupled and atmospheric correction capture.
The default and 08g arms are unchanged. After the 24th sweep, before the
existing final exact flow refresh and transport recording, propose one uniform
constant shift for each of the two captured complete closed enclosures (297
isolated and 35 duct cells). This deliberately does not change the other
163-cell atmospheric region, exterior port or any other map cells. Do not
interpret the result as a general terminal solver or a full-map conservation
certificate. The full 3 coarse corrections and 24 SOR sweeps remain; this is
extra work, not a matched-budget performance experiment.

For a uniform direction, internal symmetric faces cancel from the signed
residual. Use storage and base RHS terms, plus the internal grille's affine
flow and diagonal Y term for the conditional duct equation, holding its
external port fixed. Round the ideal scalar to a power-of-two storage grid
covering both endpoints, require exact TwoSum and binary32 storage, enforce
the pressure shift cap and a conservative binary64 cancellation margin. A
zero/unrepresentable/uncertifiable step leaves the original array unchanged.
Both proposals precede writes; rollback the experiment on capture exception.
The final shared exact-flow refresh remains the only transport recording.

The independent Fraction certificate reconstructs the line numerator and
curvature from original serialized values and checks uniform actual deltas,
exact energy non-ascent, absolute signed-residual non-ascent, and the nearest
representable lattice target. A native conservative rejection of an otherwise
representable expected step does not pass the experiment. Validate unchanged
exterior pressure, operator, recorded and working flows before final refresh.
Record a distinct terminal snapshot and 52nd isolated history stage. No
existing coarse diagnostic count is changed. No relaxed thresholds.

Offline: `audit_terminal_guard_replay.py <08g export>` translates the scalar
helper to Python and verifies all 8 projected supports on the 4 observed
post-smoothing endpoints. This is not C# compilation or execution. The exact
isolated energy deltas are negative (about -5.78e-13 to -1.76e-10), and the
conditional duct delta is -4.8030e-8 in each case. Existing 08g audit still
passes on all 12 original native runs. `audit_terminal_projection.py` retains
the distinct offline endpoint experiment documented in 18.

## Native evidence contract

Predeclare two seed pairs `(duct Pa, lobe Pa)`: `(200,200)` and `(800,800)`.
Each uses Legacy, baseline Candidate, 08g PostSmooth, and 08i Terminal, same
clean build and same prepared C fixture. This changes duct pressure in the
second pair, unlike 08g. Eight runs total. Verify export, all existing
validators and isolated replay, exact stored projection, preterminal native
trajectory equality of post/terminal arms, exact final port flow recording,
and strict isolated final energy non-regression vs original Legacy. Also
require conditional duct energy, residual RMS and pressure error RMS no worse
than baseline. Signed residual is checked by the exact scalar certificate;
conditional reference for each endpoint fixes its own outside pressure.
`audit_native_terminal.py <extracted export>` returns nonzero on gate failure.

No C# compile or native test completed in the offline environment; require the
source-linked CoupledPressure C# test group and actual game runs. Schedule
separation remains a distinct alternative: moving duct corrections changes
the lagged RHS and external-port trajectory, so cannot be certified from
these restricted endpoint snapshots alone. Defer its implementation unless
needed after the terminal experiment. Timing, the unobserved exterior region,
MultiAggregate, Jacobi, changing topology and physical conservation remain
open. Keep production cadence unchanged.
