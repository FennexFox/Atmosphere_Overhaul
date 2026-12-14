"""Check pending-checkpoint launcher guards before any game client is opened."""
from pathlib import Path
import shutil
import subprocess
import unittest


SHELL = shutil.which("pwsh") or shutil.which("powershell")


@unittest.skipUnless(SHELL, "PowerShell is required for launcher validation")
class PendingCheckpointLauncher(unittest.TestCase):
    def test_pending_checkpoint_scope_and_explicit_coast_routes(self):
        probe = r"""
$ErrorActionPreference = 'Stop'
$missing = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
$capture = @{GameDir=$missing; FixtureBase='sample'; Fixture='BIndependent'; Solver='RhsOnly'
    B10PendingCheckpoint=$true; B10SaveCoast=$true; B10BoundedCoast=$true; B10MapOwner=$true
    B10PoweredService=$true; B10CycleFault='OrdinaryDirectFan'; Measure=150
    FanSchedule='0:0,8:100,40:0'; VentSchedule='0:0'; DoorSchedule='0:0'
    GrillePort='insideA'; GrilleSchedule='0:1,16:0,32:1'; DuctSchedule='0:1'}
function Invoke-Request($request, $accepted, $message) {
    try { & ./RunRegression.ps1 @request }
    catch {
        if ($accepted -and $_.FullyQualifiedErrorId -like 'PathNotFound,*' -and $_.TargetObject -eq $missing) { return }
        if (-not $accepted -and $_.Exception.Message -like $message) { return }
        throw
    }
    throw 'Unexpected access beyond nonexistent game directory'
}
Invoke-Request $capture $true '*'
$bad = $capture.Clone(); $bad['B10Delivery'] = $true
Invoke-Request $bad $false 'Pending capture requires the authenticated v5 EndpointFan BIndependent powered coast contract.'
$bad = $capture.Clone(); $bad['B10PartialDelivery'] = $true
Invoke-Request $bad $false 'Pending capture requires the authenticated v5 EndpointFan BIndependent powered coast contract.'
$restore = @{GameDir=$missing; B10PendingCheckpoint=$true; B10RestoreCoast=$true; CheckpointRun='sample'}
Invoke-Request $restore $true '*'
$bad = $restore.Clone(); $bad['B10ResumeSeries'] = $true
Invoke-Request $bad $false 'Pending restore requires an isolated pending Capture root and only client options.'
"""
        result = subprocess.run([SHELL, "-NoProfile", "-NonInteractive", "-Command", probe],
                                cwd=Path(__file__).parent, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))


if __name__ == "__main__":
    unittest.main()
