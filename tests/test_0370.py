"""0.67.0 (Miguel, 2 Dec): the 0.37.0 UX tweak fast lane is gone; a ux_tweak flag files a normal feature."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
import server as s


class NoUxTweak(unittest.TestCase):
    def test_policy_has_no_ux_tweakers(self):
        self.assertNotIn('ux_tweakers', s.policy_base())
        self.assertFalse(hasattr(s, 'ux_lane'))

    def test_flag_files_normal_feature_without_label_creation(self):
        made = {}
        def create(acct, full, title, body, label):
            made.update(full=full, body=body, labels=label); return {'labels': label}
        with mock.patch.object(s, 'account_for', return_value=('k', {'login': 'hacalastudio', 'token': 't'})), \
             mock.patch.object(s, '_create', side_effect=create), \
             mock.patch.object(s, '_ensure_label') as ens, \
             mock.patch.object(s, 'dupe_check', return_value=[]), \
             mock.patch.object(s, 'settings', return_value={'org': 'humanitylabs-org'}):
            s.report_feature('robert', {'repo': 'wizard-ux', 'title': 'Tighter chat padding', 'ux_tweak': True})
        self.assertEqual(made['labels'], ['feature'])
        self.assertNotIn('UX tweak', made['body'])
        ens.assert_not_called()

    def test_mcp_schema_has_no_flag(self):
        names = {t['name']: t for t in s.TOOLS}
        for n in ('board_report_feature', 'report_or_request'):
            self.assertNotIn('ux_tweak', names[n]['inputSchema']['properties'])


if __name__ == '__main__':
    unittest.main()
