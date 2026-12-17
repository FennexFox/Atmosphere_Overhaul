# B04c verified; B04d matched controls (0006)

> Historical B04 experiment record. Status, limits and commands below belong to their recorded trial, not the current next action. See [B04 closure and B05 entry](59-b04-closure-and-b05-handoff.md). Preserve all FAIL/HOLD/NOT RUN evidence.

2026-12-08. Read [B04 handoff](45-b04-handoff.md), [lifecycle audit](47-b04a-topology-lifecycle-audit.md), [Native wiring](49-b04b-native-lifecycle-wiring.md), [affine reconstruction](50-b04c-affine-reconstruction.md), [dynamic windows](51-b04c-affine-dynamic-windows.md), and the [Phase 3 controls](../../phase3-runtime-regression/02-basic-duct-controls.md). These newer records supersede the older next-step language, not the original gate.

## Reviewed evidence and commit

Archive `AO-phase35-b04c-0005-20261208T070341Z-972cfcec.zip`, SHA256
`02bf7f739c3e96ca003aa239749876eff2f7eee771279678e2a17d3cdef688f1`.
Independent review: 63/63 manifest records, 23/23 normalized source blobs,
both distributed patches and plan equal, before/after selective-commit
worktree records equal. Developer-run A01–A09 and D01–D09 PASS; 89/89
managed total, 144/144 Python, RW17 build 0 errors/5 warnings; built and
installed DLL SHA256 reported equal to
`652b1412aeb2066e21134cfaf722012633774bd005ca1079194d68ea05e43ec2`, MVID
`fc9f527e-c9d3-4895-8ab6-b4e1612f498a`. DLL bytes, full commit object and
independent SDK execution not supplied; build/commit execution verified
from the submitted records, not independently rerun. RW16 and B04 Native
NOT RUN. First logical commit `a6e7ff16d1df6747a6893b5d67f6fa0fe6efc46b`
(`feat: establish duct preparation lifecycle identity`) contains 0001–0003
only, with all 14 staged blobs matching the prior plan. 0004–0005 remain
uncommitted in the reviewed worktree. Commit these exact changes and this
verification record plus current handoff/README as `feat: support guarded
affine duct pressure solves`, no push. No B04d solver code in this commit.

## B04d-control-v1: collection only, before activation

Use the existing versioned Phase 3 harness, not the pinned B03b collector.
Fresh RW17 build/deploy after the affine commit is required because the
launcher binds the manifest to actual HEAD. Require game 1.7.5028 rev893,
source identity including staged build copy, DLL hash/MVID and exact prepared
save identity. Use existing prepared B v4 and C v1 roots, 12x12 rooms/9x1
corridor, no mutation of prepared saves; record actual descriptor/hash for
both and hold them fixed across all arms and later candidates. A different
save is a different experiment, not a reproduction of historical digests.
Use nominal 200 Pa duct and 200 Pa lobe seeds, zero warmup, Profile Off,
40 measured cycles, 1 repeat, no new environment switches or candidate.

| Case | Fixture | Change after completed cycles 10 and 30 | Fan command |
|---|---|---|---|
| R05 | B v4 | exterior door open, close | 100% |
| R06 | B v4 | insideA grille close, reopen | 100% |
| R07 | B v4 | outside grille close, reopen | 100% |
| R08 | B v4 | middle duct destroy, recreate | 0% |
| R09 | C v1 | both grilles closed throughout | none |

Run R05–R08 Legacy and CoupledCoarse with MatrixTrace, default SOR24 and
explicit unit Jacobi23 (16 arms). R09 Legacy and CoupledCoarse with no trace
(2 default SOR24 arms); the existing launcher disallows the Jacobi override
in R09. Unit Jacobi23 is a comparison control, NOT an accepted candidate or
WeightedJacobi23 reference. Check runtime configuration, not just command
labels. Internal vent stays closed. Use same save, initial conditions, event
schedule and actual build for each pair. Pre-event cycles 1–10, changed
11–30, restored 31–40; 40 cycles establish a bounded trajectory, not proof of
reconvergence or long-run stability. Do not silently extend runs to chase a
passing result. R08 does not authorize running-fan rebuild.

Retain launcher, run and evidence, trajectory, flows, topology, fan/vent,
scenario, matrix trace and available log/failure artifacts. Run the existing
`inspect_run.py` and `inspect_matrix_trace.py` via the launcher. Export only
new explicitly attributed run IDs with `export_regression.py`; include
incomplete runs. Do not use latest-run selection. Stop on the first failed
arm and retain rejected or incomplete evidence; don't automatically retry or
launch a second client. Keep generated outputs out of commits. The control
collector is a developer-side script outside the upstream tree. A completed
collection is not a new B gate; independent review of raw evidence is next.

## Next decision before any Native candidate

1. Compare matching controls at every event, including actual port state,
   support membership, signed flow, pressure residual by region, peak wind,
   temperature, fan spin and recovery. Verify R09 no active coupled dispatch.
2. Inspect raw represented A/Y/F0 and row/support identity where available;
   Phase 3 matrix evidence is not a full B04 coefficient-window proof. If
   actual response/row information is missing, add only the observational
   evidence necessary for independent replay before arming a candidate.
3. Freeze scenario-specific numerical and physical limits and independent
   reference checks before candidate results. Do not import the B03b 2000 Pa /
   0.1 m3/s low-pressure fixture guard as a general B04 threshold. Absolute
   pressure, response conditioning, represented symmetry, finite flow,
   exact Record, full transport acceptance and rollback all remain gates.
   No tuning from a rejected candidate or treating baseline excursions as
   automatically safe. Distinguish affine forcing from actual in-solve RHS
   change. A reference for frozen linear algebra does not prove physical
   correctness of either solver.
4. Implement explicit B04-only isolated request/ownership and dispatch policy
   (P08), full evaluator/Record/Finish and generation evidence, fault rollback
   covering new mutations and safe rejection/quarantine. No graph mutation
   during solve. Preserve B03b historical guard, C closure, Legacy default,
   A nozzle/open-support exclusions, and avoid source relocation or transport
   model changes. B04d Native candidate, B05/B06/D remain NOT RUN; A integrated
   acceptance OPEN; Phase 4 blocked.
