"""URL generation tests. Run from the project root:  python -m unittest tests.test_url_generation -v

info.py reads its settings at import time, so every scenario is evaluated in a fresh
interpreter with the environment under test (no Telegram/Mongo connection is made).
"""
import json
import os
import re
import subprocess
import sys
import unittest
from urllib.parse import urlsplit, parse_qs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNIPPET = (
    "import json, info;"
    "h='AgAD_B';"
    "print(json.dumps({'URL':info.URL,'PORT':info.PORT,"
    "'stream':info.build_url('watch/4/Dekho_1793184663.mkv',{'hash':h}),"
    "'download':info.build_url('4',{'hash':h}),"
    "'page':info.build_url(str(4),{'hash':h})}))"
)


def load(**env):
    clean = {k: v for k, v in os.environ.items()
             if k not in ("PORT", "NO_PORT", "HAS_SSL", "FQDN", "PUBLIC_PORT", "DYNO")}
    clean.update(env)
    out = subprocess.run([sys.executable, "-c", SNIPPET], cwd=ROOT, env=clean,
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout.strip().splitlines()[-1])


class UrlGenerationTests(unittest.TestCase):
    def test_no_port_https(self):
        r = load(NO_PORT="True", HAS_SSL="True", FQDN="dekho.example.com", PORT="10000")
        self.assertEqual(r["URL"], "https://dekho.example.com/")
        self.assertEqual(r["download"], "https://dekho.example.com/4?hash=AgAD_B")
        self.assertEqual(r["stream"],
                         "https://dekho.example.com/watch/4/Dekho_1793184663.mkv?hash=AgAD_B")
        self.assertNotIn("10000", r["stream"])

    def test_no_port_http(self):
        r = load(NO_PORT="True", HAS_SSL="False", FQDN="dekho.example.com", PORT="10000")
        self.assertEqual(r["URL"], "http://dekho.example.com/")
        self.assertEqual(r["download"], "http://dekho.example.com/4?hash=AgAD_B")

    def test_port_kept_when_no_port_false(self):
        r = load(NO_PORT="False", HAS_SSL="False", FQDN="dekho.example.com", PORT="10000")
        self.assertEqual(r["URL"], "http://dekho.example.com:10000/")
        self.assertEqual(r["stream"],
                         "http://dekho.example.com:10000/watch/4/Dekho_1793184663.mkv?hash=AgAD_B")

    def test_custom_fqdn_and_port(self):
        r = load(NO_PORT="False", HAS_SSL="True", FQDN="files.example.org", PORT="8443")
        self.assertEqual(r["URL"], "https://files.example.org:8443/")
        self.assertEqual(r["download"], "https://files.example.org:8443/4?hash=AgAD_B")

    def test_public_port_separate_from_listen_port(self):
        r = load(NO_PORT="False", HAS_SSL="True", FQDN="files.example.org", PORT="10000", PUBLIC_PORT="8443")
        self.assertEqual(r["PORT"], 10000)
        self.assertEqual(r["URL"], "https://files.example.org:8443/")
        # NO_PORT still wins and hides the public port completely
        r = load(NO_PORT="True", HAS_SSL="True", FQDN="files.example.org", PORT="10000", PUBLIC_PORT="8443")
        self.assertEqual(r["URL"], "https://files.example.org/")

    def test_fqdn_with_scheme_or_slash_is_normalised(self):
        for raw in ("https://dekho.example.com/", "dekho.example.com/", " dekho.example.com "):
            r = load(NO_PORT="True", HAS_SSL="True", FQDN=raw)
            self.assertEqual(r["URL"], "https://dekho.example.com/", raw)

    def test_invalid_public_port_falls_back(self):
        r = load(NO_PORT="False", FQDN="a.b", PORT="2626", PUBLIC_PORT="abc")
        self.assertEqual(r["URL"], "http://a.b:2626/")

    def test_never_malformed(self):
        for no_port in ("True", "False"):
            for ssl in ("True", "False"):
                r = load(NO_PORT=no_port, HAS_SSL=ssl, FQDN="dekho.example.com", PORT="10000")
                self.assertTrue(r["URL"].endswith("/") and not r["URL"].endswith("//"))
                for key in ("stream", "download"):
                    parts = urlsplit(r[key])
                    self.assertTrue(parts.netloc.startswith("dekho.example.com"), r[key])
                    self.assertTrue(parts.path.startswith("/"), r[key])
                    self.assertNotIn("//", parts.path)
                    self.assertEqual(parse_qs(parts.query), {"hash": ["AgAD_B"]})

    def test_generated_urls_match_route_parsing(self):
        """Same extraction logic as web/stream_routes.py for /watch/... and /{id} routes."""
        r = load(NO_PORT="True", HAS_SSL="True")
        watch_path = urlsplit(r["stream"]).path[len("/watch/"):]
        self.assertEqual(int(re.search(r"(\d+)(?:\/\S+)?", watch_path).group(1)), 4)
        dl_path = urlsplit(r["download"]).path.lstrip("/")
        self.assertEqual(int(re.search(r"(\d+)(?:\/\S+)?", dl_path).group(1)), 4)


class BuildUrlEdgeCases(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, ROOT)
        os.environ.update(NO_PORT="True", HAS_SSL="True", FQDN="dekho.example.com")
        import info
        self.info = info

    def test_slashes_never_missing_or_duplicated(self):
        b = self.info.build_url
        expected = "https://dekho.example.com/watch/4/x.mkv"
        for p in ("watch/4/x.mkv", "/watch/4/x.mkv", "watch//4/x.mkv", "/watch/4//x.mkv"):
            self.assertEqual(b(p), expected)
        self.assertEqual(b(""), "https://dekho.example.com/")
        self.assertEqual(b("4", base="https://h.example"), "https://h.example/4")
        self.assertEqual(b("4", base="https://h.example/"), "https://h.example/4")

    def test_encoding(self):
        b = self.info.build_url
        self.assertEqual(b("watch/4/My Movie #1.mkv", {"hash": "a&b=c"}),
                         "https://dekho.example.com/watch/4/My%20Movie%20%231.mkv?hash=a%26b%3Dc")
        self.assertEqual(b("4", {"hash": "AgAD_B"}), "https://dekho.example.com/4?hash=AgAD_B")


if __name__ == "__main__":
    unittest.main()
