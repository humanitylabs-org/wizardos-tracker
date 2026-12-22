"""Tracker 0.70.0 (Miguel, 22 Dec 2026): a Look's own folder ships like a bug fix (no switch, no show-and-tell)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'app'))
import server as S  # noqa: E402


class LookLane(unittest.TestCase):
    def test_default_lane(self):
        ll = S.policy_base()['look_lane']
        self.assertEqual(ll['label'], 'look')
        self.assertEqual(ll['repo'], 'wizard-ux')
        self.assertIn('web/looks/classic/', ll['except'])
        self.assertIn('web/looks/look-api.js', ll['api_paths'])
        self.assertIn('web/core/looks.js', ll['api_paths'])

    def test_policy_exposes_look_and_look_api(self):
        ff = S.policy()['builder_rules']['feature_flow']
        self.assertEqual(ff['look']['switch'], 'none')
        self.assertIsNone(ff['look']['decider'])
        self.assertIsNone(ff['look']['show_and_tell'])
        self.assertEqual(ff['look']['label'], 'look')
        self.assertEqual(ff['look_api']['switch'], 'none')
        self.assertIn('review', ff['look_api']['review'])
        # Classic and core stay as they were
        self.assertIn('James', ff['core']['switch'])

    def test_override_label(self):
        with mock.patch.object(S, '_policy_file', return_value={'look_lane': {'label': 'looks-lane', 'off': True}}):
            ll = S.policy_base()['look_lane']
        self.assertEqual(ll['label'], 'looks-lane')
        self.assertTrue(ll['off'])
        self.assertIn('web/looks/classic/', ll['except'])


if __name__ == '__main__':
    unittest.main()
