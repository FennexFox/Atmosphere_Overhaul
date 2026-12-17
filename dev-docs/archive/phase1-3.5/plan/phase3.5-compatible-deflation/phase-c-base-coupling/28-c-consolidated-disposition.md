# Phase 3.5-C — consolidated closure record (pre-merge review)

Date: 2026-12-08. **C remains CLOSED within the frozen passive scope.**
The original [27 closure](experiments/27-c-closure.md) is authoritative for
its historical gate. This consolidation adds navigation and the current
implementation context, not a new C experiment or a broader PASS.

## Objective and decision

A coarse basis may be absent, ineligible or unable to resolve local port
modes. C therefore established a base solver whose nominal correctness is
independent of coarse eligibility. The selected foundation for B is an
implicit unique-port-cell block with guarded stored pressure and final exact
affine flow. It is a candidate, not a production selection.

| Gate | Disposition / evidence |
| --- | --- |
| Stationary comparison | [23](design/23-base-coupling-stationary-study.md): 20 combinations/method, implicit and static adaptive rho <1 in all 20, lagged .2 in 12/20; implicit completes all; adaptive stiff finite-budget errors remain large. Conditional models, not native replay. |
| Native lagged first sweep | [24](experiments/24-native-base-sweep-probe.md): 94/94 SOR, 79/79 Jacobi exact stores in selected region; no full-map proof. |
| Nominal guarded | [25](design/25-guarded-implicit-port-candidate.md): SOR24/Jacobi23 pass, combined 94/94 exact port stores, 47/47 port descents. |
| Native rollback | Scratch/Record expected abort and restored pressure/flow/recording state PASS; not solver success or whole-step rollback. |
| Historical B v4 R14-C | [26](experiments/26-r14-c-bounded-protocol.md): no-coarse divisor-1 controls fail finite-budget final envelopes; preserve both failures and diagnostics. Integrated coarse candidate divisor 1 and 128 one cycle each PASS. No higher live escalation. |
| No-coarse independent dense solve | [27](experiments/27-c-closure.md): developer-reported 29/29 managed, 8/8 new full 9-row reference cases (four variants, two methods). |
| General dynamic coefficients/topology/nozzles | B/D responsibility, not C PASS. |

## Evidence and numerical bounds

Nominal/fault exports `AO-phase35c-guarded-native-recovery.zip` and
`AO-phase35c-guarded-record-fault.zip` used MVID
`58b01d6d-9c23-4f77-9582-541799680d67`, DLL SHA256
`6F0A1E2EFDD9A52648A03BBC02472BB94CA7343EBAC0D1992A51E42DD0569835`,
80/80 manifest hashes. Last clean tested Record revision
`36fe3cce189109c0834c823b0155692ad9607f96`.
For the integrated result (see [26](experiments/26-r14-c-bounded-protocol.md)), use
`AO-phase35c-guarded-r14c-integrated.zip`, launch revision
`78ebc91f9da84d997006ca5f74ebbb59d6287fb7` with dirty changes recorded,
MVID `cb084483-ff5c-4654-8872-383197e5af1d`, DLL SHA256
`C80F4742F842FE5FF603C492630256FE483AF6C35D4CC45A5261EB5755BD9B0E`.
46/46 files; 184/184 rounded stores, 46/46 port descents, 6/6 coarse descents.
Final recorded Q 0.00858149/0.00263267 m3/s, regional absolute pressure
1.218355/1.238492 Pa (divisors 1/128). Whole-map 16 Pa vs regional 5 Pa
are separate; final Q 0.05 and regional wind 0.2 are the bounded gate.
The original incorrect whole-map 5 Pa gate failure and later diagnostic
are not retrospectively marked PASS. No whole-map dump or full dirty diff
in the historical archives; preserve those provenance limits.

The final eight manufactured no-coarse cases use nine interior cells with
signed RHS, different port structure, duplicate cells, common-mode null,
two networks and manufactured beta. Worst energy ratio 8.48231524e-5
(limit .01), pressure error .00221897684 solver units (limit .005), residual
.00087918947 (limit .005); all existing bounds and affine checks passed.
These finite-budget case thresholds are not universal convergence limits.

The historical original AO_Test/exact 31-cell reproduction is OUT OF SCOPE
by explicit owner decision, not a PASS; generalized R01 remains B/D.
C was not reopened in the A/C consolidation. Source-layout changes are
listed in [integration audit](../04-ac-integration-and-cleanup.md); historical
results are retained, and both post-relocation no-coarse Native smoke arms
passed (0046). The B03b nominal shared-helper controls also passed. No C
reopen or scope extension. See [technical summary](29-c-technical-summary.md)
and [handoff](30-c-handoff.md).
