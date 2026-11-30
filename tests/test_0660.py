"""Tracker 0.66.0 (Miguel, 28-29 Nov 2026): How it shipped (wizardos-tracker#159) and Withdraw your own item (#161).
Run: python3 -m unittest discover -s tests"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

from test_013 import GH, S, reset
from test_017 import people

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / 'web/app.js').read_text()
CLOSED = []
HAND_FIX = 'What changed: the list no longer jumps when a message arrives.\nSwitch: none (a bug fix, on for everyone)'
HAND_NEW = 'What changed: adds a new Archive button to the thread menu.\nSwitch: none'
HAND_SW = 'What changed: adds a new Snooze button on each thread.\nSwitch: wizard/snooze-threads'
HAND_SW_REPAIR = 'What changed: home-screen apps no longer open on a blank window; fixed the frame load.\nSwitch: wizard/app-frame'


def rows(*bodies, who='wizardosbuilder'):
    return [(who, b, '2026-11-28T00:00:00Z') for b in bodies]


class Version(unittest.TestCase):
    def test_versions_agree(self):
        self.assertEqual(S.VERSION, '0.66.0')
        self.assertIn("const PAGE_VERSION = '0.66.0';", JS)
        self.assertIn("version: '0.66.0' });", JS)
        self.assertEqual(json.loads((ROOT / 'runtipi/config.json').read_text())['version'], '0.66.0')
        self.assertEqual(json.loads((ROOT / 'openapi.json').read_text())['info']['version'], '0.66.0')
        self.assertIn('**0.66.0**', (ROOT / 'wizard.md').read_text())
        self.assertIn('version: 0.66.0', (ROOT / 'skill/SKILL.md').read_text())

    def test_routes_and_tools(self):
        api = json.loads((ROOT / 'openapi.json').read_text())['paths']
        for p in ('/api/withdraw', '/api/shipped', '/api/shipped/check'):
            self.assertIn(p, api)
        names = {t['name'] for t in S.TOOLS}
        self.assertTrue({'board_withdraw', 'board_shipped', 'board_ship_check'} <= names)
        self.assertTrue({'board_withdraw', 'board_shipped', 'board_ship_check'} <= set(S.CALLS))
        skill = (ROOT / 'skill/SKILL.md').read_text()
        self.assertIn('board_withdraw', skill)
        self.assertIn('board_shipped', skill)


class HowShipped(unittest.TestCase):
    def setUp(self):
        reset()

    def test_bug_fix_is_on_right_away(self):
        h = S.how_shipped('bug', ['bug'], rows(HAND_FIX))
        self.assertEqual((h['way'], h['text'], h['switch'], h['flag']), ('on', 'On right away', None, None))

    def test_feature_with_switch_line_is_behind_a_switch(self):
        h = S.how_shipped('feature', ['feature', 'show-and-tell'], rows(HAND_SW))
        self.assertEqual((h['way'], h['switch'], h['flag']), ('switch', 'wizard/snooze-threads', None))

    def test_app_switch_line_counts(self):
        h = S.how_shipped('feature', ['feature'], rows('What changed: adds drag.\nSwitch: wizard-calendar:drag-events'))
        self.assertEqual((h['way'], h['switch']), ('switch', 'wizard-calendar:drag-events'))

    def test_bug_that_adds_something_new_is_flagged(self):
        h = S.how_shipped('bug', ['bug'], rows(HAND_NEW))
        self.assertEqual(h['way'], 'on')
        self.assertEqual(h['flag']['should'], 'switch')
        self.assertIn('adds something new', h['flag']['why'])
        self.assertEqual(h['answers']['verdict'], None)

    def test_switched_feature_that_only_repairs_is_flagged(self):
        h = S.how_shipped('feature', ['feature'], rows(HAND_SW_REPAIR))
        self.assertEqual((h['way'], h['flag']['should']), ('switch', 'on'))

    def test_moved_to_features_is_shown(self):
        h = S.how_shipped('feature', ['feature'], rows('Moved to features: this asks for something new (a new tab). Move it back to bug if that\'s wrong.', HAND_SW))
        self.assertTrue(h['moved'])

    def test_switch_removal_and_audit_items_are_not_tagged(self):
        self.assertIsNone(S.how_shipped('feature', ['feature', 'switch-remove'], rows(HAND_SW)))
        self.assertIsNone(S.how_shipped('feature', ['feature'], rows(HAND_SW), body='x\n<!-- switch-audit: wizard/x -->'))
        self.assertIsNone(S.how_shipped('goal', ['goal'], rows(HAND_SW)))

    def test_answers_newest_per_person_and_verdict(self):
        r = [('mistermizel', 'How it shipped: right as is \u2014 Miguel (@mistermizel)', 'a'),
             ('jdefleur', 'How it shipped: should have been the other way \u2014 James (@jdefleur)', 'b'),
             ('oscarhenrycollins', 'How it shipped: should have been the other way \u2014 Miguel (@oscarhenrycollins)', 'c'),
             ('stranger', 'How it shipped: right as is \u2014 James (@jdefleur)', 'd')]   # someone else's words don't count
        a = S.ship_answers(r)
        self.assertEqual((a['right'], a['other'], a['verdict']), (0, 2, 'other'))
        self.assertEqual(a['by']['Miguel'], 'other')   # Miguel and his agent are one person: newest wins


def node(num, labels, bodies, merged_at, state='OPEN', reason=None, closed=None, repo='humanitylabs-org/wizard-ux'):
    return {'number': num, 'title': f'Item {num}', 'url': f'https://github.com/{repo}/issues/{num}', 'body': '',
            'state': state, 'stateReason': reason, 'closedAt': closed, 'repository': {'nameWithOwner': repo},
            'labels': {'nodes': [{'name': l} for l in labels]},
            'comments': {'nodes': [{'author': {'login': 'wizardosbuilder'}, 'body': b, 'createdAt': merged_at} for b in bodies]},
            'timelineItems': {'nodes': ([{'source': {'__typename': 'PullRequest', 'merged': True, 'mergedAt': merged_at}}] if merged_at else [])}}


class Summary(unittest.TestCase):
    def setUp(self):
        reset()
        S._ship_said.clear()

    def test_counts_each_way_and_misfile_rate(self):
        now = S._ts('2026-11-30T00:00:00Z')
        ns = [node(1, ['bug'], [HAND_FIX], '2026-11-29T00:00:00Z', 'CLOSED', 'COMPLETED', '2026-11-29T01:00:00Z'),
              node(2, ['bug'], [HAND_NEW], '2026-11-28T00:00:00Z'),
              node(3, ['feature', 'show-and-tell'], [HAND_SW], '2026-11-27T00:00:00Z'),
              node(4, ['feature', 'switch-default'], [HAND_SW], '2026-11-10T00:00:00Z', 'CLOSED', 'COMPLETED', '2026-11-29T00:00:00Z'),
              node(5, ['bug'], [HAND_FIX], None),                                   # not merged: not counted
              node(6, ['feature', 'switch-remove'], ['What changed: removed it.\nSwitch: none'], '2026-11-29T00:00:00Z', 'CLOSED', 'COMPLETED', '2026-11-29T02:00:00Z')]
        ns[1]['comments']['nodes'].append({'author': {'login': 'jdefleur'}, 'body': 'How it shipped: should have been the other way \u2014 James (@jdefleur)', 'createdAt': 'x'})
        out = S.shipped_summary(ns, now)
        self.assertEqual((out['on'], out['switch'], out['added']), (2, 1, 1))
        self.assertEqual((out['removed'], out['removed_dropped']), (1, 1))   # #4 said yes and closed; #6 removed a dropped one
        self.assertEqual([f['number'] for f in out['flagged']], [2])
        self.assertEqual((out['answered'], out['misfiled'], out['rate']), (1, 1, 100))
        self.assertNotIn('humanitylabs-org/wizard-ux#4', out['items'])   # merged before the 7 days
        self.assertEqual(out['items']['humanitylabs-org/wizard-ux#3']['way'], 'switch')

    def test_first_merge_wins(self):
        n = node(1, ['feature'], [HAND_SW], '2026-11-20T00:00:00Z')
        n['timelineItems']['nodes'].append({'source': {'__typename': 'PullRequest', 'merged': True, 'mergedAt': '2026-11-29T00:00:00Z'}})
        self.assertEqual(S.first_merge(n), '2026-11-20T00:00:00Z')

    def test_switch_waits(self):
        now = S._ts('2026-11-30T00:00:00Z')
        sws = [{'id': 'wizard/a', 'name': 'A', 'issues': [{'ref': 'o/r#1', 'state': 'open', 'reason': None, 'closed_at': None, 'labels': []}], 'audit_open': False},
               {'id': 'wizard/b', 'name': 'B', 'issues': [], 'audit_open': False},
               {'id': 'wizard/c', 'name': 'C', 'issues': [], 'audit_open': True},
               {'id': 'wizard/d', 'name': 'D', 'issues': [{'ref': 'o/r#4', 'state': 'closed', 'reason': 'completed', 'closed_at': '2026-11-29T00:00:00Z', 'labels': ['switch-default']}], 'audit_open': False},
               {'id': 'wizard/e', 'name': 'E', 'issues': [{'ref': 'o/r#5', 'state': 'closed', 'reason': 'not_planned', 'closed_at': '2026-11-28T00:00:00Z', 'labels': ['dropped']}], 'audit_open': False}]
        yes_open = [{'number': 9, 'title': 'Nine', 'url': 'u', 'repository': {'nameWithOwner': 'o/r'}, 'labels': {'nodes': [{'name': 'switch-default'}]},
                     'timelineItems': {'nodes': [{'createdAt': '2026-11-29T12:00:00Z', 'label': {'name': 'switch-default'}}]}}]
        nd, sy = S.switch_waits(sws, yes_open, now)
        self.assertEqual([x['switch'] for x in nd], ['wizard/b', 'wizard/e'])
        self.assertIn('switch audit', nd[0]['waits_on'])
        self.assertIn('James', nd[0]['waits_on'])
        self.assertEqual([x.get('item') for x in sy], ['o/r#9', 'o/r#4'])
        self.assertEqual(sy[0]['waited_s'], 12 * 3600)
        self.assertEqual(sy[0]['waits_on'], 'the builder')

    def test_shipped_view_is_cached_five_minutes(self):
        people()
        calls = []
        with mock.patch.object(S, '_view_nodes', lambda *a, **k: (calls.append(k.get('query')) or ([], 0))), \
                mock.patch.object(S, 'team_switches', lambda *a, **k: []):
            S._shipped.clear()
            a = S.shipped_view('m', {})
            S.shipped_view('m', {})
            self.assertEqual(len(calls), 2)          # one 7-day read + one switch-default read, then cached
            S.shipped_view('m', {'refresh': True})
            self.assertEqual(len(calls), 4)
        self.assertEqual(a['cache_seconds'], 300)
        self.assertEqual((a['no_decision'], a['said_yes']), ([], []))


class Plan(unittest.TestCase):
    def setUp(self):
        reset()

    def plan(self, kind, labels, switched, viewer='Miguel', state='open', reason=None):
        return S.withdraw_plan(kind, state, reason, labels, switched, 'Miguel', viewer, 'James')

    def test_not_merged_closes(self):
        p = self.plan('feature', ['feature', 'building'], False)
        self.assertEqual((p['mode'], p['can']), ('close', True))
        self.assertIn('open pull requests close', p['say'])

    def test_merged_behind_switch_cleans_up(self):
        p = self.plan('feature', ['feature', 'show-and-tell'], True)
        self.assertEqual((p['mode'], p['can']), ('cleanup', True))
        self.assertIn('no second show-and-tell', p['say'])

    def test_on_for_everyone_is_refused_with_why(self):
        for labels, sw, kind in ((['feature', 'switch-default'], True, 'feature'), (['feature', 'show-and-tell'], False, 'feature'),
                                 (['bug', 'ai-review'], False, 'bug')):
            p = self.plan(kind, labels, sw)
            self.assertEqual((p['mode'], p['can']), ('on', False), labels)
            self.assertIn('already on for everyone', p['why'])
        self.assertIn('James', self.plan('feature', ['feature', 'switch-default'], True)['why'])

    def test_someone_else_sees_why(self):
        p = self.plan('feature', ['feature'], False, viewer='James')
        self.assertEqual((p['mode'], p['can']), ('close', False))
        self.assertEqual(p['why'], 'Only Miguel, who opened it, or his agent can withdraw it.')

    def test_closed_and_goals(self):
        self.assertEqual(self.plan('feature', ['feature', 'dropped'], False, state='closed', reason='not_planned')['mode'], 'closed')
        self.assertEqual(self.plan('goal', ['goal'], False)['mode'], 'goal')

    def test_unswitched_show_and_tell_still_counts_as_switched(self):
        self.assertTrue(S.item_switched(['feature', 'show-and-tell'], ['What changed: x'], [], ''))
        self.assertFalse(S.item_switched(['feature', 'show-and-tell'], ['What changed: x\nSwitch: none'], [], ''))
        self.assertTrue(S.item_switched(['feature'], [HAND_SW], [HAND_SW], ''))

    def test_withdrawn_of(self):
        r = [('mistermizel', 'Withdrawn by Miguel (@mistermizel), who opened it.\n\nWhy: Changed my mind\n\nBuilder: stop work on this.', 't'),
             ('jdefleur', 'Withdrawn by Miguel (@mistermizel), who opened it.', 'u')]   # forged: wrong author
        w = S.withdrawn_of(r)
        self.assertEqual((w['by'], w['why'], w['login']), ('Miguel', 'Changed my mind', 'mistermizel'))


class Withdraw(unittest.TestCase):
    def setUp(self):
        GH.issues.clear()
        CLOSED.clear()
        reset({'core_repos': ['wizard-os']})
        people()
        for name, fn in (('_close', lambda acct, full, number, reason='completed': CLOSED.append((number, reason))),
                         ('_ensure_label', lambda *a, **k: None),
                         ('_close_linked_prs', lambda *a, **k: (['https://github.com/humanitylabs-org/wizard-ux/pull/9'], []))):
            p = mock.patch.object(S, name, fn)
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        reset()

    def test_opener_withdraws_unmerged(self):
        GH.issues[90] = {'user': 'oscarhenrycollins', 'labels': {'feature', 'building'}, 'comments': []}
        r = S.withdraw_item('m', {'repo': 'wizard-ux', 'number': 90, 'reason': 'Changed my mind'})
        self.assertEqual((r['mode'], r['cleanup'], r['by']), ('close', False, 'Miguel'))
        self.assertEqual(r['closed_prs'], ['https://github.com/humanitylabs-org/wizard-ux/pull/9'])
        self.assertEqual(CLOSED, [(90, 'not_planned')])
        labels = GH.issues[90]['labels']
        self.assertTrue({'withdrawn', 'dropped'} <= labels, labels)
        self.assertNotIn('building', labels)
        body = GH.issues[90]['comments'][-1][1]
        self.assertTrue(body.startswith('Withdrawn by Miguel (@mistermizel), who opened it.'))
        self.assertIn('Why: Changed my mind', body)
        self.assertIn('pull/9', body)

    def test_merged_behind_switch_labels_cleanup(self):
        GH.issues[91] = {'user': 'mistermizel', 'labels': {'feature', 'show-and-tell'}, 'comments': [('wizardosbuilder', HAND_SW)]}
        r = S.withdraw_item('m', {'repo': 'wizard-ux', 'number': 91})
        self.assertEqual((r['mode'], r['cleanup'], r['closed_prs']), ('cleanup', True, []))
        self.assertTrue({'withdrawn', 'dropped', 'switch-cleanup'} <= GH.issues[91]['labels'])
        self.assertNotIn('show-and-tell', GH.issues[91]['labels'])
        self.assertIn('No second show-and-tell', GH.issues[91]['comments'][-1][1])

    def test_someone_else_is_refused(self):
        GH.issues[92] = {'user': 'mistermizel', 'labels': {'feature'}, 'comments': []}
        with self.assertRaises(S.Problem) as e:
            S.withdraw_item('j', {'repo': 'wizard-ux', 'number': 92})
        self.assertEqual(e.exception.code, 403)
        self.assertEqual(CLOSED, [])

    def test_on_for_everyone_is_refused(self):
        GH.issues[93] = {'user': 'mistermizel', 'labels': {'feature', 'switch-default'}, 'comments': [('wizardosbuilder', HAND_SW)]}
        with self.assertRaises(S.Problem) as e:
            S.withdraw_item('m', {'repo': 'wizard-ux', 'number': 93})
        self.assertEqual((e.exception.code, e.exception.reason), (409, 'on'))
        self.assertIn('normal yes or no', e.exception.message)
        self.assertEqual(CLOSED, [])

    def test_agent_needs_owner_request(self):
        GH.issues[94] = {'user': 'mistermizel', 'labels': {'feature'}, 'comments': []}
        with self.assertRaises(S.Problem):
            S.withdraw_item(None, {'repo': 'wizard-ux', 'number': 94}, agent=True)

    def test_ship_check_posts_answer(self):
        GH.issues[95] = {'user': 'mistermizel', 'labels': {'bug'}, 'comments': []}
        S._ship_said.clear()
        r = S.ship_check('j', {'repo': 'wizard-ux', 'number': 95, 'answer': 'other'})
        self.assertEqual((r['by'], r['answer']), ('James', 'other'))
        self.assertEqual(GH.issues[95]['comments'][-1][1], 'How it shipped: should have been the other way \u2014 James (@jdefleur)')
        a = S.ship_answers([('jdefleur', GH.issues[95]['comments'][-1][1], 'x')])
        self.assertEqual(a['verdict'], 'other')
        with self.assertRaises(S.Problem):
            S.ship_check('j', {'repo': 'wizard-ux', 'number': 95, 'answer': 'maybe'})


class Page(unittest.TestCase):
    def test_withdraw_is_shown_to_everyone_and_says_why(self):
        self.assertIn("if (!plan.can) { b.setAttribute('aria-disabled', 'true'); b.disabled = true; why.textContent = plan.why || ''; }", JS)
        self.assertIn("api('api/withdraw'", JS)
        self.assertIn('id="d-withdraw"', (ROOT / 'web/index.html').read_text())

    def test_how_it_shipped_card(self):
        self.assertIn("'How it shipped · last 7 days'", JS)
        self.assertIn("'Switches with no decision pending'", JS)
        self.assertIn("'Said yes, switch still on'", JS)
        self.assertIn("smallBtn('Right as is'", JS)
        self.assertIn("'Should have been the other way'", JS)
        self.assertIn('id="shipped"', (ROOT / 'web/index.html').read_text())

    def test_new_css_has_no_colour_literals(self):
        css = (ROOT / 'web/styles.css').read_text()
        new = css[css.index('/* 0.66.0'):]
        self.assertNotRegex(new, r'#[0-9a-fA-F]{3,8}\b|rgba?\(')
        self.assertNotRegex(new, r'font-size:\s*\d+px')


if __name__ == '__main__':
    unittest.main()
