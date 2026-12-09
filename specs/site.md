# Site

What the site consists of, and the rules the built web root must meet.
`make test` checks the rules marked (tested); `make lint` checks the ones
marked (linted).

## The web root

`make build` produces `dist/` with exactly these files (tested):

| file in `dist/`        | built from                       | served as               |
|------------------------|----------------------------------|-------------------------|
| `index.html`           | `src/page.html` + `i18n/en.toml` | `/`                     |
| `bg/index.html`        | `src/page.html` + `i18n/bg.toml` | `/bg/`                  |
| `de/index.html`        | `src/page.html` + `i18n/de.toml` | `/de/`                  |
| `robots.txt`           | `robots.txt`                     | `/robots.txt`           |
| `sitemap.xml`          | `sitemap.xml`                    | `/sitemap.xml`          |
| `favicon.ico`          | `assets/favicon.ico`             | `/favicon.ico`          |
| `assets/logo-icon.png` | `assets/logo-icon.png`           | `/assets/logo-icon.png` |

- The three pages are the language versions of one page: one template,
  one text file per language. See `i18n.md`.
- `favicon.ico` is served from the root because the pages link to
  `/favicon.ico?v=2`.
- `assets/invader.png` is not deployed. The sprite is embedded in the
  page as a `data:` URI; the file is kept as its source.
- The logo in the top bar is loaded from `/assets/logo-icon.png` (it was
  a second embedded copy up to `v1.13.3`).
- No project file (specs, notes, tests, Makefile) is part of `dist/`.
  Reason: the repository root holds both, and nothing but the site may
  reach the web root.

## Rules

"Page" means each of the three language versions.

1. Every page is self-contained (tested). It loads no script, style,
   font, image or frame from any other host, and its CSS has no
   `@import`. Reason: no third-party request means no third-party
   tracking of visitors, no supply-chain exposure, and a strict
   Content-Security-Policy stays possible. Ordinary links (`<a href>`) to
   other sites are allowed.
2. Every file a page loads exists in `dist/` and is addressed by a path
   that starts with `/` (tested). Reason: two of the pages live in a
   subdirectory, where a relative path would point somewhere else.
3. Every `https://bstconsult.com/...` URL written in a page, in
   `robots.txt` or in `sitemap.xml` maps to a file in `dist/` (tested).
   This covers the canonical and alternate links, Open Graph and Twitter
   images, the JSON-LD block and the sitemap entries.
4. The canonical URL of a page is its own URL (tested).
5. `sitemap.xml` lists exactly the three pages, and `robots.txt` names
   `https://bstconsult.com/sitemap.xml` (tested).
6. Every page has a non-empty `<title>` (tested). Its `theme-color` meta
   tag carries the background colour of the default palette (tested), so
   the browser chrome matches the page before any script runs.
7. No built page has a duplicate `id`; its inline JavaScript parses, its
   JSON-LD block is valid JSON, and `tidy` reports no errors (linted).
   Tidy warnings are printed but do not fail the check.
8. The template, the language files, `robots.txt` and `sitemap.xml` have
   no tab characters, no trailing whitespace and end with a newline
   (linted).
9. The template, `robots.txt`, `sitemap.xml` and the English text are
   plain ASCII (linted), and so is the built English page (tested).
   Symbols in the markup are written as entities (`&copy;`, `&middot;`,
   `&nbsp;`) and characters in script as `\uXXXX` escapes. The other
   language files may use only the letters of their language (`i18n.md`,
   rule 5). Reason: the look-alike characters the glitch effect uses
   must never end up in the page copy by accident, and the project keeps
   its text files free of typographic punctuation.
10. The language versions have the same markup and differ only in their
    text (tested; `i18n.md`, rule 8).

## Behaviour of the page

This describes the redesign made on 2026-12-08 and released as `v2.0.0` on
2026-12-09. It keeps every sentence of the `v1.13.3` copy and combines the
effects of that version (the wandering invader, its fortunes, the bolt and
the text glitch, the typed statistics) with a terminal-style presentation:
a pixel field behind the page, a wordmark etched on a cell grid, tiled
panes and a palette picker.

The text of the page comes from the language files (`i18n.md`). Strings
quoted below are the English ones.

### Look

- One monospace system font stack for all text. No web fonts (rule 1).
- Square corners and one-pixel rules. Every block is a "pane": a framed
  tile with a title bar, in the manner of a tiling window manager.
- The top bar is a status line: logo, numbered section links
  (`1:services` .. `5:contact`, the section in view is highlighted), font
  size, palette, animation switch and the language flags (`i18n.md`).
- The bar is a single row only when it is wider than 66 rem, which is
  where the longest version, the German one, fits. Below that the section
  links get a row of their own and scroll sideways if they have to. The
  limits are container queries on the bar, in rem of the current font
  size, so they follow the font size picker. Reason: viewport breakpoints
  ignore the chosen font size, and between 47 and 66 rem the controls
  were pushed off the screen. A browser without container queries gets
  the same limits as viewport breakpoints.
- A long word never widens the page: text may break inside a word, and
  German headings are hyphenated on a phone.

### Palettes

- Five palettes: `terminal`, `amber` and `ice` (dark), `paper` and `sand`
  (light). `terminal` and `paper` carry the dark and light colours of
  `v1.13.3`.
- `terminal` is the default. Reason: the redesign is built around the
  dark terminal look, and the pixel field and the etched wordmark read
  best on it. This replaces the light default that `v1.12.0` introduced.
- The default is the base of the stylesheet (`:root`), so it also applies
  without JavaScript. The other palettes are overrides selected by the
  `data-theme` attribute.
- A stored choice wins over the default: a visitor who picked the light
  theme earlier keeps `paper`.
- The choice is stored in `localStorage` under `bst-theme`. The old values
  `light` and `dark` are read as `paper` and `terminal`.
- Changing the palette opens the new colours from the centre line outwards
  (View Transitions API). Browsers without it switch at once.

### Pixel field

- A canvas fixed behind the page draws square cells on a 22 px grid. The
  side gutters are dense, the text column is nearly empty, so the field
  never competes with the copy.
- Cells breathe slowly, light up near the pointer, and shift at a fifth of
  the scroll speed.
- The invader leaves a glow in the field, its bolt leaves a trail, and its
  explosion and every click send a ring through it.

### Wordmark

- "BST CONSULT" is drawn on a cell grid from a 5x7 bitmap font; on narrow
  screens it breaks into two lines.
- On load the frame rules draw first, then each letter tile fills with
  dither noise and settles into its glyph. Cells near the pointer light
  up, and single cells flash now and then.
- It is decorative (`aria-hidden`); the brand name is in the bar and the
  heading text.

### The wandering glitch

- An invader descends from the top, then drifts and bounces inside the
  viewport below the bar. It is a `<button>` placed last in the document.
- Three seconds after it appears it shows a fortune in a speech box that
  follows it; the first one is always "I am the wandering glitch -- catch
  me if you can.", later ones are random and never repeat back to back.
  A fortune stays five seconds; a new one comes every ten.
- One second after a fortune hides, the invader shoots a bolt at a
  visible line of text, or about one time in three at a letter of the
  wordmark. A hit line flickers while one look-alike character sweeps
  along it and the text is then restored; a hit letter is etched again.
  Only one glitch runs at a time.
- Latin letters, digits, Cyrillic letters and the German special letters
  have look-alikes. Any other character is replaced by a block or a
  symbol.
- Clicking the invader breaks it into square pieces; it returns after
  2.2 seconds.
- The fortune box is hidden from assistive technology. Reason: a live
  region that speaks every ten seconds is noise for screen reader users.

### Typed text

- On load `whoami` is typed after the prompt, then the three statistics
  and their labels, with a `_` cursor. The label of the third statistic
  then cycles through ten phrases, erased and retyped every 5 to 10 s.
- The stack prompt `bstconsult --stack --verbose` is typed when its pane
  scrolls into view; the stack groups appear after it like command output.
- The phrase "with the receipts to prove it." gets an underline that
  draws itself once the heading has appeared.
- Hero elements rise in on load; panes rise in when they scroll into
  view.

### Controls and fallbacks

- The animation switch stops all of the above: the field and wordmark are
  drawn once in their final state, text appears in full, the invader
  stands still (fortunes still change). The choice is stored under
  `bst-motion`; `prefers-reduced-motion: reduce` has the same effect.
  Switching animations off while the invader is still descending places
  it at its resting height instead of leaving it over the bar.
- Three font sizes (16, 18, 20 px root size), stored under
  `bst-fontsize`. Layout dimensions are in `rem`, so the page scales.
- Without JavaScript all copy is visible: nothing is hidden unless the
  script has marked the document with the `js` class.
- Canvases are redrawn on resize and paused while the tab is hidden.
- The page keeps four values in `localStorage`: `bst-theme`,
  `bst-fontsize`, `bst-motion` and `bst-lang` (`i18n.md`). It sets no
  cookie and sends nothing anywhere.

## Security note

- Rule 1 is a security property, not a style choice. Adding an external
  script, font or analytics tag needs a decision recorded here first.
- The page uses inline `<style>` and `<script>`. A Content-Security-Policy
  for it needs hashes or nonces; `unsafe-inline` would defeat the purpose.
  The inline script differs per language (it carries the fortunes), so
  each page has its own hashes.
- Text from the language files is escaped by the build for the place it
  goes to; see the security note in `i18n.md`.
