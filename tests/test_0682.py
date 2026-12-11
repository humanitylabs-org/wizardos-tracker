"""Tracker 0.68.2 (Miguel, 11 Dec 2026): items in archived repos never wait at show-and-tell (read-only, undecidable)."""
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent


class ArchivedReposSkipped(unittest.TestCase):
    def test_decide_query_skips_archived(self):
        src = (ROOT / 'app/server.py').read_text()
        line = [l for l in src.splitlines() if l.startswith('DECIDE_Q =')][0]
        self.assertIn('archived:false', line)


if __name__ == '__main__':
    unittest.main()
