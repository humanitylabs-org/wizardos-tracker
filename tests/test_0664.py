"""Tracker 0.66.4 (James, 1 Dec 2026, wizardos-tracker#171): a feature card waiting on James's show-and-tell showed the
goal sections (No status yet, Status history, Done-list, only James closes goals, Linked bugs and features) and no
Approve / Decline or Try it, because the detail took 'the Goals tab is open' to mean 'this is a goal'. An item is a
goal by its own labels now. The UI test opens real cards in headless Chromium.
Run: python3 -m unittest discover -s tests"""
import functools
import http.server
import json
import re
import shutil
import subprocess
import sys
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / 'web' / 'app.js').read_text()
sys.path.insert(0, str(ROOT / 'app'))
import server as S  # noqa: E402

CHROME = next((shutil.which(b) for b in ('chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable') if shutil.which(b)), None)


class Source(unittest.TestCase):
    def test_version(self):
        self.assertEqual(S.VERSION, '0.66.4')
        self.assertIn("const PAGE_VERSION = '0.66.4';", JS)
        self.assertIn("version: '0.66.4' });", JS)
        self.assertEqual(json.loads((ROOT / 'runtipi/config.json').read_text())['version'], '0.66.4')
        self.assertEqual(json.loads((ROOT / 'openapi.json').read_text())['info']['version'], '0.66.4')
        self.assertIn('**0.66.4**', (ROOT / 'wizard.md').read_text())

    def test_the_detail_never_asks_which_tab_is_open_to_call_an_item_a_goal(self):
        for fn in ('roles', 'detailGoal', 'detailAct'):
            with self.subTest(fn):
                body = re.search(r'^function ' + fn + r'\(.*?^}', JS, re.S | re.M).group(0)
                self.assertNotIn("view === 'goals'", body)
                self.assertNotIn("view !== 'goals'", body)
                self.assertIn('isGoal(', body)


@unittest.skipUnless(shutil.which('node') and CHROME, 'node or chromium missing')
class RenderedDetail(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler = functools.partial(type('Q', (http.server.SimpleHTTPRequestHandler,), {'log_message': lambda *a: None}),
                                    directory=str(ROOT / 'web'))
        cls.httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        url = f'http://127.0.0.1:{cls.httpd.server_address[1]}/index.html'
        p = subprocess.run(['node', str(ROOT / 'tests' / 'cdp_eval.mjs'), CHROME, url, str(ROOT / 'tests' / 'feature_not_goal_fixture.js')],
                           capture_output=True, text=True, timeout=90)
        if p.returncode:
            raise AssertionError(p.stderr or p.stdout)
        cls.out = json.loads(p.stdout.strip().splitlines()[-1])

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def test_a_feature_opened_on_the_goals_tab_has_no_goal_sections(self):
        for k in ('feature_on_goals', 'bare_on_goals', 'feature_on_core'):
            with self.subTest(k):
                c = self.out[k]
                self.assertFalse(c['goalShown'], c)
                self.assertNotIn('goal', c['roles'].lower(), c)

    def test_its_decider_gets_the_pitch_a_live_switch_and_approve_decline(self):
        for k in ('feature_on_goals', 'feature_on_core'):
            with self.subTest(k):
                c = self.out[k]
                self.assertIn('Labels under every icon', c['act'])
                self.assertTrue(c['toggle'] and not c['grey'], c)
                self.assertEqual(c['coreSwitch'], 'wizard/phone-bar-lit')
                self.assertEqual(c['buttons'][-2:], ['Approve', 'Decline'])

    def test_the_bare_copy_from_a_link_says_it_is_loading(self):
        self.assertIn('Loading what it needs', self.out['bare_on_goals']['act'])

    def test_a_goal_card_is_unchanged(self):
        for k in ('goal_on_goals', 'goal_on_core'):
            with self.subTest(k):
                c = self.out[k]
                self.assertTrue(c['goalShown'], c)
                self.assertIn('Status history', c['goalText'])
                self.assertIn('only James closes goals', c['goalText'])
                self.assertIn('Human-led goal', c['roles'])
                self.assertEqual(c['act'], '')


if __name__ == '__main__':
    unittest.main()
