# Redesign Phase 4: Home Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the home page's flat "Latest" archive list with three blocks built from data the other sections already expose:
1. **Recently watched:** the last 6 watched titles.
2. **Latest review:** the newest written review, with a pull quote.
3. **Latest trip + Notes:** two columns.

**Architecture:** Two small data partials return values and render nothing; the templates use them.
- `home/recent.html` returns the newest 6 watchlist entries.
- `home/latest-review.html` returns the newest entry with a `review`.

The trips index's sorting moves into `trips/sorted.html`, so `/trips/` and the home page pick the same "latest trip". Everything renders without JavaScript, and nothing new is fetched at build time.

**Tech Stack:** Hugo extended 0.159.1 templates, plain CSS, Python `unittest` over the built site.

## Global Constraints

- Hugo: exactly `0.159.1` extended, `tools/hugo/hugo`. Use `hugo.Data`, not `.Site.Data` (its WARN fails `test_build`).
- Branch: work on `redesign/phase-4-home`. Never commit to `main`, and never push without the user.
- No generic AI tropes:
  - no gradients and no icon card rows;
  - no filler or marketing copy;
  - no invented numbers: every rating, year and date comes from data or front matter;
  - section labels are plain ("Recently watched", "Latest review", "Latest trip", "Notes").
- Contrast and focus: every text/background pair meets WCAG AA. Focus is always visible (the global `:focus-visible`, 2px `--accent`, 3px offset).
- Tokens and fonts: use the existing tokens in `assets/css/tokens.css`. Newsreader for headings and quotes; Instrument Sans for labels, meta and numbers (`tabular-nums`).
- Layout:
  - No horizontal scroll at 320px.
  - On mobile, a 16px gutter and the sticky top bar below 900px.
  - The main column stays `max-width: 760px`.
- Images: posters reuse `partial "watchlist/poster.html"`, and trip images reuse `partial "trips/photo-or-fallback.html"`. Images inside a link whose text already names the item get `alt=""`.
- Every URL in `tests/fixtures/old-urls.txt` still resolves.
- Tests: `.venv/bin/python -m unittest discover -s tests -t .`.
- Commit messages end with a blank line, then `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Decisions

1. **"Current year".** The current year is the newest key in `hugo.Data.watchlist`, which is 2026 today, not the build date.
   - "Recently watched" is that year's entries in descending `n` (latest watched first), up to 6.
   - If the year has fewer than 6, the list is topped up from the previous year, again in descending `n`.
   - Each card links to its row on the year page (`/watchlist/<year>/#e<n>`).
2. **"Latest review".** This is the newest entry with a `review`, scanning years newest first and `n` descending. Today that is Attack on Titan (2026, #27).
   - The pull quote is `quote` if set. Otherwise it is the review's first sentence, after `markdownify | plainify`, matched with `^.*?[.!?](\s|$)`, then trimmed.
   - If the review has no sentence end, the quote is the whole plain review truncated at 200 characters.
3. **Rating chip.** It shows the number only, styled like a small tag: Instrument Sans, `tabular-nums`, `--ink` on `--bar-track`. It reads "Rated 9 out of 10" to screen readers through visually hidden text. No color carries meaning by itself.
4. **Page heading.** The home `h1` stays the site intro line (`site.Params.intro`). Each block gets an `h2`.
5. **The old "Latest" list is removed from home.** `archive.html` stays, because sections and taxonomies still use it.
6. **Notes.** The Notes column lists the latest 3 notes by `.Date`, each with its year, plus a "All notes →" link.

## File Structure

| Path | Responsibility |
|---|---|
| `layouts/partials/home/recent.html` | Returns up to 6 newest entries (Decision 1) |
| `layouts/partials/home/latest-review.html` | Returns the newest reviewed entry plus a `pull` string (Decision 2) |
| `layouts/partials/trips/sorted.html` | Returns trips sorted newest first as `dict "page" "trip"`, plus `lead`; `/trips/` and home both use it |
| `layouts/partials/home/rating-chip.html` | Number chip with visually hidden "Rated … out of 10" |
| `layouts/index.html` | Home page |
| `layouts/trips/list.html` | Switches to `trips/sorted.html` (no visible change) |
| `assets/css/components/home.css` | All home styles |
| `tests/test_home.py` | Home tests |

`layouts/partials/head/css.html` gets `"css/components/home.css"` appended.

---

### Task 1: Recently watched and Latest review

**Files:**
- Create: `layouts/partials/home/recent.html`
- Create: `layouts/partials/home/latest-review.html`
- Create: `layouts/partials/home/rating-chip.html`
- Create: `assets/css/components/home.css`
- Modify: `layouts/index.html`
- Modify: `layouts/partials/head/css.html`
- Test: `tests/test_home.py`
- Test: `tests/test_templates.py::test_home_lists_recent_posts_without_pages`. Rewrite it so it still checks that home links to `/watchlist/2026/` and that `/about/` is not listed. Do not delete it.

**Interfaces:**
- Consumes: `partial "watchlist/entries.html" "<year>"` returns entries with `title`, `kind`, `rating`, `where`, `n`, `year`, `url`, and optional `tmdb`/`review`/`quote`; `partial "watchlist/poster.html" (dict "entry" $e "size" "strip"|"thumb")`.
- Produces:
  - `partial "home/recent.html" .` returns a slice of entries;
  - `partial "home/latest-review.html" .` returns `dict "entry" $e "pull" $text`, or `false`;
  - `partial "home/rating-chip.html" $rating`.

- [ ] **Step 1: Write the failing tests**

```python
"""Home page blocks."""
import re
import unittest

from tests import site


def section(html, label_id):
    return re.search(rf'<section class="home-block[^"]*" aria-labelledby="{label_id}">(.*?)</section>', html, re.S).group(1)


class RecentTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/")
        self.block = section(self.html, "recent-title")

    def test_heading_and_year_link(self):
        self.assertIn('<h2 id="recent-title">Recently watched</h2>', self.block)
        self.assertIn('<a class="more" href="/watchlist/2026/">2026 watchlist →</a>', self.block)

    def test_six_newest_entries_latest_first(self):
        links = re.findall(r'<a class="recent-card" href="/watchlist/(\d{4})/#e(\d+)">', self.block)
        self.assertEqual(links, [("2026", str(n)) for n in (28, 27, 26, 25, 24, 23)])

    def test_card_content(self):
        card = re.search(r'<li class="recent-item">(.*?)</li>', self.block, re.S).group(1)
        self.assertIn("Pulang Kampung", card)
        self.assertRegex(card, r'<span class="rating-chip"><span class="visually-hidden">Rated </span>[0-9.]+<span class="visually-hidden"> out of 10</span></span>')
        self.assertRegex(card, r'class="recent-where meta">[^<]+<')
        self.assertRegex(card, r'<img [^>]*alt=""')


class LatestReviewTest(unittest.TestCase):
    def setUp(self):
        self.block = section(site.read("/"), "review-title")

    def test_latest_review_is_attack_on_titan(self):
        self.assertIn('<h2 id="review-title">Latest review</h2>', self.block)
        self.assertIn("Attack on Titan: Complete Series (2013–2023)", self.block)
        self.assertIn('href="/watchlist/2026/#e27"', self.block)
        self.assertIn(">Read the review →</a>", self.block)

    def test_pull_quote_is_first_sentence(self):
        quote = re.search(r'<blockquote class="pull">\s*<p>(.*?)</p>', self.block, re.S).group(1)
        self.assertTrue(quote.startswith("Years after its release"), quote)
        self.assertTrue(quote.rstrip().endswith((".", "!", "?")), quote)
        self.assertNotIn("<", quote)
```

- [ ] **Step 2: Run them to verify they fail**

Run `.venv/bin/python -m unittest tests.test_home -v`. Expected: an error, because there is no `home-block` section yet.

- [ ] **Step 3: `layouts/partials/home/recent.html`**

```go-html-template
{{- $years := slice -}}
{{- range $k, $_ := hugo.Data.watchlist }}{{ $years = $years | append $k }}{{ end -}}
{{- $years = sort $years "value" "desc" -}}
{{- $out := slice -}}
{{- range $years -}}
  {{- if lt (len $out) 6 -}}
    {{- $entries := partial "watchlist/entries.html" . -}}
    {{- range sort $entries "n" "desc" -}}
      {{- if lt (len $out) 6 }}{{ $out = $out | append . }}{{ end -}}
    {{- end -}}
  {{- end -}}
{{- end -}}
{{- return $out -}}
```

- [ ] **Step 4: `layouts/partials/home/latest-review.html`**

```go-html-template
{{- $years := slice -}}
{{- range $k, $_ := hugo.Data.watchlist }}{{ $years = $years | append $k }}{{ end -}}
{{- $found := false -}}
{{- range sort $years "value" "desc" -}}
  {{- if not $found -}}
    {{- range sort (partial "watchlist/entries.html" .) "n" "desc" -}}
      {{- if and (not $found) .review }}{{ $found = . }}{{ end -}}
    {{- end -}}
  {{- end -}}
{{- end -}}
{{- $result := false -}}
{{- with $found -}}
  {{- $pull := .quote | default "" -}}
  {{- if not $pull -}}
    {{- $plain := .review | markdownify | plainify | htmlUnescape | strings.TrimSpace -}}
    {{- $first := index (findRE `^[\s\S]*?[.!?](\s|$)` $plain 1) 0 | default "" -}}
    {{- $pull = cond (ne $first "") (strings.TrimSpace $first) (truncate 200 $plain) -}}
  {{- end -}}
  {{- $result = dict "entry" . "pull" $pull -}}
{{- end -}}
{{- return $result -}}
```

- [ ] **Step 5: `layouts/partials/home/rating-chip.html`**

```go-html-template
<span class="rating-chip"><span class="visually-hidden">Rated </span>{{ . }}<span class="visually-hidden"> out of 10</span></span>
```

- [ ] **Step 6: `layouts/index.html`.** Replace the whole file:

```go-html-template
{{ define "main" }}
  {{- $recent := partial "home/recent.html" . -}}
  {{- $review := partial "home/latest-review.html" . -}}
  <header class="home-head">
    <h1>{{ site.Params.intro }}</h1>
  </header>

  {{- with $recent }}{{ $year := (index . 0).year }}
  <section class="home-block" aria-labelledby="recent-title">
    <div class="home-block-head">
      <h2 id="recent-title">Recently watched</h2>
      {{ with site.GetPage (printf "/watchlist/%s" $year) }}<a class="more" href="{{ .RelPermalink }}">{{ $year }} watchlist →</a>{{ end }}
    </div>
    <ol class="recent-list">
      {{- range . }}
      <li class="recent-item">
        <a class="recent-card" href="/watchlist/{{ .year }}/#e{{ .n }}">
          {{ partial "watchlist/poster.html" (dict "entry" . "size" "strip") }}
          <span class="recent-title">{{ .title }}</span>
        </a>
        {{ partial "home/rating-chip.html" .rating }}
        <span class="recent-where meta">{{ .where }}</span>
      </li>
      {{- end }}
    </ol>
  </section>
  {{- end }}

  {{- with $review }}{{ $e := .entry }}
  <section class="home-block home-review" aria-labelledby="review-title">
    <h2 id="review-title">Latest review</h2>
    <div class="review-feature">
      {{ partial "watchlist/poster.html" (dict "entry" $e "size" "strip") }}
      <div>
        <blockquote class="pull">
          <p>{{ .pull }}</p>
        </blockquote>
        <p class="review-feature-title">{{ $e.title }} {{ partial "home/rating-chip.html" $e.rating }}</p>
        <p><a href="/watchlist/{{ $e.year }}/#e{{ $e.n }}">Read the review →</a></p>
      </div>
    </div>
  </section>
  {{- end }}
{{ end }}
```

Check `watchlist/poster.html`: its `<img>` must already have `alt=""`, and its fallback must be `aria-hidden`. The test asserts `alt=""`. If the partial renders a non-empty alt, fix the partial, not the test.

- [ ] **Step 7: `assets/css/components/home.css`**

```css
.home-head h1 { font-size: clamp(1.75rem, 4vw, 2.5rem); line-height: 1.15; margin: 0 0 2.5rem; max-width: 22ch; }
.home-block { margin: 0 0 3rem; }
.home-block h2 { font-size: 1.375rem; margin: 0; }
.home-block-head { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; border-top: 1px solid var(--ink); padding-top: 10px; margin-bottom: 14px; }
.home-review h2 { border-top: 1px solid var(--ink); padding-top: 10px; margin-bottom: 14px; }
.more { font-family: var(--sans); font-size: 0.875rem; white-space: nowrap; }

.recent-list { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(6, minmax(0, 1fr)); gap: 14px 12px; }
.recent-card { display: block; color: var(--ink); text-decoration: none; }
.recent-card .poster-strip { width: 100%; }
.recent-title { display: block; margin-top: 6px; font-size: 0.9375rem; line-height: 1.25; }
.recent-card:hover .recent-title { color: var(--accent); text-decoration: underline; }
.recent-where { display: block; font-size: 0.75rem; margin-top: 2px; overflow-wrap: anywhere; }

.rating-chip { display: inline-block; margin-top: 4px; padding: 1px 6px; font-family: var(--sans); font-size: 0.75rem; font-weight: 600; font-variant-numeric: tabular-nums; color: var(--ink); background: var(--bar-track); }

.review-feature { display: grid; grid-template-columns: 120px minmax(0, 1fr); gap: 20px; align-items: start; }
.pull { margin: 0 0 12px; padding: 0; border: 0; font-family: var(--serif); font-size: 1.375rem; line-height: 1.4; }
.pull p { margin: 0; }
.pull p::before { content: "“"; }
.pull p::after { content: "”"; }
.review-feature-title { margin: 0 0 6px; font-family: var(--sans); font-size: 0.9375rem; }

@media (max-width: 899px) {
  .recent-list { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media (max-width: 479px) {
  .recent-list { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .review-feature { grid-template-columns: 80px minmax(0, 1fr); gap: 14px; }
  .pull { font-size: 1.125rem; }
}
```

- [ ] **Step 8:** Append `"css/components/home.css"` to the file list in `layouts/partials/head/css.html`. Run the full suite. Rewrite `test_home_lists_recent_posts_without_pages` (see Files).

- [ ] **Step 9: Commit** with the message "Add recently watched and latest review to home".

---

### Task 2: Latest trip and Notes

**Files:**
- Create: `layouts/partials/trips/sorted.html`
- Modify: `layouts/trips/list.html` (use it; no visible change)
- Modify: `layouts/index.html` (two-column block)
- Modify: `assets/css/components/home.css`
- Test: `tests/test_home.py` (add `TripNotesTest`); `tests/test_trips.py` must stay green unchanged.

**Interfaces:**
- Produces: `partial "trips/sorted.html" (site.GetPage "/trips").RegularPages` returns `dict "trips" (slice of dict "page" "trip") "lead" (dict "page" "trip" | false)`. The `lead` is the first trip that is not cancelled.

- [ ] **Step 1: Write the failing tests**

```python
class TripNotesTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/")

    def test_latest_trip(self):
        block = section(self.html, "trip-title")
        self.assertIn('<h2 id="trip-title">Latest trip</h2>', block)
        self.assertIn('href="/trips/umroh-2024/"', block)
        self.assertIn("Umroh 2024", block)
        self.assertIn("Saudi Arabia · October 2024", block)
        self.assertIn('<div class="trip-band trip-band-lead" aria-hidden="true"><span>Madinah &amp; Mecca</span></div>', block)

    def test_latest_three_notes_with_year(self):
        block = section(self.html, "notes-title")
        items = re.findall(r'<li><a href="(/notes/[^"]+/)">([^<]+)</a>\s*<span class="meta">(\d{4})</span></li>', block)
        self.assertEqual(len(items), 3)
        self.assertEqual([y for _, _, y in items], sorted([y for _, _, y in items], reverse=True))
        self.assertIn('<a class="more" href="/notes/">All notes →</a>', block)

    def test_two_columns_wrapper(self):
        self.assertRegex(self.html, r'<div class="home-split">\s*<section class="home-block" aria-labelledby="trip-title">')

    def test_old_latest_list_is_gone(self):
        self.assertNotIn('class="archive-row"', self.html)
```

- [ ] **Step 2: Run them, and confirm they fail.**

- [ ] **Step 3: `layouts/partials/trips/sorted.html`.** Move the sort out of `layouts/trips/list.html`, keeping its key:

```go-html-template
{{- $trips := slice -}}
{{- range . -}}
  {{- $t := partial "trips/trip.html" . -}}
  {{- $trips = $trips | append (dict "page" . "trip" $t "key" (printf "%s|%s" (cond (ne .Params.start nil) (string .Params.start) (.Date.Format "2006-01-02")) .Title)) -}}
{{- end -}}
{{- $trips = sort $trips "key" "desc" -}}
{{- $lead := false -}}
{{- range $trips }}{{ if and (not $lead) (not .trip.cancelled) }}{{ $lead = . }}{{ end }}{{ end -}}
{{- return dict "trips" $trips "lead" $lead -}}
```

In `layouts/trips/list.html`, replace its first four lines with these, and leave the rest unchanged:

```go-html-template
  {{- $sorted := partial "trips/sorted.html" .RegularPages -}}
  {{- $trips := $sorted.trips -}}{{- $lead := $sorted.lead -}}
```

- [ ] **Step 4: Append to `layouts/index.html`**, inside `define "main"`, after the review block:

```go-html-template
  {{- $lead := (partial "trips/sorted.html" (site.GetPage "/trips").RegularPages).lead -}}
  {{- $notes := first 3 (where site.RegularPages "Type" "notes").ByDate.Reverse -}}
  <div class="home-split">
    {{- with $lead }}{{ $p := .page }}
    <section class="home-block" aria-labelledby="trip-title">
      <h2 id="trip-title">Latest trip</h2>
      <a href="{{ $p.RelPermalink }}" aria-hidden="true" tabindex="-1">{{ partial "trips/photo-or-fallback.html" (dict "page" $p "size" "lead") }}</a>
      <h3><a href="{{ $p.RelPermalink }}">{{ $p.Title }}</a></h3>
      <p class="meta">{{ $p.Params.country }} · {{ (time.AsTime $p.Params.start).Format "January 2006" }}</p>
    </section>
    {{- end }}
    {{- with $notes }}
    <section class="home-block" aria-labelledby="notes-title">
      <h2 id="notes-title">Notes</h2>
      <ul class="home-notes">
        {{- range . }}
        <li><a href="{{ .RelPermalink }}">{{ .Title }}</a> <span class="meta">{{ .Date.Format "2006" }}</span></li>
        {{- end }}
      </ul>
      {{ with site.GetPage "/notes" }}<a class="more" href="{{ .RelPermalink }}">All notes →</a>{{ end }}
    </section>
    {{- end }}
  </div>
```

- [ ] **Step 5: CSS (append)**

```css
.home-split { display: grid; grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); gap: 32px; }
.home-split h2 { border-top: 1px solid var(--ink); padding-top: 10px; margin-bottom: 14px; }
.home-split > section > a[aria-hidden] { display: block; text-decoration: none; }
.home-split .trip-band-lead { aspect-ratio: 16 / 9; font-size: clamp(1.75rem, 4vw, 2.5rem); padding: 16px 18px; }
.home-split h3 { font-size: 1.25rem; margin: 12px 0 2px; }
.home-notes { list-style: none; margin: 0 0 12px; padding: 0; }
.home-notes li { padding: 8px 0; border-bottom: 1px solid var(--rule); }
.home-notes .meta { font-variant-numeric: tabular-nums; }
@media (max-width: 899px) { .home-split { grid-template-columns: minmax(0, 1fr); gap: 0; } }
```

- [ ] **Step 6: Run the full suite.** `tests/test_trips.py` must pass unchanged. Then commit with the message "Add latest trip and notes to home; share trip sorting".

---

### Task 3: Verification

- [ ] **Step 1:** Run the full suite plus `tools/hugo/hugo --gc --minify --logLevel warn --destination "$TMPDIR/p4"`, and check there are 0 WARN lines.
- [ ] **Step 2: Browser check (controller).** Check `/` at 1280px, 375px and 320px, in day and night themes.
  - No horizontal scroll.
  - The recent grid reflows from 6 to 3 to 2 columns.
  - The pull quote is readable.
  - The split becomes one column below 900px.
  - Tabbing reaches every card and link with visible focus, in a sensible order.
- [ ] **Step 3: Spec verification list (all phases).** Run the old-URL check (`tests/test_urls.py`), and walk through a keyboard-only pass of the skip link, nav, filter/sort, review toggle and day index.
- [ ] **Step 4:** Check the Vercel preview after the user pushes.
