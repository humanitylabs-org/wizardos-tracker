"""Tracker 0.66.5 (Miguel, 1 Dec 2026, wizardos-tracker#170). James: experimental switches must never reach everyone
without an explicit yes from the decider. The 0.51.0 rule (an idea filed by its own decider approved itself after 7
quiet days, done by the builder's sweep off policy feature_flow.auto_approve and /api/decisions auto_due) is gone.
Run: python3 -m unittest discover -s tests"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / 'web' / 'app.js').read_text()
sys.path.insert(0, str(ROOT / 'app'))
import server as S  # noqa: E402

ORG = 'humanitylabs-org'


class Version(unittest.TestCase):
    def test_version(self):
        self.assertEqual(S.VERSION, '0.66.5')
        self.assertIn("const PAGE_VERSION = '0.66.5';", JS)
        self.assertIn("version: '0.66.5' });", JS)
        self.assertEqual(json.loads((ROOT / 'runtipi/config.json').read_text())['version'], '0.66.5')
        self.assertEqual(json.loads((ROOT / 'openapi.json').read_text())['info']['version'], '0.66.5')
        self.assertIn('**0.66.5**', (ROOT / 'wizard.md').read_text())


class NothingApprovesItself(unittest.TestCase):
    def test_policy_has_no_auto_approve(self):
        p = S.policy()
        flow = p['builder_rules']['feature_flow']
        self.assertNotIn('auto_approve', flow)
        self.assertNotIn('auto_approve', json.dumps(p))

    def test_decisions_never_auto_due_even_for_an_old_self_filed_idea(self):
        old = {'id': f'{ORG}/wizard-music#1', 'repo': f'{ORG}/wizard-music', 'number': 1, 'title': 'Sort playlists',
               'url': 'https://github.com/x', 'category': 'app', 'created_at': '2026-10-01T00:00:00Z',
               'decider': 'Miguel', 'opener': 'Miguel', 'since': '2026-10-02T00:00:00Z', 'switch': 'music/sort',
               '_part_of': []}
        other = {**old, 'id': f'{ORG}/wizard-music#2', 'number': 2, 'switch': None, 'opener': 'Jan'}
        saved = S.account_for, S.show_ideas
        S.account_for = lambda person, agent=False: (None, {'login': 'mistermizel'})
        S.show_ideas = lambda acct, base, gone=(), refresh=False: ([old, other], S.idea_groups([old, other], base))
        try:
            for who in ('all', 'Miguel', None):
                d = S.decisions('m', {'for': who} if who else {})
                self.assertTrue(d['items'])
                for i in d['items']:
                    self.assertIs(i['auto_due'], False)
                    self.assertIsNone(i['auto_at'])
        finally:
            S.account_for, S.show_ideas = saved

    def test_the_card_says_nothing_about_turning_on_by_itself(self):
        self.assertFalse('for everyone by itself' in JS)
        self.assertFalse('auto_at' in JS)

    def test_the_skill_says_ideas_never_approve_themselves(self):
        sk = (ROOT / 'skill' / 'SKILL.md').read_text()
        self.assertIn('Ideas never approve themselves', sk)
        self.assertNotIn('Approved by itself after 7 days', sk)


if __name__ == '__main__':
    unittest.main()
