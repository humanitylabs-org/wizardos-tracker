"""Tracker 0.68.3 (Miguel, 11 Dec 2026): Clips Pipeline features are decided by James, whoever filed them."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'app'))
import server as S  # noqa: E402


class ClipsGoesToJames(unittest.TestCase):
    def test_app_decider(self):
        base = S.policy_base()
        self.assertEqual(base['app_deciders'].get('clips-pipeline'), 'James')
        for author in ('nolanjamesfyfe-eng', 'mistermizel', 'wizardos-builder[bot]'):
            self.assertEqual(S.show_decider('humanitylabs-org/wizard-os', author, '', base, None,
                                            'clips-pipeline:range-select'), 'James')

    def test_other_apps_unchanged(self):
        base = S.policy_base()
        self.assertEqual(S.show_decider('humanitylabs-org/wizard-os', 'x', '', base, None, 'wizard/image-zoom'),
                         base['show_deciders']['core'])


if __name__ == '__main__':
    unittest.main()
