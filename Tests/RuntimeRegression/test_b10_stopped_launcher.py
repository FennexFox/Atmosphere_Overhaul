"""Check extended recovery scope without opening a client."""
from pathlib import Path
import shutil
import subprocess
import unittest


SHELL = shutil.which("pwsh") or shutil.which("powershell")


@unittest.skipUnless(SHELL, "PowerShell is required for launcher validation")
class StoppedLauncher(unittest.TestCase):
    def test_only_stopped_can_extend_the_vent(self):
        probe = r"""
$ErrorActionPreference = 'Stop'
$missing = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
$vent = @{GameDir=$missing; FixtureBase='sample'; Fixture='B'; Solver='RhsOnly'
    B10BoundedVent=$true; B10CycleFault='OrdinaryDirectFan'; Measure=150
    FanSchedule='0:0'; VentSchedule='0:0,10:1,30:0'; B10MapOwner=$true
    B10FrameClock=$true; B10ElapsedVent=$true; B10StoppedService=$true}
function Test-VentRequest($request, $accepted) {
    try { & ./RunRegression.ps1 @request }
    catch {
        if ($accepted -and $_.FullyQualifiedErrorId -like 'PathNotFound,*' -and $_.TargetObject -eq $missing) { return }
        if (-not $accepted -and $_.Exception.Message -match '^(Frame clock requires|Stopped service requires)') { return }
        throw
    }
    throw 'Unexpected access beyond nonexistent game directory'
}
Test-VentRequest $vent $true
foreach ($n in 40,149,151) {
    $case = $vent.Clone()
    $case.Measure = $n
    Test-VentRequest $case ($n -eq 40)
}
$case = $vent.Clone()
$case.Remove('B10ElapsedVent')
Test-VentRequest $case $false
$case = $vent.Clone()
$case.Remove('B10StoppedService')
$case.Remove('B10MapOwner')
$case['B10MicTimingOnly'] = $true
Test-VentRequest $case $false
Test-VentRequest @{GameDir=$missing; FixtureBase='sample'; Fixture='B'; Solver='Legacy'
    Measure=150; FanSchedule='0:0'; VentSchedule='0:0,10:1,30:0'
    B10FrameClock=$true; B10ElapsedVent=$true} $false
"""
        result = subprocess.run([SHELL, "-NoProfile", "-NonInteractive", "-Command", probe],
                                cwd=Path(__file__).parent, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
