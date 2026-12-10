"""Tracker 0.65.0 (Miguel, 29 Nov 2026): 'It says that the builder both has no work to do, but is also currently being
constrained.' With nothing queued, no Builder row is at the limit or tight (except a test box stuck right now), the one
sentence says when new features would wait for the Claude allowance, and the chip drops 'server too small'.
Run: python3 -m unittest discover -s tests"""
import os, pathlib, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
JS = (ROOT / 'web/app.js').read_text()


def fresh():
    os.environ['DATA_DIR'] = tempfile.mkdtemp()
    sys.path.insert(0, str(ROOT / 'app'))
    import importlib, server, feedback_inbox
    importlib.reload(feedback_inbox)
    importlib.reload(server)
    return server


WORK = {'pool': 0, 'held': 0, 'repos': 0, 'top_repo': 0, 'top_name': '', 'waiting': 0, 'oldest_h': 0, 'over_day': 0}
SV = {'hours': 54.3, 'cpus': 8, 'mem_total_mb': 32094, 'workers': 20, 'test_boxes': 2, 'workers_busy_now': 0,
      'cpu_busy_p50': 46.2, 'held_pct': 25, 'mem_free_p5_mb': 23592, 'disk_used_pct': 47.8, 'test_box_busy_pct': 57,
      'tester_wait_pct': 0, 'workers_enabled': 20, 'workers_fit': 9, 'quota_used_pct': 96.0, 'quota_resets_at': 4102444800,
      'test_box_leaks': 4, 'test_box_leak_min': 145, 'verdict': 'upgrade', 'test_box_verdict': 'fine',
      'quota_accounts': [{'label': 'b-max', 'used_pct': 96, 'in_use': True}, {'label': 'oscar-max', 'used_pct': 99, 'in_use': False}]}
EST = {'hours': 0.0, 'limit': 'test_boxes', 'repo_workers': 6, 'test_boxes': 2, 'pool': 0}


class IdleIsNotHeldBack(unittest.TestCase):
    def test_idle_rows_are_fine(self):
        s = fresh()
        r = s.builder_bottlenecks(WORK, SV, EST)
        self.assertEqual({x['status'] for x in r['rows']}, {'fine'})
        by = {x['key']: x['say'] for x in r['rows']}
        self.assertTrue(by['server'].startswith('Idle now. While busy:'))
        self.assertIn('held for resources 25%', by['server'])
        self.assertTrue(by['test_boxes'].startswith('Nothing waits for one now.'))
        self.assertTrue(by['allowance'].startswith('Nothing waits on it now.'))
        self.assertIn('Every account is at 95% or more', by['allowance'])
        self.assertTrue(r['slowest'].startswith('Nothing to build right now. Everything would wait until an account resets'))
        self.assertEqual(r['help'], 'Nothing; the builder is out of work.')

    def test_busy_still_names_the_limits(self):
        s = fresh()
        w = {**WORK, 'pool': 12, 'repos': 5, 'top_repo': 3, 'top_name': 'wizard-ux', 'waiting': 12, 'oldest_h': 3}
        r = s.builder_bottlenecks(w, SV, {**EST, 'pool': 12, 'hours': 3})
        st = {x['key']: x['status'] for x in r['rows']}
        self.assertEqual((st['server'], st['allowance']), ('limit', 'limit'))
        self.assertTrue(r['slowest'].startswith('Slowest part: the Claude allowance.'))
        self.assertIn('Another Claude subscription', r['help'])

    def test_stuck_box_still_tight_when_idle(self):
        s = fresh()
        r = s.builder_bottlenecks(WORK, {**SV, 'test_boxes_leaked_now': 1}, EST)
        self.assertEqual({x['key']: x['status'] for x in r['rows']}['test_boxes'], 'tight')

    def test_one_account_with_room_is_not_a_hold(self):
        s = fresh()   # 0.68.1: the pool decides; one account under 95% means the builder still runs
        sv = {**SV, 'quota_accounts': [{'label': 'a', 'used_pct': 94, 'in_use': True}, {'label': 'b', 'used_pct': 100, 'in_use': False, 'resets_at': 0}]}
        q = s._allowance(sv)
        self.assertEqual(q['status'], 'tight')
        self.assertNotIn('on hold', q['say'])
        self.assertIn('Used: a 94% (in use), b 100% (full).', q['say'])

    def test_chip_drops_server_word_when_out_of_work(self):
        self.assertIn("const svWord = w.pool && sv && !sv.stale && SERVER_WORD[sv.verdict];", JS)
        self.assertIn("(w.pool && sv && sv.verdict === 'upgrade') ? ' stale'", JS)


if __name__ == '__main__':
    unittest.main()
