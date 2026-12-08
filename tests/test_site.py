"""Tests for the built web root (specs/site.md, specs/i18n.md).

Run through `make test`, which builds dist/ first. The directory under test
comes from the DIST environment variable (default: dist).
"""

import json
import os
import re
import shutil
import subprocess
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
DIST = (ROOT / os.environ.get("DIST", "dist")).resolve()
ORIGIN = "https://bstconsult.com"
BOOT_HARNESS = Path(__file__).with_name("boot_harness.js")

# Every language version: language code -> path of the page on the site.
# The first one is the default language, which x-default points to.
PAGES = {"en": "/", "bg": "/bg/", "de": "/de/"}
DEFAULT = next(iter(PAGES))

# The complete set of files that make up the live web root.
EXPECTED_FILES = {
    "index.html",
    "bg/index.html",
    "de/index.html",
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
    """Collects what the tests look at in one page."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.loads = []       # (tag, url) of everything the browser fetches
        self.lang = []        # lang attribute of <html>
        self.canonical = []
        self.alternates = {}  # hreflang -> href
        self.theme_color = []
        self.title = []
        self.css = []
        self.shape = []       # (tag, id, class) of every element, in order
        self.flags = []       # (hreflang, href, aria-current) in nav.lang
        self.scripts = []     # text of every inline script without a type
        self._in = None
        self._in_lang_nav = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.shape.append((tag, attrs.get("id"), attrs.get("class")))
        if tag in ("style", "title"):
            self._in = tag
        if tag == "script" and not attrs.get("type") and not attrs.get("src"):
            self._in = tag
            self.scripts.append("")
        if tag == "html":
            self.lang.append(attrs.get("lang"))
        if tag == "nav":
            self._in_lang_nav = attrs.get("class") == "lang"
        if tag == "a" and self._in_lang_nav:
            self.flags.append((attrs.get("hreflang"), attrs.get("href"),
                               attrs.get("aria-current")))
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
            if "alternate" in rels and attrs.get("hreflang"):
                self.alternates[attrs["hreflang"]] = attrs["href"]
            if rels & LOADING_RELS:
                self.loads.append((tag, attrs["href"]))

    def handle_data(self, data):
        if self._in == "style":
            self.css.append(data)
        elif self._in == "title":
            self.title.append(data)
        elif self._in == "script":
            self.scripts[-1] += data

    def handle_endtag(self, tag):
        if tag == self._in:
            self._in = None
        if tag == "nav":
            self._in_lang_nav = False


def dist_path(url_path):
    """Maps a URL path on the site to the file that serves it in dist/."""
    relative = url_path.lstrip("/")
    if not relative or relative.endswith("/"):
        relative += "index.html"
    return DIST / relative


class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (DIST / "index.html").is_file():
            raise unittest.SkipTest(f"{DIST} is not built; run `make build`")
        cls.html = {}
        cls.pages = {}
        cls.loads = {}
        for lang, path in PAGES.items():
            html = dist_path(path).read_text(encoding="utf-8")
            page = PageParser()
            page.feed(html)
            page.close()
            loads = list(page.loads)
            for block in page.css:
                loads += [("css", url) for url in CSS_URL.findall(block)]
            cls.html[lang], cls.pages[lang], cls.loads[lang] = html, page, loads

    def each_page(self):
        """Yields (language, parsed page), one subtest per language."""
        for lang, page in self.pages.items():
            with self.subTest(page=PAGES[lang]):
                yield lang, page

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
        for _, page in self.each_page():
            self.assertTrue("".join(page.title).strip())

    def test_page_loads_nothing_from_other_hosts(self):
        for lang in PAGES:
            for tag, url in self.loads[lang]:
                if url.startswith(("data:", "#")):
                    continue
                with self.subTest(page=PAGES[lang], tag=tag, url=url[:80]):
                    parts = urlsplit(url)
                    if parts.scheme or parts.netloc:
                        self.assertEqual(
                            f"{parts.scheme}://{parts.netloc}", ORIGIN,
                            "the page must not load third-party resources",
                        )

    def test_css_has_no_import(self):
        for _, page in self.each_page():
            for block in page.css:
                self.assertNotIn("@import", block)

    def test_every_loaded_file_exists(self):
        for lang in PAGES:
            for tag, url in self.loads[lang]:
                if url.startswith(("data:", "#")):
                    continue
                parts = urlsplit(url)
                if parts.netloc and f"{parts.scheme}://{parts.netloc}" != ORIGIN:
                    continue  # reported by the third-party test
                with self.subTest(page=PAGES[lang], tag=tag, url=url[:80]):
                    # A page in a subdirectory must not use relative paths:
                    # they would resolve below that directory.
                    self.assertTrue(parts.netloc or parts.path.startswith("/"),
                                    "use a path that starts with /")
                    self.assertTrue(dist_path(parts.path).is_file(),
                                    f"{parts.path} is missing from dist/")

    def test_every_own_url_resolves(self):
        for name in sorted(EXPECTED_FILES):
            if not name.endswith((".html", ".txt", ".xml")):
                continue
            text = (DIST / name).read_text(encoding="utf-8")
            for match in OWN_URL.finditer(text):
                path = urlsplit(match.group(0)).path
                with self.subTest(file=name, url=match.group(0)):
                    self.assertTrue(dist_path(path).is_file(),
                                    f"{path or '/'} is missing from dist/")

    def test_canonical_url_is_the_page_itself(self):
        for lang, page in self.each_page():
            self.assertEqual(page.canonical, [ORIGIN + PAGES[lang]])

    def test_page_declares_its_language(self):
        for lang, page in self.each_page():
            self.assertEqual(page.lang, [lang])

    def test_page_lists_every_language_version(self):
        expected = {lang: ORIGIN + path for lang, path in PAGES.items()}
        expected["x-default"] = ORIGIN + PAGES[DEFAULT]
        for _, page in self.each_page():
            self.assertEqual(page.alternates, expected)

    def test_flags_link_to_every_language_and_mark_the_current_one(self):
        for lang, page in self.each_page():
            self.assertEqual(
                page.flags,
                [(code, path, "true" if code == lang else "false")
                 for code, path in PAGES.items()],
            )

    def redirects(self, lang, cases):
        """Where the boot script of a page sends the visitor in each case.

        The boot script is the first inline script of the page. It runs in
        node against stand-ins for the browser (tests/boot_harness.js).
        """
        request = {
            "script": self.pages[lang].scripts[0],
            "cases": [dict(case, lang=lang) for case in cases],
        }
        result = subprocess.run(
            ["node", str(BOOT_HARNESS)],
            input=json.dumps(request),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def assert_redirects(self, lang, expectations):
        got = self.redirects(lang, [case for case, _ in expectations])
        for (case, expected), target in zip(expectations, got):
            with self.subTest(page=PAGES[lang], case=case):
                self.assertEqual(target, expected)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_default_page_follows_the_browser_language(self):
        self.assert_redirects(DEFAULT, [
            ({"languages": ["bg-BG", "bg", "en"]}, "/bg/"),
            ({"languages": ["de-AT", "en"]}, "/de/"),
            ({"languages": ["BG"]}, "/bg/"),
            # the first language of the browser that the site has
            ({"languages": ["fr", "de", "bg"]}, "/de/"),
            ({"languages": ["en-US", "bg"]}, None),
            ({"languages": ["fr-FR", "es"]}, None),
            ({"languages": []}, None),
            # the rest of the address is kept
            ({"languages": ["bg"], "search": "?a=1", "hash": "#stack"},
             "/bg/?a=1#stack"),
        ])

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_a_picked_language_wins_over_the_browser_language(self):
        self.assert_redirects(DEFAULT, [
            ({"languages": ["bg"], "storage": {"bst-lang": "en"}}, None),
            ({"languages": ["en"], "storage": {"bst-lang": "de"}}, "/de/"),
            # a stored value that is not a language of the site is ignored
            ({"languages": ["bg"], "storage": {"bst-lang": "constructor"}}, "/bg/"),
            ({"languages": ["en"], "storage": {"bst-lang": "__proto__"}}, None),
            ({"languages": ["en"], "storage": {"bst-lang": "//example.org/"}}, None),
            # storage that cannot be read falls back to the browser language
            ({"languages": ["bg"], "storage": "blocked"}, "/bg/"),
        ])

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_no_redirect_inside_the_site_or_from_a_language_page(self):
        self.assert_redirects(DEFAULT, [
            ({"languages": ["bg"], "referrer": ORIGIN + "/bg/"}, None),
            ({"languages": ["bg"], "referrer": ORIGIN + "/"}, None),
            # another site whose name merely starts the same way
            ({"languages": ["bg"], "referrer": ORIGIN + ".example.org/"}, "/bg/"),
            ({"languages": ["bg"], "referrer": "https://example.org/"}, "/bg/"),
            # a copy opened from disk has nowhere to go
            ({"languages": ["bg"], "protocol": "file:"}, None),
        ])
        for lang in PAGES:
            if lang == DEFAULT:
                continue
            other = next(code for code in PAGES if code not in (lang, DEFAULT))
            self.assert_redirects(lang, [
                ({"languages": ["en"]}, None),
                ({"languages": [other]}, None),
                ({"languages": ["en"], "storage": {"bst-lang": other}}, None),
            ])

    def test_pages_have_the_same_structure(self):
        reference = self.pages[DEFAULT].shape
        for _, page in self.each_page():
            self.assertEqual(page.shape, reference,
                             "a translation changed the markup")

    def test_pages_are_translated(self):
        titles = {lang: "".join(page.title) for lang, page in self.pages.items()}
        self.assertEqual(len(set(titles.values())), len(PAGES), titles)

    def test_no_placeholder_is_left(self):
        for lang, _ in self.each_page():
            self.assertNotIn("{{", self.html[lang])

    def test_default_page_is_plain_ascii(self):
        self.assertTrue(self.html[DEFAULT].isascii())

    def test_theme_color_is_the_default_palette_background(self):
        for _, page in self.each_page():
            match = DEFAULT_BG.search("\n".join(page.css))
            self.assertIsNotNone(match, "no --bg in the :root palette")
            self.assertEqual(page.theme_color, [match.group(1)])

    def test_sitemap_lists_every_page(self):
        root = ET.parse(DIST / "sitemap.xml").getroot()
        locations = [
            element.text.strip()
            for element in root.iter()
            if element.tag.endswith("}loc") or element.tag == "loc"
        ]
        self.assertEqual(sorted(locations),
                         sorted(ORIGIN + path for path in PAGES.values()))

    def test_robots_points_to_the_sitemap(self):
        lines = (DIST / "robots.txt").read_text(encoding="utf-8").splitlines()
        self.assertIn(f"Sitemap: {ORIGIN}/sitemap.xml", lines)


if __name__ == "__main__":
    unittest.main()
