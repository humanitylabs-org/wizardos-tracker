"""Tracker 0.51.0 (Miguel, 21-22 Nov 2026).
1. (Dropped in 0.66.5, wizardos-tracker#170: ideas never approve themselves.) `since`: when an item reached final
   approval.
2. "When I refresh, this one item always seems open": the shell keeps the last link it opened in the Tracker's window
   and loads it on every refresh. A link opens its card once.
Run: python3 -m unittest discover -s tests"""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / 'web' / 'app.js').read_text()
sys.path.insert(0, str(ROOT / 'app'))
import server as S  # noqa: E402


def fn(name):
    m = re.search(r'\n(?:async )?function ' + name + r'\(', JS)
    i, depth = JS.index('{', m.start()), 0
    for j in range(i, len(JS)):
        depth += {'{': 1, '}': -1}.get(JS[j], 0)
        if depth == 0:
            return JS[m.start():j + 1]


def node(src):
    p = subprocess.run(['node', '-e', src], capture_output=True, text=True, timeout=30)
    if p.returncode:
        raise AssertionError(p.stderr)
    return json.loads(p.stdout.strip().splitlines()[-1])


BASE = {**S.POLICY_DEFAULT}
ORG = 'humanitylabs-org'


def item(n, repo='wizard-music', opener='Miguel', decider='Miguel', since='2026-11-23T10:00:00Z', switch=None, part_of=()):
    return {'id': f'{ORG}/{repo}#{n}', 'repo': f'{ORG}/{repo}', 'number': n, 'created_at': f'2026-11-{10 + n:02d}T00:00:00Z',
            'decider': decider, 'opener': opener, 'since': since, 'switch': switch, '_part_of': list(part_of)}


class AutoApprove(unittest.TestCase):
    def test_version(self):
        self.assertGreaterEqual(tuple(int(x) for x in S.VERSION.split('.')), (0, 51, 0))
        self.assertIn('**0.51.0**', (ROOT / 'wizard.md').read_text())

    def test_when_it_reached_final_approval(self):
        n = {'stages': {'nodes': [{'createdAt': '2026-11-01T00:00:00Z', 'label': {'name': 'show-and-tell'}},
                                  {'createdAt': '2026-11-05T00:00:00Z', 'label': {'name': 'building'}},
                                  {'createdAt': '2026-11-09T00:00:00Z', 'label': {'name': 'Show-And-Tell'}}, {}, None]}}
        self.assertEqual(S.show_since(n), '2026-11-09T00:00:00Z')      # the last time, when it went back and came again
        self.assertIsNone(S.show_since({'stages': {'nodes': [{'createdAt': '2026-11-05T00:00:00Z', 'label': {'name': 'building'}}]}}))
        self.assertIsNone(S.show_since({}))
        self.assertIn('stages: timelineItems(itemTypes: [LABELED_EVENT]', S.DECIDE_PAGE)
        self.assertEqual(S.DECIDE_PAGE.count(' timelineItems('), 2)    # the second one needs its alias

    def test_the_rule_is_gone(self):
        # 0.66.5 (Miguel, 1 Dec 2026, wizardos-tracker#170): ideas never approve themselves (see test_0665)
        self.assertFalse(hasattr(S, 'SHOW_AUTO_SECONDS'))
        self.assertIsNone(S.show_auto_at([{'opener': 'Miguel', 'since': '2026-10-01T00:00:00Z'}], 'Miguel'))
        a, b = item(1, switch='music/queue'), item(2, repo='wizard-podcasts', switch='music/queue', since='2026-11-25T10:00:00Z')
        g = S.idea_groups([a, b], BASE)
        self.assertIs(g[a['id'].lower()], g[b['id'].lower()])
        self.assertIsNone(g[a['id'].lower()]['auto_at'])

    def test_the_card_never_says_by_itself(self):
        self.assertNotIn('Turns on for everyone by itself', JS)
        self.assertNotIn('i.auto_at', JS)


@unittest.skipUnless(shutil.which('node'), 'node missing')
class LinkOpensOnce(unittest.TestCase):
    """linkRestored(): is this load the shell putting an old link back (true: show the list), or a link someone tapped?"""
    def run_case(self, framed, tapped, shown, hash_='#item/humanitylabs-org/wizard-ux/1665'):
        src = f"""
const store = {json.dumps({'board.link.shown': shown} if shown is not None else {})};
const localStorage = {{ getItem: k => (k in store ? store[k] : null), setItem: (k, v) => {{ store[k] = v; }} }};
const window = {{}}; window.parent = {'{}' if framed else 'window'};
const location = {{ hash: {json.dumps(hash_)} }};
const LINK_KEY = 'board.link.shown'; const tappedIn = {json.dumps(tapped)};
{fn('linkShown')}
{fn('linkRestored')}
console.log(JSON.stringify(linkRestored()));"""
        return node(src)

    def test_truth_table(self):
        link, other = '#item/humanitylabs-org/wizard-ux/1665', '#item/humanitylabs-org/wizard-ux/9'
        self.assertFalse(self.run_case(False, False, link))    # the page in its own tab: a link always opens
        self.assertTrue(self.run_case(True, False, link))      # the shell put back the link this page already showed
        self.assertTrue(self.run_case(True, None, link))       # the same, in a browser that cannot say what was tapped
        self.assertFalse(self.run_case(True, True, link))      # the same link tapped again while the app was closed
        self.assertFalse(self.run_case(True, False, other))    # a link it has not shown yet
        self.assertTrue(self.run_case(True, False, None))      # nothing shown since this release and nothing tapped: the stuck one
        self.assertFalse(self.run_case(True, True, None))      # a first link, tapped
        self.assertFalse(self.run_case(True, None, None))      # cannot tell: open it

    def test_wired(self):
        self.assertIn("if (fresh && linkRestored()) return linkDone();", JS)
        self.assertIn("load(view); openLinked(true); loadSide();", JS)
        self.assertIn("window.addEventListener('hashchange', () => { if (ITEM_RE.test(location.hash)) openLinked(); });", JS)   # a tap while open always opens
        self.assertIn("unpop(); hold(false); linkDone(); });", JS)   # closing the card lets the same link open it again


if __name__ == '__main__':
    unittest.main()
