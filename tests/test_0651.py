"""Tracker 0.65.1 (Miguel, 29 Nov 2026): 'Why does the tracker say builder is out of work?' while 8 items were Building.
The Builder chip was fetched once at page load; it must refresh with the board and when the page comes back."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / 'web/app.js').read_text()


class BuilderChipRefresh(unittest.TestCase):
    def test_chip_refreshes_on_a_timer(self):
        self.assertRegex(JS, r"const builderTick = \(\) => \{ if \(quiet\(\)\) api\('api/builder'\)\.then\(showBuilder\)")
        self.assertIn('setInterval(builderTick, 30000);', JS)

    def test_chip_refreshes_when_page_returns(self):
        self.assertIn("document.addEventListener('visibilitychange', builderTick);", JS)

    def test_version(self):
        self.assertIn("const PAGE_VERSION = '0.65.1';", JS)


if __name__ == '__main__':
    unittest.main()
