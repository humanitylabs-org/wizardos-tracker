"""Tracker 0.69.0 (Miguel, 15 Dec 2026, #183): Robert's own features are his to decide, also in core repos."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'app'))
import server as S  # noqa: E402


class RobertDecidesHisOwn(unittest.TestCase):
    def test_robert_and_nebula(self):
        base = S.policy_base()
        self.assertEqual(S.person_of('mynebularobot', base), 'Robert')
        for who in ('hacalastudio', 'mynebularobot'):
            self.assertEqual(S.show_decider('humanitylabs-org/wizard-ux', who, '', base, None, 'wizard/x'), 'Robert')

    def test_others_unchanged(self):
        base = S.policy_base()
        for who in ('mistermizel', 'JanMesaric', 'defleur-agents', 'stranger'):
            self.assertEqual(S.show_decider('humanitylabs-org/wizard-ux', who, '', base, None, 'wizard/x'), 'James')

    def test_policy_says_auto_yes(self):
        self.assertIn('Robert', S.policy_base()['self_deciders'])


if __name__ == '__main__':
    unittest.main()
