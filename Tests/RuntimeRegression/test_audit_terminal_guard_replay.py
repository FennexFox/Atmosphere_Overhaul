"""Check that offline replay does not bypass the coupled capture validator."""
import unittest
from pathlib import Path
from unittest.mock import patch

import audit_terminal_guard_replay as replay
import test_frozen_schedule as schedule_tests


class TerminalGuardReplayTests(unittest.TestCase):
    def test_crossing_face_rejected_before_scalar_replay(self):
        fixture = schedule_tests.ScheduleTests().fixture()
        fixture.data['ductPhysicalFaces'][0][0] = 1
        root = Path('export')
        launch = dict(fixture.launch, lobePressureDifferencePa=50)
        with patch.object(replay, 'verify_export', return_value=2), \
             patch.object(replay, 'load', side_effect=[
                 {'runs': [{'runId': 'run'}]}, launch, fixture.data]), \
             patch.object(replay, 'inspect_coupled',
                          side_effect=lambda path: fixture.check()) as inspect, \
             patch.object(replay, 'targets') as targets:
            with self.assertRaisesRegex(ValueError, 'crossing/asymmetric physical face'):
                replay.audit(root)
            inspect.assert_called_once_with(root / 'run')
            targets.assert_not_called()

    def test_valid_post_arms_checked_before_replay(self):
        fixture = schedule_tests.ScheduleTests().fixture()
        root = Path('export')
        pressures = (50, 200, 400, 800)
        runs = [{'runId': str(p)} for p in pressures]
        loads = [{'runs': runs + [{'runId': 'baseline'}]}]
        for p in pressures:
            loads.extend([dict(fixture.launch, lobePressureDifferencePa=p), fixture.data])
        loads.append({'frozenPostSmooth': False})
        events = []
        def inspect(path):
            fixture.check()
            events.append(('inspect', path.name))
        def targets(rows, extra, diag, scale):
            events.append(('targets', None))
            return [r[7] for r in rows]
        with patch.object(replay, 'verify_export', return_value=9), \
             patch.object(replay, 'load', side_effect=loads), \
             patch.object(replay, 'inspect_coupled', side_effect=inspect), \
             patch.object(replay, 'targets', side_effect=targets), \
             patch.object(replay, 'verify_terminal', return_value={}):
            report = replay.audit(root)
        self.assertEqual(events, [e for p in pressures for e in
                                  [('inspect', str(p)), ('targets', None), ('targets', None)]])
        self.assertEqual([r['pressure'] for r in report['results']], list(pressures))


if __name__ == '__main__':
    unittest.main()
