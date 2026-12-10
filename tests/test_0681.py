"""Tracker 0.68.1 (Miguel, 10 Dec 2026): the Claude allowance row said 'new features are on hold until the first account
resets' with new-max at 91% (in use) while b-max (74%) and oscar-max (5%) had room and the builder kept picking
features. The builder has no feature reserve and moves to the next account at 95%, so the row judges the whole pool.
Run: python3 -m unittest discover -s tests"""
import os, pathlib, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
NOW = 1796890000   # 10 Dec 2026


def fresh():
    os.environ['DATA_DIR'] = tempfile.mkdtemp()
    sys.path.insert(0, str(ROOT / 'app'))
    import importlib, server, feedback_inbox
    importlib.reload(feedback_inbox)
    importlib.reload(server)
    return server


LIVE = {'quota_used_pct': 91.0, 'quota_pct_per_hour': 2.4, 'quota_hours_left': 1.7, 'quota_resets_at': 1797159600,
        'quota_accounts': [{'label': 'new-max', 'used_pct': 91, 'resets_at': 1797159599, 'in_use': True},
                           {'label': 'b-max', 'used_pct': 74, 'resets_at': 1796976000, 'in_use': False},
                           {'label': 'oscar-max', 'used_pct': 5, 'resets_at': 1797098399, 'in_use': False}]}
WORK = {'pool': 40, 'held': 0, 'repos': 8, 'top_repo': 6, 'top_name': 'wizard-ux', 'repo_workers': 3,
        'waiting': 40, 'oldest_h': 3, 'over_day': 0}
RES = {'verdict': 'fine', 'hours': 30, 'cpus': 8, 'mem_total_mb': 32000, 'workers': 12, 'workers_fit': 6,
       'worker_min_per_item': 60, 'test_boxes': 2, 'box_h_per_item': 0.2, 'test_box_verdict': 'fine', 'held_pct': 0,
       'mem_free_p5_mb': 20000, 'disk_used_pct': 40, 'test_box_busy_pct': 10, 'tester_wait_pct': 0}


class Pool(unittest.TestCase):
    def test_the_live_pool_is_not_on_hold(self):
        s = fresh()
        q = s._allowance(LIVE, now=NOW)
        self.assertEqual(q['status'], 'fine', q)
        self.assertEqual(q['hold'], '')
        self.assertNotIn('on hold', q['say'])
        self.assertTrue(q['say'].startswith('Room left on all 3 accounts; the builder moves on at 95%. '
                                            'Used: oscar-max 5%, b-max 74%, new-max 91% (in use).'), q['say'])
        self.assertIn('At this pace the pool lasts until the next account resets', q['say'])

    def test_slowest_and_help_do_not_name_the_allowance(self):
        s = fresh()
        out = s.builder_bottlenecks(WORK, {**RES, **LIVE}, s.builder_estimate(WORK, RES))
        by = {r['key']: r for r in out['rows']}
        self.assertEqual(by['allowance']['status'], 'fine')
        self.assertNotIn('Claude allowance', out['slowest'])
        self.assertNotIn('Claude subscription', out['help'])

    def test_every_account_at_95_is_the_limit(self):
        s = fresh()
        full = {**LIVE, 'quota_accounts': [{**a, 'used_pct': 97} for a in LIVE['quota_accounts']]}
        q = s._allowance(full, now=NOW)
        self.assertEqual(q['status'], 'limit')
        self.assertEqual(q['hold'], f"Everything is on hold until the earliest account resets {s._day(1796976000)}.")
        out = s.builder_bottlenecks(WORK, {**RES, **full}, s.builder_estimate(WORK, RES))
        self.assertTrue(out['slowest'].startswith('Slowest part: the Claude allowance. Everything is on hold'), out['slowest'])
        self.assertIn('Another Claude subscription', out['help'])

    def test_one_full_account_is_said_but_not_a_hold(self):
        s = fresh()
        accts = [{**LIVE['quota_accounts'][0], 'used_pct': 99, 'in_use': False},
                 {**LIVE['quota_accounts'][1], 'in_use': True}, LIVE['quota_accounts'][2]]
        q = s._allowance({**LIVE, 'quota_accounts': accts}, now=NOW)
        self.assertNotEqual(q['status'], 'limit')
        self.assertIn('Room left on 2 of 3 accounts', q['say'])
        self.assertIn('new-max 99% (full, resets ', q['say'])

    def test_tight_when_the_pool_runs_out_before_a_reset(self):
        s = fresh()
        accts = [{**a, 'used_pct': 90} for a in LIVE['quota_accounts']]   # 15 points of room at 2.4/h: about 6 h
        q = s._allowance({**LIVE, 'quota_accounts': accts}, now=NOW)
        self.assertEqual(q['status'], 'tight')
        self.assertIn('the pool runs out in about 6 h, before the next account resets', q['say'])
        self.assertNotIn('on hold', q['say'])

    def test_every_account_past_85_is_tight_never_on_hold(self):
        s = fresh()
        accts = [{**a, 'used_pct': 88} for a in LIVE['quota_accounts']]
        q = s._allowance({**LIVE, 'quota_pct_per_hour': None, 'quota_accounts': accts}, now=NOW)
        self.assertEqual(q['status'], 'tight')
        self.assertNotIn('on hold', q['say'])

    def test_no_85_percent_hold_left_anywhere(self):
        src = (ROOT / 'app/server.py').read_text()
        self.assertFalse('ew features are on hold' in src, 'the 85% feature hold is back')


if __name__ == '__main__':
    unittest.main()
