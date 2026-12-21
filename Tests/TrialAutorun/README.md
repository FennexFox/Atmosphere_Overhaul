# Isolated 1x trial runner

Build the RW1.7 mod first. From the repository root in PowerShell, set
`$rw` to the game root and `$refs` to the .NET 10 reference directory
(both with trailing slash), and `$dll` to the absolute path of the matching
AtmosphereOverhaul.dll.

```powershell
dotnet build Tests/TrialAutorun -c Release "-p:RimWorld17Dir=$rw" "-p:Net10RefDir=$refs" "-p:ModDll=$dll"
```

Only for a supervised test, with the game closed, place AO.TrialAutorun.dll
from bin/Release/net8.0 beside the matching mod DLL in an isolated dev install.
Remove it after testing. The mod project never builds or deploys this assembly.
Set AO_TRIAL_AUTORUN for the test process only, for example
`save=AO_Trial_Tiia;ticks=3600;timeout=900`. Leave AO_REGRESSION_ROOT unset.
Use a disposable save copy. Omit saveas for a read-only trial. Optional saveas
requires a new name. Unsupported probes and speeds other than 1 are rejected.
Add `summary=1` to turn on the Recovery summary line for this process only,
and `summaryticks=N` (60 to 2,500, default 2,500) for a shorter window.

The runner checks the current map on Play UI frames and requests normal speed.
It logs actual observation ticks at the first frame crossing each 300-tick
boundary. Compare only common ticks for the same map and settings. Check
Recovery activation separately. Missing samples, exceptions, quarantine,
timeout or missing completion invalidate the run. Use an external timeout
for hangs before the Play UI opens. Field names are bound at runtime.
