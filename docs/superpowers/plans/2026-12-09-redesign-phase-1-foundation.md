# Redesign Phase 1: Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the whole blog the new "Festival Programme" shell: tokens, self-hosted fonts, sidebar layout, night mode, the article and archive templates, and the section renames (`reviews → watchlist`, `itineraries → trips`, `thoughts → notes`), with every old URL still resolving.

**Architecture:** Hugo templates stay fully custom (no theme). CSS moves from one `static/css/site.css` into `assets/css/` files that Hugo Pipes concatenates, minifies, and fingerprints. JS moves into `assets/js/` modules bundled with Hugo's built-in `js.Build`. Phase 1 changes no data models: the yearly review pages keep their current HTML content and regex rendering, restyled under the new watchlist URLs. Tests are Python `unittest` files that build the site with the pinned Hugo binary (HTML not minified, so attribute quotes are kept) and assert on the generated HTML.

**Tech Stack:** Hugo extended 0.159.1 (binary in `tools/hugo/hugo`), Hugo Pipes (`resources.Concat`, `minify`, `fingerprint`, `js.Build`), Python 3 stdlib `unittest` for tests, fonts from `@fontsource-variable/newsreader@5.2.8` and `@fontsource-variable/instrument-sans@5.2.8`.

Spec: `docs/superpowers/specs/2026-12-09-blog-redesign-design.md`

## Global Constraints

- Hugo version: exactly `0.159.1` extended (matches Vercel `HUGO_VERSION`).
- Work happens on branch `redesign/editorial-programme`. Never commit to `main`.
- Do not stage `content/reviews/2026-movies-series.md`'s pre-existing uncommitted rating change (Attack on Titan 9.5 → 9). It belongs on `main` and is handled separately. Task 2 moves that file, so the move must keep that working-tree change unstaged (see Task 2, Step 1).
- No generic AI tropes: no purple/blue gradients, no icon card rows, no filler marketing copy, no invented numbers.
- Every text/background pair meets WCAG AA; focus is always visible (2px `--accent` outline, 3px offset); no `outline: none` without a replacement.
- Day tokens: `--paper #efeae0`, `--ink #1d2a24`, `--muted #5b6560`, `--accent #8b3a2b`, `--rule #cfc7b6`, `--bar-track #d9d1c1`, `--side #1d3b32`, `--side-ink #e9e3d3`, `--side-accent #f0b37e`, `--side-muted #b9c4bd`.
- Night tokens: `--paper #141a17`, `--ink #ece6d8`, `--muted #a9b3ad`, `--accent #e0896b`, `--rule #2e3832`, `--bar-track #2e3832`, `--side #0e2a22`, `--side-ink #e9e3d3`, `--side-accent #f0b37e`, `--side-muted #b9c4bd`.
- Fonts: Newsreader for headings and body (18px / 1.6, about 65ch measure); Instrument Sans for labels, meta, nav, and numbers (`tabular-nums`). Both self-hosted WOFF2 with `font-display: swap`. No Google Fonts requests.
- Night mode: first visit follows `prefers-color-scheme`; a manual toggle is stored in `localStorage` key `theme-preference` (values `day`/`night`), always wrapped in try/catch.
- Layout: sidebar about 190px at ≥ 900px; below 900px a top bar plus menu panel; 16px side gutters on mobile; no horizontal scroll at 320px.
- Animations respect `prefers-reduced-motion`.
- Every URL in the pre-change sitemap must still resolve after the change.

## File Structure

| Path | Responsibility |
|---|---|
| `tools/hugo/hugo` | Pinned Hugo binary (git-ignored, created by setup step) |
| `scripts/setup_hugo.sh` | Downloads and extracts the pinned Hugo binary |
| `scripts/rename_sections.py` | One-off content move + front matter rewrite + aliases |
| `tests/site.py` | Shared test helper: builds the site once, reads output files |
| `tests/fixtures/old-urls.txt` | URL paths from the pre-change sitemap |
| `tests/test_build.py` | Build succeeds, no warnings |
| `tests/test_urls.py` | Old URLs resolve, new URLs are real pages |
| `tests/test_assets.py` | CSS/JS bundles, fonts, tokens |
| `tests/test_shell.py` | Skip link, sidebar nav, theme toggle, menu, footer |
| `tests/test_templates.py` | Article, archive, taxonomy, legacy watchlist pages |
| `static/fonts/*.woff2` | Self-hosted font files |
| `assets/css/tokens.css` | Color and font tokens, day + night |
| `assets/css/fonts.css` | `@font-face` rules |
| `assets/css/base.css` | Reset, typography, links, focus, skip link, prose, labels |
| `assets/css/layout.css` | Site grid, sidebar, mobile bar + menu panel, footer |
| `assets/css/components/article.css` | Article header and meta |
| `assets/css/components/archive.css` | Year-grouped lists, section intro, pagination |
| `assets/css/components/watch-legacy.css` | Styles for the current regex-rendered review markup |
| `assets/js/site.js` | Entry: imports `theme.js`, `menu.js` |
| `assets/js/theme.js` | Night mode toggle |
| `assets/js/menu.js` | Mobile menu toggle |
| `assets/js/legacy-watch.js` | Stats, sort, and review toggle for legacy review pages (moved from inline script) |
| `layouts/partials/head/css.html` | CSS bundle + font preloads |
| `layouts/partials/head/theme-init.html` | Inline pre-paint theme script |
| `layouts/partials/sidebar.html` | Sidebar / mobile bar (replaces `header.html`) |
| `layouts/partials/footer.html` | Footer |
| `layouts/partials/archive.html` | Year-grouped list of pages |
| `layouts/_default/baseof.html` | Page skeleton |
| `layouts/_default/single.html` | Generic article template |
| `layouts/_default/list.html` | Section index |
| `layouts/_default/taxonomy.html`, `terms.html` | Taxonomy pages |
| `layouts/index.html` | Interim home (replaced in phase 4) |
| `layouts/pages/page.html` | Standalone pages (About, Contact) |
| `layouts/watchlist/single.html` | Legacy yearly review page in the new shell |
| `.claude/launch.json` | Dev server config for the browser preview |

---

### Task 1: Pinned Hugo toolchain and test harness

**Files:**
- Create: `scripts/setup_hugo.sh`
- Create: `tests/__init__.py` (empty)
- Create: `tests/site.py`
- Create: `tests/test_build.py`
- Create: `tests/fixtures/old-urls.txt`
- Modify: `README.md` (Run Locally section)

**Interfaces:**
- Produces: `tests/site.py` exposing `ROOT: pathlib.Path`, `build_dir() -> pathlib.Path` (builds once per test process, cached), `build_log() -> str`, `read(path: str) -> str` (accepts `"/notes/"` style URL paths or file paths like `"/sitemap.xml"`), `exists(path: str) -> bool`, `is_alias(path: str) -> bool`.

- [ ] **Step 1: Write the setup script**

`scripts/setup_hugo.sh`:

```bash
#!/usr/bin/env bash
# Downloads the Hugo version Vercel uses and extracts the binary to tools/hugo/hugo.
# macOS only ships a .pkg for this version; we expand it without installing system-wide.
set -euo pipefail
VERSION="0.159.1"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="$ROOT/tools/hugo"
PKG_URL="https://github.com/gohugoio/hugo/releases/download/v${VERSION}/hugo_extended_${VERSION}_darwin-universal.pkg"

if [[ -x "$DEST/hugo" ]] && "$DEST/hugo" version | grep -q "v${VERSION}.*extended"; then
  echo "Hugo ${VERSION} extended already at $DEST/hugo"
  exit 0
fi

mkdir -p "$DEST"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
curl -fsSL -o "$WORK/hugo.pkg" "$PKG_URL"
pkgutil --expand-full "$WORK/hugo.pkg" "$WORK/expanded"
BIN="$(find "$WORK/expanded" -type f -name hugo -perm -u+x | head -1)"
if [[ -z "$BIN" ]]; then
  echo "Could not find the hugo binary inside the package" >&2
  exit 1
fi
cp "$BIN" "$DEST/hugo"
chmod +x "$DEST/hugo"
"$DEST/hugo" version
```

- [ ] **Step 2: Run it**

Run: `chmod +x scripts/setup_hugo.sh && scripts/setup_hugo.sh`
Expected: a line starting with `hugo v0.159.1-` and containing `+extended darwin/`.
Then run: `git status --short tools/`
Expected: no output (`tools/` is git-ignored).

- [ ] **Step 3: Record the pre-change URL list**

This must run before any content or layout change in this plan. It lists every URL the live site currently has.

```bash
tools/hugo/hugo --quiet --destination "$TMPDIR/dioriza-baseline"
mkdir -p tests/fixtures
python3 -I - "$TMPDIR/dioriza-baseline/sitemap.xml" > tests/fixtures/old-urls.txt <<'EOF'
import re, sys
from urllib.parse import urlparse
xml = open(sys.argv[1], encoding="utf-8").read()
paths = sorted({urlparse(u).path for u in re.findall(r"<loc>([^<]+)</loc>", xml)})
print("\n".join(paths))
EOF
wc -l tests/fixtures/old-urls.txt
grep -c '^/reviews/20' tests/fixtures/old-urls.txt
```

Expected: more than 30 lines in total, and `8` for the second count (one per yearly review page, 2019–2026).

- [ ] **Step 4: Write the test helper**

`tests/__init__.py`: empty file.

`tests/site.py`:

```python
"""Builds the site once per test run and gives tests read access to the output."""
import functools
import os
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
HUGO = os.environ.get("HUGO_BIN", str(ROOT / "tools" / "hugo" / "hugo"))


@functools.lru_cache(maxsize=1)
def _build():
    out = pathlib.Path(tempfile.mkdtemp(prefix="dioriza-build-"))
    result = subprocess.run(
        [HUGO, "--gc", "--logLevel", "warn",
         "--source", str(ROOT), "--destination", str(out)],
        capture_output=True, text=True,
    )
    log = result.stdout + result.stderr
    if result.returncode != 0:
        raise RuntimeError(f"hugo build failed:\n{log}")
    return out, log


def build_dir() -> pathlib.Path:
    return _build()[0]


def build_log() -> str:
    return _build()[1]


def _file_for(path: str) -> pathlib.Path:
    rel = path.lstrip("/")
    target = build_dir() / rel
    if path.endswith("/") or rel == "":
        target = target / "index.html"
    return target


def exists(path: str) -> bool:
    return _file_for(path).is_file()


def read(path: str) -> str:
    return _file_for(path).read_text(encoding="utf-8")


def is_alias(path: str) -> bool:
    """True when the page is a Hugo alias redirect stub."""
    return 'http-equiv="refresh"' in read(path) or "http-equiv=refresh" in read(path)
```

- [ ] **Step 5: Write the build test**

`tests/test_build.py`:

```python
import unittest

from tests import site


class BuildTest(unittest.TestCase):
    def test_build_succeeds_and_has_home(self):
        self.assertTrue(site.exists("/"), "home page missing")

    def test_build_has_no_warnings(self):
        warnings = [l for l in site.build_log().splitlines() if "WARN" in l]
        self.assertEqual(warnings, [], "\n".join(warnings))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 6: Run the tests**

Run: `python3 -m unittest discover -s tests -t . -v`
Expected: `Ran 2 tests` and `OK`.
If `test_build_has_no_warnings` fails on the untouched site, stop and report the warning lines to the user before changing anything. The baseline must be clean, or the user decides which warnings to accept.

- [ ] **Step 7: Document local commands in the README**

In `README.md`, replace the whole `## Run Locally` section (from that heading up to, not including, `## Create New Posts`) with:

````markdown
## Run Locally

The site is pinned to Hugo extended 0.159.1, the same version Vercel uses. Install it into `tools/hugo/` (git-ignored) once:

```bash
scripts/setup_hugo.sh
```

Then start the dev server:

```bash
tools/hugo/hugo server --buildDrafts --disableFastRender
```

Open [http://localhost:1313](http://localhost:1313).

## Tests

The tests build the site and check the generated HTML:

```bash
python3 -m unittest discover -s tests -t . -v
```
````

- [ ] **Step 8: Commit**

```bash
git add scripts/setup_hugo.sh tests/__init__.py tests/site.py tests/test_build.py tests/fixtures/old-urls.txt README.md
git commit -m "Add pinned Hugo setup and build test harness"
```

---

### Task 2: Rename sections and keep every old URL working

**Files:**
- Create: `scripts/rename_sections.py`
- Create: `tests/test_urls.py`
- Move: `content/reviews/` → `content/watchlist/`, `content/itineraries/` → `content/trips/`, `content/thoughts/` → `content/notes/`
- Modify: every moved `.md` file's front matter (done by the script)
- Modify: `hugo.toml` (permalinks, menu)
- Modify: `layouts/_default/single.html` (`"reviews"` → `"watchlist"`)

**Interfaces:**
- Consumes: `tests/site.py` (`exists`, `is_alias`, `read`), `tests/fixtures/old-urls.txt`.
- Produces: content types `watchlist`, `trips`, `notes`. Year pages live at `/watchlist/<year>/`, with `slug` equal to the year string and `year` front matter unchanged.

- [ ] **Step 1: Set aside the unrelated uncommitted change**

```bash
git stash push -m "aot-rating-9" -- content/reviews/2026-movies-series.md
git status --short
```

Expected: no modified files listed. The stash is restored on `main` later, outside this plan. Do not `git stash pop` on this branch.

- [ ] **Step 2: Write the failing URL test**

`tests/test_urls.py`:

```python
import pathlib
import unittest

from tests import site

FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "old-urls.txt"
OLD_URLS = [l.strip() for l in FIXTURE.read_text().splitlines() if l.strip()]

NEW_PAGES = [
    "/watchlist/", "/watchlist/2026/", "/watchlist/2019/",
    "/trips/", "/trips/tokyo-2023/", "/trips/cancelled-singapore-2020/",
    "/notes/", "/notes/it-project-paradox/",
]

REDIRECTS = {
    "/reviews/2026-movies-series/": "/watchlist/2026/",
    "/reviews/2019-movies/": "/watchlist/2019/",
    "/itineraries/tokyo-2023/": "/trips/tokyo-2023/",
    "/itineraries/tokyo-itinerary-2023/": "/trips/tokyo-2023/",
    "/thoughts/it-project-paradox/": "/notes/it-project-paradox/",
    "/reviews/": "/watchlist/",
    "/itineraries/": "/trips/",
    "/thoughts/": "/notes/",
}


class UrlTest(unittest.TestCase):
    def test_every_old_url_still_resolves(self):
        missing = [u for u in OLD_URLS if not site.exists(u)]
        self.assertEqual(missing, [])

    def test_new_section_urls_are_real_pages(self):
        for url in NEW_PAGES:
            with self.subTest(url=url):
                self.assertTrue(site.exists(url), f"{url} missing")
                self.assertFalse(site.is_alias(url), f"{url} is only a redirect")

    def test_old_urls_redirect_to_new_ones(self):
        for old, new in REDIRECTS.items():
            with self.subTest(old=old):
                self.assertTrue(site.is_alias(old), f"{old} is not a redirect")
                self.assertIn(f"blog.dioriza.com{new}", site.read(old))

    def test_internal_links_use_new_paths(self):
        html = site.read("/trips/tokyo-2023/")
        self.assertIn('href="/trips/tokyo-2018/"', html)
        self.assertNotIn('href="/itineraries/', html)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 3: Run it to verify it fails**

Run: `python3 -m unittest tests.test_urls -v`
Expected: FAIL in `test_new_section_urls_are_real_pages` (`/watchlist/ missing`) and `test_old_urls_redirect_to_new_ones`.

- [ ] **Step 4: Write the rename script**

`scripts/rename_sections.py`:

```python
#!/usr/bin/env python3
"""One-off: move reviews/itineraries/thoughts to watchlist/trips/notes.

For each moved page it:
- sets `type` to the new section name,
- for watchlist year pages, sets `slug` to the year (so the URL is /watchlist/<year>/),
- appends the page's old URL to `aliases` (keeping existing aliases),
- rewrites internal links in the body from the old section paths to the new ones.
Section _index.md files get a new title and an alias for the old section URL.
"""
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
MOVES = {"reviews": "watchlist", "itineraries": "trips", "thoughts": "notes"}
SECTION_TITLES = {"watchlist": "Watchlist", "trips": "Trips", "notes": "Notes"}
FM = re.compile(r"\A(﻿?)\+\+\+\n(.*?)\n\+\+\+\n", re.S)


def get(fm: str, key: str):
    m = re.search(rf'^{key}\s*=\s*"([^"]*)"', fm, re.M)
    return m.group(1) if m else None


def set_value(fm: str, key: str, value: str) -> str:
    line = f'{key} = "{value}"'
    if re.search(rf"^{key}\s*=", fm, re.M):
        return re.sub(rf"^{key}\s*=.*$", line, fm, count=1, flags=re.M)
    return fm + "\n" + line


def add_alias(fm: str, alias: str) -> str:
    m = re.search(r"^aliases\s*=\s*\[(.*?)\]", fm, re.M)
    existing = re.findall(r'"([^"]+)"', m.group(1)) if m else []
    if alias not in existing:
        existing.append(alias)
    line = "aliases = [" + ", ".join(f'"{a}"' for a in existing) + "]"
    if m:
        return fm[: m.start()] + line + fm[m.end():]
    return fm + "\n" + line


def rewrite_links(body: str) -> str:
    for old, new in MOVES.items():
        body = body.replace(f"](/{old}/", f"](/{new}/").replace(f'href="/{old}/', f'href="/{new}/')
    return body


def main():
    for old, new in MOVES.items():
        subprocess.run(["git", "mv", f"content/{old}", f"content/{new}"], cwd=ROOT, check=True)
        for path in sorted((CONTENT / new).glob("*.md")):
            text = path.read_text(encoding="utf-8")
            m = FM.match(text)
            if not m:
                raise SystemExit(f"no TOML front matter in {path}")
            bom, fm, body = m.group(1), m.group(2), text[m.end():]
            if path.name == "_index.md":
                fm = set_value(fm, "title", SECTION_TITLES[new])
                fm = add_alias(fm, f"/{old}/")
            else:
                old_slug = get(fm, "slug") or path.stem
                fm = set_value(fm, "type", new)
                if new == "watchlist":
                    year = get(fm, "year")
                    if not year:
                        raise SystemExit(f"watchlist page without year: {path}")
                    fm = set_value(fm, "slug", year)
                fm = add_alias(fm, f"/{old}/{old_slug}/")
            path.write_text(f"{bom}+++\n{fm}\n+++\n{rewrite_links(body)}", encoding="utf-8")
            print(f"updated {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Run the script**

Run: `python3 -I scripts/rename_sections.py`
Expected: `updated content/watchlist/2019-movies-series.md` … one line per moved file (8 watchlist pages + `_index.md`, 6 trips + `_index.md`, 3 notes + `_index.md`, 20 lines in total).
Then run: `grep -h '^slug\|^aliases' content/watchlist/2026-movies-series.md content/trips/tokyo-2023.md`
Expected:
```
slug = "2026"
aliases = ["/reviews/2026-movies-series/"]
slug = "tokyo-2023"
aliases = ["/itineraries/tokyo-itinerary-2023/", "/itineraries/tokyo-2023/"]
```

- [ ] **Step 6: Update `hugo.toml`**

Replace the `[permalinks]` block with:

```toml
[permalinks]
  watchlist = "/watchlist/:slug/"
  trips = "/trips/:slug/"
  notes = "/notes/:slug/"
  pages = "/:slug/"
```

Replace the whole `[menu]` block with:

```toml
[menu]
  [[menu.main]]
    name = "Home"
    pageRef = "/"
    weight = 1
  [[menu.main]]
    name = "Watchlist"
    pageRef = "/watchlist"
    weight = 2
  [[menu.main]]
    name = "Trips"
    pageRef = "/trips"
    weight = 3
  [[menu.main]]
    name = "Notes"
    pageRef = "/notes"
    weight = 4
  [[menu.main]]
    name = "About"
    pageRef = "/pages/about"
    weight = 5
```

In `[params]`, replace the `description` and `intro` lines with:

```toml
  description = "Bobby Dioriza's yearly watchlists of movies and series, trip itineraries, and a few notes."
  intro = "Films, series & trips, written down so I remember them."
```

- [ ] **Step 7: Point the review template at the new type**

In `layouts/_default/single.html`, replace every occurrence of `eq .Type "reviews"` with `eq .Type "watchlist"` (three occurrences: the `<article>` class, the content branch, and the script block).

- [ ] **Step 8: Run the tests**

Run: `python3 -m unittest discover -s tests -t . -v`
Expected: all tests in `test_build` and `test_urls` PASS.

- [ ] **Step 9: Commit**

```bash
git add -A content scripts/rename_sections.py tests/test_urls.py hugo.toml layouts/_default/single.html
git status --short
git commit -m "Rename sections to watchlist, trips and notes with redirects for old URLs"
```

Before committing, check that `git status --short` lists only renames (`R`) and modifications inside those paths. Nothing outside them should be staged.

---

### Task 3: Tokens, fonts and the CSS/JS pipeline

**Files:**
- Create: `static/fonts/newsreader-latin-opsz-normal.woff2`, `static/fonts/newsreader-latin-opsz-italic.woff2`, `static/fonts/instrument-sans-latin-wght-normal.woff2`
- Create: `assets/css/tokens.css`, `assets/css/fonts.css`, `assets/css/base.css`
- Create: `assets/js/site.js`, `assets/js/theme.js`
- Create: `layouts/partials/head/css.html`, `layouts/partials/head/theme-init.html`
- Create: `tests/test_assets.py`
- Modify: `layouts/_default/baseof.html`
- Modify: `layouts/partials/seo.html` (theme-color)
- Delete: `static/css/site.css`

**Interfaces:**
- Produces: the CSS custom properties listed in Global Constraints, plus `--serif`, `--sans`, `--measure`, `--sidebar-w`. Utility classes `.label` (small uppercase sans in accent), `.skip-link`, `.prose`, `.visually-hidden`. The theme attribute `html[data-theme="day"|"night"]` and class `html.js` (set when JS runs). JS entry `assets/js/site.js`. Each later task adds one `import` line there and one path to the `$files` list in `layouts/partials/head/css.html`.

- [ ] **Step 1: Write the failing asset test**

`tests/test_assets.py`:

```python
import re
import unittest

from tests import site


def stylesheet_path(html: str) -> str:
    m = re.search(r'<link rel=stylesheet href=(/css/site\.min\.[0-9a-f]+\.css)', html)
    if not m:
        m = re.search(r'<link rel="stylesheet" href="(/css/site\.min\.[0-9a-f]+\.css)"', html)
    assert m, "fingerprinted stylesheet link not found"
    return m.group(1)


class AssetTest(unittest.TestCase):
    def setUp(self):
        self.home = site.read("/")

    def test_css_is_bundled_and_fingerprinted(self):
        css = site.read(stylesheet_path(self.home))
        self.assertIn("--paper:#efeae0", css)
        self.assertIn("--paper:#141a17", css)
        self.assertIn('[data-theme=night]', css.replace('"', ""))
        self.assertIn("font-display:swap", css)

    def test_old_static_stylesheet_is_gone(self):
        self.assertFalse(site.exists("/css/site.css"))

    def test_fonts_are_self_hosted_and_preloaded(self):
        for name in ["newsreader-latin-opsz-normal", "newsreader-latin-opsz-italic",
                     "instrument-sans-latin-wght-normal"]:
            with self.subTest(font=name):
                self.assertTrue(site.exists(f"/fonts/{name}.woff2"))
        self.assertIn("/fonts/newsreader-latin-opsz-normal.woff2", self.home)
        self.assertNotIn("fonts.googleapis.com", self.home)

    def test_theme_is_set_before_paint(self):
        head = self.home.split("</head>")[0]
        self.assertIn("theme-preference", head)
        self.assertIn("prefers-color-scheme: dark", head)
        self.assertIn("try{", head.replace(" ", ""))

    def test_js_is_bundled_and_fingerprinted(self):
        m = re.search(r'src="?(/js/site\.min\.[0-9a-f]+\.js)', self.home)
        self.assertIsNotNone(m, "fingerprinted script not found")
        self.assertTrue(site.exists(m.group(1)))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run it to verify it fails**

Run: `python3 -m unittest tests.test_assets -v`
Expected: FAIL with `fingerprinted stylesheet link not found`.

- [ ] **Step 3: Add the font files**

```bash
mkdir -p static/fonts
curl -fsSL -o static/fonts/newsreader-latin-opsz-normal.woff2 https://cdn.jsdelivr.net/npm/@fontsource-variable/newsreader@5.2.8/files/newsreader-latin-opsz-normal.woff2
curl -fsSL -o static/fonts/newsreader-latin-opsz-italic.woff2 https://cdn.jsdelivr.net/npm/@fontsource-variable/newsreader@5.2.8/files/newsreader-latin-opsz-italic.woff2
curl -fsSL -o static/fonts/instrument-sans-latin-wght-normal.woff2 https://cdn.jsdelivr.net/npm/@fontsource-variable/instrument-sans@5.2.8/files/instrument-sans-latin-wght-normal.woff2
file static/fonts/*.woff2
```

Expected: each file reported as `Web Open Font Format (Version 2)`. Both fonts are licensed under the SIL Open Font License, so self-hosting them is allowed.

- [ ] **Step 4: Write the token, font and base CSS**

`assets/css/tokens.css`:

```css
:root {
  --paper: #efeae0;
  --ink: #1d2a24;
  --muted: #5b6560;
  --accent: #8b3a2b;
  --rule: #cfc7b6;
  --bar-track: #d9d1c1;
  --side: #1d3b32;
  --side-ink: #e9e3d3;
  --side-accent: #f0b37e;
  --side-muted: #b9c4bd;
  --serif: "Newsreader", Charter, "Iowan Old Style", Georgia, serif;
  --sans: "Instrument Sans", "Avenir Next", Avenir, "Segoe UI", system-ui, sans-serif;
  --measure: 65ch;
  --sidebar-w: 190px;
  color-scheme: light;
}

:root[data-theme="night"] {
  --paper: #141a17;
  --ink: #ece6d8;
  --muted: #a9b3ad;
  --accent: #e0896b;
  --rule: #2e3832;
  --bar-track: #2e3832;
  --side: #0e2a22;
  --side-ink: #e9e3d3;
  --side-accent: #f0b37e;
  --side-muted: #b9c4bd;
  color-scheme: dark;
}
```

`assets/css/fonts.css`:

```css
@font-face {
  font-family: "Newsreader";
  font-style: normal;
  font-weight: 200 800;
  font-display: swap;
  src: url("/fonts/newsreader-latin-opsz-normal.woff2") format("woff2");
}

@font-face {
  font-family: "Newsreader";
  font-style: italic;
  font-weight: 200 800;
  font-display: swap;
  src: url("/fonts/newsreader-latin-opsz-italic.woff2") format("woff2");
}

@font-face {
  font-family: "Instrument Sans";
  font-style: normal;
  font-weight: 400 700;
  font-display: swap;
  src: url("/fonts/instrument-sans-latin-wght-normal.woff2") format("woff2");
}
```

`assets/css/base.css`:

```css
*, *::before, *::after { box-sizing: border-box; }

html { font-size: 100%; -webkit-text-size-adjust: 100%; }

body {
  margin: 0;
  background: var(--paper);
  color: var(--ink);
  font-family: var(--serif);
  font-size: 1.125rem;
  line-height: 1.6;
  font-optical-sizing: auto;
}

h1, h2, h3, h4 { font-weight: 400; line-height: 1.1; margin: 0 0 0.5em; }
h1 { font-size: clamp(2rem, 1.4rem + 2.4vw, 2.75rem); letter-spacing: -0.01em; }
h2 { font-size: 1.6rem; }
h3 { font-size: 1.25rem; }
p { margin: 0 0 1em; }
img { max-width: 100%; height: auto; }

a {
  color: inherit;
  text-decoration: underline;
  text-decoration-color: var(--accent);
  text-decoration-thickness: 1px;
  text-underline-offset: 3px;
}
a:hover { color: var(--accent); text-decoration-thickness: 2px; }

:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 3px;
  border-radius: 1px;
}

.skip-link {
  position: absolute;
  left: 16px;
  top: -100px;
  z-index: 100;
  background: var(--ink);
  color: var(--paper);
  font-family: var(--sans);
  font-size: 0.875rem;
  padding: 8px 12px;
  text-decoration: none;
}
.skip-link:focus { top: 12px; }

.label {
  font-family: var(--sans);
  font-size: 0.6875rem;
  font-weight: 500;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--accent);
  margin: 0 0 0.5rem;
}

.meta {
  font-family: var(--sans);
  font-size: 0.8125rem;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}

.visually-hidden {
  position: absolute !important;
  width: 1px; height: 1px;
  overflow: hidden; clip: rect(0 0 0 0);
  white-space: nowrap;
}

.prose { max-width: var(--measure); }
.prose h2 { font-size: 1.5rem; margin-top: 2.2em; padding-top: 0.4em; border-top: 1px solid var(--ink); }
.prose h3 { margin-top: 1.6em; }
.prose ul, .prose ol { padding-left: 1.25em; margin: 0 0 1em; }
.prose li { margin: 0.2em 0; }
.prose li > ul { margin: 0.2em 0 0; }
.prose blockquote {
  margin: 1.5em 0;
  padding-left: 1em;
  border-left: 3px solid var(--accent);
  font-style: italic;
}
.prose hr { border: 0; border-top: 1px solid var(--rule); margin: 2em 0; }
.prose table { border-collapse: collapse; width: 100%; font-size: 0.95rem; }
.prose th, .prose td { text-align: left; padding: 6px 8px 6px 0; border-bottom: 1px solid var(--rule); }
.prose .summary-block { margin: 0.4em 0; }
.prose .tight-list { margin-top: 0; }
.prose h2[id^="day-"] + p { font-family: var(--sans); font-size: 0.875rem; color: var(--muted); }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; scroll-behavior: auto !important; }
}
```

- [ ] **Step 5: Write the head partials**

`layouts/partials/head/theme-init.html`:

```html
<script>
  (function () {
    var root = document.documentElement;
    root.classList.add("js");
    var theme = null;
    try { theme = localStorage.getItem("theme-preference"); } catch (e) {}
    if (theme !== "night" && theme !== "day") {
      theme = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "night" : "day";
    }
    root.setAttribute("data-theme", theme);
  })();
</script>
```

`layouts/partials/head/css.html`:

```html
{{- $files := slice
  "css/tokens.css"
  "css/fonts.css"
  "css/base.css"
-}}
{{- $resources := slice -}}
{{- range $files -}}
  {{- $resources = $resources | append (resources.Get .) -}}
{{- end -}}
{{- $css := $resources | resources.Concat "css/site.css" | minify | fingerprint -}}
<link rel="preload" href="/fonts/newsreader-latin-opsz-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/instrument-sans-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{{ $css.RelPermalink }}" integrity="{{ $css.Data.Integrity }}">
```

- [ ] **Step 6: Write the JS entry and theme module**

`assets/js/theme.js`:

```js
const root = document.documentElement;
const KEY = "theme-preference";

function isNight() {
  return root.getAttribute("data-theme") === "night";
}

function render() {
  document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
    btn.setAttribute("aria-pressed", String(isNight()));
  });
}

document.querySelectorAll("[data-theme-toggle]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const next = isNight() ? "day" : "night";
    root.setAttribute("data-theme", next);
    try { localStorage.setItem(KEY, next); } catch (e) { /* storage blocked: theme still applies for this page */ }
    render();
  });
});

render();
```

`assets/js/site.js`:

```js
import "./theme.js";
```

- [ ] **Step 7: Wire the partials into `baseof.html`**

Replace `layouts/_default/baseof.html` with:

```html
<!doctype html>
<html lang="{{ site.LanguageCode | default "en-us" }}" data-theme="day">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    {{ partial "head/theme-init.html" . }}
    {{ partial "seo.html" . }}
    <link rel="icon" type="image/x-icon" href="/favicon.ico">
    <link rel="icon" type="image/png" href="/favicon.png">
    {{ partial "head/css.html" . }}
  </head>
  <body>
    {{ partial "header.html" . }}
    <main class="shell site-main" id="content">
      {{ block "main" . }}{{ end }}
    </main>
    {{ partial "footer.html" . }}
    {{ $js := resources.Get "js/site.js" | js.Build (dict "minify" true "target" "es2018") | fingerprint }}
    <script src="{{ $js.RelPermalink }}" integrity="{{ $js.Data.Integrity }}" defer></script>
  </body>
</html>
```

(`header.html` is replaced by the sidebar in Task 4. Its old theme toggle markup keeps working with `theme.js` because it uses `data-theme-toggle`.)

- [ ] **Step 8: Update the theme-color meta**

In `layouts/partials/seo.html`, replace:

```html
<meta name="theme-color" content="#f7f3ec">
```

with:

```html
<meta name="theme-color" content="#1d3b32" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0e2a22" media="(prefers-color-scheme: dark)">
```

- [ ] **Step 9: Delete the old stylesheet**

Run: `git rm static/css/site.css`

- [ ] **Step 10: Run the tests**

Run: `python3 -m unittest discover -s tests -t . -v`
Expected: all tests PASS.

- [ ] **Step 11: Commit**

```bash
git add static/fonts assets/css assets/js layouts/partials/head layouts/_default/baseof.html layouts/partials/seo.html tests/test_assets.py
git commit -m "Add design tokens, self-hosted fonts and asset pipeline"
```

---

### Task 4: Sidebar shell, mobile menu and footer

**Files:**
- Create: `layouts/partials/sidebar.html`
- Create: `assets/css/layout.css`
- Create: `assets/js/menu.js`
- Create: `tests/test_shell.py`
- Modify: `layouts/_default/baseof.html`
- Modify: `layouts/partials/footer.html`
- Modify: `layouts/partials/head/css.html` (add `css/layout.css`)
- Modify: `assets/js/site.js` (import `menu.js`)
- Delete: `layouts/partials/header.html`

**Interfaces:**
- Consumes: tokens, `.label`, `.skip-link`, the `html.js` class, `theme.js` (`[data-theme-toggle]`).
- Produces: `.site` grid with children `header.sidebar` and `div.main-col`. Inside `.main-col` are `main#content.main` and `footer.site-footer`. The menu panel is `#site-menu` with `.is-open`, toggled by `button.menu-toggle[aria-expanded]`. Nav links carry `.is-active`, and `aria-current="page"` on the exact page.

- [ ] **Step 1: Write the failing shell test**

`tests/test_shell.py`:

```python
import re
import unittest

from tests import site


def body(path):
    return site.read(path).split("<body>", 1)[1]


class ShellTest(unittest.TestCase):
    def test_skip_link_is_first_focusable_element(self):
        html = body("/")
        first_link = re.search(r"<a [^>]*>", html).group(0)
        self.assertIn("skip-link", first_link)
        self.assertIn('href="#content"', first_link)
        self.assertRegex(site.read("/"), r'<main[^>]*id="?content"?')

    def test_sidebar_has_main_nav_in_order(self):
        html = site.read("/")
        nav = re.search(r'<nav[^>]*aria-label="?Main"?[^>]*>(.*?)</nav>', html, re.S).group(1)
        labels = re.findall(r">([^<]+)</a>", nav)
        self.assertEqual([l.strip() for l in labels], ["Home", "Watchlist", "Trips", "Notes", "About"])

    def test_active_section_is_marked(self):
        html = site.read("/notes/it-project-paradox/")
        nav = re.search(r'<nav[^>]*aria-label="?Main"?[^>]*>(.*?)</nav>', html, re.S).group(1)
        notes_link = re.search(r"<a [^>]*>\s*Notes\s*</a>", nav).group(0)
        self.assertIn("is-active", notes_link)
        home = site.read("/")
        home_nav = re.search(r'<nav[^>]*aria-label="?Main"?[^>]*>(.*?)</nav>', home, re.S).group(1)
        self.assertRegex(re.search(r"<a [^>]*>\s*Home\s*</a>", home_nav).group(0), r'aria-current="?page"?')

    def test_watchlist_years_are_listed_newest_first(self):
        html = site.read("/")
        years = re.findall(r'href="?/watchlist/(20\d\d)/"?', html.split("sidebar-years", 1)[1].split("</ul>", 1)[0])
        self.assertEqual(years, ["2026", "2025", "2024", "2023", "2022", "2021", "2020", "2019"])

    def test_theme_toggle_and_menu_button(self):
        html = site.read("/")
        self.assertRegex(html, r'<button[^>]*data-theme-toggle[^>]*aria-pressed="?false"?')
        self.assertRegex(html, r'<button[^>]*class="?menu-toggle"?[^>]*aria-expanded="?false"?[^>]*aria-controls="?site-menu"?')
        self.assertRegex(html, r'id="?site-menu"?')

    def test_footer_links_resume_site(self):
        self.assertIn("https://bobby.dioriza.com", site.read("/").split("site-footer", 1)[1])

    def test_old_header_is_gone(self):
        self.assertNotIn("site-header", site.read("/"))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run it to verify it fails**

Run: `python3 -m unittest tests.test_shell -v`
Expected: FAIL (no skip link, no `aria-label="Main"` nav).

- [ ] **Step 3: Write the sidebar partial**

`layouts/partials/sidebar.html`:

```html
{{- $years := where site.RegularPages "Section" "watchlist" -}}
<header class="sidebar">
  <div class="sidebar-top">
    <a class="brand" href="/">{{ replace site.Title " " "<br>" | safeHTML }}</a>
    <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="site-menu">Menu</button>
  </div>
  <div class="sidebar-menu" id="site-menu">
    <p class="tagline">{{ site.Params.intro }}</p>
    <nav class="sidebar-nav" aria-label="Main">
      {{- range site.Menus.main }}
        {{- $exact := $.IsMenuCurrent "main" . -}}
        {{- $within := $.HasMenuCurrent "main" . -}}
        <a href="{{ .URL }}" class="{{ if or $exact $within }}is-active{{ end }}"{{ if $exact }} aria-current="page"{{ end }}>{{ .Name }}</a>
      {{- end }}
    </nav>
    {{- with $years }}
    <div class="sidebar-years">
      <p class="sidebar-label">Watchlist years</p>
      <ul>
        {{- range sort . "Params.year" "desc" }}
        <li><a href="{{ .RelPermalink }}">{{ .Params.year }}</a></li>
        {{- end }}
      </ul>
    </div>
    {{- end }}
    <button class="theme-toggle" type="button" data-theme-toggle aria-pressed="false">
      <span class="theme-toggle-icon" aria-hidden="true"></span>
      <span>Night mode</span>
    </button>
  </div>
</header>
```

- [ ] **Step 4: Write the footer**

Replace `layouts/partials/footer.html` with:

```html
<footer class="site-footer">
  <p>A more professional side of me lives at <a href="https://bobby.dioriza.com">bobby.dioriza.com</a>.</p>
</footer>
```

- [ ] **Step 5: Update `baseof.html` to the new shell**

In `layouts/_default/baseof.html`, replace the block from `{{ partial "header.html" . }}` through `{{ partial "footer.html" . }}` with:

```html
    <a class="skip-link" href="#content">Skip to content</a>
    <div class="site">
      {{ partial "sidebar.html" . }}
      <div class="main-col">
        <main class="main" id="content" tabindex="-1">
          {{ block "main" . }}{{ end }}
        </main>
        {{ partial "footer.html" . }}
      </div>
    </div>
```

Then delete the old header: `git rm layouts/partials/header.html`

- [ ] **Step 6: Write the layout CSS**

`assets/css/layout.css`:

```css
.site {
  display: grid;
  grid-template-columns: var(--sidebar-w) minmax(0, 1fr);
  min-height: 100vh;
}

.sidebar {
  background: var(--side);
  color: var(--side-ink);
  font-family: var(--sans);
  position: sticky;
  top: 0;
  height: 100vh;
  overflow-y: auto;
  padding: 28px 20px 24px;
}

.sidebar a { color: var(--side-ink); text-decoration: none; }
.sidebar a:hover { color: var(--side-accent); }
.sidebar :focus-visible { outline-color: var(--side-accent); }

.brand {
  display: block;
  font-family: var(--serif);
  font-size: 1.6rem;
  line-height: 1.05;
}

.menu-toggle { display: none; }

.tagline { font-size: 0.8125rem; line-height: 1.45; color: var(--side-muted); margin: 10px 0 24px; }

.sidebar-nav a {
  display: block;
  font-size: 0.875rem;
  padding: 8px 0;
  border-top: 1px solid rgba(233, 227, 211, 0.22);
}
.sidebar-nav a.is-active { color: var(--side-accent); }
.sidebar-nav a.is-active::before { content: "→ "; }

.sidebar-label { font-size: 0.75rem; color: var(--side-muted); margin: 24px 0 6px; }
.sidebar-years ul { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 4px 10px; }
.sidebar-years a { font-size: 0.8125rem; font-variant-numeric: tabular-nums; text-decoration: underline; text-decoration-color: rgba(233, 227, 211, 0.35); text-underline-offset: 3px; }

.theme-toggle {
  margin-top: 24px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: none;
  color: var(--side-ink);
  border: 1px solid rgba(233, 227, 211, 0.45);
  border-radius: 2px;
  padding: 6px 10px;
  font: 500 0.75rem var(--sans);
  cursor: pointer;
}
.theme-toggle:hover { border-color: var(--side-accent); color: var(--side-accent); }
.theme-toggle[aria-pressed="true"] { background: rgba(233, 227, 211, 0.12); }
.theme-toggle-icon { width: 12px; height: 12px; border-radius: 50%; border: 1.5px solid currentColor; }
.theme-toggle[aria-pressed="true"] .theme-toggle-icon { background: currentColor; }

.main-col { min-width: 0; padding: 48px clamp(16px, 5vw, 64px) 0; display: flex; flex-direction: column; }
.main { max-width: 760px; width: 100%; flex: 1; }
.main:focus { outline: none; }

.site-footer {
  max-width: 760px;
  margin-top: 64px;
  padding: 16px 0 32px;
  border-top: 1px solid var(--rule);
  font-family: var(--sans);
  font-size: 0.8125rem;
  color: var(--muted);
}

@media (max-width: 899px) {
  .site { grid-template-columns: 1fr; }
  .sidebar { height: auto; position: sticky; z-index: 10; padding: 12px 16px; overflow: visible; }
  .sidebar-top { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
  .brand { font-size: 1.25rem; }
  .brand br { display: none; }
  .menu-toggle {
    display: inline-block;
    background: none;
    color: var(--side-ink);
    border: 1px solid rgba(233, 227, 211, 0.45);
    border-radius: 2px;
    padding: 6px 12px;
    font: 500 0.8125rem var(--sans);
    cursor: pointer;
  }
  .js .sidebar-menu { display: none; padding: 8px 0 16px; }
  .js .sidebar-menu.is-open { display: block; }
  .main-col { padding: 28px 16px 0; }
}

@media print {
  .sidebar, .skip-link, .site-footer { display: none; }
  .site { display: block; }
}
```

- [ ] **Step 7: Write the menu module**

`assets/js/menu.js`:

```js
const button = document.querySelector(".menu-toggle");
const menu = document.getElementById("site-menu");

if (button && menu) {
  const setOpen = (open) => {
    button.setAttribute("aria-expanded", String(open));
    menu.classList.toggle("is-open", open);
  };

  button.addEventListener("click", () => {
    setOpen(button.getAttribute("aria-expanded") !== "true");
  });

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && button.getAttribute("aria-expanded") === "true") {
      setOpen(false);
      button.focus();
    }
  });
}
```

Replace `assets/js/site.js` with:

```js
import "./theme.js";
import "./menu.js";
```

- [ ] **Step 8: Add the layout CSS to the bundle**

In `layouts/partials/head/css.html`, replace the `$files` slice with:

```html
{{- $files := slice
  "css/tokens.css"
  "css/fonts.css"
  "css/base.css"
  "css/layout.css"
-}}
```

- [ ] **Step 9: Run the tests**

Run: `python3 -m unittest discover -s tests -t . -v`
Expected: all tests PASS.

- [ ] **Step 10: Commit**

```bash
git add layouts/partials/sidebar.html layouts/partials/footer.html layouts/_default/baseof.html layouts/partials/head/css.html assets/css/layout.css assets/js/menu.js assets/js/site.js tests/test_shell.py
git commit -m "Add sidebar shell with mobile menu, skip link and footer"
```

(`layouts/partials/header.html` was already staged as deleted by `git rm` in Step 5.)

---

### Task 5: Article, archive and taxonomy templates

**Files:**
- Create: `layouts/partials/archive.html`
- Create: `assets/css/components/article.css`
- Create: `assets/css/components/archive.css`
- Create: `tests/test_templates.py`
- Modify: `layouts/_default/single.html` (generic article only; the watchlist branch moves out in Task 6)
- Modify: `layouts/_default/list.html`
- Modify: `layouts/_default/taxonomy.html`
- Modify: `layouts/_default/terms.html`
- Modify: `layouts/index.html`
- Modify: `layouts/pages/page.html`
- Modify: `layouts/partials/pagination.html`
- Modify: `layouts/partials/head/css.html`

**Interfaces:**
- Consumes: `.label`, `.meta`, `.prose`, layout shell.
- Produces: partial `archive.html`, called with `(dict "pages" <Pages> "dateFormat" "2 Jan")`. It renders `section.archive-year > h2.archive-year-label + ol.archive-list > li.archive-row` with `a.archive-title`, `p.archive-summary`, and `time.archive-date[datetime]`. Also produces the article markup `article.article > header.article-head (p.label, h1, p.meta > time) + div.prose`, and the section intro `header.section-intro (p.label, h1, div.section-copy)`.

- [ ] **Step 1: Write the failing template test**

`tests/test_templates.py`:

```python
import re
import unittest

from tests import site


class ArticleTemplateTest(unittest.TestCase):
    def test_note_uses_article_template(self):
        html = site.read("/notes/it-project-paradox/")
        self.assertRegex(html, r'<article class="?article"?')
        self.assertRegex(html, r'<p class="?label"?>Notes</p>')
        self.assertRegex(html, r'<time datetime="?2020-03-23"?>23 March 2020</time>')
        self.assertRegex(html, r'<div class="?prose"?>')

    def test_trip_article_shows_country(self):
        html = site.read("/trips/tokyo-2023/")
        self.assertRegex(html, r'<p class="?label"?>Trips</p>')
        self.assertIn("Japan", re.search(r'<header class="?article-head"?>(.*?)</header>', html, re.S).group(1))

    def test_standalone_page_has_no_date(self):
        html = site.read("/about/")
        head = re.search(r'<header class="?article-head"?>(.*?)</header>', html, re.S).group(1)
        self.assertNotIn("<time", head)
        self.assertIn("About", head)


class ArchiveTemplateTest(unittest.TestCase):
    def test_notes_index_is_grouped_by_year(self):
        html = site.read("/notes/")
        years = re.findall(r'<h2 class="?archive-year-label"?[^>]*>(\d{4})</h2>', html)
        self.assertEqual(years, ["2020", "2018"])
        self.assertEqual(len(re.findall(r'class="?archive-row"?', html)), 3)

    def test_trips_index_lists_all_six_trips(self):
        html = site.read("/trips/")
        self.assertEqual(len(re.findall(r'class="?archive-row"?', html)), 6)

    def test_home_lists_recent_posts_without_pages(self):
        html = site.read("/")
        self.assertIn('href="/watchlist/2026/"', html)
        self.assertNotIn('class="archive-title" href="/about/"', html)

    def test_year_taxonomy_term_page(self):
        html = site.read("/years/2026/")
        self.assertRegex(html, r'class="?archive-row"?')

    def test_terms_page_lists_counts(self):
        html = site.read("/destinations/")
        self.assertRegex(html, r'class="?archive-row"?')


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run it to verify it fails**

Run: `python3 -m unittest tests.test_templates -v`
Expected: FAIL (old templates use `eyebrow`/`post-item`, not `label`/`archive-row`).

- [ ] **Step 3: Write the archive partial**

`layouts/partials/archive.html`:

```html
{{- $pages := .pages -}}
{{- $fmt := .dateFormat | default "2 Jan" -}}
{{- range $pages.GroupByDate "2006" }}
<section class="archive-year" aria-labelledby="archive-{{ .Key }}">
  <h2 class="archive-year-label" id="archive-{{ .Key }}">{{ .Key }}</h2>
  <ol class="archive-list">
    {{- range .Pages }}
    <li class="archive-row">
      <a class="archive-title" href="{{ .RelPermalink }}">{{ .Title }}</a>
      {{- with .Params.summary }}
      <p class="archive-summary">{{ . }}</p>
      {{- end }}
      <time class="archive-date" datetime="{{ .Date.Format "2006-01-02" }}">{{ .Date.Format $fmt }}</time>
    </li>
    {{- end }}
  </ol>
</section>
{{- end }}
```

- [ ] **Step 4: Write the page templates**

Replace `layouts/_default/single.html` with the generic article only. The watchlist branch is re-added as its own template in Task 6, so between this commit and Task 6 the yearly review pages render their raw content inside the article template. The `test_watchlist_*` tests in Task 6 cover their final form.

```html
{{ define "main" }}
  <article class="article">
    <header class="article-head">
      <p class="label">{{ .CurrentSection.Title }}</p>
      <h1>{{ .Title }}</h1>
      <p class="meta">
        <time datetime="{{ .Date.Format "2006-01-02" }}">{{ .Date.Format "2 January 2006" }}</time>
        {{- with .Params.country }} · {{ . }}{{ end }}
      </p>
    </header>
    <div class="prose">
      {{ .Content }}
    </div>
  </article>
{{ end }}
```

Replace `layouts/pages/page.html` with:

```html
{{ define "main" }}
  <article class="article">
    <header class="article-head">
      <h1>{{ .Title }}</h1>
    </header>
    <div class="prose">
      {{ .Content }}
    </div>
  </article>
{{ end }}
```

Replace `layouts/_default/list.html` with:

```html
{{ define "main" }}
  <header class="section-intro">
    <p class="label">Archive</p>
    <h1>{{ .Title }}</h1>
    {{ with .Content }}<div class="section-copy">{{ . }}</div>{{ end }}
  </header>
  {{ partial "archive.html" (dict "pages" .RegularPages.ByDate.Reverse) }}
{{ end }}
```

Replace `layouts/index.html` with the interim home. Phase 4 replaces it.

```html
{{ define "main" }}
  <header class="section-intro">
    <p class="label">Latest</p>
    <h1>{{ site.Params.intro }}</h1>
  </header>
  {{ $recent := where site.RegularPages "Type" "in" (slice "watchlist" "trips" "notes") }}
  {{ partial "archive.html" (dict "pages" (first 12 $recent.ByDate.Reverse)) }}
{{ end }}
```

Replace `layouts/_default/taxonomy.html` with:

```html
{{ define "main" }}
  <header class="section-intro">
    <p class="label">{{ .Data.Plural | humanize }}</p>
    <h1>{{ .Title }}</h1>
  </header>
  {{ $paginator := .Paginate .Pages.ByDate.Reverse }}
  {{ partial "archive.html" (dict "pages" $paginator.Pages) }}
  {{ partial "pagination.html" . }}
{{ end }}
```

Replace `layouts/_default/terms.html` with:

```html
{{ define "main" }}
  <header class="section-intro">
    <p class="label">Archive</p>
    <h1>{{ .Title }}</h1>
  </header>
  <ol class="archive-list">
    {{ range .Data.Terms.Alphabetical }}
    <li class="archive-row">
      <a class="archive-title" href="{{ .Page.RelPermalink }}">{{ .Page.Title }}</a>
      <span class="archive-date">{{ .Count }} {{ cond (eq .Count 1) "post" "posts" }}</span>
    </li>
    {{ end }}
  </ol>
{{ end }}
```

Replace `layouts/partials/pagination.html` with:

```html
{{ with .Paginator }}
  {{ if gt .TotalPages 1 }}
    <nav class="pagination" aria-label="Pagination">
      {{ if .HasPrev }}<a href="{{ .Prev.URL }}">← Newer</a>{{ else }}<span aria-hidden="true"></span>{{ end }}
      <span class="meta">Page {{ .PageNumber }} of {{ .TotalPages }}</span>
      {{ if .HasNext }}<a href="{{ .Next.URL }}">Older →</a>{{ else }}<span aria-hidden="true"></span>{{ end }}
    </nav>
  {{ end }}
{{ end }}
```

- [ ] **Step 5: Write the component CSS**

`assets/css/components/article.css`:

```css
.article-head { margin-bottom: 2rem; }
.article-head h1 { margin-bottom: 0.4rem; }
.article-head .meta { margin: 0; }
.article .prose > p:first-child { font-size: 1.25rem; line-height: 1.55; }
```

`assets/css/components/archive.css`:

```css
.section-intro { margin-bottom: 2rem; }
.section-intro h1 { max-width: 22ch; }
.section-copy { color: var(--muted); max-width: var(--measure); }
.section-copy p:last-child { margin-bottom: 0; }

.archive-year {
  display: grid;
  grid-template-columns: 4.5rem minmax(0, 1fr);
  border-top: 1px solid var(--ink);
}
.archive-year-label {
  font-size: 1.25rem;
  padding-top: 10px;
  margin: 0;
  font-variant-numeric: tabular-nums;
}

.archive-list { list-style: none; margin: 0; padding: 0; }
.archive-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  column-gap: 16px;
  padding: 10px 0;
  border-bottom: 1px solid var(--rule);
}
.archive-title { font-size: 1.125rem; text-decoration: none; }
.archive-title:hover { text-decoration: underline; text-decoration-color: var(--accent); }
.archive-summary { grid-column: 1; margin: 2px 0 0; font-size: 0.95rem; color: var(--muted); }
.archive-date {
  grid-column: 2;
  grid-row: 1;
  font-family: var(--sans);
  font-size: 0.75rem;
  color: var(--muted);
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
  align-self: baseline;
}
ol.archive-list:not(.archive-year ol) { border-top: 1px solid var(--ink); }

.pagination {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-top: 2rem;
  font-family: var(--sans);
  font-size: 0.875rem;
}

@media (max-width: 599px) {
  .archive-year { grid-template-columns: 1fr; }
  .archive-year-label { padding: 10px 0 0; }
}
```

- [ ] **Step 6: Add the component CSS to the bundle**

In `layouts/partials/head/css.html`, replace the `$files` slice with:

```html
{{- $files := slice
  "css/tokens.css"
  "css/fonts.css"
  "css/base.css"
  "css/layout.css"
  "css/components/article.css"
  "css/components/archive.css"
-}}
```

- [ ] **Step 7: Run the tests**

Run: `python3 -m unittest discover -s tests -t . -v`
Expected: all tests PASS.

- [ ] **Step 8: Commit**

```bash
git add layouts assets/css/components tests/test_templates.py
git commit -m "Add article, archive and taxonomy templates in the new style"
```

---

### Task 6: Legacy watchlist year pages in the new shell

**Files:**
- Create: `layouts/watchlist/single.html`
- Create: `assets/js/legacy-watch.js`
- Create: `assets/css/components/watch-legacy.css`
- Modify: `layouts/partials/head/css.html`
- Modify: `tests/test_templates.py` (add `WatchlistLegacyTest`)

**Interfaces:**
- Consumes: the review markup in `content/watchlist/*.md` (`<p><a…><strong>Title</strong></a><br />My Rating: N<br />Where</p>` entries, an `<hr />` separating movies from series, and `<article class="watch-entry watch-entry-featured">` blocks).
- Produces: the same rendered structure as today (`.review-section`, `.watch-entry`, `.watch-rating`, `.watch-source`, `.watch-review`), plus a separate script `js/legacy-watch.min.<hash>.js` loaded only on watchlist year pages. Phase 2 deletes all three files.

- [ ] **Step 1: Add the failing tests**

Append to `tests/test_templates.py`, above the `if __name__` block:

```python
class WatchlistLegacyTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/watchlist/2026/")

    def test_entries_render_as_cards(self):
        self.assertEqual(len(re.findall(r'class="?watch-entry[ "]', self.html)), 28)

    def test_movies_and_series_sections(self):
        heads = re.findall(r"<h2[^>]*>(Movies|Series)</h2>", self.html)
        self.assertEqual(heads, ["Movies", "Series"])

    def test_featured_reviews_keep_their_text(self):
        self.assertIn("best anime of all time", self.html)
        self.assertEqual(len(re.findall(r'class="?watch-entry watch-entry-featured"?', self.html)), 4)

    def test_legacy_script_only_on_watchlist_pages(self):
        self.assertRegex(self.html, r'/js/legacy-watch\.min\.[0-9a-f]+\.js')
        self.assertNotRegex(site.read("/notes/it-project-paradox/"), r"legacy-watch")
```

- [ ] **Step 2: Run them to verify they fail**

Run: `python3 -m unittest tests.test_templates.WatchlistLegacyTest -v`
Expected: FAIL in `test_entries_render_as_cards` (0 found: the generic article template prints the raw `<p>` entries).

- [ ] **Step 3: Write the legacy watchlist template**

`layouts/watchlist/single.html`:

```html
{{ define "main" }}
  <article class="article article-watchlist">
    <header class="article-head">
      <p class="label">Watchlist · {{ .Params.year }}</p>
      <h1>{{ .Title }}</h1>
      {{ with .Params.summary }}<p class="section-copy">{{ . }}</p>{{ end }}
    </header>

    {{ $entry := `<article class="watch-entry"><div class="watch-entry-main"><h3 class="watch-title">$1</h3><div class="watch-meta"><span class="watch-rating">$2</span><span class="watch-source">$3</span></div></div></article>` }}
    {{ $pattern := `(?s)<p>\s*((?:<a[^>]*>.*?</a>|<strong>.*?</strong>))\s*<br ?/?>\s*My Rating:\s*([0-9.]+)\s*<br ?/?>\s*([^<]+)\s*</p>` }}
    {{ $parts := split .RawContent "<hr />" }}

    {{ if ge (len $parts) 2 }}
      {{ $movies := index $parts 0 | replaceRE `(?s)<!--.*?-->` "" | replaceRE $pattern $entry | replaceRE `(?s)<p>\s*</p>` "" }}
      {{ $series := delimit (after 1 $parts) "" | replaceRE `(?s)<!--.*?-->` "" | replaceRE $pattern $entry | replaceRE `(?s)<p>\s*</p>` "" }}
      <div class="review-sections">
        <section class="review-section" aria-labelledby="movies-heading">
          <div class="review-section-head">
            <p class="label">Part one</p>
            <h2 id="movies-heading">Movies</h2>
          </div>
          <div class="review-grid">{{ $movies | safeHTML }}</div>
        </section>
        <section class="review-section" aria-labelledby="series-heading">
          <div class="review-section-head">
            <p class="label">Part two</p>
            <h2 id="series-heading">Series</h2>
          </div>
          <div class="review-grid">{{ $series | safeHTML }}</div>
        </section>
      </div>
    {{ else }}
      <div class="prose">{{ .Content }}</div>
    {{ end }}
  </article>

  {{ $js := resources.Get "js/legacy-watch.js" | js.Build (dict "minify" true "target" "es2018") | fingerprint }}
  <script src="{{ $js.RelPermalink }}" integrity="{{ $js.Data.Integrity }}" defer></script>
{{ end }}
```

Two small changes from the old template: the rating span no longer has the `&#9733;` star (the number stands alone, styled as a chip), and the section headings have ids. The test regex `<h2[^>]*>` already allows the ids.

In the four featured `<article class="watch-entry watch-entry-featured">` blocks in the content files, the rating text is `&#9733; N`. The JS in Step 4 strips non-numeric characters, so these keep working without editing content.

- [ ] **Step 4: Move the inline script into a module**

`assets/js/legacy-watch.js`:

```js
function ratingOf(entry) {
  const el = entry.querySelector(".watch-rating");
  const m = el ? el.textContent.match(/([0-9.]+)/) : null;
  return m ? parseFloat(m[1]) : -Infinity;
}

document.querySelectorAll(".watch-rating").forEach((el) => {
  const m = el.textContent.match(/([0-9.]+)/);
  if (m) el.textContent = m[1];
});

document.querySelectorAll(".review-section").forEach((section) => {
  const grid = section.querySelector(".review-grid");
  const entries = grid ? Array.from(grid.querySelectorAll(".watch-entry")) : [];
  const ratings = entries.map(ratingOf).filter((r) => r > -Infinity);
  if (!ratings.length) return;

  const stats = document.createElement("div");
  stats.className = "review-section-stats";
  const addStat = (value, label) => {
    const item = document.createElement("span");
    item.className = "review-stat";
    const val = document.createElement("span");
    val.className = "review-stat-value";
    val.textContent = value;
    item.append(val, ` ${label}`);
    stats.append(item);
  };
  addStat(ratings.length, ratings.length === 1 ? "title" : "titles");
  if (ratings.length > 1) {
    addStat((ratings.reduce((a, b) => a + b, 0) / ratings.length).toFixed(1), "avg");
    addStat(Math.max(...ratings), "highest");

    const original = entries.slice();
    const byRating = entries.slice().sort((a, b) => ratingOf(b) - ratingOf(a));
    const sort = document.createElement("div");
    sort.className = "review-sort";
    sort.setAttribute("role", "group");
    sort.setAttribute("aria-label", "Sort entries");
    let current = "recent";
    const makeBtn = (mode, label) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "review-sort-btn";
      btn.textContent = label;
      btn.setAttribute("aria-pressed", String(mode === current));
      btn.addEventListener("click", () => {
        if (current === mode) return;
        current = mode;
        (mode === "rating" ? byRating : original).forEach((e) => grid.appendChild(e));
        sort.querySelectorAll(".review-sort-btn").forEach((b) => b.setAttribute("aria-pressed", String(b === btn)));
      });
      return btn;
    };
    sort.append(makeBtn("recent", "Recent"), makeBtn("rating", "Rating"));
    stats.append(sort);
  }

  const head = section.querySelector(".review-section-head");
  head.after(stats);
});

document.querySelectorAll(".watch-entry-featured").forEach((entry, i) => {
  const meta = entry.querySelector(".watch-meta");
  const review = entry.querySelector(".watch-review");
  if (!meta || !review) return;
  review.id = review.id || `review-${i + 1}`;
  review.hidden = true;
  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.className = "watch-toggle";
  toggle.setAttribute("aria-expanded", "false");
  toggle.setAttribute("aria-controls", review.id);
  toggle.textContent = "Read review";
  meta.append(toggle);
  toggle.addEventListener("click", () => {
    const open = toggle.getAttribute("aria-expanded") !== "true";
    toggle.setAttribute("aria-expanded", String(open));
    toggle.textContent = open ? "Hide review" : "Read review";
    review.hidden = !open;
    entry.classList.toggle("is-open", open);
  });
});
```

The old `max-height` animation is replaced with the `hidden` attribute, which is accessible and needs no reduced-motion handling. Without JS, reviews stay visible.

- [ ] **Step 5: Write the legacy watchlist CSS**

`assets/css/components/watch-legacy.css`:

```css
.review-section { margin-top: 2.5rem; }
.review-section-head { border-bottom: 1px solid var(--ink); padding-bottom: 6px; }
.review-section-head h2 { margin: 0; }

.review-section-stats {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 20px;
  padding: 10px 0;
  font-family: var(--sans);
  font-size: 0.8125rem;
  color: var(--muted);
}
.review-stat-value { color: var(--ink); font-size: 1.125rem; font-variant-numeric: tabular-nums; }

.review-sort { margin-left: auto; display: inline-flex; border: 1px solid var(--ink); border-radius: 2px; }
.review-sort-btn {
  background: none;
  border: 0;
  color: var(--ink);
  font: 500 0.75rem var(--sans);
  padding: 5px 12px;
  cursor: pointer;
}
.review-sort-btn[aria-pressed="true"] { background: var(--ink); color: var(--paper); }
.review-sort-btn:focus-visible { outline-offset: -4px; }

.review-grid { border-top: 1px solid var(--rule); }
.watch-entry { border-bottom: 1px solid var(--rule); padding: 10px 0; }
.watch-entry-main {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 4px 16px;
  align-items: baseline;
}
.watch-title { font-size: 1.125rem; margin: 0; }
.watch-title a { text-decoration: none; }
.watch-title a:hover { text-decoration: underline; text-decoration-color: var(--accent); }
.watch-title strong { font-weight: 400; }
.watch-meta { display: contents; }
.watch-source { grid-column: 1; grid-row: 2; font-family: var(--sans); font-size: 0.8125rem; color: var(--muted); }
.watch-rating {
  grid-column: 2;
  grid-row: 1 / span 2;
  align-self: center;
  font-family: var(--sans);
  font-weight: 600;
  font-size: 1rem;
  font-variant-numeric: tabular-nums;
  min-width: 2.5ch;
  text-align: right;
}
.watch-toggle {
  grid-column: 1;
  justify-self: start;
  background: none;
  border: 0;
  padding: 2px 0;
  color: var(--accent);
  font: 500 0.8125rem var(--sans);
  text-decoration: underline;
  text-underline-offset: 3px;
  cursor: pointer;
}
.watch-review { margin: 10px 0 4px; padding-left: 14px; border-left: 3px solid var(--accent); max-width: var(--measure); }
.watch-review p { margin: 0 0 0.8em; }
.watch-entry-featured.is-open { background: color-mix(in srgb, var(--paper) 92%, var(--ink)); }
```

- [ ] **Step 6: Add it to the bundle**

In `layouts/partials/head/css.html`, replace the `$files` slice with:

```html
{{- $files := slice
  "css/tokens.css"
  "css/fonts.css"
  "css/base.css"
  "css/layout.css"
  "css/components/article.css"
  "css/components/archive.css"
  "css/components/watch-legacy.css"
-}}
```

- [ ] **Step 7: Run the tests**

Run: `python3 -m unittest discover -s tests -t . -v`
Expected: all tests PASS.

- [ ] **Step 8: Commit**

```bash
git add layouts/watchlist/single.html assets/js/legacy-watch.js assets/css/components/watch-legacy.css layouts/partials/head/css.html tests/test_templates.py
git commit -m "Render yearly watchlist pages in the new shell"
```

---

### Task 7: Visual, keyboard and responsive verification

**Files:**
- Create: `.claude/launch.json`
- Modify: only files the checks below show to be broken (each fix with its own test where the problem is visible in HTML)

**Interfaces:**
- Consumes: everything above.

- [ ] **Step 1: Add the dev server config**

`.claude/launch.json`:

```json
{
  "version": "0.0.1",
  "configurations": [
    {
      "name": "blog",
      "runtimeExecutable": "tools/hugo/hugo",
      "runtimeArgs": ["server", "--buildDrafts", "--disableFastRender", "--port", "1313"],
      "port": 1313
    }
  ]
}
```

- [ ] **Step 2: Start the server and check these pages**

Start the `blog` preview. For each of `/`, `/watchlist/2026/`, `/trips/tokyo-2023/`, `/notes/it-project-paradox/`, `/about/`, `/years/2026/`, check at widths 1280 and 375, in both day and night themes:

- Text is readable, with no overlap or clipped content. The sidebar is sticky on desktop; the top bar and Menu button appear on mobile.
- No horizontal scroll. In the browser console, `document.documentElement.scrollWidth <= window.innerWidth` must be `true`, including at width 320.
- Fonts are Newsreader and Instrument Sans: `getComputedStyle(document.querySelector('h1')).fontFamily` starts with `Newsreader`, and `document.fonts.check('16px Newsreader')` is `true`.
- Night mode toggles and persists across a reload. With `localStorage` cleared, the theme follows the emulated `prefers-color-scheme`.

- [ ] **Step 3: Keyboard-only pass**

On `/` and `/watchlist/2026/`, using only Tab, Shift+Tab, Enter, Space, and Escape:

- The first Tab shows "Skip to content", and Enter moves focus into `main`.
- Every nav link, year link, the theme toggle, the Sort buttons, and "Read review" are reachable with visible focus.
- At width 375, Menu opens with Enter, Escape closes it, and focus returns to the Menu button.

- [ ] **Step 4: Run the full suite one last time**

Run: `python3 -m unittest discover -s tests -t . -v`
Expected: all tests PASS, with no `WARN` lines in the build.

- [ ] **Step 5: Commit**

```bash
git add .claude/launch.json
git commit -m "Add dev server config for browser preview"
```

Commit any fixes from Steps 2–3 separately, each with a message naming the problem fixed.
