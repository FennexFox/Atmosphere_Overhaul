# B10-0083 — Outdoor Jet supply history

The [0043 follow-up](167-b10-jet-stage-attribution.md) measured incoming duct air below the ambient setting but omitted the outdoor grille from the stage history. One isolated C v1 OrdinaryDirectJet run added that cell to the existing observer. This tests the historical affine path only. No Immediate admission, law, thresholds or gameplay changes.

## Where the cold air came from

The fixture sets initial exterior **pressure** to ambient and seeds temperature at 21 °C. The 7.0588303 °C ambient setting does not fix the local stored temperature. All 880 readings at cell 2585 join across 40 cycles with no intercycle gaps. Summing changes between consecutive stored binary32 temperatures gives the following ledger.

| Stage | Total change °C |
| --- | ---: |
| Applied temperature arrivals | −2.670773 |
| AdvanceProvisional | −13.046800 |
| Local adiabatic | +0.000363 |
| Duct transport (cycle 1 only) | +0.046619 |
| All other observed stages including Jet transport | 0 |
| Final stored temperature | 5.329410 |

The outdoor supply reached 5.068653 °C at cycle 22. Each applied temperature write reproduced from the recorded input. AdvanceProvisional includes scalar advection, conservation, diffusion and thermodynamics. This evidence isolates that stage without attributing the change to an individual substep.

During the 39 subsequent indoor inflows the outlet target differed from the measured exterior supply by at most 0.000005857 °C. At cycle 40 the 17.949238 °C room mean and 5.329410 °C target drove −6.141981 units of accepted model temperature content into a single grille cell. Its temperature fell from 7.089050 to 5.718848 °C. The [172](172-b10-duct-mixing-and-remaining-gates.md) local replacement comparison gives 6.897997 °C on this input. All 40 weighted room readbacks matched accepted content. The observed local cooling is explained through the stored supply and existing enclosure-based transfer. Whether that concentration of cooling is desirable remains a physical-model question.

## Transfer and limits

All 80 grille flows joined synchronization. The grouped rate and accepted volume join covered 1,440 pump rows, with 4.216485 scaled and accepted cell-volumes. Independent references at 1/20/40 passed the original Jet screens. Maximum pressure error was 0.414548 Pa, flow error 0.000009923 Q and pump-rate error below 4.58e-10. At 20 the reference itself reached 2.819233 Q. The 2.5 Q flag occurred on 23 cycles, including a 4.763153 Q peak on 2. That peak has synchronized transfer evidence but no independent terminal matrix. Retain the [historical 4.96427 Q failure](175-b10-physical-screen-audit.md), unsampled flags and thermal HOLD. No matched Legacy or SI conservation claim.

## Reproduction

96ef7d2 plus observer, SDK 10.0.404, RW1.7.5028 rev893 Release. DLL 3135C6642529E20CCFF7D1F5618DA38C94970858B0BA38B2715E27E4E471F628, MVID 3fcdd558-bb5f-4a20-a3a5-6450d812fe6d. The final observer uses FixtureIndex(autoFixture.Outside) and asserts the same 2585 instead of a center offset. Both build variants compiled with five warnings and zero errors after that edit. No second launch. No solver workspace change or new allocation measurement.

One launch budgeted at about a minute from 167, 40 × 24 sweeps. About 53 s from launcher creation to result, final sync tick 667. Same isolated C base as [211](211-b10-open-passive.md). Use RunRegression.ps1 -FixtureBase $base -Fixture C -Scenario R12Jet -Solver RhsOnly -Profile Off -Warmup 0 -Measure 40 -DuctPressurePa 200 -LobePressureDifferencePa 200 -B10CycleFault OrdinaryDirectJet -GameDir $game -BuildManifest $manifest -TimeoutSeconds 180 -CloseOnCompletion -CloseOnValidationFailure.

~~~powershell
$d = "$env:LOCALAPPDATA/AO-DuctDiagnostics/isolated-regression"
python -B Tests/RuntimeRegression/audit_b10_jet_exterior.py "$d/20261213_175705_766_ebd5d8644e0a45b1bb27f974471ff3ee"
~~~

In-memory corruptions of intercycle input, applied temperature, stage name, outside source and synchronized flow each failed the corresponding check. The pinned 0043 ZIP still passes the original mixing audit.
