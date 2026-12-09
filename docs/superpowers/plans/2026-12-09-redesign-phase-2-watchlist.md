# Redesign Phase 2: Watchlist Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the watchlist off hand-written HTML. Each year's entries become structured data (`data/watchlist/<year>.yaml`) with TMDB posters stored in the repo. The new year pages and the `/watchlist/` index are rendered from that data.

**Architecture:**
- **Python scripts** (run locally, never on Vercel) handle data: a one-off migration from the current Markdown bodies, plus two TMDB tools that resolve ids and download posters into `assets/posters/`.
- **Hugo templates** read `site.Data.watchlist`, validate it with `errorf`, and render rows, fact rows and rating bars.
- **Hugo image processing** turns the posters into WebP with a JPEG fallback.
- **Progressive enhancement:** the page works fully without JavaScript. `watchlist.js` adds the filter, sort and review toggle on top.

**Tech Stack:**
- Hugo extended 0.159.1: data files, `resources.Get` and `.Resize`, `errorf`, partials that `return` values.
- Python 3 standard library, plus PyYAML in a project `.venv`.
- TMDB API v3, authenticated with a Bearer token (the API Read Access Token).
- Vanilla JS module bundled through `js.Build`.

Spec: `docs/superpowers/specs/2026-12-09-blog-redesign-design.md` (sections "Watchlist", "Code structure", "Migration", "Verification").

## Decisions this plan makes (deviations from or clarifications of the spec)

1. **`summary` stays in each year page's front matter.** It does not move into the YAML. The archive lists, SEO tags and sidebar already read `.Params.summary`, and moving it would mean duplicating it. The YAML files hold only `entries`.
2. **Year content files become `content/watchlist/<year>.md`.** They keep `title`, `date`, `slug`, `year`, `years`, `categories`, `summary`, `type` and `aliases`. Only the HTML body is removed. Because the `slug` stays the same, URLs do not change.
3. **Movie vs series comes from the last `<hr />`.** Everything after the last `<hr />` in an old body is `series`, and everything before it is `movie`. 2023 and 2024 each have two `<hr />`: cinema movies, then streaming movies, then series. The legacy template wrongly showed their middle group as series. Totals and averages are unchanged, but per-kind counts for 2023 and 2024 change.
4. **Titles are migrated verbatim** (for example "Young Sheldon: Season 7"). `label` stays available for hand edits later.
5. **Poster file names use the TMDB media type:** `assets/posters/movie-<id>.jpg` and `assets/posters/tv-<id>.jpg`. This mirrors the `tmdb` value (`movie/<id>` or `tv/<id>`) with `/` replaced by `-`.
6. **Poster sizes:** row thumbnails render at 68px wide (136px source) and index strips at 120px wide (240px source).
7. **The watch-order number stays fixed to each entry.** When sorted by rating, the numbers travel with their rows rather than being renumbered.

## Expected migration results (computed from the current content; tests assert them)

| Year | Titles | Movies | Series | Avg (1 dp) | Rated ≥ 9 |
|---|---|---|---|---|---|
| 2019 | 17 | 8 | 9 | 7.5 | 2 |
| 2020 | 14 | 7 | 7 | 7.4 | 3 |
| 2021 | 17 | 8 | 9 | 7.7 | 1 |
| 2022 | 13 | 9 | 4 | 8.1 | 2 |
| 2023 | 22 | 20 | 2 | 7.5 | 3 |
| 2024 | 11 | 5 | 6 | 8.2 | 2 |
| 2025 | 31 | 20 | 11 | 7.7 | 4 |
| 2026 | 28 | 10 | 18 | 7.7 | 2 |

There are 153 entries in total and 19 of them are rated ≥ 9. Only 2026 has written reviews; it has 4.

## Global Constraints

- Hugo version: exactly `0.159.1` extended (matches Vercel `HUGO_VERSION`). Binary: `tools/hugo/hugo` (installed by `scripts/setup_hugo.sh`).
- Work happens on branch `redesign/phase-2-watchlist`. Never commit to `main`. Never push without the user.
- The build is fully offline. Nothing in the Hugo build calls TMDB, and `TMDB_TOKEN` never reaches Vercel or the repo. `.env` is git-ignored, and the token is never printed, logged or committed.
- No generic AI tropes: no purple/blue gradients, no icon card rows, no filler marketing copy, no invented numbers. Every figure shown is computed from data.
- Every text/background pair meets WCAG AA. Focus is always visible (2px `--accent` outline, 3px offset). No `outline: none` without a replacement.
- Day tokens: `--paper #efeae0`, `--ink #1d2a24`, `--muted #5b6560`, `--accent #8b3a2b`, `--rule #cfc7b6`, `--bar-track #d9d1c1`. Night tokens: `--paper #141a17`, `--ink #ece6d8`, `--muted #a9b3ad`, `--accent #e0896b`, `--rule #2e3832`, `--bar-track #2e3832`.
- Fonts: Newsreader for headings and body; Instrument Sans for labels, meta and numbers (`tabular-nums`).
- Layout: no horizontal scroll at 320px. On mobile there is a 16px gutter and a sticky top bar below 900px.
- Without JavaScript, every entry and every review is visible in watch order.
- Every URL in `tests/fixtures/old-urls.txt` still resolves.
- Tests run with `.venv/bin/python -m unittest discover -s tests -t .`.
- Commit messages end with a blank line and then `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## File Structure

| Path | Responsibility |
|---|---|
| `requirements-dev.txt` | PyYAML pin for the local scripts |
| `.env.example` | Documents `TMDB_TOKEN=` (no value) |
| `scripts/watchlist_data.py` | Shared: paths, load/dump YAML, field order, `validate_entry`, `.env` reader |
| `scripts/migrate_watchlist.py` | One-off: old Markdown bodies → `data/watchlist/<year>.yaml`; `--strip` reduces content files to front matter |
| `scripts/tmdb.py` | Minimal TMDB client (Bearer auth, JSON GET, poster download) |
| `scripts/find_tmdb.py` | Fills missing `tmdb` ids (IMDb lookup first, then title search); prints entries needing a manual check |
| `scripts/fetch_posters.py` | Downloads missing posters, fills `imdb` |
| `data/watchlist/<year>.yaml` | The watchlist data (8 files) |
| `assets/posters/*.jpg` | Downloaded w342 posters |
| `layouts/partials/watchlist/entries.html` | Validates one year's data, returns entries enriched with `n`, `year` and `url` |
| `layouts/partials/watchlist/fact-row.html` | Titles / movies / series / average / reviews |
| `layouts/partials/watchlist/rating-bar.html` | Bar plus number |
| `layouts/partials/watchlist/poster.html` | `<picture>` WebP+JPEG, or the initials fallback |
| `layouts/partials/watchlist/watch-row.html` | One list row, including the inline review |
| `layouts/watchlist/single.html` | Year page |
| `layouts/watchlist/list.html` | `/watchlist/` index |
| `assets/css/components/watchlist.css` | All watchlist styles (replaces `watch-legacy.css`) |
| `assets/js/watchlist.js` | Filter, sort, review toggle |
| `tests/test_watchlist_data.py`, `tests/test_migrate_watchlist.py`, `tests/test_tmdb_scripts.py`, `tests/test_watchlist_pages.py` | Tests |

Removed: `assets/js/legacy-watch.js`, `assets/css/components/watch-legacy.css`, `scripts/import_wordpress.py`, `scripts/rename_sections.py`, `layouts/partials/pagination.html`, and the `WatchlistLegacyTest` class in `tests/test_templates.py`.

---

### Task 1: Python toolchain and shared watchlist data module

**Files:**
- Create: `requirements-dev.txt`, `.env.example`, `scripts/watchlist_data.py`, `tests/test_watchlist_data.py`
- Modify: `.gitignore`, `tests/__init__.py`, `README.md` (Tests section)

**Interfaces:**
- Produces (`scripts/watchlist_data.py`):
  - Paths: `ROOT`, `DATA_DIR` (`data/watchlist`), `POSTER_DIR` (`assets/posters`).
  - Field lists: `FIELD_ORDER`, `REQUIRED`.
  - Functions:
    - `year_files() -> list[Path]`
    - `load(path) -> dict` (always has `entries`)
    - `dumps(data) -> str`, `dump(data, path) -> None`
    - `ordered(entry) -> dict`
    - `validate_entry(entry, year: str, number: int) -> list[str]`
    - `load_env(path=ROOT/".env") -> dict`
- Produces (tests): `tests/__init__.py` puts `scripts/` on `sys.path`, so tests can `import watchlist_data`, `import migrate_watchlist` and so on.

- [ ] **Step 1: Create the venv and the ignore rules**

```bash
cat > requirements-dev.txt <<'EOF'
PyYAML>=6.0.2,<7
EOF
cat > .env.example <<'EOF'
# TMDB API Read Access Token (themoviedb.org → Settings → API). Copy to .env and fill in.
TMDB_TOKEN=
EOF
printf '.env\n.venv/\n' >> .gitignore
python3 -m venv .venv
.venv/bin/pip install -q -r requirements-dev.txt
.venv/bin/python -c "import yaml; print(yaml.__version__)"
```

Expected: a PyYAML version of 6.0.2 or later is printed.

- [ ] **Step 2: Put `scripts/` on the test import path**

Write `tests/__init__.py`:

```python
import pathlib
import sys

_SCRIPTS = pathlib.Path(__file__).resolve().parent.parent / "scripts"
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))
```

- [ ] **Step 3: Write the failing test**

Create `tests/test_watchlist_data.py`:

```python
import pathlib
import tempfile
import unittest

import watchlist_data as wd


class DumpTest(unittest.TestCase):
    def test_field_order_and_literal_review(self):
        data = {"entries": [{
            "review": "First paragraph.\n\nSecond paragraph.\n",
            "rating": 9, "where": "Netflix", "kind": "series", "title": "Attack on Titan",
            "link": "https://example.org/aot",
        }]}
        text = wd.dumps(data)
        self.assertEqual(
            text,
            "entries:\n"
            "  - title: Attack on Titan\n"
            "    kind: series\n"
            "    rating: 9\n"
            "    where: Netflix\n"
            "    link: https://example.org/aot\n"
            "    review: |\n"
            "      First paragraph.\n"
            "\n"
            "      Second paragraph.\n",
        )

    def test_round_trip(self):
        data = {"entries": [{"title": "Na Willa", "kind": "movie", "rating": 7.5,
                             "where": "Trans Studio Mall Bandung XXI", "imdb": "tt38607663"}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "2026.yaml"
            wd.dump(data, path)
            self.assertEqual(wd.load(path), data)

    def test_load_empty_file_has_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "2030.yaml"
            path.write_text("", encoding="utf-8")
            self.assertEqual(wd.load(path), {"entries": []})


class ValidateTest(unittest.TestCase):
    def good(self, **extra):
        entry = {"title": "Na Willa", "kind": "movie", "rating": 8, "where": "XXI"}
        entry.update(extra)
        return entry

    def test_valid_entry_has_no_errors(self):
        self.assertEqual(wd.validate_entry(self.good(tmdb="movie/12", imdb="tt1"), "2026", 1), [])

    def test_missing_required_field_names_year_entry_and_field(self):
        entry = self.good()
        del entry["rating"]
        self.assertEqual(wd.validate_entry(entry, "2026", 3),
                         ["2026 entry 3 (Na Willa): missing 'rating'"])

    def test_bad_values(self):
        self.assertTrue(wd.validate_entry(self.good(kind="film"), "2026", 1))
        self.assertTrue(wd.validate_entry(self.good(rating=7.3), "2026", 1))
        self.assertTrue(wd.validate_entry(self.good(rating=11), "2026", 1))
        self.assertTrue(wd.validate_entry(self.good(rating=True), "2026", 1))
        self.assertTrue(wd.validate_entry(self.good(tmdb="1429"), "2026", 1))
        self.assertTrue(wd.validate_entry(self.good(imdb="38607663"), "2026", 1))


class EnvTest(unittest.TestCase):
    def test_reads_key_values_and_ignores_comments(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / ".env"
            path.write_text("# comment\nTMDB_TOKEN=\"abc.def\"\n\nOTHER = 1\n", encoding="utf-8")
            self.assertEqual(wd.load_env(path), {"TMDB_TOKEN": "abc.def", "OTHER": "1"})

    def test_missing_file_is_empty(self):
        self.assertEqual(wd.load_env(pathlib.Path("/nonexistent/.env")), {})


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 4: Run the test to verify it fails**

Run: `.venv/bin/python -m unittest tests.test_watchlist_data -v`
Expected: ERROR with `ModuleNotFoundError: No module named 'watchlist_data'`.

- [ ] **Step 5: Write the module**

Create `scripts/watchlist_data.py`:

```python
"""Shared helpers for data/watchlist/<year>.yaml: paths, load/dump, validation, .env."""
from __future__ import annotations

import pathlib
import re

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "watchlist"
POSTER_DIR = ROOT / "assets" / "posters"

FIELD_ORDER = ["title", "label", "kind", "rating", "where", "tmdb", "imdb", "link", "review", "quote"]
REQUIRED = ["title", "kind", "rating", "where"]
TMDB_RE = re.compile(r"^(movie|tv)/\d+$")
IMDB_RE = re.compile(r"^tt\d+$")


class _Dumper(yaml.SafeDumper):
    """Indents list items under their key and writes multi-line strings as | blocks."""

    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow, False)


def _represent_str(dumper, value):
    style = "|" if "\n" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


_Dumper.add_representer(str, _represent_str)


def ordered(entry: dict) -> dict:
    known = {key: entry[key] for key in FIELD_ORDER if key in entry}
    extra = {key: value for key, value in entry.items() if key not in FIELD_ORDER}
    return {**known, **extra}


def year_files() -> list[pathlib.Path]:
    return sorted(DATA_DIR.glob("*.yaml"))


def load(path) -> dict:
    with open(path, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    data.setdefault("entries", [])
    return data


def dumps(data: dict) -> str:
    out = dict(data)
    out["entries"] = [ordered(entry) for entry in data.get("entries", [])]
    return yaml.dump(out, Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=1000)


def dump(data: dict, path) -> None:
    pathlib.Path(path).write_text(dumps(data), encoding="utf-8")


def _is_half_step(value) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return 0 <= value <= 10 and float(value * 2).is_integer()


def validate_entry(entry: dict, year: str, number: int) -> list[str]:
    where = f"{year} entry {number} ({entry.get('title', 'untitled')})"
    errors = [f"{where}: missing {field!r}" for field in REQUIRED if field not in entry]
    if "kind" in entry and entry["kind"] not in ("movie", "series"):
        errors.append(f"{where}: kind must be movie or series")
    if "rating" in entry and not _is_half_step(entry["rating"]):
        errors.append(f"{where}: rating must be 0-10 in half steps")
    if "tmdb" in entry and not TMDB_RE.match(str(entry["tmdb"])):
        errors.append(f"{where}: tmdb must look like movie/123 or tv/123")
    if "imdb" in entry and not IMDB_RE.match(str(entry["imdb"])):
        errors.append(f"{where}: imdb must look like tt123")
    return errors


def load_env(path=ROOT / ".env") -> dict:
    env = {}
    path = pathlib.Path(path)
    if not path.is_file():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip().strip('"').strip("'")
    return env
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `.venv/bin/python -m unittest tests.test_watchlist_data -v`
Expected: 8 tests OK.

If `test_field_order_and_literal_review` fails only on indentation or blank-line spacing, adjust the expected string to what PyYAML emits. Before doing so, confirm the emitted text still has the same field order and a `|` block, and that it round-trips. Note the change in the report.

- [ ] **Step 7: Update the README's Tests section**

In `README.md`, replace the test command block (currently `python3 -m unittest discover -s tests -t . -v`) with:

````markdown
The tests and the data scripts need a local Python environment once:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
```

Then run:

```bash
.venv/bin/python -m unittest discover -s tests -t . -v
```
````

- [ ] **Step 8: Full suite, then commit**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: every test passes.

```bash
git add requirements-dev.txt .env.example .gitignore scripts/watchlist_data.py tests/__init__.py tests/test_watchlist_data.py README.md
git commit -m "Add Python toolchain and shared watchlist data helpers

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Migrate the old watchlist bodies to YAML

**Files:**
- Create: `scripts/migrate_watchlist.py`, `tests/test_migrate_watchlist.py`, `data/watchlist/2019.yaml` … `data/watchlist/2026.yaml` (generated)
- Content files are **not** changed in this task. The legacy template keeps rendering until Task 4.

**Interfaces:**
- Consumes: `watchlist_data` (`ROOT`, `DATA_DIR`, `dump`, `validate_entry`).
- Produces:
  - `migrate_watchlist.parse_body(body: str) -> list[dict]`
  - `migrate_watchlist.strip()`: rewrites every `content/watchlist/20*.md` to its front matter only. Task 4 uses it.
  - Data files with `entries:` in the field order from Task 1.

- [ ] **Step 1: Write the failing test**

Create `tests/test_migrate_watchlist.py`:

```python
import unittest

import migrate_watchlist as mw
import watchlist_data as wd

PLAIN = '<p><a href="https://www.imdb.com/title/tt38607663/"><strong>Na Willa</strong></a><br />My Rating: 8<br />Trans Studio Mall Bandung XXI</p>'

FEATURED = '''<article class="watch-entry watch-entry-featured">
  <div class="watch-entry-main">
    <h3 class="watch-title"><a href="https://www.rottentomatoes.com/tv/attack_on_titan"><strong>Attack on Titan: Complete Series (2013–2023)</strong></a></h3>
    <div class="watch-meta">
      <span class="watch-rating">&#9733; 9</span>
      <span class="watch-source">Netflix</span>
    </div>
  </div>
  <div class="watch-review">
    <p>Years after its release, I finally <em>watched</em> it.</p>

    <p>For me, it's the best anime of all time.</p>
  </div>
</article>'''


class ParseTest(unittest.TestCase):
    def test_plain_entry_with_imdb_link(self):
        self.assertEqual(mw.parse_body(PLAIN), [{
            "title": "Na Willa", "rating": 8, "where": "Trans Studio Mall Bandung XXI",
            "imdb": "tt38607663", "kind": "movie",
        }])

    def test_br_without_slash_entities_and_half_ratings(self):
        body = '<p><a href="https://m.imdb.com/title/tt6263850/"><strong>Deadpool &amp; Wolverine</strong></a><br>My Rating: 7.5<br>Living World Kota Wisata XXI - IMAX</p>'
        entry = mw.parse_body(body)[0]
        self.assertEqual(entry["title"], "Deadpool & Wolverine")
        self.assertEqual(entry["rating"], 7.5)
        self.assertEqual(entry["imdb"], "tt6263850")
        self.assertEqual(entry["where"], "Living World Kota Wisata XXI - IMAX")

    def test_multiline_title_and_missing_closing_p(self):
        body = ('<!-- wp:paragraph -->\n<p><a href="https://www.rottentomatoes.com/tv/young_sheldon/s07"><strong>Young Sheldon: Season 7\n'
                '</strong></a><br>My Rating: 8<br>Netflix\n<!-- /wp:paragraph -->')
        entry = mw.parse_body(body)[0]
        self.assertEqual(entry["title"], "Young Sheldon: Season 7")
        self.assertEqual(entry["where"], "Netflix")
        self.assertEqual(entry["link"], "https://www.rottentomatoes.com/tv/young_sheldon/s07")
        self.assertNotIn("imdb", entry)

    def test_static_rotten_tomatoes_host_is_fixed(self):
        body = '<p><a href="https://static.rottentomatoes.com/tv/one_piece_2023/s02"><strong>One Piece: Season 2</strong></a><br />My Rating: 8<br />Netflix</p>'
        self.assertEqual(mw.parse_body(body)[0]["link"], "https://www.rottentomatoes.com/tv/one_piece_2023/s02")

    def test_kind_comes_from_the_last_hr(self):
        body = PLAIN + "\n<hr />\n" + PLAIN.replace("Na Willa", "Two") + "\n<hr />\n" + PLAIN.replace("Na Willa", "Three")
        kinds = [(e["title"], e["kind"]) for e in mw.parse_body(body)]
        self.assertEqual(kinds, [("Na Willa", "movie"), ("Two", "movie"), ("Three", "series")])

    def test_no_hr_means_all_movies(self):
        self.assertEqual(mw.parse_body(PLAIN)[0]["kind"], "movie")

    def test_featured_entry_keeps_review_as_markdown_in_document_order(self):
        body = "<hr />\n" + PLAIN + "\n" + FEATURED
        entries = mw.parse_body(body)
        self.assertEqual([e["title"] for e in entries], ["Na Willa", "Attack on Titan: Complete Series (2013–2023)"])
        aot = entries[1]
        self.assertEqual(aot["kind"], "series")
        self.assertEqual(aot["rating"], 9)
        self.assertEqual(aot["where"], "Netflix")
        self.assertEqual(aot["link"], "https://www.rottentomatoes.com/tv/attack_on_titan")
        self.assertEqual(aot["review"], "Years after its release, I finally *watched* it.\n\nFor me, it's the best anime of all time.\n")


EXPECTED = {
    "2019": (17, 8, 7.5), "2020": (14, 7, 7.4), "2021": (17, 8, 7.7), "2022": (13, 9, 8.1),
    "2023": (22, 20, 7.5), "2024": (11, 5, 8.2), "2025": (31, 20, 7.7), "2026": (28, 10, 7.7),
}


class MigratedDataTest(unittest.TestCase):
    def test_every_year_matches_the_old_content(self):
        found = {}
        for path in wd.year_files():
            entries = wd.load(path)["entries"]
            movies = sum(1 for e in entries if e["kind"] == "movie")
            avg = round(sum(e["rating"] for e in entries) / len(entries), 1)
            found[path.stem] = (len(entries), movies, avg)
        self.assertEqual(found, EXPECTED)

    def test_every_entry_is_valid(self):
        for path in wd.year_files():
            for n, entry in enumerate(wd.load(path)["entries"], 1):
                self.assertEqual(wd.validate_entry(entry, path.stem, n), [])

    def test_2026_reviews_survive(self):
        entries = wd.load(wd.DATA_DIR / "2026.yaml")["entries"]
        reviews = [e for e in entries if "review" in e]
        self.assertEqual(len(reviews), 4)
        self.assertTrue(any("best anime of all time" in e["review"] for e in reviews))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `.venv/bin/python -m unittest tests.test_migrate_watchlist -v`
Expected: ERROR with `No module named 'migrate_watchlist'`.

- [ ] **Step 3: Write the migration script**

Create `scripts/migrate_watchlist.py`:

```python
"""One-off migration of the old watchlist pages to data/watchlist/<year>.yaml.

Usage:
  python scripts/migrate_watchlist.py          # write data/watchlist/<year>.yaml from content bodies
  python scripts/migrate_watchlist.py --strip  # reduce content/watchlist/20*.md to front matter only
"""
from __future__ import annotations

import html
import re
import sys
import tomllib

import watchlist_data as wd

CONTENT_DIR = wd.ROOT / "content" / "watchlist"
COMMENT = re.compile(r"<!--.*?-->", re.S)
HR = re.compile(r"<hr\s*/?>")
PLAIN = re.compile(
    r'<p>\s*(?:<a href="(?P<href>[^"]*)">)?\s*<strong>(?P<title>.*?)</strong>\s*(?:</a>)?\s*'
    r"<br\s*/?>\s*My Rating:\s*(?P<rating>[0-9.]+)\s*<br\s*/?>\s*(?P<where>[^<\n]+)",
    re.S,
)
FEATURED = re.compile(r'<article class="watch-entry watch-entry-featured">(?P<body>.*?)</article>', re.S)
IMDB = re.compile(r"^https?://(?:www\.|m\.)?imdb\.com/title/(tt\d+)")


def split_front_matter(text: str) -> tuple[str, str]:
    _, front, body = text.split("+++", 2)
    return front, body


def number(raw: str):
    value = float(raw)
    return int(value) if value.is_integer() else value


def clean(fragment: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", fragment)).split())


def inline_markdown(fragment: str) -> str:
    fragment = re.sub(r'<a href="([^"]*)">(.*?)</a>', r"[\2](\1)", fragment, flags=re.S)
    fragment = re.sub(r"</?(?:em|i)>", "*", fragment)
    fragment = re.sub(r"</?(?:strong|b)>", "**", fragment)
    return clean(fragment)


def review_markdown(block: str) -> str:
    paragraphs = re.findall(r"<p>(.*?)</p>", block, re.S)
    return "\n\n".join(inline_markdown(p) for p in paragraphs) + "\n"


def apply_link(entry: dict, href: str | None) -> None:
    if not href:
        return
    match = IMDB.match(href)
    if match:
        entry["imdb"] = match.group(1)
    else:
        entry["link"] = href.replace("://static.rottentomatoes.com/", "://www.rottentomatoes.com/")


def parse_featured(block: str) -> dict:
    title = re.search(r"<strong>(.*?)</strong>", block, re.S).group(1)
    href = re.search(r'<h3 class="watch-title"><a href="([^"]*)"', block)
    rating = re.search(r"&#9733;\s*([0-9.]+)", block).group(1)
    where = re.search(r'class="watch-source">([^<]*)<', block).group(1)
    entry = {"title": clean(title), "rating": number(rating), "where": clean(where)}
    apply_link(entry, href.group(1) if href else None)
    review = re.search(r'<div class="watch-review">(.*?)</div>', block, re.S)
    if review:
        entry["review"] = review_markdown(review.group(1))
    return entry


def parse_body(body: str) -> list[dict]:
    parts = HR.split(COMMENT.sub("", body))
    entries = []
    for index, part in enumerate(parts):
        kind = "series" if len(parts) > 1 and index == len(parts) - 1 else "movie"
        found = []
        for match in PLAIN.finditer(part):
            entry = {"title": clean(match["title"]), "rating": number(match["rating"]),
                     "where": clean(match["where"])}
            apply_link(entry, match["href"])
            found.append((match.start(), entry))
        for match in FEATURED.finditer(part):
            found.append((match.start(), parse_featured(match["body"])))
        for _, entry in sorted(found, key=lambda pair: pair[0]):
            entry["kind"] = kind
            entries.append(entry)
    return entries


def migrate() -> None:
    wd.DATA_DIR.mkdir(parents=True, exist_ok=True)
    for path in sorted(CONTENT_DIR.glob("20*.md")):
        front, body = split_front_matter(path.read_text(encoding="utf-8"))
        year = str(tomllib.loads(front)["year"])
        entries = parse_body(body)
        errors = [err for n, entry in enumerate(entries, 1) for err in wd.validate_entry(entry, year, n)]
        if errors:
            sys.exit("\n".join(errors))
        wd.dump({"entries": entries}, wd.DATA_DIR / f"{year}.yaml")
        print(f"{year}: {len(entries)} entries")


def strip() -> None:
    for path in sorted(CONTENT_DIR.glob("20*.md")):
        front, _ = split_front_matter(path.read_text(encoding="utf-8"))
        path.write_text(f"+++{front}+++\n", encoding="utf-8")


if __name__ == "__main__":
    strip() if "--strip" in sys.argv[1:] else migrate()
```

- [ ] **Step 4: Run the parser tests**

Run: `.venv/bin/python -m unittest tests.test_migrate_watchlist.ParseTest -v`
Expected: 7 tests OK.

- [ ] **Step 5: Run the migration and check the data**

```bash
.venv/bin/python scripts/migrate_watchlist.py
.venv/bin/python -m unittest tests.test_migrate_watchlist -v
```

Expected output: `2019: 17 entries`, then the other years, ending with `2026: 28 entries`. All 10 tests OK.

Open `data/watchlist/2026.yaml` and check that it starts like this:

```yaml
entries:
  - title: Na Willa
    kind: movie
    rating: 8
    where: Trans Studio Mall Bandung XXI
    imdb: tt38607663
```

Also check that Attack on Titan has `review: |` with five paragraphs.

- [ ] **Step 6: Full suite, then commit**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: every test passes. The legacy watchlist tests still pass, because content is untouched.

```bash
git add scripts/migrate_watchlist.py tests/test_migrate_watchlist.py data/watchlist
git commit -m "Migrate watchlist entries into per-year YAML data

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: TMDB client, `find_tmdb.py` and `fetch_posters.py`

**Files:**
- Create: `scripts/tmdb.py`, `scripts/find_tmdb.py`, `scripts/fetch_posters.py`, `tests/test_tmdb_scripts.py`

These tests are fully offline (they use fake clients). No network and no token are needed.

**Interfaces:**
- Consumes: `watchlist_data` (`load`, `dump`, `year_files`, `load_env`, `POSTER_DIR`).
- Produces:
  - `tmdb.Client(token, urlopen=urllib.request.urlopen)` with `.get(path, **params) -> dict` and `.download(poster_path, dest) -> None`
  - `tmdb.from_env() -> Client`
  - `find_tmdb.search_title(title) -> str`
  - `find_tmdb.resolve(client, entry) -> tuple[str | None, list[tuple[str, str, str]]]`
  - `fetch_posters.poster_file(tmdb_id) -> Path`
  - `fetch_posters.fetch(client, entry) -> list[str]`

- [ ] **Step 1: Write the failing test**

Create `tests/test_tmdb_scripts.py`:

```python
import io
import pathlib
import tempfile
import unittest
from unittest import mock

import fetch_posters
import find_tmdb
import tmdb
import watchlist_data as wd


class FakeClient:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []
        self.downloads = []

    def get(self, path, **params):
        self.calls.append((path, params))
        return self.responses[path]

    def download(self, poster_path, dest):
        self.downloads.append(poster_path)
        pathlib.Path(dest).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(dest).write_bytes(b"jpg")


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class ClientTest(unittest.TestCase):
    def test_get_sends_bearer_token_and_query(self):
        seen = {}

        def urlopen(request, timeout):
            seen["url"] = request.full_url
            seen["auth"] = request.get_header("Authorization")
            return FakeResponse(b'{"ok": true}')

        client = tmdb.Client("secret", urlopen=urlopen)
        self.assertEqual(client.get("/search/movie", query="Na Willa"), {"ok": True})
        self.assertEqual(seen["url"], "https://api.themoviedb.org/3/search/movie?query=Na+Willa")
        self.assertEqual(seen["auth"], "Bearer secret")

    def test_download_writes_w342_image_without_token(self):
        seen = {}

        def urlopen(request, timeout):
            seen["url"] = request.full_url
            seen["auth"] = request.get_header("Authorization")
            return FakeResponse(b"\xff\xd8jpeg")

        with tempfile.TemporaryDirectory() as tmp:
            dest = pathlib.Path(tmp) / "posters" / "movie-1.jpg"
            tmdb.Client("secret", urlopen=urlopen).download("/abc.jpg", dest)
            self.assertEqual(dest.read_bytes(), b"\xff\xd8jpeg")
        self.assertEqual(seen["url"], "https://image.tmdb.org/t/p/w342/abc.jpg")
        self.assertIsNone(seen["auth"])

    def test_from_env_exits_without_token(self):
        with mock.patch.dict("os.environ", {}, clear=True), \
                mock.patch.object(wd, "load_env", return_value={}):
            with self.assertRaises(SystemExit) as ctx:
                tmdb.from_env()
        self.assertIn("TMDB_TOKEN", str(ctx.exception))


class SearchTitleTest(unittest.TestCase):
    def test_strips_season_and_years(self):
        self.assertEqual(find_tmdb.search_title("Young Sheldon: Season 7"), "Young Sheldon")
        self.assertEqual(find_tmdb.search_title("Attack on Titan: Complete Series (2013–2023)"), "Attack on Titan")
        self.assertEqual(find_tmdb.search_title("Exhuma (2024)"), "Exhuma")
        self.assertEqual(find_tmdb.search_title("Squid Game: Season 3"), "Squid Game")
        self.assertEqual(find_tmdb.search_title("Na Willa"), "Na Willa")


class ResolveTest(unittest.TestCase):
    def test_imdb_lookup_wins(self):
        client = FakeClient({"/find/tt38607663": {"movie_results": [{"id": 101}], "tv_results": []}})
        entry = {"title": "Na Willa", "kind": "movie", "imdb": "tt38607663"}
        self.assertEqual(find_tmdb.resolve(client, entry), ("movie/101", []))
        self.assertEqual(client.calls, [("/find/tt38607663", {"external_source": "imdb_id"})])

    def test_imdb_lookup_can_return_the_other_media_type(self):
        client = FakeClient({"/find/tt1": {"movie_results": [], "tv_results": [{"id": 7}]}})
        self.assertEqual(find_tmdb.resolve(client, {"title": "X", "kind": "movie", "imdb": "tt1"}), ("tv/7", []))

    def test_single_search_result(self):
        client = FakeClient({"/search/tv": {"results": [{"id": 1429, "name": "Attack on Titan", "first_air_date": "2013-04-07"}]}})
        entry = {"title": "Attack on Titan: Complete Series (2013–2023)", "kind": "series"}
        self.assertEqual(find_tmdb.resolve(client, entry), ("tv/1429", []))
        self.assertEqual(client.calls, [("/search/tv", {"query": "Attack on Titan"})])

    def test_one_exact_title_among_many(self):
        client = FakeClient({"/search/movie": {"results": [
            {"id": 1, "title": "Exhuma: The Making Of", "release_date": "2024-05-01"},
            {"id": 2, "title": "Exhuma", "release_date": "2024-02-22"},
        ]}})
        self.assertEqual(find_tmdb.resolve(client, {"title": "Exhuma (2024)", "kind": "movie"}), ("movie/2", []))

    def test_ambiguous_returns_candidates(self):
        client = FakeClient({"/search/movie": {"results": [
            {"id": 1, "title": "Dune", "release_date": "1984-12-14"},
            {"id": 2, "title": "Dune", "release_date": "2021-09-15"},
        ]}})
        tmdb_id, candidates = find_tmdb.resolve(client, {"title": "Dune", "kind": "movie"})
        self.assertIsNone(tmdb_id)
        self.assertEqual(candidates, [("movie/1", "Dune", "1984"), ("movie/2", "Dune", "2021")])

    def test_no_results(self):
        client = FakeClient({"/search/movie": {"results": []}})
        self.assertEqual(find_tmdb.resolve(client, {"title": "Nothing", "kind": "movie"}), (None, []))


class FetchTest(unittest.TestCase):
    def test_downloads_missing_poster_and_fills_imdb(self):
        client = FakeClient({"/tv/1429": {"poster_path": "/aot.jpg", "external_ids": {"imdb_id": "tt2560140"}}})
        entry = {"title": "Attack on Titan", "kind": "series", "tmdb": "tv/1429"}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(wd, "POSTER_DIR", pathlib.Path(tmp)):
            notes = fetch_posters.fetch(client, entry)
            self.assertTrue((pathlib.Path(tmp) / "tv-1429.jpg").is_file())
        self.assertEqual(entry["imdb"], "tt2560140")
        self.assertEqual(client.downloads, ["/aot.jpg"])
        self.assertEqual(notes, ["imdb tt2560140", "poster tv-1429.jpg"])
        self.assertEqual(client.calls, [("/tv/1429", {"append_to_response": "external_ids"})])

    def test_skips_when_poster_exists_and_imdb_known(self):
        client = FakeClient({})
        entry = {"title": "Na Willa", "kind": "movie", "tmdb": "movie/101", "imdb": "tt38607663"}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(wd, "POSTER_DIR", pathlib.Path(tmp)):
            (pathlib.Path(tmp) / "movie-101.jpg").write_bytes(b"jpg")
            self.assertEqual(fetch_posters.fetch(client, entry), [])
        self.assertEqual(client.calls, [])

    def test_keeps_existing_imdb_and_reports_missing_poster(self):
        client = FakeClient({"/movie/5": {"poster_path": None, "imdb_id": "tt999"}})
        entry = {"title": "X", "kind": "movie", "tmdb": "movie/5", "imdb": "tt1"}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(wd, "POSTER_DIR", pathlib.Path(tmp)):
            self.assertEqual(fetch_posters.fetch(client, entry), ["no poster on TMDB"])
        self.assertEqual(entry["imdb"], "tt1")


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `.venv/bin/python -m unittest tests.test_tmdb_scripts -v`
Expected: ERROR with `No module named 'fetch_posters'`.

- [ ] **Step 3: Write `scripts/tmdb.py`**

```python
"""Minimal TMDB v3 client using the API Read Access Token (Bearer). Local use only."""
from __future__ import annotations

import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import watchlist_data as wd

API = "https://api.themoviedb.org/3"
IMAGE = "https://image.tmdb.org/t/p/w342"


class Client:
    def __init__(self, token: str, urlopen=urllib.request.urlopen):
        self._token = token
        self._urlopen = urlopen

    def _request(self, url: str, auth: bool) -> bytes:
        headers = {"User-Agent": "dioriza-blog-scripts", "Accept": "application/json"}
        if auth:
            headers["Authorization"] = f"Bearer {self._token}"
        request = urllib.request.Request(url, headers=headers)
        for attempt in range(3):
            try:
                with self._urlopen(request, timeout=30) as response:
                    return response.read()
            except urllib.error.HTTPError as error:
                if error.code == 429 and attempt < 2:
                    time.sleep(2)
                    continue
                raise
        raise RuntimeError("unreachable")

    def get(self, path: str, **params) -> dict:
        query = f"?{urllib.parse.urlencode(params)}" if params else ""
        return json.loads(self._request(f"{API}{path}{query}", auth=True))

    def download(self, poster_path: str, dest) -> None:
        dest = pathlib.Path(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(self._request(f"{IMAGE}{poster_path}", auth=False))


def from_env() -> Client:
    token = os.environ.get("TMDB_TOKEN") or wd.load_env().get("TMDB_TOKEN")
    if not token:
        sys.exit("TMDB_TOKEN is not set. Put your TMDB API Read Access Token in .env (see .env.example).")
    return Client(token)
```

- [ ] **Step 4: Write `scripts/find_tmdb.py`**

```python
"""Fill in `tmdb` ids for watchlist entries that do not have one yet.

Usage: python scripts/find_tmdb.py [YEAR ...]

IMDb ids are looked up first (exact). Otherwise the title is searched; a single result
or a single exact-title match is accepted. Everything else is printed under CHECK with
candidates, for you to settle by editing data/watchlist/<year>.yaml.
"""
from __future__ import annotations

import re
import sys

import tmdb
import watchlist_data as wd

SUFFIX = re.compile(
    r"\s*(?::|-|–)?\s*(?:Season|Part|Volume|Vol\.)\s+\d+.*$"
    r"|\s*:\s*Complete Series.*$"
    r"|\s*\(\d{4}(?:\s*[–-]\s*\d{4})?\)\s*$",
    re.I,
)


def search_title(title: str) -> str:
    previous = None
    while previous != title:
        previous, title = title, SUFFIX.sub("", title).strip()
    return title


def _norm(text: str) -> str:
    return re.sub(r"[^0-9a-z]+", "", text.lower())


def _label(result: dict) -> str:
    return result.get("title") or result.get("name") or ""


def _year(result: dict) -> str:
    return (result.get("release_date") or result.get("first_air_date") or "")[:4]


def resolve(client, entry: dict):
    media = "movie" if entry["kind"] == "movie" else "tv"
    if entry.get("imdb"):
        found = client.get(f"/find/{entry['imdb']}", external_source="imdb_id")
        for key, kind in ((f"{media}_results", media), ("movie_results", "movie"), ("tv_results", "tv")):
            hits = found.get(key) or []
            if len(hits) == 1:
                return f"{kind}/{hits[0]['id']}", []
    query = search_title(entry["title"])
    results = client.get(f"/search/{media}", query=query).get("results", [])
    if len(results) == 1:
        return f"{media}/{results[0]['id']}", []
    exact = [r for r in results if _norm(_label(r)) == _norm(query)]
    if len(exact) == 1:
        return f"{media}/{exact[0]['id']}", []
    return None, [(f"{media}/{r['id']}", _label(r), _year(r)) for r in (exact or results)[:5]]


def main(argv: list[str]) -> None:
    years = set(argv)
    client = tmdb.from_env()
    resolved = unresolved = 0
    for path in wd.year_files():
        if years and path.stem not in years:
            continue
        data = wd.load(path)
        changed = False
        for n, entry in enumerate(data["entries"], 1):
            if entry.get("tmdb"):
                continue
            tmdb_id, candidates = resolve(client, entry)
            if tmdb_id:
                entry["tmdb"] = tmdb_id
                changed = True
                resolved += 1
                print(f"{path.stem} #{n} {entry['title']}: {tmdb_id}")
            else:
                unresolved += 1
                print(f"CHECK {path.stem} #{n} {entry['title']}:")
                for tmdb_id_, label, year in candidates or [("-", "no results", "")]:
                    print(f"    {tmdb_id_}  {label} ({year})")
        if changed:
            wd.dump(data, path)
    print(f"resolved {resolved}, needs a manual check {unresolved}")


if __name__ == "__main__":
    main(sys.argv[1:])
```

- [ ] **Step 5: Write `scripts/fetch_posters.py`**

```python
"""Download missing TMDB posters (w342) to assets/posters/ and fill `imdb` when TMDB knows it.

Usage: python scripts/fetch_posters.py
"""
from __future__ import annotations

import pathlib

import tmdb
import watchlist_data as wd


def poster_file(tmdb_id: str) -> pathlib.Path:
    return wd.POSTER_DIR / f"{tmdb_id.replace('/', '-')}.jpg"


def fetch(client, entry: dict) -> list[str]:
    notes = []
    dest = poster_file(entry["tmdb"])
    if dest.exists() and entry.get("imdb"):
        return notes
    kind, tmdb_id = entry["tmdb"].split("/")
    details = client.get(f"/{kind}/{tmdb_id}", append_to_response="external_ids")
    imdb = details.get("imdb_id") or (details.get("external_ids") or {}).get("imdb_id")
    if imdb and not entry.get("imdb"):
        entry["imdb"] = imdb
        notes.append(f"imdb {imdb}")
    if not dest.exists():
        if details.get("poster_path"):
            client.download(details["poster_path"], dest)
            notes.append(f"poster {dest.name}")
        else:
            notes.append("no poster on TMDB")
    return notes


def main() -> None:
    client = tmdb.from_env()
    for path in wd.year_files():
        data = wd.load(path)
        changed = False
        for n, entry in enumerate(data["entries"], 1):
            if not entry.get("tmdb"):
                continue
            before = entry.get("imdb")
            notes = fetch(client, entry)
            changed = changed or entry.get("imdb") != before
            if notes:
                print(f"{path.stem} #{n} {entry['title']}: {', '.join(notes)}")
        if changed:
            wd.dump(data, path)


if __name__ == "__main__":
    main()
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `.venv/bin/python -m unittest tests.test_tmdb_scripts -v`
Expected: 15 tests OK.

- [ ] **Step 7: Full suite, then commit**

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: every test passes.

```bash
git add scripts/tmdb.py scripts/find_tmdb.py scripts/fetch_posters.py tests/test_tmdb_scripts.py
git commit -m "Add TMDB scripts to resolve ids and download posters

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: Data-driven year page (no JavaScript yet)

**Files:**
- Create:
  - `layouts/partials/watchlist/entries.html`
  - `layouts/partials/watchlist/fact-row.html`
  - `layouts/partials/watchlist/rating-bar.html`
  - `layouts/partials/watchlist/poster.html`
  - `layouts/partials/watchlist/watch-row.html`
  - `assets/css/components/watchlist.css`
  - `tests/test_watchlist_pages.py`
- Modify:
  - `layouts/watchlist/single.html` (full rewrite)
  - `layouts/partials/head/css.html` (swap `watch-legacy.css` for `watchlist.css`)
  - `assets/css/base.css` (add a `[hidden]` rule)
  - `tests/test_templates.py` (delete the `WatchlistLegacyTest` class)
- Rename and strip: `content/watchlist/<year>-movies-series.md` → `content/watchlist/<year>.md`, keeping front matter only.
- Delete: `assets/js/legacy-watch.js`, `assets/css/components/watch-legacy.css`

**Interfaces:**
- Consumes:
  - `data/watchlist/<year>.yaml` from Task 2.
  - `migrate_watchlist.strip()`.
  - Global classes `.label`, `.meta`, `.prose`, `.visually-hidden`, `.section-copy`, `.article-head`.
- Produces (Tasks 5 and 6 rely on these names):
  - `partial "watchlist/entries.html" "<year>"` returns a slice of maps. Each map has the YAML fields plus `n` (1-based watch order), `year` (string) and `url` (outbound link or "").
  - `partial "watchlist/fact-row.html" (dict "entries" $entries "compact" false)` renders `<dl class="fact-row">`.
  - `partial "watchlist/rating-bar.html" $rating` renders `<span class="rating">`.
  - `partial "watchlist/poster.html" (dict "entry" $e "size" "thumb"|"strip")`.
  - `partial "watchlist/watch-row.html" $entry` renders `<li class="watch-row" id="e{n}" data-kind data-rating data-order>`. A row with a review contains `<button class="watch-toggle" … hidden>` and `<div class="watch-review prose" id="review-{n}">`.
  - The year page has `<ol class="watch-list">`, and an empty `{{ block "watch-controls" . }}` slot just before it. Task 5 fills that slot directly in the template.

- [ ] **Step 1: Write the failing test**

Create `tests/test_watchlist_pages.py`:

```python
import pathlib
import re
import shutil
import subprocess
import tempfile
import unittest

import yaml

from tests import site

COUNTS = {"2019": 17, "2020": 14, "2021": 17, "2022": 13, "2023": 22, "2024": 11, "2025": 31, "2026": 28}


def facts(html):
    return dict(re.findall(r"<dt>([^<]+)</dt>\s*<dd>([^<]+)</dd>", html))


class YearPageTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/watchlist/2026/")

    def test_every_year_renders_all_rows(self):
        for year, count in COUNTS.items():
            html = site.read(f"/watchlist/{year}/")
            self.assertEqual(len(re.findall(r'<li class="watch-row"', html)), count, year)

    def test_rows_are_in_watch_order_with_numbers(self):
        rows = re.findall(r'<li class="watch-row" id="e(\d+)" data-kind="(movie|series)" data-rating="([0-9.]+)" data-order="(\d+)"', self.html)
        self.assertEqual([int(r[0]) for r in rows], list(range(1, 29)))
        self.assertEqual(rows[0][1:], ("movie", "8", "1"))
        self.assertIn('<span class="watch-n">1</span>', self.html)

    def test_fact_row_is_computed_from_data(self):
        self.assertEqual(facts(self.html), {"Titles": "28", "Movies": "10", "Series": "18", "Average": "7.7", "Reviews": "4"})
        self.assertEqual(facts(site.read("/watchlist/2023/"))["Movies"], "20")

    def test_rating_bar(self):
        self.assertRegex(self.html, r'<span class="rating-fill" style="width: 80%"></span></span><span class="rating-num">8</span>')
        self.assertIn('<span class="visually-hidden"> out of 10</span>', self.html)

    def test_outbound_links(self):
        self.assertIn('<a href="https://www.imdb.com/title/tt38607663/">Na Willa</a>', self.html)
        self.assertIn('<a href="https://www.rottentomatoes.com/tv/attack_on_titan">Attack on Titan', self.html)

    def test_reviews_are_in_the_html_and_toggles_start_hidden(self):
        self.assertIn("best anime of all time", self.html)
        toggles = re.findall(r'<button class="watch-toggle" type="button" aria-expanded="true" aria-controls="review-(\d+)" hidden>', self.html)
        self.assertEqual(len(toggles), 4)
        for n in toggles:
            self.assertIn(f'<div class="watch-review prose" id="review-{n}">', self.html)

    def test_every_row_has_a_poster_or_fallback(self):
        posters = len(re.findall(r'<picture class="poster poster-thumb"', self.html))
        fallbacks = len(re.findall(r'<span class="poster poster-thumb poster-fallback" aria-hidden="true">', self.html))
        self.assertEqual(posters + fallbacks, 28)

    def test_breadcrumb_and_year_navigation(self):
        self.assertRegex(self.html, r'<nav class="crumbs label" aria-label="Breadcrumb"><a href="/watchlist/">Watchlist</a> · 2026</nav>')
        self.assertIn('<a rel="prev" href="/watchlist/2025/">← 2025</a>', self.html)
        self.assertNotIn('rel="next"', self.html)
        first = site.read("/watchlist/2019/")
        self.assertNotIn('rel="prev"', first)
        self.assertIn('<a rel="next" href="/watchlist/2020/">2020 →</a>', first)

    def test_legacy_rendering_is_gone(self):
        self.assertNotIn("watch-entry", self.html)
        self.assertNotIn("legacy-watch", self.html)
        for path in (site.ROOT / "content" / "watchlist").glob("20*.md"):
            self.assertNotIn("My Rating", path.read_text(encoding="utf-8"), path.name)
        self.assertFalse((site.ROOT / "assets" / "js" / "legacy-watch.js").exists())

    def test_old_urls_still_redirect(self):
        self.assertTrue(site.is_alias("/reviews/2026-movies-series/"))


class ValidationTest(unittest.TestCase):
    def test_missing_rating_fails_the_build_with_a_clear_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "site"
            shutil.copytree(site.ROOT, src, ignore=shutil.ignore_patterns(
                ".git", ".venv", "tools", "public", "resources", ".superpowers", "__pycache__"))
            path = src / "data" / "watchlist" / "2026.yaml"
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            del data["entries"][0]["rating"]
            path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
            result = subprocess.run([site.HUGO, "--source", str(src), "--destination", str(pathlib.Path(tmp) / "out")],
                                    capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('watchlist 2026 entry 1 (Na Willa): missing "rating"', result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `.venv/bin/python -m unittest tests.test_watchlist_pages -v`
Expected: FAIL. For example, `test_every_year_renders_all_rows` gets 0 rows.

- [ ] **Step 3: Rename the content files and strip their bodies**

```bash
for f in content/watchlist/20*-movies-series.md; do
  y=$(basename "$f" | cut -c1-4)
  git mv "$f" "content/watchlist/$y.md"
done
.venv/bin/python scripts/migrate_watchlist.py --strip
head -14 content/watchlist/2026.md
```

Expected: the file is front matter only. It still contains `slug = "2026"`, `summary = …` and `aliases = ["/reviews/2026-movies-series/"]`, and it ends right after the closing `+++`.

- [ ] **Step 4: Write `layouts/partials/watchlist/entries.html`**

```go-html-template
{{- /* Validates one year's data and returns its entries with n, year and url added. */ -}}
{{- $year := . -}}
{{- $data := index site.Data.watchlist $year -}}
{{- if not $data -}}
  {{- errorf "watchlist %s: data/watchlist/%s.yaml is missing" $year $year -}}
{{- end -}}
{{- $out := slice -}}
{{- range $i, $e := $data.entries -}}
  {{- $n := add $i 1 -}}
  {{- $title := $e.title | default "untitled" -}}
  {{- range slice "title" "kind" "rating" "where" -}}
    {{- if not (isset $e .) -}}
      {{- errorf "watchlist %s entry %d (%s): missing %q" $year $n $title . -}}
    {{- end -}}
  {{- end -}}
  {{- if not (in (slice "movie" "series") $e.kind) -}}
    {{- errorf "watchlist %s entry %d (%s): kind must be movie or series, got %q" $year $n $title $e.kind -}}
  {{- end -}}
  {{- $url := "" -}}
  {{- with $e.link -}}
    {{- $url = . -}}
  {{- else -}}
    {{- with $e.imdb -}}
      {{- $url = printf "https://www.imdb.com/title/%s/" . -}}
    {{- else -}}
      {{- with $e.tmdb }}{{ $url = printf "https://www.themoviedb.org/%s" . }}{{ end -}}
    {{- end -}}
  {{- end -}}
  {{- $out = $out | append (merge $e (dict "n" $n "year" $year "url" $url)) -}}
{{- end -}}
{{- return $out -}}
```

- [ ] **Step 5: Write `layouts/partials/watchlist/fact-row.html`**

```go-html-template
{{- $entries := .entries -}}
{{- $sum := 0.0 -}}{{- $movies := 0 -}}{{- $reviews := 0 -}}
{{- range $entries -}}
  {{- $sum = add $sum (float .rating) -}}
  {{- if eq .kind "movie" }}{{ $movies = add $movies 1 }}{{ end -}}
  {{- with .review }}{{ $reviews = add $reviews 1 }}{{ end -}}
{{- end -}}
{{- $n := len $entries -}}
<dl class="fact-row{{ if .compact }} fact-row-compact{{ end }}">
  <div><dt>Titles</dt><dd>{{ $n }}</dd></div>
  <div><dt>Movies</dt><dd>{{ $movies }}</dd></div>
  <div><dt>Series</dt><dd>{{ sub $n $movies }}</dd></div>
  <div><dt>Average</dt><dd>{{ if $n }}{{ lang.FormatNumber 1 (div $sum $n) }}{{ else }}–{{ end }}</dd></div>
  <div><dt>Reviews</dt><dd>{{ $reviews }}</dd></div>
</dl>
```

- [ ] **Step 6: Write `layouts/partials/watchlist/rating-bar.html`**

```go-html-template
{{- $r := float . -}}
<span class="rating"><span class="rating-bar" aria-hidden="true"><span class="rating-fill" style="width: {{ mul $r 10 }}%"></span></span><span class="rating-num">{{ . }}</span><span class="visually-hidden"> out of 10</span></span>
```

If Hugo's contextual escaping renders the style value differently (for example `ZgotmplZ`), build the value with `{{ printf "width: %v%%" (mul $r 10) | safeCSS }}` inside `style="…"`. Keep the rendered output exactly `style="width: 80%"` so the test holds.

- [ ] **Step 7: Write `layouts/partials/watchlist/poster.html`**

```go-html-template
{{- $e := .entry -}}
{{- $size := .size | default "thumb" -}}
{{- $w := cond (eq $size "strip") 120 68 -}}
{{- $h := div (mul $w 3) 2 -}}
{{- $img := false -}}
{{- with $e.tmdb }}{{ $img = resources.Get (printf "posters/%s.jpg" (replace . "/" "-")) }}{{ end -}}
{{- with $img -}}
  {{- $px := printf "%dx" (mul $w 2) -}}
  {{- $webp := .Resize (printf "%s webp q75" $px) -}}
  {{- $jpg := .Resize (printf "%s jpg q80" $px) -}}
  <picture class="poster poster-{{ $size }}">
    <source srcset="{{ $webp.RelPermalink }}" type="image/webp">
    <img src="{{ $jpg.RelPermalink }}" alt="" width="{{ $w }}" height="{{ $h }}" loading="lazy" decoding="async">
  </picture>
{{- else -}}
  <span class="poster poster-{{ $size }} poster-fallback" aria-hidden="true">{{ range first 2 (split $e.title " ") }}{{ substr . 0 1 | upper }}{{ end }}</span>
{{- end -}}
```

The image uses `alt=""` because the title is written right next to it. A text alternative would only make screen readers say the title twice.

- [ ] **Step 8: Write `layouts/partials/watchlist/watch-row.html`**

```go-html-template
{{- $e := . -}}
<li class="watch-row" id="e{{ $e.n }}" data-kind="{{ $e.kind }}" data-rating="{{ $e.rating }}" data-order="{{ $e.n }}">
  <span class="watch-n">{{ $e.n }}</span>
  {{ partial "watchlist/poster.html" (dict "entry" $e "size" "thumb") }}
  <div class="watch-body">
    <h3 class="watch-title">{{ with $e.url }}<a href="{{ . }}">{{ $e.title }}</a>{{ else }}{{ $e.title }}{{ end }}</h3>
    <p class="watch-meta meta">{{ cond (eq $e.kind "movie") "Movie" "Series" }}{{ with $e.label }} · {{ . }}{{ end }} · {{ $e.where }}</p>
    {{- with $e.review }}
    <button class="watch-toggle" type="button" aria-expanded="true" aria-controls="review-{{ $e.n }}" hidden>Close review</button>
    {{- end }}
  </div>
  {{ partial "watchlist/rating-bar.html" $e.rating }}
  {{- with $e.review }}
  <div class="watch-review prose" id="review-{{ $e.n }}">{{ . | markdownify }}</div>
  {{- end }}
</li>
```

- [ ] **Step 9: Rewrite `layouts/watchlist/single.html`**

```go-html-template
{{ define "main" }}
  {{- $year := .Params.year -}}
  {{- $entries := partial "watchlist/entries.html" $year -}}
  {{- $years := slice -}}
  {{- range $key, $_ := site.Data.watchlist }}{{ $years = $years | append $key }}{{ end -}}
  {{- $prev := "" -}}{{- $next := "" -}}
  {{- range $i, $y := $years -}}
    {{- if eq $y $year -}}
      {{- if gt $i 0 }}{{ $prev = index $years (sub $i 1) }}{{ end -}}
      {{- if lt (add $i 1) (len $years) }}{{ $next = index $years (add $i 1) }}{{ end -}}
    {{- end -}}
  {{- end -}}
  <article class="watchlist-year">
    <header class="article-head">
      <nav class="crumbs label" aria-label="Breadcrumb"><a href="{{ (site.GetPage "/watchlist").RelPermalink }}">Watchlist</a> · {{ $year }}</nav>
      <h1>{{ .Title }}</h1>
      {{ with .Params.summary }}<p class="section-copy">{{ . }}</p>{{ end }}
      {{- if or $prev $next }}
      <nav class="year-nav meta" aria-label="Other years">
        {{- with $prev }}{{ with site.GetPage (printf "/watchlist/%s" .) }}<a rel="prev" href="{{ .RelPermalink }}">← {{ $prev }}</a>{{ end }}{{ end }}
        {{- with $next }}{{ with site.GetPage (printf "/watchlist/%s" .) }}<a rel="next" href="{{ .RelPermalink }}">{{ $next }} →</a>{{ end }}{{ end }}
      </nav>
      {{- end }}
    </header>

    {{ partial "watchlist/fact-row.html" (dict "entries" $entries "compact" false) }}

    {{ block "watch-controls" . }}{{ end }}

    <ol class="watch-list">
      {{- range $entries }}
      {{ partial "watchlist/watch-row.html" . }}
      {{- end }}
    </ol>
  </article>
{{ end }}
```

- [ ] **Step 10: Write `assets/css/components/watchlist.css`**

```css
/* Breadcrumb + year navigation */
.crumbs a { color: inherit; }
.year-nav { display: flex; gap: 20px; margin-top: 0.75rem; }
.year-nav a { text-decoration-color: var(--rule); }

/* Fact row */
.fact-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 32px;
  margin: 0 0 1.5rem;
  padding: 12px 0;
  border-top: 1px solid var(--ink);
  border-bottom: 1px solid var(--rule);
}
.fact-row div { display: flex; flex-direction: column-reverse; }
.fact-row dt {
  font-family: var(--sans);
  font-size: 0.6875rem;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--muted);
}
.fact-row dd { margin: 0; font-size: 1.75rem; line-height: 1.1; font-variant-numeric: tabular-nums; }
.fact-row-compact { border: 0; padding: 0; margin: 0; gap: 4px 20px; }
.fact-row-compact dd { font-size: 1.125rem; }

/* Rows */
.watch-list { list-style: none; margin: 0; padding: 0; border-top: 1px solid var(--ink); }
.watch-row {
  display: grid;
  grid-template-columns: 2.25rem 68px minmax(0, 1fr) 8.5rem;
  column-gap: 16px;
  align-items: start;
  padding: 14px 0;
  border-bottom: 1px solid var(--rule);
}
.watch-n {
  font-family: var(--sans);
  font-size: 0.8125rem;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
  padding-top: 4px;
}
.watch-title { font-size: 1.25rem; margin: 0 0 4px; }
.watch-title a { text-decoration-color: var(--rule); }
.watch-title a:hover { text-decoration-color: var(--accent); }
.watch-meta { margin: 0; }
.watch-review { grid-column: 3 / -1; margin: 12px 0 4px; padding-left: 14px; border-left: 3px solid var(--accent); }
.watch-review p:last-child { margin-bottom: 0; }
.watch-toggle {
  margin-top: 8px;
  background: none;
  border: 1px solid var(--ink);
  border-radius: 2px;
  color: var(--ink);
  font: 500 0.8125rem var(--sans);
  padding: 4px 10px;
  cursor: pointer;
}
.watch-toggle:hover { border-color: var(--accent); color: var(--accent); }

/* Posters */
.poster { display: block; aspect-ratio: 2 / 3; background: var(--bar-track); }
.poster img { display: block; width: 100%; height: 100%; object-fit: cover; }
.poster-thumb { width: 68px; }
.poster-strip { width: 120px; }
.poster-fallback {
  display: grid;
  place-items: center;
  color: var(--ink);
  font: 500 1rem var(--sans);
  letter-spacing: 0.06em;
}
.poster-strip.poster-fallback { font-size: 1.5rem; }

/* Rating bar */
.rating { display: flex; align-items: center; gap: 10px; justify-self: end; padding-top: 4px; }
.rating-bar { position: relative; width: 5rem; height: 6px; background: var(--bar-track); }
.rating-fill { position: absolute; inset: 0 auto 0 0; background: var(--accent); }
.rating-num {
  min-width: 2ch;
  text-align: right;
  font: 600 1rem var(--sans);
  font-variant-numeric: tabular-nums;
}

@media (max-width: 599px) {
  .watch-row { grid-template-columns: 1.75rem 52px minmax(0, 1fr); column-gap: 12px; }
  .poster-thumb { width: 52px; }
  .rating { grid-column: 3; justify-self: start; padding-top: 8px; }
  .watch-review { grid-column: 1 / -1; }
}
```

Then, in `assets/css/base.css`, add this right after the `.visually-hidden` rule:

```css
[hidden] { display: none !important; }
```

- [ ] **Step 11: Swap the CSS bundle entry, delete legacy files and the legacy tests**

In `layouts/partials/head/css.html`, replace `"css/components/watch-legacy.css"` with `"css/components/watchlist.css"`.

```bash
git rm -q assets/js/legacy-watch.js assets/css/components/watch-legacy.css
```

In `tests/test_templates.py`, delete the entire `class WatchlistLegacyTest(unittest.TestCase):` block, which has 4 tests. `test_open_featured_entry_keeps_muted_text_contrast` in `tests/test_assets.py` asserts the `92%`/`95%` mix from `watch-legacy.css`, so delete that test too. The rule is gone now; the review in the new design has no tinted background.

- [ ] **Step 12: Run the tests to verify they pass**

Run: `.venv/bin/python -m unittest tests.test_watchlist_pages -v`
Expected: 11 tests OK.

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: every test passes, including `test_build` (no WARN lines) and `test_urls`.

- [ ] **Step 13: Commit**

```bash
git add -A content/watchlist layouts/watchlist layouts/partials/watchlist layouts/partials/head/css.html \
  assets/css tests/test_watchlist_pages.py tests/test_templates.py tests/test_assets.py
git commit -m "Render watchlist year pages from YAML data

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: Filter, sort and review toggle (`watchlist.js`)

**Files:**
- Create: `assets/js/watchlist.js`
- Modify: `layouts/watchlist/single.html` (controls markup and script tag), `assets/css/components/watchlist.css` (controls), `tests/test_watchlist_pages.py` (new test class)

**Interfaces:**
- Consumes (from Task 4):
  - Row markup: `.watch-row` with `data-kind`, `data-rating` and `data-order`, and `id="e{n}"`.
  - `.watch-toggle[aria-controls]` and `.watch-review#review-{n}`.
  - `.watch-list`.
- Produces:
  - `.watch-controls[hidden]` containing `button[data-filter]` (`all`/`movie`/`series`) and `button[data-sort]` (`order`/`rating`), each with `aria-pressed`.
  - `.watch-status[aria-live=polite]`.
  - The script is loaded only on watchlist year pages.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_watchlist_pages.py`, just before the `if __name__ == "__main__":` line:

```python
class ControlsTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/watchlist/2026/")

    def test_controls_are_hidden_until_script_runs(self):
        self.assertIn('<div class="watch-controls" hidden>', self.html)

    def test_filter_and_sort_buttons(self):
        self.assertIn('<div class="segmented" role="group" aria-label="Show">', self.html)
        self.assertIn('<div class="segmented" role="group" aria-label="Sort by">', self.html)
        filters = re.findall(r'<button type="button" data-filter="(\w+)" aria-pressed="(true|false)">([^<]+)</button>', self.html)
        self.assertEqual(filters, [("all", "true", "All"), ("movie", "false", "Movies"), ("series", "false", "Series")])
        sorts = re.findall(r'<button type="button" data-sort="(\w+)" aria-pressed="(true|false)">([^<]+)</button>', self.html)
        self.assertEqual(sorts, [("order", "true", "Watch order"), ("rating", "false", "Rating")])
        self.assertIn('<p class="watch-status meta" aria-live="polite"></p>', self.html)

    def test_script_only_on_year_pages(self):
        self.assertRegex(self.html, r'<script src="/js/watchlist(?:\.min)?\.[0-9a-f]+\.js" integrity="[^"]+" defer></script>')
        self.assertNotRegex(site.read("/notes/it-project-paradox/"), r"/js/watchlist")

    def test_script_source_handles_toggle_filter_sort_and_hash(self):
        js = (site.ROOT / "assets" / "js" / "watchlist.js").read_text(encoding="utf-8")
        for needle in ('aria-expanded', 'aria-pressed', 'dataset.rating', 'dataset.order', 'location.hash', 'Read review'):
            self.assertIn(needle, js)
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `.venv/bin/python -m unittest tests.test_watchlist_pages.ControlsTest -v`
Expected: FAIL or ERROR (no controls, and `watchlist.js` is missing).

- [ ] **Step 3: Write `assets/js/watchlist.js`**

```js
const list = document.querySelector(".watch-list");

if (list) {
  const rows = Array.from(list.querySelectorAll(".watch-row"));

  for (const row of rows) {
    const button = row.querySelector(".watch-toggle");
    const review = row.querySelector(".watch-review");
    if (!button || !review) continue;
    const setOpen = (open) => {
      button.setAttribute("aria-expanded", String(open));
      button.textContent = open ? "Close review" : "Read review";
      review.hidden = !open;
    };
    button.hidden = false;
    setOpen(location.hash === `#${row.id}`);
    button.addEventListener("click", () => {
      setOpen(button.getAttribute("aria-expanded") !== "true");
    });
  }

  const controls = document.querySelector(".watch-controls");
  if (controls) {
    const status = controls.querySelector(".watch-status");
    const byOrder = (a, b) => Number(a.dataset.order) - Number(b.dataset.order);
    const byRating = (a, b) => Number(b.dataset.rating) - Number(a.dataset.rating) || byOrder(a, b);
    let kind = "all";
    let sort = "order";

    const apply = () => {
      let shown = 0;
      for (const row of rows.slice().sort(sort === "rating" ? byRating : byOrder)) {
        const match = kind === "all" || row.dataset.kind === kind;
        row.hidden = !match;
        if (match) shown += 1;
        list.append(row);
      }
      status.textContent = `Showing ${shown} of ${rows.length}`;
    };

    controls.addEventListener("click", (event) => {
      const button = event.target.closest("button[data-filter], button[data-sort]");
      if (!button) return;
      const group = button.dataset.filter ? "filter" : "sort";
      if (group === "filter") kind = button.dataset.filter;
      else sort = button.dataset.sort;
      for (const other of controls.querySelectorAll(`button[data-${group}]`)) {
        other.setAttribute("aria-pressed", String(other === button));
      }
      apply();
    });

    controls.hidden = false;
  }
}
```

- [ ] **Step 4: Add the controls and the script to the year page**

In `layouts/watchlist/single.html`, replace the line `{{ block "watch-controls" . }}{{ end }}` with:

```go-html-template
    <div class="watch-controls" hidden>
      <div class="segmented" role="group" aria-label="Show">
        <button type="button" data-filter="all" aria-pressed="true">All</button>
        <button type="button" data-filter="movie" aria-pressed="false">Movies</button>
        <button type="button" data-filter="series" aria-pressed="false">Series</button>
      </div>
      <div class="segmented" role="group" aria-label="Sort by">
        <button type="button" data-sort="order" aria-pressed="true">Watch order</button>
        <button type="button" data-sort="rating" aria-pressed="false">Rating</button>
      </div>
      <p class="watch-status meta" aria-live="polite"></p>
    </div>
```

Then add this right before `{{ end }}` at the end of the `main` block:

```go-html-template
  {{- $js := resources.Get "js/watchlist.js" | js.Build (dict "minify" true "target" "es2018") | fingerprint }}
  <script src="{{ $js.RelPermalink }}" integrity="{{ $js.Data.Integrity }}" defer></script>
```

- [ ] **Step 5: Style the controls**

Append to `assets/css/components/watchlist.css`:

```css
/* Controls (shown only when watchlist.js runs) */
.watch-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px 24px;
  margin: 0 0 1rem;
}
.segmented { display: flex; gap: 6px; }
.segmented button {
  background: none;
  border: 1px solid var(--ink);
  border-radius: 2px;
  color: var(--ink);
  font: 500 0.8125rem var(--sans);
  padding: 5px 11px;
  cursor: pointer;
}
.segmented button:hover { border-color: var(--accent); color: var(--accent); }
.segmented button[aria-pressed="true"] { background: var(--ink); color: var(--paper); border-color: var(--ink); }
.watch-status { margin: 0; }
```

The buttons have a 6px gap between them, so each one's 3px-offset focus ring is drawn on `--paper` and never over a neighbouring ink-filled button.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `.venv/bin/python -m unittest tests.test_watchlist_pages -v`
Expected: 15 tests OK.

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: every test passes.

- [ ] **Step 7: Commit**

```bash
git add assets/js/watchlist.js layouts/watchlist/single.html assets/css/components/watchlist.css tests/test_watchlist_pages.py
git commit -m "Add filter, sort and review toggle to watchlist year pages

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: `/watchlist/` index, TMDB credit and anchor offset

**Files:**
- Create: `layouts/watchlist/list.html`
- Modify:
  - `assets/css/components/watchlist.css` (index styles)
  - `layouts/partials/footer.html` (TMDB credit)
  - `assets/css/layout.css` (mobile `scroll-margin-top`)
  - `tests/test_watchlist_pages.py` (new test class)

**Interfaces:**
- Consumes (from Task 4):
  - `partial "watchlist/entries.html"`, which returns entries with `n`, `year` and `url`.
  - The `fact-row.html` (`compact` true), `poster.html` (`size` "strip") and `rating-bar.html` partials.
- Produces:
  - The `/watchlist/` page with `<ol class="year-list">`, `<ol class="top-list">` and `<ol class="review-list">`.
  - Entry deep links of the form `/watchlist/<year>/#e<n>`.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_watchlist_pages.py`, just before the `if __name__ == "__main__":` line:

```python
class IndexTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/watchlist/")

    def test_years_newest_first_with_fact_rows(self):
        years = re.findall(r'<a class="year-link" href="/watchlist/(\d{4})/">', self.html)
        self.assertEqual(years, ["2026", "2025", "2024", "2023", "2022", "2021", "2020", "2019"])
        self.assertEqual(self.html.count('<dl class="fact-row fact-row-compact">'), 8)

    def test_all_time_top_rated(self):
        top = re.search(r'<ol class="top-list">(.*?)</ol>', self.html, re.S).group(1)
        links = re.findall(r'<a class="top-title" href="/watchlist/(\d{4})/#e(\d+)">', top)
        self.assertEqual(len(links), 19)
        self.assertEqual(links[0][0], "2026")
        years = [y for y, _ in links]
        self.assertEqual(years, sorted(years, reverse=True))

    def test_written_reviews(self):
        reviews = re.search(r'<ol class="review-list">(.*?)</ol>', self.html, re.S).group(1)
        self.assertEqual(len(re.findall(r'<li class="review-item">', reviews)), 4)
        self.assertIn('href="/watchlist/2026/#e', reviews)
        self.assertIn("Years after its release", reviews)

    def test_tmdb_credit_in_footer(self):
        for path in ("/", "/watchlist/", "/notes/"):
            self.assertIn("This product uses the TMDB API but is not endorsed or certified by TMDB.", site.read(path))

    def test_anchor_offset_for_sticky_bar(self):
        css = (site.ROOT / "assets" / "css" / "layout.css").read_text(encoding="utf-8")
        self.assertIn("scroll-margin-top: 4.5rem", css)
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `.venv/bin/python -m unittest tests.test_watchlist_pages.IndexTest -v`
Expected: FAIL (the index still uses the generic archive list).

- [ ] **Step 3: Write `layouts/watchlist/list.html`**

```go-html-template
{{ define "main" }}
  {{- $pages := sort (where .RegularPages "Params.year" "!=" nil) "Params.year" "desc" -}}
  {{- $all := slice -}}
  <header class="section-intro">
    <p class="label">Watchlist</p>
    <h1>{{ .Title }}</h1>
    {{ with .Content }}<div class="section-copy">{{ . }}</div>{{ end }}
  </header>

  <section class="watch-index" aria-labelledby="by-year">
    <h2 id="by-year">By year</h2>
    <ol class="year-list">
      {{- range $pages }}
      {{- $entries := partial "watchlist/entries.html" .Params.year }}
      {{- $all = $all | append $entries }}
      <li class="year-row">
        <a class="year-link" href="{{ .RelPermalink }}">{{ .Params.year }}</a>
        {{ partial "watchlist/fact-row.html" (dict "entries" $entries "compact" true) }}
      </li>
      {{- end }}
    </ol>
  </section>

  {{- $top := slice -}}
  {{- range where $all "rating" "ge" 9 -}}
    {{- $top = $top | append (merge . (dict "sortkey" (printf "%04.1f|%s|%03d" (float .rating) .year (sub 999 .n)))) -}}
  {{- end }}
  {{- with $top }}
  <section class="watch-index" aria-labelledby="top-rated">
    <h2 id="top-rated">All-time top rated</h2>
    <p class="meta">Everything I rated 9 or higher.</p>
    <ol class="top-list">
      {{- range sort . "sortkey" "desc" }}
      <li class="top-item">
        {{ partial "watchlist/poster.html" (dict "entry" . "size" "strip") }}
        <a class="top-title" href="/watchlist/{{ .year }}/#e{{ .n }}">{{ .title }}</a>
        <p class="meta">{{ .year }} · {{ cond (eq .kind "movie") "Movie" "Series" }}</p>
        {{ partial "watchlist/rating-bar.html" .rating }}
      </li>
      {{- end }}
    </ol>
  </section>
  {{- end }}

  {{- $reviews := slice -}}
  {{- range $all }}{{ if .review }}{{ $reviews = $reviews | append (merge . (dict "sortkey" (printf "%s|%03d" .year .n))) }}{{ end }}{{ end }}
  {{- with $reviews }}
  <section class="watch-index" aria-labelledby="written-reviews">
    <h2 id="written-reviews">Written reviews</h2>
    <ol class="review-list">
      {{- range sort . "sortkey" "desc" }}
      <li class="review-item">
        <a class="review-title" href="/watchlist/{{ .year }}/#e{{ .n }}">{{ .title }}</a>
        <p class="meta">{{ .year }} · {{ .rating }}/10 · {{ .where }}</p>
        <p class="review-excerpt">{{ (.quote | default (index (split .review "\n\n") 0)) | markdownify | plainify | truncate 240 }}</p>
      </li>
      {{- end }}
    </ol>
  </section>
  {{- end }}
{{ end }}
```

- [ ] **Step 4: Style the index**

Append to `assets/css/components/watchlist.css`:

```css
/* /watchlist/ index */
.watch-index { margin-bottom: 3rem; }
.watch-index > h2 { font-size: 1.5rem; padding-top: 0.4em; border-top: 1px solid var(--ink); }
.watch-index > .meta { margin-top: -0.25rem; }

.year-list, .top-list, .review-list { list-style: none; margin: 0; padding: 0; }
.year-row {
  display: grid;
  grid-template-columns: 5rem minmax(0, 1fr);
  align-items: center;
  column-gap: 16px;
  padding: 12px 0;
  border-bottom: 1px solid var(--rule);
}
.year-link { font-size: 1.5rem; font-variant-numeric: tabular-nums; text-decoration-color: var(--rule); }

.top-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 24px 20px;
}
.top-item { display: flex; flex-direction: column; gap: 6px; }
.top-item .poster-strip { width: 100%; max-width: 120px; }
.top-title { font-size: 1rem; line-height: 1.3; text-decoration-color: var(--rule); }
.top-item .meta { margin: 0; }
.top-item .rating { justify-self: start; padding-top: 0; }
.top-item .rating-bar { width: 3.5rem; }

.review-item { padding: 14px 0; border-bottom: 1px solid var(--rule); }
.review-title { font-size: 1.25rem; text-decoration-color: var(--rule); }
.review-item .meta { margin: 2px 0 6px; }
.review-excerpt { margin: 0; max-width: var(--measure); color: var(--muted); }

@media (max-width: 599px) {
  .year-row { grid-template-columns: 1fr; row-gap: 6px; }
  .top-list { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
```

- [ ] **Step 5: Add the TMDB credit to the footer**

Replace `layouts/partials/footer.html` with:

```go-html-template
<footer class="site-footer">
  <p>A more professional side of me lives at <a href="https://bobby.dioriza.com">bobby.dioriza.com</a>.</p>
  <p class="meta">Posters and film data from <a href="https://www.themoviedb.org/">TMDB</a>. This product uses the TMDB API but is not endorsed or certified by TMDB.</p>
</footer>
```

- [ ] **Step 6: Offset anchors under the sticky mobile bar**

In `assets/css/layout.css`, inside the existing `@media (max-width: 899px) { … }` block, add this line just before the block's closing `}`:

```css
  [id] { scroll-margin-top: 4.5rem; }
```

- [ ] **Step 7: Run the tests to verify they pass**

Run: `.venv/bin/python -m unittest tests.test_watchlist_pages -v`
Expected: 20 tests OK.

Run: `.venv/bin/python -m unittest discover -s tests -t .`
Expected: every test passes. `test_templates` may still contain an assertion that the watchlist index uses the generic archive (`archive-row`). If so, delete that assertion and name it in the report.

- [ ] **Step 8: Commit**

```bash
git add layouts/watchlist/list.html layouts/partials/footer.html assets/css tests
git commit -m "Add watchlist index with top rated, written reviews and TMDB credit

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 7: TMDB data pass (needs the user's token)

This task is data work done by the controller, not a code task. It needs `.env` with `TMDB_TOKEN=<API Read Access Token>`, which the user adds themselves; the token is never pasted in chat. Check with `test -s .env && grep -q '^TMDB_TOKEN=.' .env`, which prints nothing. If the check fails, stop and ask the user to create `.env`.

**Files:**
- Modify: `data/watchlist/*.yaml` (adds `tmdb`, and `imdb` where TMDB knows it)
- Create: `assets/posters/*.jpg`

- [ ] **Step 1: Resolve ids**

```bash
.venv/bin/python scripts/find_tmdb.py
```

Expected: one line per resolved entry, `CHECK` blocks for the rest, and a final `resolved N, needs a manual check M` line.

- [ ] **Step 2: Settle every `CHECK`**

For each `CHECK`, pick the right candidate using the watch year, the venue (cinema means a release that year) and the title. Write `tmdb: movie/<id>` or `tmdb: tv/<id>` into that entry in `data/watchlist/<year>.yaml`. If none of the candidates fits, search TMDB by hand for the right id; the `client.get("/search/...")` call in a Python shell works for this. If a title is still genuinely uncertain, list it for the user and leave it without `tmdb`. Its row will show the initials fallback.

- [ ] **Step 3: Download posters and fill IMDb ids**

```bash
.venv/bin/python scripts/fetch_posters.py
ls assets/posters | wc -l
du -sh assets/posters
```

Expected: one poster per distinct `tmdb` id, about 30 KB each.

- [ ] **Step 4: Verify the data is unchanged and the pages use posters**

```bash
.venv/bin/python -m unittest discover -s tests -t .
grep -c 'poster-fallback' <(tools/hugo/hugo --quiet --destination "$TMPDIR/wl" >/dev/null && cat "$TMPDIR/wl/watchlist/2026/index.html")
```

Expected: every test passes (the counts and averages from Task 2 hold). The fallback count equals the number of 2026 entries left without `tmdb`.

- [ ] **Step 5: Commit**

```bash
git add data/watchlist assets/posters
git commit -m "Add TMDB ids and posters for every watchlist entry

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 8: Cleanup, deploy safety and verification

**Files:**
- Create: `vercel.json`
- Modify:
  - `layouts/_default/taxonomy.html` (no pagination)
  - `assets/css/components/archive.css` (drop `.pagination`)
  - `README.md` (new watchlist workflow)
  - `tests/test_templates.py` and `tests/test_urls.py` (new assertions)
- Delete: `layouts/partials/pagination.html`, `scripts/import_wordpress.py`, `scripts/rename_sections.py`

**Interfaces:** none new.

- [ ] **Step 1: Write the failing tests**

Append to `tests/test_templates.py`, inside `class ArchiveTemplateTest`:

```python
    def test_taxonomy_lists_every_page_without_pagination(self):
        html = site.read("/categories/movies-and-series/")
        self.assertEqual(len(re.findall(r'<li class="archive-row">', html)), 8)
        self.assertNotIn('class="pagination"', html)
```

Append to `tests/test_urls.py`, as a new test class at the end of the file before `if __name__ == "__main__":` (add `import json` at the top if it is missing):

```python
class VercelRedirectTest(unittest.TestCase):
    def test_old_section_feeds_redirect(self):
        config = json.loads((site.ROOT / "vercel.json").read_text(encoding="utf-8"))
        redirects = {r["source"]: r["destination"] for r in config["redirects"]}
        self.assertEqual(redirects, {
            "/reviews/index.xml": "/watchlist/index.xml",
            "/itineraries/index.xml": "/trips/index.xml",
            "/thoughts/index.xml": "/notes/index.xml",
        })
        self.assertTrue(all(r["permanent"] for r in config["redirects"]))
        self.assertEqual(set(config), {"redirects"})
```

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m unittest tests.test_templates tests.test_urls -v`
Expected: `test_old_section_feeds_redirect` errors (no `vercel.json`). `test_taxonomy_lists_every_page_without_pagination` may already pass, since there are exactly 8 pages, which is the page size. It must still pass after the fix.

- [ ] **Step 3: Remove taxonomy pagination**

Replace `layouts/_default/taxonomy.html` with:

```go-html-template
{{ define "main" }}
  <header class="section-intro">
    <p class="label">{{ .Data.Plural | humanize }}</p>
    <h1>{{ .Title }}</h1>
  </header>
  {{ partial "archive.html" (dict "pages" .Pages.ByDate.Reverse) }}
{{ end }}
```

```bash
grep -rn 'pagination' layouts || git rm -q layouts/partials/pagination.html
```

In `assets/css/components/archive.css`, delete the whole `.pagination { … }` rule.

- [ ] **Step 4: Add `vercel.json`**

```json
{
  "redirects": [
    { "source": "/reviews/index.xml", "destination": "/watchlist/index.xml", "permanent": true },
    { "source": "/itineraries/index.xml", "destination": "/trips/index.xml", "permanent": true },
    { "source": "/thoughts/index.xml", "destination": "/notes/index.xml", "permanent": true }
  ]
}
```

`vercel.json` contains only `redirects`, so Vercel keeps detecting Hugo and keeps the build settings configured in its dashboard.

- [ ] **Step 5: Retire the one-off scripts**

```bash
git rm -q scripts/import_wordpress.py scripts/rename_sections.py
grep -rn 'import_wordpress\|rename_sections' README.md scripts tests || true
```

Remove any README lines that mention `import_wordpress.py` (and its `data/wordpress/` note). Keep `migrate_watchlist.py`; the spec names it, and it documents how the data was produced.

- [ ] **Step 6: Document the new watchlist workflow in the README**

In `README.md`, replace the paragraph or list that tells you to add watchlist entries by editing `content/watchlist/…` with:

````markdown
### Adding a watched title

1. Append an entry to `data/watchlist/<year>.yaml` (list order is watch order):

   ```yaml
     - title: Pulang Kampung
       kind: movie          # movie | series
       rating: 7.5          # 0–10, half steps
       where: Plaza Senayan XXI
   ```

   Optional fields: `label` (e.g. "Season 2"), `link` (overrides the outbound link), `review` (Markdown, use `|`), `quote`.
2. Look up the TMDB id and poster (needs `TMDB_TOKEN` in `.env`, see `.env.example`):

   ```bash
   .venv/bin/python scripts/find_tmdb.py <year>
   .venv/bin/python scripts/fetch_posters.py
   ```

3. Commit the YAML and the new file in `assets/posters/`.

A new year needs `content/watchlist/<year>.md` with front matter only (copy the previous year's file and change `title`, `date`, `slug`, `year`, `years`, `summary`, and drop `aliases`).
````

- [ ] **Step 7: Run the full suite and a minified build**

```bash
.venv/bin/python -m unittest discover -s tests -t .
tools/hugo/hugo --gc --minify --destination "$TMPDIR/phase2-min" 2>&1 | tail -5
```

Expected: every test passes, and the build shows no `WARN` or `ERROR` lines.

- [ ] **Step 8: Commit**

```bash
git add -A layouts assets/css vercel.json README.md scripts tests
git commit -m "Drop taxonomy pagination, redirect old feeds and retire one-off scripts

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

- [ ] **Step 9: Browser verification (controller)**

Start the `blog` preview (`.claude/launch.json`). Check `/watchlist/`, `/watchlist/2026/` and `/watchlist/2023/` at 1280px, 375px and 320px, in both day and night:

- No horizontal scroll at 320px.
- Posters load. Any entry without a poster shows its initials block, and the layout does not collapse.
- Keyboard only:
  - Filter: All, Movies, Series. The status shows "Showing 10 of 28" for Movies on 2026.
  - Sort by Rating puts the 8.5s and 9s first, with their watch numbers kept.
  - "Read review" opens and closes the review, with `aria-expanded` following.
  - Focus is visible on every control.
- `/watchlist/2026/#e<n>` for the AoT row opens with the review expanded, and on mobile the row is not hidden under the sticky bar.
- With JavaScript disabled: no controls and no toggle buttons, and all reviews are visible.
- Contrast: rating number, meta text and fallback initials in both themes.

Fix any finding in this task before finishing. Note what was checked in the ledger.

- [ ] **Step 10: Vercel preview check (after the branch is pushed, with the user)**

After the user opens the PR, confirm that the Vercel preview build succeeds. Image processing (WebP) runs on Vercel's Hugo, so a failure there is the main deploy risk. If it fails on WebP, switch `poster.html` to JPEG only (drop the `<source>` and the WebP resize) and push again.
