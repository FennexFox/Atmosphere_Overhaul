"""Check the pinned Immediate fan requests up to a deliberately missing game path."""
from pathlib import Path
import shutil
import subprocess
import unittest


SHELL = shutil.which('pwsh') or shutil.which('powershell')


@unittest.skipUnless(SHELL, 'PowerShell is required for launcher validation')
class FanRampLauncher(unittest.TestCase):
    def test_immediate_fan_protocol(self):
        probe = r"""
$ErrorActionPreference = 'Stop'
$missing = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
$arm = @{GameDir=$missing; FixtureBase='sample'; Fixture='B'; Solver='RhsOnly'
         B10CycleFault='OrdinaryDirectFan'; B10ImmediateGmres=$true; Measure=40
         FanSchedule='0:0,8:10,16:50,24:100,32:0'; VentSchedule='0:0'; DoorSchedule='0:0'
         GrillePort='insideA'; GrilleSchedule='0:1'; DuctSchedule='0:1'}
function Test-FanRequest($change, $accepted) {
    $request = $arm.Clone()
    foreach ($key in $change.Keys) { $request[$key] = $change[$key] }
    try { & ./RunRegression.ps1 @request }
    catch {
        if ($accepted -and $_.FullyQualifiedErrorId -like 'PathNotFound,*' -and
            $_.TargetObject -eq $missing) { return }
        if (-not $accepted -and $_.Exception.Message -like 'Immediate B-v4 OrdinaryDirectFan requires*') { return }
        throw
    }
    throw 'Unexpected access beyond nonexistent game directory'
}
Test-FanRequest @{} $true
Test-FanRequest @{FanSchedule='0:100'; DoorSchedule='0:0,10:1,30:0'} $true
Test-FanRequest @{FanSchedule='0:0'; VentSchedule='0:0,10:1,30:0'} $true
foreach ($change in @(@{FanSchedule='0:0,8:10,16:51,24:100,32:0'}, @{Measure=350},
    @{DoorSchedule='0:0,10:1,30:0'}, @{VentSchedule='0:0,10:1,30:0'},
    @{GrillePort='outside'}, @{GrilleSchedule='0:1,10:0,30:1'},
    @{DuctSchedule='0:1,10:0,30:1'}, @{B10SelectedAccounting=$true})) {
    Test-FanRequest $change $false
}
"""
        result = subprocess.run([SHELL, '-NoProfile', '-NonInteractive', '-Command', probe],
                                cwd=Path(__file__).parent, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
