# Redesign Phase 5: Desktop Width Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** On wide desktop screens, stop leaving most of the right side empty.
- List pages (Home, `/watchlist/`, the watchlist year pages, `/trips/`) widen to 1200px and use the room with more columns.
- Reading pages (notes, about, trip pages, taxonomy lists) keep the current 760px reading width.
- Nothing changes below 900px.

**Architecture:**
- A centred frame of up to `--wide-w` (1200px) sits in the space right of the sidebar.
- Inside the frame, `main` defaults to `--read-w` (760px), aligned to the frame's left edge.
- A template opts into the full frame width by defining a `main-class` block that adds `main-wide`.
- Each wide page gets its own layout from 1400px viewport width up:
  - Home: three lower columns.
  - Year page: a sticky aside holding the title, facts and controls.
  - `/trips/`: the lead trip beside the year lists.

**Tech Stack:** Hugo extended 0.159.1 templates, plain CSS, Python `unittest` over the built site.

## Global Constraints

- Hugo: exactly `0.159.1` extended, `tools/hugo/hugo`. Use `hugo.Data`, not `.Site.Data`; its WARN fails `test_build`.
- Branch: `redesign/phase-5-desktop-width`. Never commit to `main`, and never push without the user.
- No generic AI tropes: no gradients, no icon card rows, no filler or marketing copy, no invented numbers. Section labels stay as they are.
- Contrast and focus: every text/background pair meets WCAG AA. Focus stays visible (the global `:focus-visible` is a 2px `--accent` outline with a 3px offset).
- Responsive:
  - Below 900px, everything renders exactly as before this phase: 16px gutter, sticky top bar.
  - No horizontal scroll at 320px, 375px, 1280px, 1440px or 2000px.
- Widths come from two tokens in `assets/css/tokens.css`: `--read-w: 760px` and `--wide-w: 1200px`. The number 760px must not appear anywhere else in CSS.
- The wide-layout breakpoint is `@media (min-width: 1400px)`, written literally (CSS custom media is not available).
- Reading text keeps `max-width: var(--measure)` (65ch) even on wide pages: review excerpts, `.prose`, `.section-copy`.
- DOM order is reading order. Grid placement must never put something visually before an element that comes earlier in the source, so keyboard tab order stays sensible.
- Every URL in `tests/fixtures/old-urls.txt` still resolves.
- Tests run with `.venv/bin/python -m unittest discover -s tests -t .`. Never weaken an existing assertion. If one depends on markup this phase changes on purpose, rewrite it to check the new markup with at least the same strength, and say so in the report.
- Commit messages end with a blank line, then `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Decisions

1. **The left edge stays stable.** The frame (max 1200px) is centred in the space right of the sidebar.
   - Reading pages sit at the frame's left edge, so moving between Home and a note doesn't shift the content sideways.
   - On a 2000px screen this leaves about 240px on the left of the frame. On reading pages it also leaves free space to the right of the 760px column. That is accepted, because reading width matters more there.
   - The footer spans the full frame width.
2. **The wide pages are exactly these templates:** `layouts/index.html`, `layouts/watchlist/list.html`, `layouts/watchlist/single.html` (year pages) and `layouts/trips/list.html`. Everything else stays at reading width.
3. **Home:** recent posters use a new poster size `card` (180px wide, so 360px images for 2x screens) instead of `strip`. The lower blocks (review, trip, notes) move into one `.home-lower` grid:
   - 1 column below 900px;
   - from 900px, review on its own row, then trip and notes at 3fr/2fr (the current look);
   - from 1400px, three columns at 5fr/4fr/3fr.
4. **Year page, from 1400px:**
   - Left: a 300px sticky aside holding the breadcrumb, h1, summary, year nav, fact row and controls.
   - Right: the list.
   - The aside is capped at `max-height: calc(100vh - 48px)` and scrolls on its own if it gets too tall.
5. **`/trips/`, from 1400px:**
   - The lead trip is sticky in a 5fr column on the left; the year lists are 7fr on the right.
   - If there is no lead, the years take the full width.
6. **`/watchlist/` index:** the wider frame is enough. The top-rated grid already uses `auto-fill` and gains columns by itself. No new layout.
7. **The spec gets amended:** the line in `docs/superpowers/specs/2026-12-09-blog-redesign-design.md` that says content has "a max width of about 760px" is updated to describe the two widths.

## File Structure

| Path | Change |
|---|---|
| `assets/css/tokens.css` | Add `--read-w`, `--wide-w` |
| `layouts/_default/baseof.html` | Add the `.main-frame` wrapper and the `main-class` block |
| `assets/css/layout.css` | Frame, `.main`, `.main-wide` and footer widths |
| `layouts/index.html`, `layouts/watchlist/list.html`, `layouts/watchlist/single.html`, `layouts/trips/list.html` | `{{ define "main-class" }} main-wide{{ end }}` |
| `layouts/partials/watchlist/poster.html` | Add the `card` size |
| `layouts/index.html`, `assets/css/components/home.css` | `.home-lower` grid (replaces `.home-split`) |
| `layouts/watchlist/single.html`, `assets/css/components/watchlist.css` | `.year-aside` and the year grid |
| `layouts/trips/list.html`, `assets/css/components/trips.css` | `.trips-index` grid |
| `tests/test_layout_width.py` | New tests |
| `docs/superpowers/specs/2026-12-09-blog-redesign-design.md` | Amend the width line |

---

### Task 1: Frame, two widths, opt-in

**Files:**
- Modify: `assets/css/tokens.css`
- Modify: `layouts/_default/baseof.html`
- Modify: `assets/css/layout.css`
- Modify: `layouts/index.html`
- Modify: `layouts/watchlist/list.html`
- Modify: `layouts/watchlist/single.html`
- Modify: `layouts/trips/list.html`
- Modify: the spec doc
- Test: `tests/test_layout_width.py`

**Interfaces:**
- Produces:
  - `<main class="main main-wide" …>` on the four wide templates, and `<main class="main" …>` everywhere else;
  - the `.main-frame` wrapper around `main` and the footer;
  - the tokens `--read-w` and `--wide-w`.

- [ ] **Step 1: Write the failing tests** in `tests/test_layout_width.py`:

```python
"""Desktop widths: wide list pages, reading-width pages."""
import re
import unittest

from tests import site

WIDE = ["/", "/watchlist/", "/watchlist/2026/", "/trips/"]
READING = ["/notes/it-project-paradox/", "/trips/tokyo-2023/", "/about/", "/notes/", "/years/2026/"]


def main_tag(path):
    return re.search(r"<main [^>]*>", site.read(path)).group(0)


class WidthOptInTest(unittest.TestCase):
    def test_wide_pages(self):
        for path in WIDE:
            with self.subTest(path=path):
                self.assertRegex(main_tag(path), r'class="?main main-wide"?[ >]')

    def test_reading_pages(self):
        for path in READING:
            with self.subTest(path=path):
                self.assertRegex(main_tag(path), r'class="?main"?[ >]')

    def test_frame_wraps_main_and_footer(self):
        html = site.read("/")
        frame = html.split('class="main-frame"', 1)[1]
        self.assertLess(frame.index("<main "), frame.index("site-footer"))


class WidthCssTest(unittest.TestCase):
    def css(self, name):
        return (site.ROOT / "assets/css" / name).read_text()

    def test_tokens(self):
        tokens = self.css("tokens.css")
        self.assertIn("--read-w: 760px;", tokens)
        self.assertIn("--wide-w: 1200px;", tokens)

    def test_no_hard_coded_760(self):
        for path in (site.ROOT / "assets/css").rglob("*.css"):
            if path.name == "tokens.css":
                continue
            with self.subTest(path=path.name):
                self.assertNotIn("760px", path.read_text())

    def test_layout_rules(self):
        layout = self.css("layout.css")
        self.assertRegex(layout, r"\.main-frame \{[^}]*max-width: var\(--wide-w\);[^}]*margin-inline: auto;")
        self.assertRegex(layout, r"\.main \{[^}]*max-width: var\(--read-w\);")
        self.assertRegex(layout, r"\.main-wide \{ max-width: none; \}")
```

- [ ] **Step 2: Run** `.venv/bin/python -m unittest tests.test_layout_width -v`. Expected: it fails.

- [ ] **Step 3: Tokens.** In `assets/css/tokens.css`, add next to `--measure` in the day `:root` block only (widths don't change with theme):

```css
  --read-w: 760px;
  --wide-w: 1200px;
```

- [ ] **Step 4: `baseof.html`.** Replace the `main-col` block with:

```go-html-template
      <div class="main-col">
        <div class="main-frame">
          <main class="main{{ block "main-class" . }}{{ end }}" id="content" tabindex="-1">
            {{ block "main" . }}{{ end }}
          </main>
          {{ partial "footer.html" . }}
        </div>
      </div>
```

- [ ] **Step 5: `layout.css`.** Replace the `.main-col`, `.main` and `.site-footer` max-width rules:

```css
.main-col { min-width: 0; padding: 48px clamp(16px, 5vw, 64px) 0; display: flex; flex-direction: column; }
.main-frame { width: 100%; max-width: var(--wide-w); margin-inline: auto; flex: 1; display: flex; flex-direction: column; }
.main { max-width: var(--read-w); width: 100%; flex: 1; }
.main-wide { max-width: none; }
```

Delete `max-width: 760px;` from `.site-footer`; the footer now spans the frame. The mobile rule `.main-col { padding: 28px 16px 0; }` stays as it is.

- [ ] **Step 6: Opt in.** Add this line as the first line of each of the four wide templates, before `{{ define "main" }}`:

```go-html-template
{{ define "main-class" }} main-wide{{ end }}
```

- [ ] **Step 7: Spec.** In `docs/superpowers/specs/2026-12-09-blog-redesign-design.md`, replace "Content sits to the right with a max width of about 760px." with:

> "Content sits in a frame up to 1200px wide, centred in the space right of the sidebar. Reading pages (notes, about, trip pages, taxonomy lists) keep a 760px column at the frame's left edge. List pages (Home, the watchlist index and year pages, the trips index) use the full frame, with extra columns from 1400px."

- [ ] **Step 8:** Run the full suite, then a `--gc --minify --logLevel warn` build, which must have 0 WARN. Commit with the message "Add a wide frame for list pages; keep reading width elsewhere".

---

### Task 2: Home uses the width

**Files:**
- Modify: `layouts/partials/watchlist/poster.html`
- Modify: `layouts/index.html`
- Modify: `assets/css/components/home.css`
- Modify: `assets/css/components/watchlist.css` (`.poster-card`)
- Test: `tests/test_layout_width.py` (add `HomeWideTest`)
- Test: `tests/test_home.py`. `test_two_columns_wrapper` asserts `<div class="home-split">`. Rewrite it for `.home-lower` holding the three sections in this order: review, trip, notes.

**Interfaces:**
- Consumes: `partial "watchlist/poster.html" (dict "entry" $e "size" "thumb"|"strip"|"card")`.
- Produces: the `card` poster size, 180×270 with 360px-wide sources.

- [ ] **Step 1: Write the failing tests.** Add to `tests/test_layout_width.py`:

```python
class HomeWideTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/")

    def test_recent_posters_use_card_size(self):
        cards = re.findall(r'<a class="recent-card"[^>]*>\s*<picture class="poster poster-card">.*?<img [^>]*width="180" height="270"', self.html, re.S)
        self.assertEqual(len(cards), 6)

    def test_lower_grid_holds_review_trip_notes_in_order(self):
        lower = self.html.split('<div class="home-lower">', 1)[1]
        ids = re.findall(r'<section class="home-block[^"]*" aria-labelledby="([a-z-]+)">', lower)
        self.assertEqual(ids, ["review-title", "trip-title", "notes-title"])
        self.assertNotIn("home-split", self.html)

    def test_three_columns_from_1400(self):
        css = (site.ROOT / "assets/css/components/home.css").read_text()
        wide = css.split("@media (min-width: 1400px)", 1)[1]
        self.assertIn(".home-lower { grid-template-columns: minmax(0, 5fr) minmax(0, 4fr) minmax(0, 3fr);", wide)
```

In `tests/test_home.py`, replace `test_two_columns_wrapper` with:

```python
    def test_lower_wrapper(self):
        self.assertRegex(self.html, r'<div class="home-lower">\s*<section class="home-block home-review" aria-labelledby="review-title">')
```

- [ ] **Step 2: Run them, and confirm they fail.**

- [ ] **Step 3: Poster size.** In `layouts/partials/watchlist/poster.html`, replace line 3:

```go-html-template
{{- $w := index (dict "thumb" 68 "strip" 120 "card" 180) $size | default 68 -}}
```

Add to `assets/css/components/watchlist.css` after `.poster-strip`:

```css
.poster-card { width: 180px; }
.poster-card.poster-fallback { font-size: 1.75rem; }
```

- [ ] **Step 4: Home template.**
  - In the recent cards, change `"size" "strip"` to `"size" "card"`.
  - Then wrap the review section, the trip section and the notes section in one `<div class="home-lower">`, and delete the `<div class="home-split">` wrapper.
  - The trip section gets `class="home-block home-trip"`; the notes section keeps `class="home-block"`.
  - Each section still sits inside its own `with`, in this order: review, trip, notes.

- [ ] **Step 5: `home.css`.**
  - Delete the `.home-split …` rules and the `.home-review h2` rule.
  - Change `.recent-card .poster-strip` to `.recent-card .poster-card`.
  - Then add:

```css
.home-lower { display: grid; grid-template-columns: minmax(0, 1fr); }
.home-lower h2 { border-top: 1px solid var(--ink); padding-top: 10px; margin-bottom: 14px; }
.home-trip > a[aria-hidden] { display: block; text-decoration: none; }
.home-trip .trip-band-lead { aspect-ratio: 16 / 9; font-size: clamp(1.75rem, 4vw, 2.5rem); padding: 16px 18px; }
.home-trip h3 { font-size: 1.25rem; margin: 12px 0 2px; }

@media (min-width: 900px) {
  .home-lower { grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); column-gap: 32px; }
  .home-lower > .home-review { grid-column: 1 / -1; }
}
@media (min-width: 1400px) {
  .recent-list { gap: 20px 20px; }
  .home-lower { grid-template-columns: minmax(0, 5fr) minmax(0, 4fr) minmax(0, 3fr); column-gap: 40px; }
  .home-lower > .home-review { grid-column: auto; }
  .review-feature { grid-template-columns: 100px minmax(0, 1fr); }
}
```

Keep `.home-notes`, `.home-notes li` and `.home-notes .meta` as they are.

- [ ] **Step 6:** Run the full suite and commit with the message "Spread home across the wide frame".

---

### Task 3: Year page aside and trips index columns

**Files:**
- Modify: `layouts/watchlist/single.html`
- Modify: `assets/css/components/watchlist.css`
- Modify: `layouts/trips/list.html`
- Modify: `assets/css/components/trips.css`
- Test: `tests/test_layout_width.py` (add `YearAsideTest`, `TripsIndexWideTest`)
- `tests/test_watchlist_pages.py`, `tests/test_trips.py` and `tests/test_templates.py` must stay green. If an assertion fails only because a wrapper `div` now sits between two elements, rewrite it per the Global Constraints rule and report it.

- [ ] **Step 1: Write the failing tests:**

```python
class YearAsideTest(unittest.TestCase):
    def test_aside_holds_head_facts_controls_before_list(self):
        html = site.read("/watchlist/2026/")
        aside = re.search(r'<div class="year-aside">(.*?)</div>\s*<h2 class="visually-hidden">Titles</h2>', html, re.S)
        self.assertIsNotNone(aside)
        block = aside.group(1)
        for needle in ('class="article-head"', 'class="fact-row', 'class="watch-controls"'):
            self.assertIn(needle, block)

    def test_css(self):
        css = (site.ROOT / "assets/css/components/watchlist.css").read_text()
        wide = css.split("@media (min-width: 1400px)", 1)[1]
        self.assertIn(".watchlist-year { display: grid; grid-template-columns: 300px minmax(0, 1fr);", wide)
        self.assertRegex(wide, r"\.year-aside \{[^}]*position: sticky;[^}]*max-height: calc\(100vh - 48px\);")


class TripsIndexWideTest(unittest.TestCase):
    def test_lead_then_years_inside_grid(self):
        html = site.read("/trips/")
        grid = html.split('<div class="trips-index">', 1)[1]
        self.assertLess(grid.index('class="trip-lead"'), grid.index('<div class="trip-years">'))
        years = grid.split('<div class="trip-years">', 1)[1]
        self.assertEqual(len(re.findall(r'<section class="trip-year"', years)), len(re.findall(r'<section class="trip-year"', html)))

    def test_css(self):
        css = (site.ROOT / "assets/css/components/trips.css").read_text()
        wide = css.split("@media (min-width: 1400px)", 1)[1]
        self.assertIn(".trips-index { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr);", wide)
        self.assertRegex(wide, r"\.trips-index > \.trip-lead \{[^}]*position: sticky;")
```

Before you write the trips test, check that the year sections in `layouts/trips/list.html` really render as `<section class="trip-year"`. If the class differs, use the real one in both the test and the CSS, and report it.

- [ ] **Step 2: Run them, and confirm they fail.**

- [ ] **Step 3: Year page markup.** In `layouts/watchlist/single.html`, wrap everything from `<header class="article-head">` through the closing `</div>` of `.watch-controls` in `<div class="year-aside">…</div>`. The `<h2 class="visually-hidden">Titles</h2>` and the `<ol class="watch-list">` stay after the wrapper, as direct children of `article.watchlist-year`.

- [ ] **Step 4: Year page CSS.** Append to `watchlist.css`:

```css
@media (min-width: 1400px) {
  .watchlist-year { display: grid; grid-template-columns: 300px minmax(0, 1fr); column-gap: 48px; align-items: start; }
  .watchlist-year > :not(.year-aside) { grid-column: 2; }
  .year-aside { grid-row: 1 / span 3; position: sticky; top: 32px; max-height: calc(100vh - 48px); overflow-y: auto; }
  .year-aside .fact-row { gap: 8px 24px; }
  .year-aside .watch-controls { flex-direction: column; align-items: flex-start; }
}
```

`grid-row: 1 / span 3` keeps the aside beside the visually-hidden h2 and the list, so it doesn't push them below. If the rendered article has a different number of direct children after the aside, set the span to that count and report it.

- [ ] **Step 5: Trips index markup.** In `layouts/trips/list.html`, after the `</header>`, wrap the lead `with` block and the year sections in `<div class="trips-index">…</div>`. Inside it, wrap the year sections in `<div class="trip-years">…</div>`, after the lead.

- [ ] **Step 6: Trips index CSS.** Append to `trips.css`:

```css
@media (min-width: 1400px) {
  .trips-index { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); column-gap: 48px; align-items: start; }
  .trips-index > .trip-lead { position: sticky; top: 32px; margin: 0; }
  .trips-index > .trip-years:only-child { grid-column: 1 / -1; }
}
```

- [ ] **Step 7:** Run the full suite, then the minified build (0 WARN). Commit with the message "Give the year page an aside and the trips index two columns".

---

### Task 4: Verification (controller)

- [ ] **Step 1:** Run the full suite, the minified build (0 WARN) and `tests/test_urls.py`.
- [ ] **Step 2: Browser check** at 2000, 1440, 1280, 375 and 320, in both day and night themes:
  - No horizontal scroll anywhere.
  - 2000 and 1440:
    - Home lower blocks sit in three columns.
    - Year page: the aside stays sticky while the list scrolls.
    - `/trips/`: the lead trip stays sticky beside the years.
    - The frame is centred.
    - Reading pages share the same left edge as the wide pages.
  - 1280: the pages fall back to the 900–1399 layouts with nothing clipped.
  - 375 and 320: identical to before this phase. Compare against screenshots of `main`.
- [ ] **Step 3: Keyboard check.** On Home, the year page and `/trips/`, tab order follows the visual order and the focus ring is visible.
- [ ] **Step 4:** Ask the user before pushing.
