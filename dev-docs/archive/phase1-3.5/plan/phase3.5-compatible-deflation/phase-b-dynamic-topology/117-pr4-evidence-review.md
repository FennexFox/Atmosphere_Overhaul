# PR #4 — first review response: evidence integrity

Review base `6703746d86155a59293947bb7af04cb26a80e6aa` (PR #4). This is a
narrow follow-up to [116](116-b09-pr-readiness-and-handoff.md), not a new phase.
Do not merge or resolve review threads until the corresponding local checks pass.

## First batch

- [4865719061](https://github.com/FennexFox/Atmosphere_Overhaul/pull/4#discussion_r4865719061)
  and [4865853865](https://github.com/FennexFox/Atmosphere_Overhaul/pull/4#discussion_r4865853865): raw Y stays fixed across dynamic windows;
  a skewed response always requires raw residual mode. Initial coarse mode
  also binds the first four sweeps, and unchanged epochs retain it. Symmetric
  raw Y can still acquire assembled-roundoff mode after a valid epoch change.
- [4865719066](https://github.com/FennexFox/Atmosphere_Overhaul/pull/4#discussion_r4865719066): check actual Record port pressures on every cycle, not just
  selected full snapshots. Hard 2000 Pa admitted envelope unchanged; relative
  1e-12 serialization slack only for the terminal observed upper-bound comparison
  (native double multiplication and round-trip JSON; not a physical threshold).
- [4865853845](https://github.com/FennexFox/Atmosphere_Overhaul/pull/4#discussion_r4865853845): exact scenario/solve coverage and control stage pairing;
  reject a named control archive without row evidence, not silent omission.
- [4865853853](https://github.com/FennexFox/Atmosphere_Overhaul/pull/4#discussion_r4865853853): distinct run IDs, Legacy/CoupledCoarse/RhsOnly role binding,
  actual loaded MVID equals launcher/archive MVID.
- Related Minor findings: first-window mode, R10 finite observations and label
  coordinates, passive R10 chain array (zero fan chains), control snapshot pairing,
  missing control rows, matched loaded DLL. Targeted negative tests included.

## Pending review work

Review-0002 implementation and verification contract: [118](118-pr4-paced-runtime-boundary.md).
The first batch passed local verification; no remote commit yet.

Separate runtime batch: paced gas-drain/receipt failure, v2-r10 control-row
admission, quarantine cancellation/map removal; evaluate related arm rollback,
settings capture, queue publication and evidence I/O findings jointly. Do not
change the numerical core until the row-local store-floor finding is reproduced
and the correct contract is confirmed. Remaining CodeRabbit Minor and nitpick
findings (including overflow comments) need individual triage and tests; no
claim of closure. Historical artifacts must not be rewritten. Original gates,
Legacy default, generalized R01 OPEN, integrated A/B OPEN, D NOT RUN and
Phase 4 BLOCKED remain unchanged.

First batch is Python readers/tests/docs only; replay existing bounded evidence
and verify rebuilt RW17 DLL identity before reusing prior runtime evidence.
