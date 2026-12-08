"""Tests for the built web root (specs/site.md).

Run through `make test`, which builds dist/ first. The directory under test
comes from the DIST environment variable (default: dist).
"""

import os
import re
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DIST = (ROOT / os.environ.get("DIST", "dist")).resolve()
ORIGIN = "https://bstconsult.com"

# The complete set of files that make up the live web root.
EXPECTED_FILES = {
    "index.html",
    "robots.txt",
    "sitemap.xml",
    "favicon.ico",
    "assets/logo-icon.png",
}

# <link rel="..."> values that make the browser fetch the href.
LOADING_RELS = {
    "stylesheet", "icon", "shortcut", "apple-touch-icon", "manifest",
    "preload", "modulepreload", "prefetch", "preconnect", "dns-prefetch",
}

CSS_URL = re.compile(r"url\(\s*['\"]?([^'\")\s]+)", re.IGNORECASE)
# The first rule that starts with :root holds the default palette.
DEFAULT_BG = re.compile(r":root[^{]*\{[^}]*?--bg:\s*(#[0-9a-fA-F]{6})\s*;")
OWN_URL = re.compile(re.escape(ORIGIN) + r"(/[^\s\"'<>)]*)?")


class PageParser(HTMLParser):
    """Collects every URL the browser fetches while rendering the page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.loads = []       # (tag, url)
        self.canonical = []
        self.theme_color = []
        self.title = []
        self.css = []
        self._in = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("style", "title"):
            self._in = tag
        for name in ("src", "poster", "data"):
            if attrs.get(name):
                self.loads.append((tag, attrs[name]))
        if attrs.get("srcset"):
            for candidate in attrs["srcset"].split(","):
                parts = candidate.split()
                if parts:
                    self.loads.append((tag, parts[0]))
        if attrs.get("style"):
            self.css.append(attrs["style"])
        if tag == "meta" and attrs.get("name") == "theme-color":
            self.theme_color.append(attrs.get("content"))
        if tag == "link" and attrs.get("href"):
            rels = set((attrs.get("rel") or "").lower().split())
            if "canonical" in rels:
                self.canonical.append(attrs["href"])
            if rels & LOADING_RELS:
                self.loads.append((tag, attrs["href"]))

    def handle_data(self, data):
        if self._in == "style":
            self.css.append(data)
        elif self._in == "title":
            self.title.append(data)

    def handle_endtag(self, tag):
        if tag == self._in:
            self._in = None


def dist_path(url_path):
    """Maps a URL path on the site to the file that serves it in dist/."""
    relative = url_path.lstrip("/") or "index.html"
    return DIST / relative


class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (DIST / "index.html").is_file():
            raise unittest.SkipTest(f"{DIST} is not built; run `make build`")
        cls.html = (DIST / "index.html").read_text(encoding="utf-8")
        cls.page = PageParser()
        cls.page.feed(cls.html)
        cls.page.close()
        cls.loads = list(cls.page.loads)
        for block in cls.page.css:
            cls.loads += [("css", url) for url in CSS_URL.findall(block)]

    def test_dist_holds_exactly_the_web_root_files(self):
        found = {
            path.relative_to(DIST).as_posix()
            for path in DIST.rglob("*")
            if path.is_file()
        }
        self.assertEqual(found, EXPECTED_FILES)

    def test_no_file_is_empty(self):
        for name in sorted(EXPECTED_FILES):
            with self.subTest(file=name):
                self.assertGreater((DIST / name).stat().st_size, 0)

    def test_page_has_a_title(self):
        self.assertTrue("".join(self.page.title).strip())

    def test_page_loads_nothing_from_other_hosts(self):
        for tag, url in self.loads:
            if url.startswith(("data:", "#")):
                continue
            with self.subTest(tag=tag, url=url[:80]):
                parts = urlsplit(url)
                if parts.scheme or parts.netloc:
                    self.assertEqual(
                        f"{parts.scheme}://{parts.netloc}", ORIGIN,
                        "the page must not load third-party resources",
                    )

    def test_css_has_no_import(self):
        for block in self.page.css:
            self.assertNotIn("@import", block)

    def test_every_loaded_file_exists(self):
        for tag, url in self.loads:
            if url.startswith(("data:", "#")):
                continue
            parts = urlsplit(url)
            if parts.netloc and f"{parts.scheme}://{parts.netloc}" != ORIGIN:
                continue  # reported by the third-party test
            with self.subTest(tag=tag, url=url[:80]):
                self.assertTrue(dist_path(parts.path).is_file(),
                                f"{parts.path} is missing from dist/")

    def test_every_own_url_resolves(self):
        for name in ("index.html", "robots.txt", "sitemap.xml"):
            text = (DIST / name).read_text(encoding="utf-8")
            for match in OWN_URL.finditer(text):
                path = urlsplit(match.group(0)).path
                with self.subTest(file=name, url=match.group(0)):
                    self.assertTrue(dist_path(path).is_file(),
                                    f"{path or '/'} is missing from dist/")

    def test_canonical_url(self):
        self.assertEqual(self.page.canonical, [ORIGIN + "/"])

    def test_theme_color_is_the_default_palette_background(self):
        match = DEFAULT_BG.search("\n".join(self.page.css))
        self.assertIsNotNone(match, "no --bg in the :root palette")
        self.assertEqual(self.page.theme_color, [match.group(1)])

    def test_sitemap_lists_only_own_urls(self):
        root = ET.parse(DIST / "sitemap.xml").getroot()
        locations = [
            element.text.strip()
            for element in root.iter()
            if element.tag.endswith("}loc") or element.tag == "loc"
        ]
        self.assertTrue(locations, "sitemap.xml has no <loc> entries")
        for location in locations:
            with self.subTest(loc=location):
                self.assertTrue(location.startswith(ORIGIN + "/"))

    def test_robots_points_to_the_sitemap(self):
        lines = (DIST / "robots.txt").read_text(encoding="utf-8").splitlines()
        self.assertIn(f"Sitemap: {ORIGIN}/sitemap.xml", lines)


if __name__ == "__main__":
    unittest.main()
