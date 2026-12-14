"""Exercise only the parameter and protocol checks, without game or build I/O."""
from pathlib import Path
import shutil
import subprocess
import unittest


SHELL = shutil.which('pwsh') or shutil.which('powershell')
LAUNCHER = Path(__file__).with_name('RunRegression.ps1')


class MatchedR10Launcher(unittest.TestCase):
    @unittest.skipUnless(SHELL, 'PowerShell is required for launcher validation')
    def test_isolated_protocol(self):
        probe = r"""
$ErrorActionPreference = 'Stop'
$env:AO_REGRESSION_B07B_ACCOUNTING = ''
$source = Get-Content -LiteralPath ./RunRegression.ps1 -Raw
$null = [scriptblock]::Create($source)
$prefix = $source.Substring(0, $source.IndexOf('$repo = (Resolve-Path'))
$start = $source.IndexOf('if (($B10MatchedR10 -or $B10BoundedOpen -or $B10BoundedR01) -and $descriptor')
$checks = $prefix + $source.Substring($start, $source.IndexOf('$fanFixture =') - $start)
if ($checks -match 'Start-Process|New-Item|Set-Content') { throw 'Unexpected side effect in preflight.' }
$validate = [scriptblock]::Create($checks)
$descriptor = 'ao.fixture-base.v1,C,12,12,9,1,71,5,1,0,250,250,66B7E4F32D1CCBB551B5EE71F099701C84C7A99950FEA5E7654B037592AF0B5D'
$fields = $descriptor.Split(',')
$arm = @{B10MatchedR10=$true; Fixture='C'; FixtureBase='sample'; Solver='RhsOnly'; Scenario='R10'
         B10CycleFault='OrdinaryDirect'; B10ImmediateGmres=$true; B10SelectedAccounting=$true
         Measure=40; DuctPressurePa=200; LobePressureDifferencePa=200; CloseOnCompletion=$true}
function Assert-RejectedArm($change, $message) {
    $attempt = $arm.Clone()
    foreach ($key in $change.Keys) { $attempt[$key] = $change[$key] }
    try { & $validate @attempt }
    catch {
        if ($_.Exception.Message -like $message) { return }
        throw
    }
    throw "Unexpected admission for $($change.Keys)"
}
& $validate @arm
Assert-RejectedArm @{B10MatchedR10=$false} 'B10 schedule requires*'
$arm.DuctPressurePa = 4000
& $validate @arm
foreach ($change in @(@{B07bPacing=$true}, @{B09TracerControl=$true}, @{MatrixTrace=$true},
    @{B10SelectedAccounting=$false}, @{B10ImmediateGmres=$false}, @{B10CycleFault='OrdinaryNominal'},
    @{Measure=39}, @{Repeat=2}, @{Warmup=1}, @{DuctPressurePa=1600}, @{LobePressureDifferencePa=20})) {
    Assert-RejectedArm $change 'B10MatchedR10 requires the isolated*'
}
$matched = $arm
$arm = $arm.Clone()
$arm.Remove('B10MatchedR10')
$arm.Remove('B10ImmediateGmres')
$arm.B10BoundedR01 = $true
foreach ($pressure in @(600,1600,4000)) {
    $arm.DuctPressurePa = $pressure
    & $validate @arm
}
foreach ($change in @(@{Measure=39}, @{DuctPressurePa=200}, @{B10SelectedAccounting=$false}, @{Fixture='B'})) {
    Assert-RejectedArm $change 'B10BoundedR01 requires the isolated*'
}
$arm.Remove('B10BoundedR01')
$arm.B10BoundedOpen = $true
$arm.Scenario = 'R10OpenPassive'
foreach ($pressure in @(20,200)) {
    $arm.DuctPressurePa = $arm.LobePressureDifferencePa = $pressure
    & $validate @arm
}
Assert-RejectedArm @{B10BoundedVent=$true} 'B10InteriorMic requires*'
Assert-RejectedArm @{B10MicTimingOnly=$true} 'Interior timing requires*'
foreach ($change in @(@{B10ImmediateGmres=$true}, @{B10SelectedAccounting=$false},
    @{Scenario='R10'}, @{Fixture='B'}, @{DuctPressurePa=20}, @{Measure=39})) {
    Assert-RejectedArm $change 'B10BoundedOpen requires the isolated*'
}
$descriptor = $descriptor.Replace('66B7', '66B8')
Assert-RejectedArm @{} 'B10BoundedOpen requires the pinned*'
$arm = $matched
Assert-RejectedArm @{} 'B10MatchedR10 requires the pinned*'
"""
        result = subprocess.run([SHELL, '-NoProfile', '-NonInteractive', '-Command', probe],
                                cwd=LAUNCHER.parent, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))

    def test_marker(self):
        script = LAUNCHER.read_text(encoding='utf-8-sig')
        self.assertIn("if ($B10MatchedR10) { $launch['b10MatchedR10'] = $true }", script)
        self.assertIn("$keys += @('B10_MATCHED_R10',", script)
        self.assertIn("$vals['B10_MATCHED_R10'] = $(if ($B10MatchedR10) { '1' } else { '' })", script)
        self.assertIn('$run.b10MatchedR10 -isnot [bool] -or -not $run.b10MatchedR10', script)
