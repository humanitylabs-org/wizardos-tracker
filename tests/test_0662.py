"""Tracker 0.66.2 (Miguel, 30 Nov 2026): a part is the limit only when work really waited on it. Live: the queue
estimate's test-box math made Test boxes 'the limit' with 'Another test box.' while testers never waited for one.
Run: python3 -m unittest discover -s tests"""
import os, pathlib, sys, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_0661 import WORK, SV, fresh

EST = {'hours': 4.3, 'limit': 'test_boxes', 'repo_workers': 6, 'test_boxes': 2, 'pool': 6}


class TestBoxLimit(unittest.TestCase):
    def run_(self, sv):
        out = fresh().builder_bottlenecks(WORK, sv, EST)
        return {x['key']: x for x in out['rows']}, out

    def test_estimate_alone_is_not_a_limit_when_testers_never_waited(self):
        by, out = self.run_({**SV, 'test_box_busy_pct': 56})
        self.assertNotEqual(by['test_boxes']['status'], 'limit')
        self.assertNotIn('Another test box', out['help'])
        self.assertNotIn('Finished items wait for one', out['slowest'])

    def test_testers_waiting_makes_it_the_limit(self):
        by, out = self.run_({**SV, 'test_box_busy_pct': 90, 'tester_wait_pct': 12})
        self.assertEqual(by['test_boxes']['status'], 'limit')
        self.assertIn('Another test box.', out['help'])
        self.assertIn('Finished items wait for one', out['slowest'])


if __name__ == '__main__':
    unittest.main()
