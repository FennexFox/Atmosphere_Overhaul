"""Structural contract checks for arm, applied weather and metadata ownership."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
R = ROOT / '1.6/Source/AtmosphereOverhaul'


class PacingMetadataTests(unittest.TestCase):
    def setUp(self):
        self.reg = (R/'RimWorld/AtmosphereMapComponent.Regression.cs').read_text(encoding='utf-8')
        self.main = (R/'RimWorld/AtmosphereMapComponent.cs').read_text(encoding='utf-8')
        self.fixture = (R/'RimWorld/AtmosphereMapComponent.RegressionFixture.cs').read_text(encoding='utf-8')
        self.observer = (R/'Regression/PhaseB/LocalAtmosphereEngine.B07Timing.cs').read_text(encoding='utf-8')

    def test_weather_after_preparation_before_worker(self):
        before = self.reg.split('private void B07bBeforeLaunch()', 1)[1].split('private void B07bCapturePreparedAmbient()', 1)[0]
        self.assertIn('b07bDt = settings.TimeStep;', before)
        self.assertNotIn('settings.Ambient', before)
        # The launch-owned dispatch adds a parameter; weather ordering is
        # independent of the signature. Restrict the check to this method.
        start = self.main.split('private void StartSimulationTask(', 1)[1].split('\n        private ', 1)[0]
        self.assertLess(start.index('PrepareDuctLaunch();'), start.index('B07bCapturePreparedAmbient();'))
        self.assertLess(start.index('B07bCapturePreparedAmbient();'), start.index('simulationTask = Task.Factory.StartNew'))
        capture = self.reg.split('private void B07bCapturePreparedAmbient()', 1)[1].split('private void B07bAfterSynchronization()', 1)[0]
        for field in ('AmbientTemperatureCelsius', 'AmbientRelativeHumidity', 'AmbientWindSpeed', 'AmbientWindNorthSpeed'):
            self.assertIn('settings.' + field, capture)

    def test_accounting_from_armed_run(self):
        self.assertIn('SelectedAccounting = b07bAuditEnabled', self.reg)
        self.assertIn('if (r.SelectedAccounting) b.Append(', self.reg)
        record = next(line for line in self.reg.splitlines() if 'if (b05.IsRecordEnvelope) b.Append' in line)
        self.assertNotIn('b07bAccounting', record)

    def test_prearm_cleanup_and_observer_publication(self):
        clear = self.reg.split('private void B07bClearPreparedPacing()', 1)[1].split('private void B07bCheckPacingSettings()', 1)[0]
        for s in ('B07bStopLegacyJetRateAudit();', 'b07bPaced = false;', 'b07bAuditEnabled = b07bAuditCycle = b07bAuditDrained = false;', 'b09TracerArmed = b09TracerSeeded = false;', 'b07bPacingDirectory = null;'):
            self.assertIn(s, clear)
        self.assertIn('else B07bClearPreparedPacing();', self.fixture)
        finish = self.reg.split('private void FinishRegression(', 1)[1]
        self.assertLess(finish.index('if (b07bPaced && !B07bWorkersSettled)'), finish.index('B07bClearPreparedPacing();'))
        enable = self.observer.split('internal void B07bEnableLegacyJetRateAudit(', 1)[1].split('internal void B07bStopLegacyJetRateAudit()', 1)[0]
        self.assertLess(enable.index('File.WriteAllText(path,'), enable.index('b07bLegacyJetRatePath = path;'))

    def test_temporal_conflict_before_fixture_seed(self):
        self.assertLess(self.fixture.index('"temporal probe conflicts with pacing"'), self.fixture.index('EnableRegressionTemporalProbe();'))
        self.assertLess(self.fixture.index('"temporal probe conflicts with pacing"'), self.fixture.index('InitializeFixtureAir(autoFixture, false);'))
        launcher = (ROOT/'Tests/RuntimeRegression/RunRegression.ps1').read_text(encoding='utf-8')
        self.assertLess(launcher.index('if ($B07bPacing -and $TemporalProbe)'), launcher.index('$repo = (Resolve-Path'))


if __name__ == '__main__':
    unittest.main()
