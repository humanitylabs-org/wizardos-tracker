"""0.66.3 (James, 30 Nov 2026): Approve PR #N said 'Not approved: Your GitHub token cannot do that here (Resource not
accessible by integration)' because the Tracker's GitHub App only reads pull requests. The approval now lands as the
person's comment on the item, which the builder and the Owner corrections guard (wizard-ux#2169) read.
Run: python3 -m unittest discover -s tests"""
import unittest

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_0420 as T  # noqa: E402
S = T.S


class Refused(T.Fake):
    def gh(self, token, method, path, body=None, **kw):
        if method == 'POST' and path.endswith('/reviews'):
            raise S.Problem(403, 'Your GitHub token cannot do that here (Resource not accessible by integration).')
        return super().gh(token, method, path, body, **kw)


class ApproveWithoutPrWrite(unittest.TestCase):
    def test_refused_review_lands_as_a_comment_on_the_item(self):
        with Refused() as f:
            out = S.approve_pr('k', {'repo': T.ISSUE, 'number': 1190, 'pr': 1571})
        self.assertTrue(out['approved'])
        self.assertEqual(out['via'], 'comment')
        self.assertIsNone(out['warning'])
        self.assertEqual([w[0] for w in f.writes], ['comment'])
        self.assertIn('/issues/1190/comments', f.writes[0][1])
        self.assertIn('Approved PR #1571', f.writes[0][2]['body'])

    def test_refused_review_and_refused_comment_is_an_error(self):
        f = Refused(comment_fails=True)
        with f:
            with self.assertRaises(S.Problem) as e:
                S.approve_pr('k', {'repo': T.ISSUE, 'number': 1190, 'pr': 1571})
        self.assertIn('Not saved', e.exception.message)

    def test_a_working_review_still_reviews(self):
        with T.Fake() as f:
            out = S.approve_pr('k', {'repo': T.ISSUE, 'number': 1190, 'pr': 1571})
        self.assertEqual(out['via'], 'review')
        self.assertEqual([w[0] for w in f.writes], ['review', 'comment'])


if __name__ == '__main__':
    unittest.main()
