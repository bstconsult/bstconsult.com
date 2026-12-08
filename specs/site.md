# Site

What the site consists of, and the rules the built web root must meet.
`make test` checks the rules marked (tested); `make lint` checks the ones
marked (linted).

## The web root

`make build` produces `dist/` with exactly these files (tested):

| file in `dist/`        | built from             | served as                |
|------------------------|------------------------|--------------------------|
| `index.html`           | `index.html`           | `/`                      |
| `robots.txt`           | `robots.txt`           | `/robots.txt`            |
| `sitemap.xml`          | `sitemap.xml`          | `/sitemap.xml`           |
| `favicon.ico`          | `assets/favicon.ico`   | `/favicon.ico`           |
| `assets/logo-icon.png` | `assets/logo-icon.png` | `/assets/logo-icon.png`  |

- `favicon.ico` is served from the root because the page links to
  `favicon.ico?v=2` relative to `/`.
- `assets/invader.png` is not deployed. The sprite is embedded in the
  page as a `data:` URI; the file is kept as its source.
- No project file (specs, notes, tests, Makefile) is part of `dist/`.
  Reason: the repository root holds both, and nothing but the site may
  reach the web root.

## Rules

1. The page is self-contained (tested). It loads no script, style, font,
   image or frame from any other host, and its CSS has no `@import`.
   Reason: no third-party request means no third-party tracking of
   visitors, no supply-chain exposure, and a strict Content-Security-Policy
   stays possible. Ordinary links (`<a href>`) to other sites are allowed.
2. Every file the page loads exists in `dist/` (tested).
3. Every `https://bstconsult.com/...` URL written in `index.html`,
   `robots.txt` or `sitemap.xml` maps to a file in `dist/` (tested). This
   covers the canonical link, Open Graph and Twitter images, the JSON-LD
   block and the sitemap entries.
4. The canonical URL is `https://bstconsult.com/` (tested).
5. `sitemap.xml` lists only URLs under `https://bstconsult.com/`, and
   `robots.txt` names `https://bstconsult.com/sitemap.xml` (tested).
6. The page has a non-empty `<title>` (tested).
7. `index.html` has no duplicate `id`, its inline JavaScript parses, its
   JSON-LD block is valid JSON, and `tidy` reports no errors (linted).
   Tidy warnings are printed but do not fail the check.
8. `index.html`, `robots.txt` and `sitemap.xml` have no tab characters, no
   trailing whitespace and end with a newline (linted).

## Behaviour of the page

The page content and its interactive details (theme switch, animation
toggle, the wandering sprite and its messages, the text effects) are
described by the commit history up to `v1.13.3`. They are not yet written
down here; add a section when one of them is changed, so the intended
behaviour is recorded before the code moves.

## Security note

- Rule 1 is a security property, not a style choice. Adding an external
  script, font or analytics tag needs a decision recorded here first.
- The page uses inline `<style>` and `<script>`. A Content-Security-Policy
  for it needs hashes or nonces; `unsafe-inline` would defeat the purpose.
