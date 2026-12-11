"""0.68.0 (Miguel, 7 Dec 2026): Clips Pipeline and Calendar features filed in the core repo wizard-os switch an app, so
their filer decides them, not James. Shell switches (`wizard/...`, `<person>/...`, `tg-style:...`) stay James's.
Run: python3 -m unittest discover -s tests"""
import unittest

from test_013 import GH, S, reset
from test_017 import people
from test_048 import BOT, piece

ORG = 'humanitylabs-org'
OS_, MUSIC = f'{ORG}/wizard-os', f'{ORG}/wizard-music'


def item(i, repo, day, decider, switch=None, part_of=()):
    return {'id': f'{repo}#{i}', 'repo': repo, 'number': i, 'created_at': f'2026-12-{day:02d}T00:00:00Z', 'decider': decider,
            'switch': switch, '_part_of': [p.lower() for p in part_of]}


class AppSwitchDecider(unittest.TestCase):
    def setUp(self):
        GH.issues.clear()
        reset()
        people()

    # 0.68.3: Clips Pipeline now has its own decider (James, app_deciders), so these use another app's switch
    def test_app_switch_in_core_is_the_filer(self):
        self.assertEqual(S.show_decider(OS_, 'mistermizel', '', switch='second-hand:edit-progress'), 'Miguel')
        self.assertEqual(S.show_decider(OS_, 'JanMesaric', '', switch='wizard-calendar:reminders'), 'Jan')
        self.assertEqual(S.show_decider(OS_, 'stranger', '', switch='second-hand:range-select'), 'Miguel')   # default

    def test_shell_switches_stay_james(self):
        for sw in ('wizard/image-zoom', 'miguel/tg-sizing', 'tg-style:app-popups', 'wizard-os:thing', None, '',
                   'Settings > Music > Radio', 'none'):
            self.assertEqual(S.show_decider(OS_, 'mistermizel', '', switch=sw), 'James', sw)

    def test_app_repo_unchanged(self):
        for sw in (None, 'wizard/image-zoom', 'tg-style:app-popups', 'wizard-music:curated-radio'):
            self.assertEqual(S.show_decider(MUSIC, 'mistermizel', '', switch=sw), 'Miguel', sw)
            self.assertEqual(S.show_decider(MUSIC, 'jdefleur', '', switch=sw), 'James', sw)

    def test_app_switch_app(self):
        self.assertEqual(S.app_switch_app('Clips-Pipeline:Edit-Progress'), 'clips-pipeline')
        for sw in ('wizard/image-zoom', 'tg-style:app-popups', 'wizard:x', None, 'none', 'Settings: x'):
            self.assertIsNone(S.app_switch_app(sw), sw)

    def test_ideas(self):
        base = S.policy_base()
        g = S.idea_groups([item(1, OS_, 1, 'Miguel', 'clips-pipeline:edit-progress'),
                           item(2, f'{ORG}/clips-pipeline', 2, 'Miguel', 'clips-pipeline:edit-progress')], base)
        self.assertEqual(g[f'{OS_}#1'.lower()]['decider'], 'Miguel')
        g = S.idea_groups([item(1, f'{ORG}/clips-pipeline', 1, 'Miguel', 'wizard/zoom'),
                           item(2, OS_, 2, 'James', 'wizard/zoom')], base)
        self.assertEqual(g[f'{OS_}#2'.lower()]['decider'], 'James')

    def test_show_items_use_the_switch(self):
        nodes = [piece(1, OS_, 1, switch='second-hand:edit-progress'), piece(2, OS_, 2, switch='wizard/image-zoom'),
                 piece(3, OS_, 3, switch='tg-style:app-popups')]
        old = S._view_nodes
        S._view_nodes = lambda *a, **k: (nodes, len(nodes))
        try:
            S._decide_cache.clear()
            got = {i['number']: i['decider'] for i in S._show_items({'token': 't-0680'}, S.policy_base(), refresh=True)}
        finally:
            S._view_nodes = old
        self.assertEqual(got, {1: 'Miguel', 2: 'James', 3: 'James'})

    def test_withdraw_decider(self):
        seen, old = [], S.withdraw_plan
        S.withdraw_plan = lambda *a, **k: seen.append(a[7]) or {}
        try:
            for sw in ('second-hand:edit-progress', 'wizard/image-zoom', 'tg-style:app-popups'):
                S.withdraw_for({'token': 'x'}, OS_, 'feature', 'open', None, ['feature', 'show-and-tell'], 'mistermizel', '',
                               [(BOT, f'Switch: {sw}')], 'mistermizel', S.policy_base())
        finally:
            S.withdraw_plan = old
        self.assertEqual(seen, ['Miguel', 'James', 'James'])

if __name__ == '__main__':
    unittest.main()
