#!/usr/bin/env python3
"""Builds the language versions of the page (specs/i18n.md).

usage: build_site.py <output directory>

Reads the template src/page.html and one text file per language from
i18n/, and writes one page per language:

    <output>/index.html        the default language
    <output>/<code>/index.html every other language

A placeholder in the template has the form {{key}} with an optional
language prefix and an optional filter:

    {{services.title}}      text of this language, escaped for HTML
    {{hero.title_html|html}} markup, inserted as written (checked first)
    {{glitch.fortunes|json}} a JSON literal, safe inside a <script>
    {{process.step|css}}    text for inside a double-quoted CSS string
    {{bg:lang.name}}        the same key taken from another language,
                            written as character references
    {{@lang}} {{@url}} {{@current.bg}} {{@default}} {{@paths}}
                            values set by the build; @paths is a JSON
                            object: language code -> path of its page

Run through `make build`. `make lint` imports this module to check the
template against every language.
"""

import json
import re
import sys
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python older than 3.11
    sys.exit("build_site.py needs Python 3.11 or newer (tomllib)")

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "src" / "page.html"
I18N = ROOT / "i18n"
ORIGIN = "https://bstconsult.com"
DEFAULT_LANG = "en"

PLACEHOLDER = re.compile(r"\{\{(.*?)\}\}")
TOKEN = re.compile(
    r"(?:(?P<lang>[a-z]{2}):)?(?P<key>@?[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)*)"
    r"(?:\|(?P<filter>[a-z]+))?"
)
FILTERS = ("html", "json", "css")

# What a key ending in _html may contain besides text.
HTML_TAGS = re.compile(r'</?strong>|<span class="mark">|</span>')
HTML_ENTITY = re.compile(r"&(?:amp|lt|gt|quot|nbsp|#[0-9]+);")


class BuildError(Exception):
    """A placeholder that cannot be filled in, or a value that is not allowed."""


def languages():
    """Language codes found in i18n/, the default language first."""
    codes = sorted(path.stem for path in I18N.glob("*.toml"))
    if DEFAULT_LANG not in codes:
        raise BuildError(f"i18n/{DEFAULT_LANG}.toml is missing")
    codes.remove(DEFAULT_LANG)
    return [DEFAULT_LANG] + codes


def url_path(lang):
    """Path of the page on the site: / for the default language."""
    return "/" if lang == DEFAULT_LANG else f"/{lang}/"


def output_file(lang):
    """File of the page below the output directory."""
    return "index.html" if lang == DEFAULT_LANG else f"{lang}/index.html"


def load_texts():
    """Reads every language file: {code: nested dict}."""
    texts = {}
    for lang in languages():
        with open(I18N / f"{lang}.toml", "rb") as handle:
            try:
                texts[lang] = tomllib.load(handle)
            except tomllib.TOMLDecodeError as exc:
                raise BuildError(f"i18n/{lang}.toml: {exc}") from exc
    return texts


def lookup(table, key):
    """Follows a dotted key through tables and lists; KeyError if absent."""
    value = table
    for part in key.split("."):
        if isinstance(value, dict) and part in value:
            value = value[part]
        elif isinstance(value, list) and part.isdigit() and int(part) < len(value):
            value = value[int(part)]
        else:
            raise KeyError(key)
    return value


def escape_html(text):
    """Escapes text for an element or for a quoted attribute value."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
        .replace("\N{NO-BREAK SPACE}", "&nbsp;")
    )


def character_references(text):
    """Writes every non-ASCII character as a numeric character reference.

    Used for text borrowed from another language (the name of a language
    in the flag links), so a page holds only the letters of its own
    language and the default page stays plain ASCII.
    """
    return "".join(char if char.isascii() else f"&#{ord(char)};" for char in text)


def check_html(text):
    """Returns why a markup value is not allowed, or None when it is."""
    rest = HTML_TAGS.sub("", text)
    if "<" in rest or ">" in rest:
        return 'only <strong> and <span class="mark"> are allowed'
    if "&" in HTML_ENTITY.sub("", rest):
        return "write & as &amp;"
    if text.count("<strong>") != text.count("</strong>"):
        return "<strong> is not closed"
    if text.count('<span class="mark">') != text.count("</span>"):
        return "<span> is not closed"
    return None


def escape_css(text):
    """Escapes text for inside a double-quoted CSS string in a <style>."""
    return (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\a ")
        .replace("<", "\\3c ")
    )


def to_json(value):
    """A JSON literal that cannot end the <script> element it is put in."""
    return (
        json.dumps(value, ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\N{LINE SEPARATOR}", "\\u2028")
        .replace("\N{PARAGRAPH SEPARATOR}", "\\u2029")
    )


def is_text(value):
    return isinstance(value, str)


def is_text_list(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def render(lang, template, texts, used=None):
    """Fills in the template for one language and returns the page.

    `used`, when given, collects (language, key) for every text looked up,
    so the caller can find keys that no placeholder uses.
    """
    build_values = {
        "@lang": lang,
        "@url": ORIGIN + url_path(lang),
        "@default": DEFAULT_LANG,
        "@paths": to_json({code: url_path(code) for code in texts}),
    }
    for code in texts:
        build_values[f"@current.{code}"] = "true" if code == lang else "false"

    def fill(match):
        line = template.count("\n", 0, match.start()) + 1
        where = f"src/page.html:{line}: {match.group(0)}"
        token = TOKEN.fullmatch(match.group(1).strip())
        if token is None:
            raise BuildError(f"{where}: not a valid placeholder")
        key, kind = token.group("key"), token.group("filter")
        if kind is not None and kind not in FILTERS:
            raise BuildError(f"{where}: unknown filter |{kind}")

        if key.startswith("@"):
            if token.group("lang") or kind or key not in build_values:
                raise BuildError(f"{where}: unknown build value")
            return build_values[key]

        borrowed = token.group("lang") is not None
        source = token.group("lang") or lang
        if source not in texts:
            raise BuildError(f"{where}: there is no language \"{source}\"")
        if borrowed and kind is not None:
            raise BuildError(f"{where}: a filter cannot be combined with a "
                             "language prefix")
        try:
            value = lookup(texts[source], key)
        except KeyError:
            raise BuildError(f"{where}: missing in i18n/{source}.toml") from None
        if used is not None:
            used.add((source, key))

        if kind == "json":
            if not (is_text(value) or is_text_list(value)):
                raise BuildError(f"{where}: |json needs text or a list of text")
            return to_json(value)
        if not is_text(value):
            raise BuildError(f"{where}: i18n/{source}.toml has no text here")
        if key.endswith("_html") != (kind == "html"):
            raise BuildError(f"{where}: keys ending in _html go with |html, "
                             "and only those")
        if kind == "html":
            problem = check_html(value)
            if problem:
                raise BuildError(f"{where}: i18n/{source}.toml: {problem}")
            return value.replace("\N{NO-BREAK SPACE}", "&nbsp;")
        if kind == "css":
            return escape_css(value)
        if borrowed:
            return character_references(escape_html(value))
        return escape_html(value)

    return PLACEHOLDER.sub(fill, template)


def build(output):
    template = TEMPLATE.read_text(encoding="utf-8")
    texts = load_texts()
    for lang in texts:
        target = output / output_file(lang)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(lang, template, texts), encoding="utf-8",
                          newline="\n")
    return list(texts)


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return 2
    try:
        built = build(Path(argv[1]))
    except BuildError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print("pages: " + ", ".join(url_path(lang) for lang in built))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
