#!/usr/bin/env python3
"""Formatting check and static analysis for the site sources.

Run through `make lint`. Reads the sources in the project root and writes
nothing. Exits non-zero when any check fails.

Checks:
- formatting: no tabs, no trailing whitespace, final newline, ASCII only
- src/page.html: no duplicate id attributes
- src/page.html: tidy reports no errors (warnings are printed, not fatal)
- inline scripts: JavaScript parses (node --check), JSON-LD parses
- sitemap.xml: well-formed XML
"""

import json
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_FILES = ("src/page.html", "robots.txt", "sitemap.xml")
JS_TYPES = {"", "text/javascript", "application/javascript", "module"}
JSON_TYPES = {"application/ld+json", "application/json"}
REQUIRED_TOOLS = ("node", "tidy")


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


def check_formatting(errors):
    for name in TEXT_FILES:
        data = (ROOT / name).read_bytes()
        if not data.endswith(b"\n"):
            errors.append(f"{name}: no newline at end of file")
        for number, line in enumerate(data.split(b"\n"), start=1):
            if b"\t" in line:
                errors.append(f"{name}:{number}: tab character")
            if line != line.rstrip():
                errors.append(f"{name}:{number}: trailing whitespace")
            if not line.isascii():
                errors.append(f"{name}:{number}: non-ASCII character "
                              "(use an entity in HTML, an escape in script)")


def check_page(errors):
    parser = PageParser()
    parser.feed((ROOT / "src/page.html").read_text(encoding="utf-8"))
    parser.close()

    for name, count in sorted(Counter(parser.ids).items()):
        if count > 1:
            errors.append(f"src/page.html: id \"{name}\" is used {count} times")

    for kind, line, text in parser.scripts:
        where = f"src/page.html:{line}: <script>"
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
                check=False,
            )
            if result.returncode != 0:
                detail = result.stderr.strip().splitlines()
                errors.append(f"{where} JavaScript does not parse: "
                              + " | ".join(detail[:6]))
        else:
            errors.append(f"{where} has unknown type \"{kind}\"")


def check_tidy(errors):
    result = subprocess.run(
        ["tidy", "-q", "-e", "--show-warnings", "yes", "src/page.html"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    # tidy exits 0 when clean, 1 on warnings only, 2 on errors.
    for line in result.stderr.strip().splitlines():
        print(f"tidy: {line}")
    if result.returncode >= 2:
        errors.append("src/page.html: tidy reported errors (see above)")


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
    check_formatting(errors)
    check_page(errors)
    check_tidy(errors)
    check_sitemap(errors)

    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    if errors:
        print(f"lint failed: {len(errors)} problem(s)", file=sys.stderr)
        return 1
    print("lint ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
