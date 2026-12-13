# B10-0140 — ordinary bounded FanLong

## Decision and preflight

[217](217-b10-immediate-fan-ramp.md) stops at coast onset. The bounded
independent coast does not cover 10% or 50%. Under 0099 test sustained
commands and recovery through the ordinary bounded map on B v4. Keep
the paced [90](90-b08-paced-fanlong-admission.md) controls within their
own clock and preserve the earlier energy failure and pressure rejection.

StagedFan accepts only one settled fan with four fully open floor grilles,
three prepared duct groups and effective target 0, 0.1, 0.5 or 1. Snapshot
actual devices, layout and target at registry, graph and launch. Keep the
fan policy active at zero. No ordinal on the solver command. Reuse the
powered preparation, transport owner and comparison observers. FixedFull,
OpenFan and the historical ordinal ramp retain their original domains.

Managed preparation checked all four without an active solve trace,
including changed targets at graph binding, disallowed masks, missing or
wrong owner and out-of-scope commands. Both preparation builds, bounded
AffinePortLayout and 31 managed runtime groups passed. Launcher preflight
checked this and two previous arms with 26 negative controls.

## Native budget

One isolated RW1.7.5028 rev893 client. Same B v4 save as 90, 200/200 Pa,
unheld Normal, six-tick target, 350 measured cycles without warmup.
Estimate 115–126 seconds from comparable long clients, 300 s timeout.
Use RunRegression.ps1 against the disposable game and matching manifest.

~~~powershell
& ./Tests/RuntimeRegression/RunRegression.ps1 -GameDir $iso -BuildManifest $manifest -FixtureBase $base -Fixture B -Solver RhsOnly -B10CycleFault OrdinaryDirectFan -B10BoundedFanLong -Measure 350 -FanSchedule '0:0,50:10,100:50,150:100,250:0' -TimeoutSeconds 300 -CloseOnCompletion
~~~

Keep fixed vent, door, grilles and duct. At most 8400 exterior sweeps,
2450 windows and 2100 callbacks. Stop on first identity, work, guard or
evidence failure. Keep the prefix and never retry a mutated cycle.
Working limits 2000 Pa and 40 Q, Record 4 Q. Check ten terminal references
at 1, 50/51, 100/101, 150/151, 250/251 and 350 and all observed port joins.
Use the original FanLong spin, head, stop and recovery checks and 2000 Pa,
8 m/s, 17–24 °C and 4 Q physical screens. Preserve the separate 500 Pa
diagnostic. No matched clock or new timing policy inferred.
