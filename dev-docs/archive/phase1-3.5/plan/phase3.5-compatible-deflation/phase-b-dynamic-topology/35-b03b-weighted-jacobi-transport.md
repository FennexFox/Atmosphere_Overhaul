# B03b — WeightedJacobi23 bounded Native transport (0035)

> Historical experiment record. For the final bounded B03b disposition and current commands, see [closure](43-b03b-closure.md) and [B04 handoff](45-b04-handoff.md). Earlier status, paths and next actions below are preserved as evidence, not current instructions.

## Frozen scope

0032 accepted WeightedJacobi23 projection; 0034 accepted its coarse-ON
Native adapter rollback. Reuse the existing 0027/0028 transport path for
one matched C cycle, RhsOnly, weight binary32 2/3, coarse ON, 23 sweeps,
no injected fault, normalized 2000 Pa ambient/1 Pa duct/1600 Pa lobe seed.
No changes to pressure iteration, correction cadence, transport equations,
physical envelope or production defaults. Do not rerun SOR baseline arms
as a prerequisite; their historical proof remains valid.

Native authorization binds candidate magic 0x42303344, wire v3 and canonical
SHA-256 `8f93f1273cba0201608cd85e19573d340d80b034f2d1af0d23f7e397f73d816c`
from 0032 (only run ID and MVID strings omitted). The historical v2
references and schemas remain unchanged. A weighted request must explicitly
select JacobiSweeps 23, coarse ON, and no fault; unit Jacobi23 transport is
not allowed. The offline weighted projection validator still rejects a
transport request by default; only the bounded transport inspector may
explicitly opt in, with the exact approved canonical proof, epoch 7,
nonunit transition and unchanged 0022 quality gates.

## Acceptance

One completed cycle, existing FinishStep and raw Advect independent mixing
check, exactly one gas step created and consumed, final field finite and
within 0027 bounds. Pressure <=2000 Pa absolute gauge magnitude, active
absolute pressure >=1000 Pa, standard flow magnitude <=0.1 m3/s, modeled
cell exchange <=10%, configured wind cap <=120 m/s, temperature within
configured minimum and 100 C, oxygen 0..100, vapor and mist nonnegative.
Preserve historical regional >50 m/s diagnostic. No change to single-key
passive topology restrictions or gas ledger checks. No production or
long-run physical accuracy claim. Unit Jacobi HOLD remains.

`python Tests/RuntimeRegression/run_b03b_baseline.py --fixture-base <C> --weighted-jacobi-transport`
collects exactly one arm; expected status `WEIGHTED_JACOBI_TRANSPORT_COLLECTED`.

## Local implementation verification

Python 136/136 PASS (three added tests: explicit weighted transport proof
permission, v3 wire gate and dispatch restrictions). 0029 three-arm actual
transport export reproduced exactly. 0032 weighted coarse-ON canonical
digest confirmed, and its actual projection proof independently replayed
with a synthetic transport request and explicit permission (not a Native
transport run). New managed compilation, RW17 compilation and Native
one-cycle transport NOT RUN. Scope remains one passive single-key fixture
and one cycle; no tracer mass conservation or full-step rollback claim.
Nominal no-op Native control remains outstanding; B03b not closed, C closed,
no B04 entry and separate common-source relocation unchanged.
