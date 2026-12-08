#!/usr/bin/env python3
"""Formatting check and static analysis for the site sources.

Run through `make lint`. Reads the sources, builds every language version
in memory and writes nothing. Exits non-zero when any check fails.

Checks:
- formatting: no tabs, no trailing whitespace, final newline
- characters: the template, robots.txt, sitemap.xml and the English text
  are plain ASCII; every other language file uses ASCII plus the letters
  of its language, and no word in it mixes two scripts
- template and language files: every placeholder can be filled in for
  every language, and every text in a language file is used
- every built page: no duplicate id attributes, inline JavaScript parses
  (node --check), JSON-LD parses, tidy reports no errors (warnings are
  printed, not fatal)
- sitemap.xml: well-formed XML
"""

import json
import re
import shutil
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

import build_site

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = "src/page.html"
ASCII_FILES = (TEMPLATE, "robots.txt", "sitemap.xml")
JS_TYPES = {"", "text/javascript", "application/javascript", "module"}
JSON_TYPES = {"application/ld+json", "application/json"}
REQUIRED_TOOLS = ("node", "tidy")

# Letters a language file may use besides ASCII. A language that is not
# listed here must be plain ASCII, so adding a language means adding its
# letters. Reason: the glitch effect works with look-alike characters, and
# none of them may reach the copy by accident (specs/site.md rule 9).
EXTRA_LETTERS = {
    # Cyrillic capital A .. small ya, the letters Bulgarian uses
    "bg": {chr(code) for code in range(0x410, 0x450)},
    # A, O, U with umlaut in both cases, and sharp s
    "de": {chr(code) for code in (0xC4, 0xD6, 0xDC, 0xE4, 0xF6, 0xFC, 0xDF)},
}
WORD = re.compile(r"[^\W\d_]+")


class PageParser(HTMLParser):
    """Collects id attributes and the content of every <script> block."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.scripts = []  # (type, first line, text)
        self._script = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        if tag == "script" and "src" not in attrs:
            kind = (attrs.get("type") or "").strip().lower()
            self._script = [kind, self.getpos()[0], []]

    def handle_data(self, data):
        if self._script is not None:
            self._script[2].append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._script is not None:
            kind, line, parts = self._script
            self.scripts.append((kind, line, "".join(parts)))
            self._script = None


def language_files():
    return {lang: f"i18n/{lang}.toml" for lang in build_site.languages()}


def check_formatting(errors):
    for name in ASCII_FILES + tuple(language_files().values()):
        data = (ROOT / name).read_bytes()
        if not data.endswith(b"\n"):
            errors.append(f"{name}: no newline at end of file")
        for number, line in enumerate(data.split(b"\n"), start=1):
            if b"\t" in line:
                errors.append(f"{name}:{number}: tab character")
            if line != line.rstrip():
                errors.append(f"{name}:{number}: trailing whitespace")


def check_characters(errors):
    for name in ASCII_FILES:
        text = (ROOT / name).read_text(encoding="utf-8")
        for number, line in enumerate(text.split("\n"), start=1):
            if not line.isascii():
                errors.append(f"{name}:{number}: non-ASCII character "
                              "(use an entity in HTML, an escape in script)")

    for lang, name in language_files().items():
        allowed = EXTRA_LETTERS.get(lang, set())
        text = (ROOT / name).read_text(encoding="utf-8")
        for number, line in enumerate(text.split("\n"), start=1):
            strange = sorted({char for char in line
                              if not char.isascii() and char not in allowed})
            if strange:
                codes = ", ".join(f"U+{ord(char):04X}" for char in strange)
                errors.append(f"{name}:{number}: character not allowed in "
                              f"this language file: {codes}")
            for word in WORD.findall(line):
                scripts = {unicodedata.name(char, "?").split()[0] for char in word}
                if len(scripts) > 1:
                    errors.append(f"{name}:{number}: \"{word}\" mixes letters "
                                  "of two scripts: " + ", ".join(sorted(scripts)))


def text_keys(value, prefix=""):
    """Dotted key of every text in a language file."""
    if isinstance(value, dict):
        items = value.items()
    elif isinstance(value, list):
        items = enumerate(value)
    else:
        yield prefix
        return
    for key, item in items:
        yield from text_keys(item, f"{prefix}.{key}" if prefix else str(key))


def build_pages(errors):
    """Builds every language in memory: {language: page}."""
    try:
        texts = build_site.load_texts()
    except build_site.BuildError as exc:
        errors.append(str(exc))
        return {}
    template = (ROOT / TEMPLATE).read_text(encoding="utf-8")

    pages, used = {}, set()
    for lang in texts:
        try:
            pages[lang] = build_site.render(lang, template, texts, used)
        except build_site.BuildError as exc:
            errors.append(str(exc))

    if len(pages) == len(texts):
        for lang, table in texts.items():
            for key in text_keys(table):
                parts = key.split(".")
                paths = (".".join(parts[:end]) for end in range(1, len(parts) + 1))
                if not any((lang, path) in used for path in paths):
                    errors.append(f"i18n/{lang}.toml: \"{key}\" is not used "
                                  "by the template")
    return pages


def check_page(lang, page, errors):
    name = f"page {build_site.url_path(lang)}"
    if "{{" in page:
        errors.append(f"{name}: a placeholder was not filled in")

    parser = PageParser()
    parser.feed(page)
    parser.close()

    for ident, count in sorted(Counter(parser.ids).items()):
        if count > 1:
            errors.append(f"{name}: id \"{ident}\" is used {count} times")

    for kind, line, text in parser.scripts:
        where = f"{name}: line {line}: <script>"
        if kind in JSON_TYPES:
            try:
                json.loads(text)
            except ValueError as exc:
                errors.append(f"{where} JSON does not parse: {exc}")
        elif kind in JS_TYPES:
            result = subprocess.run(
                ["node", "--check", "-"],
                input=text,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            if result.returncode != 0:
                detail = result.stderr.strip().splitlines()
                errors.append(f"{where} JavaScript does not parse: "
                              + " | ".join(detail[:6]))
        else:
            errors.append(f"{where} has unknown type \"{kind}\"")

    result = subprocess.run(
        ["tidy", "-q", "-e", "-utf8", "--show-warnings", "yes"],
        input=page,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    # tidy exits 0 when clean, 1 on warnings only, 2 on errors.
    for line in result.stderr.strip().splitlines():
        print(f"tidy: {name}: {line}")
    if result.returncode >= 2:
        errors.append(f"{name}: tidy reported errors (see above)")


def check_sitemap(errors):
    try:
        ET.parse(ROOT / "sitemap.xml")
    except ET.ParseError as exc:
        errors.append(f"sitemap.xml: not well-formed XML: {exc}")


def main():
    missing = [tool for tool in REQUIRED_TOOLS if shutil.which(tool) is None]
    if missing:
        print("lint needs these tools on PATH: " + ", ".join(missing),
              file=sys.stderr)
        return 2

    errors = []
    try:
        check_formatting(errors)
        check_characters(errors)
        pages = build_pages(errors)
    except build_site.BuildError as exc:
        errors.append(str(exc))
        pages = {}
    for lang, page in pages.items():
        check_page(lang, page, errors)
    check_sitemap(errors)

    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    if errors:
        print(f"lint failed: {len(errors)} problem(s)", file=sys.stderr)
        return 1
    print(f"lint ok ({len(pages)} pages)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
