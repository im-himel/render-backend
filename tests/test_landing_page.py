"""Landing page tests. Run from the project root:  python -m unittest tests.test_landing_page -v"""
import os
import subprocess
import sys
import unittest
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOID = {"meta", "link", "br", "img", "input", "hr"}


class Balance(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack, self.errors, self.hrefs = [], [], []

    def handle_starttag(self, tag, attrs):
        if tag not in VOID:
            self.stack.append(tag)
        self.hrefs += [v for k, v in attrs if k == "href"]

    def handle_endtag(self, tag):
        if not self.stack or self.stack.pop() != tag:
            self.errors.append(tag)


def render(**env):
    clean = dict(os.environ)
    clean.update(env)
    # Load the module by path: importing the `web` package would pull in aiohttp/pyrogram.
    code = (
        "import importlib.util as u, sys;"
        "sp=u.spec_from_file_location('landing','web/utils/landing.py');"
        "m=u.module_from_spec(sp); sp.loader.exec_module(m);"
        "sys.stdout.write(m.render_landing_page())"
    )
    return subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=clean,
                          capture_output=True, text=True, check=True, encoding="utf-8").stdout


class LandingPageTests(unittest.TestCase):
    def test_renders_with_bot_and_links(self):
        page = render(BOT_USERNAME="@VYNTRA_STRMBot", SUPPORT="https://t.me/support", CHANNEL="https://t.me/chan")
        self.assertIn('href="https://t.me/VYNTRA_STRMBot"', page)
        self.assertIn('href="https://t.me/support"', page)
        self.assertIn('href="https://t.me/chan"', page)
        self.assertNotIn("__BOT_USERNAME__", page)
        self.assertNotIn("__SUPPORT_URL__", page)
        self.assertNotIn("__CHANNEL_URL__", page)

    def test_values_are_escaped(self):
        page = render(BOT_USERNAME="x", SUPPORT='https://a.b/"><script>alert(1)</script>', CHANNEL="c")
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&quot;&gt;&lt;script&gt;", page)

    def test_html_is_balanced_and_sections_present(self):
        page = render()
        p = Balance()
        p.feed(page)
        self.assertEqual(p.errors, [])
        self.assertEqual(p.stack, [])
        for anchor in ("#how", "#features", "#start"):
            self.assertIn(anchor, p.hrefs)
            self.assertIn('id="%s"' % anchor[1:], page)
        self.assertIn("fetch('/status'", page)

    def test_no_emoji_or_symbol_glyphs(self):
        """Icons must be inline SVG, not emoji/dingbat/arrow characters."""
        page = render()
        allowed = set("\u2014\u2026\u00b7\u2019\u00a9")  # em dash, ellipsis, middle dot, apostrophe, copyright
        offenders = [c for c in set(page) if ord(c) > 0x7f and c not in allowed]
        self.assertEqual(offenders, [])
        self.assertIn('<use href="#i-arrow"', page)


if __name__ == "__main__":
    unittest.main()
