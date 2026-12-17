# B09-0007 — fixed-operator initialization screen

Status: 0006 local static audit PASS (12/12 manifest, 16 pinned paths,
0.646 s); no new Native run, cap change, physical approval or gate amendment.
Owner-approved A-first / conditional-B investigation only. Read [95](95-b09-high-pressure-feasibility.md), [94](94-b09-r01-decay-contract.md),
[91](91-b08-r01-admission-audit.md) and [92](92-b08-bounded-checkpoint.md).

## Scope and reproduction

Use exact pinned B08-0006 separate pre-sweep witness, the existing
`inspect_b08_r01_frozen` validator, and an independent sparse assembly
of the same represented B and v. Preserve binary32 left-associative
atmospheric diagonal and binary64 port response; fixed zero boundary.
Reproduce the historical 57,992-row reference (~63.5552005 Pa maximum,
4.59001262 Q). Do not substitute a terminal trace or scale the 600 Pa
witness to claim a 1600/4000 Pa reference. Inventory the existing B06-0011
four control traces and replay their historical stage audit (160 cycles).
Any full-shaped row location is evidence inventory, not a qualified
same-stage 1600 Pa reference. No new control runs.

## Predeclared offline candidates

Let p be the detached seed, r=v-Bp, P the existing two-port incidence
selector, Z the existing 13 disjoint coarse groups (495 cells). Compare:

- unchanged seed (negative control; existing initial envelope rejects);
- port-only p+P(P^T B P)^(-1)P^T r;
- coarse-only p+Z(Z^T B Z)^(-1)Z^T r;
- coarse then port, recomputing r after binary32 store.

Also report the exact direct solution and its binary32-rounded version as
an oracle, not a proposed runtime direct solve. Measure pressure and affine
flow maxima, endpoint differential, normalized residual, reference error,
and computed energy delta d^T(0.5 B d-r) after each store. This is not an
interval certificate. Preserve pn, RHS, response, topology and original
physical pressure (no reset); no clamping or modification of source arrays.
If a proposed initial iterate is within the existing 2000 Pa/20Q screen
and computed correction energy is nonpositive, run up to 24 offline frozen
SOR sweeps using the represented omega, red/black excluding the ports,
port block each sweep and coarse corrections at 8/16/24. Inspect each color
and correction stage, stop on envelope violation or positive computed
block/coarse energy; report every intermediate initialization proposal,
including out-of-envelope values. Computed double energy signs do not
replace the existing interval guard or unchanged-store skip policy. Use
6Q only as a terminal descriptive screen; do not apply it to intermediate
states. No Native evaluator or dynamic coefficient update is emulated.

The existing runtime initial Observe precedes smoothing and demands exact
initial native-flow equality. A passing offline proposal is not permission
to skip this guard or reuse the old native flow. Any runtime initialization
would require a distinct reviewed contract validating the true input,
constructing a detached candidate, recapturing native flow, then executing
all normal guards and epoch checks. In particular 4000 Pa true stored gauge
cannot be hidden by choosing a lower scratch iterate. An offline failure
is not proof of mathematical impossibility. Report no qualified candidate
if none meets the descriptive screen. 1600 terminal Record and selected
transport accounting remain separate; 4000 pressure envelope unresolved.

## Execution / handoff

0007 package-local Python only; exact source pins, previous manifest,
synthetic analytic self-test, pinned historical archive checks before docs
patch. Missing/mismatched source or archive stops without patch. At most
four starts x 24 offline sweeps (96 upper bound, negative control expected
0), two sparse reference computations, 160 historical control cycles replayed;
zero new Native launches/simulation cycles/ticks. No build/deploy, commit,
new persistent phase-specific test code or source edits. Package evidence
contains full stage summaries and control inventory. Review results before
choosing any implementation or new Native test. All caps unchanged;
generalized R01 and integrated A/B OPEN, original physical HOLDs retained,
D NOT RUN, Phase 4 BLOCKED, Legacy default, RW17 primary.

## 0007 local evidence / candidate selection

`AO-phase35-b09-0007-20261209T131424Z-6db34600.zip`, 14/14 manifest
verified, 1.742 s, 160 historical cycles reviewed, zero Native. Independent
57,992-row reference: 63.555200503 Pa maximum, 4.590012620 Q. Unchanged
and port-only fail initial 20Q (47.008479, 45.249691 Q). Coarse-only and
coarse-then-port complete 24 frozen sweeps each. Coarse-only initial
4.622393 Q, peak 4.622510 Q, terminal 4.590050 Q, RMS/max pressure error
0.00220348/0.02123290 Pa, initial computed energy delta -174.46603.
Coarse-then-port has nearly identical terminal quality but higher peak
4.749780 Q and extra work. Select coarse-only for detached feasibility.
Actual 1600/4000 operator witnesses were not available in historical
controls. No dynamic certificate, native evaluation, Record or transport.
See [97](97-b09-managed-initialization-probe.md) for the next bounded probe.
