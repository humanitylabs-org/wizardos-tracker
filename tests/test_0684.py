"""Tracker 0.68.4 (Miguel, 11 Dec 2026): every open-item search skips archived repos."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'app'))
import server as S  # noqa: E402


class OpenSkipsArchived(unittest.TestCase):
    def test_open_query_gets_archived_false(self):
        seen = []
        old = S.graphql
        S.graphql = lambda token, query, variables=None, **k: seen.append((variables or {}).get('q')) or {'data': {'search': {'nodes': [], 'issueCount': 0, 'pageInfo': {'hasNextPage': False}}}}
        try:
            S._view_nodes('t', 'org:x is:issue is:open label:feature')
            S._view_nodes('t', 'org:x is:issue is:closed label:feature')
        finally:
            S.graphql = old
        self.assertTrue(seen and 'archived:false' in seen[0], seen)
        self.assertNotIn('archived:false', seen[-1])


if __name__ == '__main__':
    unittest.main()
