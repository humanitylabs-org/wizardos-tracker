"""Tracker 0.65.2 (Miguel, 30 Nov 2026): 'the box is too small only makes sense if stuff is consistently sitting in a
queue because of resources; if the box was idle all day it is obviously not too small.' Live: held_pct 25% on the 8 CPU
box, oldest queued item under an hour, nothing over a day, and the Server row said 'Too small' with 'A bigger server
(KVM 8)'. A builder that reports held_delayed_pct is read by it; the help names the current size.
Run: python3 -m unittest discover -s tests"""
import json, os, pathlib, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]


def fresh():
    os.environ['DATA_DIR'] = tempfile.mkdtemp()
    sys.path.insert(0, str(ROOT / 'app'))
    import importlib, server, feedback_inbox
    importlib.reload(feedback_inbox)
    importlib.reload(server)
    return server


WORK = {'pool': 6, 'held': 0, 'repos': 3, 'top_repo': 4, 'top_name': 'wizard-os', 'repo_workers': 6, 'waiting': 6,
        'oldest_h': 0, 'over_day': 0}
SV = {'hours': 77.1, 'cpus': 8, 'mem_total_mb': 32094, 'workers': 20, 'test_boxes': 2, 'workers_busy_now': 6,
      'cpu_busy_p50': 46.2, 'held_pct': 25, 'held_any_pct': 38, 'held_delayed_pct': 0, 'wait_known_pct': 100,
      'long_wait_h': 4, 'mem_free_p5_mb': 22481, 'disk_used_pct': 38.6, 'test_box_busy_pct': 40, 'tester_wait_pct': 0,
      'workers_enabled': 20, 'workers_fit': 9, 'verdict': 'fine', 'test_box_verdict': 'fine'}
EST = {'hours': 1.5, 'limit': 'workers', 'repo_workers': 6, 'test_boxes': 2, 'pool': 6}


class DelayedHolds(unittest.TestCase):
    def rows(self, sv, work=WORK):
        out = fresh().builder_bottlenecks(work, sv, EST)
        return {x['key']: x for x in out['rows']}, out

    def test_brief_holds_read_fine_and_say_so(self):
        by, out = self.rows(SV)
        self.assertEqual(by['server']['status'], 'fine')
        self.assertEqual(by['server']['say'], 'Jobs were held briefly 25% of the time but nothing waited long: the '
                                              'server is fine. CPU busy 46% of the time.')
        self.assertNotIn('bigger server', out['help'])

    def test_busy_cpus_without_delay_are_tight_but_never_ask_for_a_bigger_server(self):
        by, out = self.rows({**SV, 'verdict': 'watch'})
        self.assertEqual(by['server']['status'], 'tight')
        self.assertIn('held briefly 25% of the time but nothing waited long', by['server']['say'])
        self.assertNotIn('bigger server', out['help'])

    def test_holds_that_delayed_work_are_the_limit_and_name_the_size(self):
        by, out = self.rows({**SV, 'held_delayed_pct': 22, 'verdict': 'upgrade'}, {**WORK, 'oldest_h': 9})
        self.assertEqual((by['server']['status'], by['server']['say']), ('limit', 'Too small: jobs were held for '
                         'resources while work waited long 22% of the time; CPU busy 46% of the time.'))
        self.assertIn('Jobs were held for resources while work waited long 22% of the time.', out['slowest'])
        self.assertIn('A bigger server (this one has 8 CPU, 31 GB).', out['help'])
        self.assertNotIn('KVM', out['help'])
        by, out = self.rows({**SV, 'held_delayed_pct': 22, 'verdict': 'watch'})   # 20%+ is the limit on its own
        self.assertEqual(by['server']['status'], 'limit')

    def test_some_delay_is_tight_and_worth_a_bigger_server(self):
        by, out = self.rows({**SV, 'held_delayed_pct': 8, 'verdict': 'watch'})
        self.assertEqual(by['server']['status'], 'tight')
        self.assertIn('held for resources while work waited long 8% of the time', by['server']['say'])
        self.assertIn('A bigger server (this one has 8 CPU, 31 GB).', out['help'])

    def test_a_builder_without_the_field_is_read_as_before(self):
        sv = {k: v for k, v in SV.items() if k not in ('held_delayed_pct', 'held_any_pct', 'wait_known_pct', 'long_wait_h')}
        by, out = self.rows({**sv, 'verdict': 'upgrade'})
        self.assertEqual((by['server']['status'], by['server']['say']),
                         ('limit', 'Too small: jobs were held for resources 25% of the time; CPU busy 46% of the time.'))
        self.assertIn('A bigger server (this one has 8 CPU, 31 GB).', out['help'])

    def test_the_report_keeps_the_new_fields(self):
        s = fresh()
        raw = json.dumps({**SV, 'held_delayed_pct': 3, 'reasons': ['x']})
        got = s._res_clean(raw)
        self.assertEqual((got['held_delayed_pct'], got['held_any_pct'], got['wait_known_pct'], got['long_wait_h']), (3, 38, 100, 4))


if __name__ == '__main__':
    unittest.main()
