# Redesign Phase 3: Trips Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the six trips into page bundles with structured front matter, and render them with a trip page (hero or fallback band, summary card, sticky day index) and a trips index (lead block, grouped by year, cancelled styling). Add a `gallery` shortcode so Bobby's own photos can be dropped in later.

**Architecture:**
- Each trip moves to `content/trips/<slug>/index.md`. The summary blocks at the top of each body become front matter: `city`, `start`, `end`, `highlights`, `status`, `route`, `stays`, `booked`, and an optional `hero`.
- A `trips/trip.html` partial validates a trip with `errorf` and returns a dict of computed values: dates label, day count and year.
- Both trip templates read that dict, so every figure shown comes from front matter.
- Photos are optional everywhere. With no photos in a bundle (today's state), every page renders its fallback.

**Tech Stack:** Hugo extended 0.159.1, with templates, Hugo Pipes images, `js.Build` and `.Fragments`. Plain CSS. One small vanilla JS module. Python `unittest` over the built site.

## Global Constraints

- **Hugo:** exactly `0.159.1` extended, using `tools/hugo/hugo`. Use `hugo.Data`, not `.Site.Data`; its deprecation WARN fails `test_build`.
- **Branch:** work on `redesign/phase-3-trips`. Never commit to `main`, and never push without the user.
- **Photos:** trip photos come only from Bobby. No stock, scraped or generated images, and no placeholder photos committed to `content/`. Tests that need an image build a temporary copy of the site with `assets/posters/movie-1476928.jpg` copied into a bundle.
- **No generic AI tropes:**
  - no purple/blue gradients;
  - no icon card rows;
  - no filler copy;
  - no invented numbers: every figure (day counts, dates) is computed from front matter.
- **Contrast and focus:** every text/background pair meets WCAG AA. Focus is always visible (2px `--accent` outline, 3px offset).
- **Tokens:** use the existing tokens in `assets/css/tokens.css`. The fallback band uses `--side` / `--side-ink`.
- **Fonts:** Newsreader for headings, body and the fallback city name. Instrument Sans for labels, meta and numbers (`tabular-nums`).
- **Layout:**
  - No horizontal scroll at 320px.
  - On mobile, a 16px gutter and the sticky top bar below 900px.
  - The main column stays `max-width: 760px`.
- **Without JavaScript:** every day and every photo is visible, and the day index is plain links.
- **URLs:** every URL in `tests/fixtures/old-urls.txt` still resolves. Trip URLs (`/trips/<slug>/`) and their `aliases` are unchanged.
- **Tests:** run `.venv/bin/python -m unittest discover -s tests -t .`.
- **Commits:** messages end with a blank line, then `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Decisions

1. **Gallery syntax.** It is `{{</* gallery files="a.jpg b.jpg" caption="…" alt="…" */>}}`, not the positional form in the spec, because Hugo shortcodes cannot mix positional and named parameters. `alt` defaults to `caption`. If both are empty the build fails.
2. **Cost lines.** The summary block section (`## Tokyo Trip`, `## Umroh Trip`, …) is removed from the body once its facts are in front matter. Any price or cost line in it moves to a `## Costs` list placed right before the first `## Day` heading. The cancelled Singapore body keeps its `## Bookings` and `## Total Paid…` sections unchanged.
3. **Day index entries.** These are the page's level-2 headings whose text starts with `Day ` (`.Fragments.Headings`). Other `##` sections such as `Notes`, `Costs` and `Budget Tips` are listed after the days under a thin rule.
4. **Trips without `start`.** The cancelled trip has no travel dates. Its Dates cell is omitted, and its year for grouping comes from `.Date`.
5. **"Latest trip".** For the index lead block this is the newest trip by `start` with `status = "done"`.
6. **Images.**
   - The hero is resized to 1520px wide with a 760px `srcset`, served as WebP.
   - Gallery images use 720px plus a 360px `srcset`.
   - Index thumbnails are 160px wide (80px rendered).
   - The lead block uses 1520/760.
   - All images use `loading="lazy"`, except the hero, which uses `fetchpriority="high"`.

## File Structure

| Path | Responsibility |
|---|---|
| `content/trips/<slug>/index.md` | Six bundles (moved from `content/trips/<slug>.md`) with new front matter |
| `layouts/partials/trips/trip.html` | Validates one trip page; returns `dict` with `dates`, `days`, `year`, `cancelled` |
| `layouts/partials/trips/photo-or-fallback.html` | `<picture>` from a bundle image, or the `--side` band with the city |
| `layouts/partials/trips/summary-card.html` | Dates / Route / Stays / Booked ahead cells, omitting empty ones |
| `layouts/partials/trips/day-index.html` | Day links from `.Fragments`, then other sections |
| `layouts/partials/trips/trip-row.html` | One row on `/trips/` |
| `layouts/trips/single.html` | Trip page |
| `layouts/trips/list.html` | `/trips/` index |
| `layouts/shortcodes/gallery.html` | Bundle images → figure with WebP `srcset` and caption |
| `assets/css/components/trips.css` | All trip styles |
| `assets/js/trip-nav.js` | Highlights the current day with `IntersectionObserver` |
| `tests/test_trips.py` | Bundle, front matter, page, index, gallery and fallback tests |

`layouts/partials/head/css.html` gets `css/components/trips.css` appended to its file list.

---

### Task 1: Trips become bundles with structured front matter

**Files:**
- Move: `content/trips/<slug>.md` → `content/trips/<slug>/index.md` (six files, `git mv`)
- Modify: each bundle's front matter and its summary block section
- Create: `layouts/partials/trips/trip.html`
- Create: `tests/test_trips.py`

**Interfaces:**
- Produces: front matter fields `city` (string), `start`/`end` (TOML dates, optional only when `status = "cancelled"`), `highlights` (string), `status` (`"done"` or `"cancelled"`), `route`/`stays`/`booked` (string arrays, may be empty or absent), and optional `hero`/`hero_caption`.
- Produces: `partial "trips/trip.html" $page` returns a `dict`:
  - `dates`: a string such as `"4–11 November 2023"`, `"28 February – 3 March 2019"` or `""`;
  - `days`: an int, inclusive (`end − start + 1`), or 0;
  - `year`: a string from `start`, otherwise `.Date`;
  - `cancelled`: a bool.

**Front matter rules.** These apply to the implementer, who reads each trip's summary block and day sections:
- Keep every existing key: `title`, `date`, `draft`, `type`, `slug`, `summary`, `aliases`, `categories`, `tags`, `destinations`, `country`. Add the new keys after `country`.
- Take `start`/`end` from the summary block's **Dates** line. If the trip has no Dates line, leave them out.
- `route`:
  - Use the summary's **Route** line when there is one (Umroh).
  - Otherwise build it from the flights and the day headings, starting and ending in Jakarta.
  - Use only city names that appear in the text.
- `stays`: hotel names exactly as written in the summary block (accommodation lines), with no prices.
- `booked`: items from "Online bookings" or equivalent, with no prices. Leave it out when the trip has none.
- `highlights`: a short comma list taken from the existing `summary`. Do not write new prose.
- `status`:
  - `"cancelled"` for `cancelled-singapore-2020`;
  - `"done"` for the rest.
- `tokyo-2023` must match this example exactly (copied from the spec):

```toml
city = "Tokyo"
start = 2023-11-04
end = 2023-11-11
highlights = "Disneyland, Kawaguchiko, Coldplay"
status = "done"
route = ["Jakarta", "Bali", "Hanoi", "Tokyo", "Singapore", "Jakarta"]
stays = ["G-Stays Shinjuku", "Hotel Amanek Asakusa Ekimae"]
booked = ["Tokyo Disneyland 1-Day Passport", "Shibuya Sky", "Tokyo Subway Ticket 48h", "Coldplay at Tokyo Dome"]
```

- [ ] **Step 1: Write the failing tests**

```python
"""Trip bundles, trip pages, the trips index and the gallery shortcode."""
import pathlib
import re
import shutil
import subprocess
import tempfile
import tomllib
import unittest

from tests import site

TRIPS = ["tokyo-2018", "singapore-2019", "osaka-kyoto-2019", "cancelled-singapore-2020", "tokyo-2023", "umroh-2024"]


def front_matter(slug):
    text = (site.ROOT / "content" / "trips" / slug / "index.md").read_text(encoding="utf-8-sig")
    return tomllib.loads(text.split("+++")[1])


class BundleTest(unittest.TestCase):
    def test_every_trip_is_a_bundle(self):
        for slug in TRIPS:
            self.assertTrue((site.ROOT / "content" / "trips" / slug / "index.md").exists(), slug)
            self.assertFalse((site.ROOT / "content" / "trips" / f"{slug}.md").exists(), slug)

    def test_front_matter_fields(self):
        for slug in TRIPS:
            fm = front_matter(slug)
            for key in ("title", "slug", "summary", "aliases", "country", "city", "highlights", "status"):
                self.assertIn(key, fm, f"{slug}: {key}")
            self.assertIn(fm["status"], ("done", "cancelled"))
            if fm["status"] == "done":
                self.assertLessEqual(fm["start"], fm["end"], slug)
                self.assertGreaterEqual(len(fm["route"]), 2, slug)

    def test_tokyo_2023_matches_the_spec(self):
        fm = front_matter("tokyo-2023")
        self.assertEqual(str(fm["start"]), "2023-11-04")
        self.assertEqual(str(fm["end"]), "2023-11-11")
        self.assertEqual(fm["route"], ["Jakarta", "Bali", "Hanoi", "Tokyo", "Singapore", "Jakarta"])
        self.assertEqual(fm["stays"], ["G-Stays Shinjuku", "Hotel Amanek Asakusa Ekimae"])
        self.assertEqual(len(fm["booked"]), 4)

    def test_summary_block_section_is_gone_and_costs_kept(self):
        body = (site.ROOT / "content" / "trips" / "tokyo-2023" / "index.md").read_text(encoding="utf-8")
        self.assertNotIn("## Tokyo Trip", body)
        self.assertNotIn("summary-block", body)
        self.assertIn("## Costs", body)
        self.assertIn("Rp 1.763.156", body)
        self.assertLess(body.index("## Costs"), body.index("## Day 0"))

    def test_trip_urls_unchanged(self):
        for slug in TRIPS:
            self.assertIn("<h1", site.read(f"/trips/{slug}/"), slug)
```

- [ ] **Step 2: Run them to verify they fail**

Run `.venv/bin/python -m unittest tests.test_trips -v`. Expected: `BundleTest` fails, because the files are not bundles yet.

- [ ] **Step 3: Move the files**

```bash
for s in tokyo-2018 singapore-2019 osaka-kyoto-2019 cancelled-singapore-2020 tokyo-2023 umroh-2024; do
  mkdir -p content/trips/$s && git mv content/trips/$s.md content/trips/$s/index.md
done
```

`cancelled-singapore-2020` starts with a UTF-8 BOM. Remove it (`sed -i '' '1s/^\xEF\xBB\xBF//'`).

- [ ] **Step 4: Edit front matter and bodies** following the rules above and Decision 2.

- [ ] **Step 5: Write `layouts/partials/trips/trip.html`**

```go-html-template
{{- $p := . -}}
{{- $status := $p.Params.status | default "" -}}
{{- if not (in (slice "done" "cancelled") $status) }}{{ errorf "trip %s: status must be \"done\" or \"cancelled\"" $p.File.Path }}{{ end -}}
{{- if not $p.Params.city }}{{ errorf "trip %s: missing \"city\"" $p.File.Path }}{{ end -}}
{{- $dates := "" -}}{{- $days := 0 -}}{{- $year := $p.Date.Format "2006" -}}
{{- with $p.Params.start -}}
  {{- $s := time.AsTime . -}}
  {{- with $p.Params.end }}{{ else }}{{ errorf "trip %s: \"start\" without \"end\"" $p.File.Path }}{{ end -}}
  {{- $e := time.AsTime $p.Params.end -}}
  {{- if $e.Before $s }}{{ errorf "trip %s: \"end\" is before \"start\"" $p.File.Path }}{{ end -}}
  {{- $days = add (div ($e.Sub $s).Hours 24 | int) 1 -}}
  {{- $year = $s.Format "2006" -}}
  {{- if eq ($s.Format "2006-01") ($e.Format "2006-01") -}}
    {{- $dates = printf "%d–%s" $s.Day ($e.Format "2 January 2006") -}}
  {{- else if eq $s.Year $e.Year -}}
    {{- $dates = printf "%s – %s" ($s.Format "2 January") ($e.Format "2 January 2006") -}}
  {{- else -}}
    {{- $dates = printf "%s – %s" ($s.Format "2 January 2006") ($e.Format "2 January 2006") -}}
  {{- end -}}
{{- else -}}
  {{- if eq $status "done" }}{{ errorf "trip %s: missing \"start\"" $p.File.Path }}{{ end -}}
{{- end -}}
{{- return dict "dates" $dates "days" $days "year" $year "cancelled" (eq $status "cancelled") -}}
```

- [ ] **Step 6: Run the tests.** `BundleTest` passes. Run the full suite: `test_templates` and `test_urls` must still pass, because URLs are unchanged.

- [ ] **Step 7: Commit**

```bash
git add -A content/trips layouts/partials/trips tests/test_trips.py
git commit -m "Move trips into page bundles with structured front matter

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Trip page (hero or fallback, summary card, day index)

**Files:**
- Create: `layouts/trips/single.html`
- Create: `layouts/partials/trips/photo-or-fallback.html`
- Create: `layouts/partials/trips/summary-card.html`
- Create: `layouts/partials/trips/day-index.html`
- Create: `assets/css/components/trips.css`
- Modify: `layouts/partials/head/css.html` (append `"css/components/trips.css"`)
- Test: `tests/test_trips.py` (add `TripPageTest`)

**Interfaces:**
- Consumes: `partial "trips/trip.html" .` from Task 1.
- Produces:
  - `partial "trips/photo-or-fallback.html" (dict "page" $p "size" "hero"|"lead"|"thumb")`;
  - `.trip-day-index` links `<a href="#<heading id>">`, which Task 3 enhances.

- [ ] **Step 1: Write the failing tests**

```python
class TripPageTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/trips/tokyo-2023/")

    def test_breadcrumb_and_title(self):
        self.assertRegex(self.html, r'<nav class="crumbs label" aria-label="Breadcrumb"><a href="/trips/">Trips</a> · Japan · 2023</nav>')
        self.assertIn("<h1>Tokyo 2023</h1>", self.html)

    def test_fallback_band_without_photos(self):
        self.assertRegex(self.html, r'<div class="trip-band trip-band-hero" aria-hidden="true"><span>Tokyo</span></div>')

    def test_summary_card_cells(self):
        card = re.search(r'<dl class="trip-card">(.*?)</dl>', self.html, re.S).group(1)
        self.assertEqual(re.findall(r"<dt>([^<]+)</dt>", card), ["Dates", "Route", "Stays", "Booked ahead"])
        self.assertIn("4–11 November 2023", card)
        self.assertIn("8 days", card)
        self.assertIn("Jakarta → Bali → Hanoi → Tokyo → Singapore → Jakarta", card)

    def test_card_omits_empty_cells(self):
        card = re.search(r'<dl class="trip-card">(.*?)</dl>', site.read("/trips/tokyo-2018/"), re.S).group(1)
        self.assertNotIn("<dt>Booked ahead</dt>", card)

    def test_day_index_from_headings(self):
        nav = re.search(r'<nav class="trip-day-index" aria-label="Days">(.*?)</nav>', self.html, re.S).group(1)
        links = re.findall(r'<a href="#([^"]+)">([^<]+)</a>', nav)
        self.assertEqual(links[0], ("day-0-departure-and-transit", "Day 0"))
        self.assertEqual(len([l for l in links if l[1].startswith("Day ")]), 8)
        for anchor, _ in links:
            self.assertIn(f'id="{anchor}"', self.html)

    def test_cancelled_trip_page(self):
        html = site.read("/trips/cancelled-singapore-2020/")
        self.assertIn('<p class="trip-status">Cancelled</p>', html)
        self.assertNotIn("<dt>Dates</dt>", html)

    def test_no_horizontal_layout_assumptions_in_css(self):
        css = (site.ROOT / "assets" / "css" / "components" / "trips.css").read_text(encoding="utf-8")
        self.assertIn("@media (max-width: 899px)", css)
        self.assertNotRegex(css, r"gradient")
```

- [ ] **Step 2: Run, and confirm they fail.**

- [ ] **Step 3: `layouts/partials/trips/photo-or-fallback.html`**

```go-html-template
{{- $p := .page -}}
{{- $size := .size | default "hero" -}}
{{- $img := false -}}
{{- with $p.Params.hero }}{{ $img = $p.Resources.Get . }}{{ end -}}
{{- with $img -}}
  {{- $w := cond (eq $size "thumb") 160 1520 -}}
  {{- $big := .Resize (printf "%dx webp q75" $w) -}}
  {{- $small := .Resize (printf "%dx webp q75" (div $w 2)) -}}
  {{- $alt := $p.Params.hero_caption | default (printf "%s, %s" $p.Params.city $p.Params.country) -}}
  <img class="trip-photo trip-photo-{{ $size }}" src="{{ $big.RelPermalink }}" srcset="{{ $small.RelPermalink }} {{ $small.Width }}w, {{ $big.RelPermalink }} {{ $big.Width }}w" sizes="{{ cond (eq $size "thumb") "80px" "(max-width: 899px) 100vw, 760px" }}" width="{{ $big.Width }}" height="{{ $big.Height }}" alt="{{ $alt }}" {{ if eq $size "hero" }}fetchpriority="high"{{ else }}loading="lazy"{{ end }} decoding="async">
{{- else -}}
  <div class="trip-band trip-band-{{ $size }}" aria-hidden="true"><span>{{ $p.Params.city }}</span></div>
{{- end -}}
```

If `hero` names a file that is not in the bundle, call `errorf "trip %s: hero %q not found in bundle"` instead of falling back silently. Add a test for this in Task 4.

- [ ] **Step 4: `layouts/partials/trips/summary-card.html`**

```go-html-template
{{- $p := .page -}}{{- $t := .trip -}}
<dl class="trip-card">
  {{- with $t.dates }}<div><dt>Dates</dt><dd>{{ . }}<span class="meta"> · {{ $t.days }} days</span></dd></div>{{ end }}
  {{- with $p.Params.route }}<div><dt>Route</dt><dd>{{ delimit . " → " }}</dd></div>{{ end }}
  {{- with $p.Params.stays }}<div><dt>Stays</dt><dd><ul>{{ range . }}<li>{{ . }}</li>{{ end }}</ul></dd></div>{{ end }}
  {{- with $p.Params.booked }}<div><dt>Booked ahead</dt><dd><ul>{{ range . }}<li>{{ . }}</li>{{ end }}</ul></dd></div>{{ end }}
</dl>
```

- [ ] **Step 5: `layouts/partials/trips/day-index.html`**

```go-html-template
{{- $days := slice -}}{{- $other := slice -}}
{{- range .Fragments.Headings -}}{{- range .Headings -}}
  {{- if hasPrefix .Title "Day " }}{{ $days = $days | append . }}{{ else }}{{ $other = $other | append . }}{{ end -}}
{{- end -}}{{- end -}}
{{- if $days -}}
<nav class="trip-day-index" aria-label="Days">
  <ol>{{ range $days }}<li><a href="#{{ .ID }}">{{ index (split .Title ":") 0 }}</a><span class="meta">{{ trim (substr .Title (add (len (index (split .Title ":") 0)) 1)) " " | plainify }}</span></li>{{ end }}</ol>
  {{- with $other }}<ul class="trip-day-other">{{ range . }}<li><a href="#{{ .ID }}">{{ .Title | plainify }}</a></li>{{ end }}</ul>{{ end }}
</nav>
{{- end -}}
```

Note: `.Fragments.Headings` nests by level. The h1 is in the layout, not the content, so Markdown `##` headings are at depth 2. Verify against the built output, and adjust the range depth if the first level is already the `##` headings. The test `test_day_index_from_headings` decides.

The test expects the link text to be `Day 0`. If the `<span class="meta">` sits inside the `<a>`, the regex in the test fails, so keep the span outside the link as shown.

- [ ] **Step 6: `layouts/trips/single.html`**

```go-html-template
{{ define "main" }}
  {{- $t := partial "trips/trip.html" . -}}
  <article class="trip{{ if $t.cancelled }} is-cancelled{{ end }}">
    <header class="article-head">
      <nav class="crumbs label" aria-label="Breadcrumb"><a href="{{ (site.GetPage "/trips").RelPermalink }}">Trips</a> · {{ .Params.country }} · {{ $t.year }}</nav>
      <h1>{{ .Title }}</h1>
      {{- if $t.cancelled }}<p class="trip-status">Cancelled</p>{{ end }}
    </header>
    <figure class="trip-hero">
      {{ partial "trips/photo-or-fallback.html" (dict "page" . "size" "hero") }}
      {{- with .Params.hero_caption }}{{ if $.Params.hero }}<figcaption class="meta">{{ . }}</figcaption>{{ end }}{{ end }}
    </figure>
    {{ partial "trips/summary-card.html" (dict "page" . "trip" $t) }}
    <div class="trip-body">
      {{ partial "trips/day-index.html" . }}
      <div class="prose">{{ .Content }}</div>
    </div>
  </article>
{{ end }}
```

Remove the old `test_trip_article_shows_country` assertion only if its exact markup changed. Rewrite it to check that the breadcrumb shows the country. Do not delete it.

- [ ] **Step 7: `assets/css/components/trips.css`**

```css
.trip-hero { margin: 0 0 0; }
.trip-photo { display: block; width: 100%; height: auto; }
.trip-photo-hero { aspect-ratio: 16 / 9; object-fit: cover; }
.trip-band {
  display: flex; align-items: flex-end;
  background: var(--side); color: var(--side-ink);
  font-family: var(--serif); line-height: 1;
}
.trip-band-hero { aspect-ratio: 16 / 7; padding: 24px 28px; font-size: clamp(2.5rem, 8vw, 4.5rem); }
.trip-band-lead { aspect-ratio: 16 / 7; padding: 20px 24px; font-size: clamp(2rem, 6vw, 3.5rem); }
.trip-band-thumb { width: 80px; height: 60px; padding: 6px 8px; font-size: 0.8125rem; }
.trip-hero figcaption { margin-top: 6px; }

.trip-card {
  position: relative; margin: -40px 20px 2.5rem; padding: 18px 20px;
  display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px 20px;
  background: var(--paper); border: 1px solid var(--rule);
}
.trip-card dt { font-family: var(--sans); font-size: 0.75rem; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); }
.trip-card dd { margin: 4px 0 0; font-size: 0.9375rem; line-height: 1.4; overflow-wrap: anywhere; }
.trip-card ul { margin: 0; padding: 0; list-style: none; }

.trip-body { display: grid; grid-template-columns: 150px minmax(0, 1fr); gap: 32px; }
.trip-day-index { position: sticky; top: 24px; align-self: start; font-family: var(--sans); font-size: 0.875rem; }
.trip-day-index ol, .trip-day-index ul { margin: 0; padding: 0; list-style: none; }
.trip-day-index li { padding: 6px 0; border-top: 1px solid var(--rule); }
.trip-day-index li .meta { display: block; font-size: 0.75rem; }
.trip-day-index a { color: var(--ink); text-decoration: none; font-variant-numeric: tabular-nums; }
.trip-day-index a:hover { color: var(--accent); text-decoration: underline; }
.trip-day-index a[aria-current] { color: var(--accent); font-weight: 600; }
.trip-day-other { margin-top: 12px !important; }
.trip .prose h2 { scroll-margin-top: 24px; }
.trip-status { font-family: var(--sans); font-size: 0.8125rem; letter-spacing: 0.08em; text-transform: uppercase; color: var(--accent); margin: 0.4rem 0 0; }

@media (max-width: 899px) {
  .trip-card { grid-template-columns: repeat(2, minmax(0, 1fr)); margin: -24px 12px 2rem; }
  .trip-body { grid-template-columns: minmax(0, 1fr); gap: 16px; }
  .trip-day-index { position: static; overflow-x: auto; }
  .trip-day-index ol { display: flex; gap: 8px; }
  .trip-day-index li { border: 1px solid var(--rule); padding: 4px 10px; white-space: nowrap; }
  .trip-day-index li .meta, .trip-day-other { display: none; }
  .trip .prose h2 { scroll-margin-top: 4.5rem; }
}
@media (max-width: 479px) {
  .trip-card { grid-template-columns: minmax(0, 1fr); margin: -16px 8px 1.5rem; }
}
```

- [ ] **Step 8: Run the full suite**, then commit with the message "Add trip page with fallback band, summary card and day index".

---

### Task 3: Current-day highlight

**Files:**
- Create: `assets/js/trip-nav.js`
- Modify: `layouts/trips/single.html` (script tag, trip pages only)
- Test: `tests/test_trips.py` (add `TripNavTest`)

- [ ] **Step 1: Write the failing tests**

```python
class TripNavTest(unittest.TestCase):
    def test_script_only_on_trip_pages(self):
        self.assertRegex(site.read("/trips/tokyo-2023/"), r'<script src="/js/trip-nav\.[0-9a-f]+\.js" integrity="[^"]+" defer></script>')
        self.assertNotIn("trip-nav", site.read("/trips/"))
        self.assertNotIn("trip-nav", site.read("/watchlist/2026/"))

    def test_script_source(self):
        js = (site.ROOT / "assets" / "js" / "trip-nav.js").read_text(encoding="utf-8")
        for needle in ("IntersectionObserver", "aria-current", ".trip-day-index"):
            self.assertIn(needle, js)
```

- [ ] **Step 2: Run, and confirm they fail.**

- [ ] **Step 3: `assets/js/trip-nav.js`**

```js
const nav = document.querySelector(".trip-day-index");
if (nav && "IntersectionObserver" in window) {
  const links = new Map();
  for (const a of nav.querySelectorAll('a[href^="#"]')) {
    const target = document.getElementById(decodeURIComponent(a.hash.slice(1)));
    if (target) links.set(target, a);
  }
  const visible = new Set();
  const mark = () => {
    let current = null;
    for (const heading of links.keys()) {
      if (heading.getBoundingClientRect().top <= window.innerHeight * 0.35) current = heading;
    }
    for (const [heading, a] of links) {
      if (heading === current) a.setAttribute("aria-current", "location");
      else a.removeAttribute("aria-current");
    }
  };
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) e.isIntersecting ? visible.add(e.target) : visible.delete(e.target);
    mark();
  }, { rootMargin: "0px 0px -65% 0px" });
  for (const heading of links.keys()) io.observe(heading);
  window.addEventListener("scroll", mark, { passive: true });
  mark();
}
```

- [ ] **Step 4: Add the script tag** at the end of `define "main"` in `layouts/trips/single.html`:

```go-html-template
{{- $js := resources.Get "js/trip-nav.js" | js.Build (dict "minify" true "target" "es2018") | fingerprint -}}
<script src="{{ $js.RelPermalink }}" integrity="{{ $js.Data.Integrity }}" defer></script>
```

- [ ] **Step 5: Run the suite.** Then commit with the message "Highlight the current day in the trip day index".

---

### Task 4: Gallery shortcode and photo handling

**Files:**
- Create: `layouts/shortcodes/gallery.html`
- Modify: `assets/css/components/trips.css` (gallery block)
- Modify: `layouts/partials/trips/photo-or-fallback.html` (missing-hero `errorf`)
- Test: `tests/test_trips.py` (add `PhotoTest`, which builds a temp copy)

- [ ] **Step 1: Write the failing tests**

```python
def build_copy(edit):
    """Copy the site to a temp dir, let `edit(src)` change it, build, return (returncode, log, out_dir)."""
    tmp = tempfile.mkdtemp(prefix="dioriza-trip-")
    src = pathlib.Path(tmp) / "site"
    shutil.copytree(site.ROOT, src, ignore=shutil.ignore_patterns(
        ".git", ".venv", "tools", "public", "resources", ".superpowers", "__pycache__"))
    edit(src)
    out = pathlib.Path(tmp) / "out"
    r = subprocess.run([site.HUGO, "--source", str(src), "--destination", str(out), "--quiet"], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr, out


def add_photo(src, name="a.jpg"):
    shutil.copy(src / "assets" / "posters" / "movie-1476928.jpg", src / "content" / "trips" / "tokyo-2023" / name)


class PhotoTest(unittest.TestCase):
    def test_hero_photo_replaces_band(self):
        def edit(src):
            add_photo(src)
            p = src / "content" / "trips" / "tokyo-2023" / "index.md"
            p.write_text(p.read_text(encoding="utf-8").replace('status = "done"', 'status = "done"\nhero = "a.jpg"\nhero_caption = "Kawaguchiko, Day 4"', 1), encoding="utf-8")
        code, log, out = build_copy(edit)
        self.assertEqual(code, 0, log)
        html = (out / "trips" / "tokyo-2023" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("trip-band-hero", html)
        self.assertRegex(html, r'<img class="trip-photo trip-photo-hero" src="/trips/tokyo-2023/a_hu_[0-9a-f]+\.webp" srcset="[^"]+ \d+w, [^"]+ \d+w"[^>]* alt="Kawaguchiko, Day 4" fetchpriority="high"')
        self.assertIn('<figcaption class="meta">Kawaguchiko, Day 4</figcaption>', html)

    def test_missing_hero_file_fails_the_build(self):
        def edit(src):
            p = src / "content" / "trips" / "tokyo-2023" / "index.md"
            p.write_text(p.read_text(encoding="utf-8").replace('status = "done"', 'status = "done"\nhero = "nope.jpg"', 1), encoding="utf-8")
        code, log, _ = build_copy(edit)
        self.assertNotEqual(code, 0)
        self.assertIn('hero "nope.jpg" not found', log)

    def test_gallery_shortcode(self):
        def edit(src):
            add_photo(src, "a.jpg"); add_photo(src, "b.jpg")
            p = src / "content" / "trips" / "tokyo-2023" / "index.md"
            text = p.read_text(encoding="utf-8")
            p.write_text(text.replace("## Day 2", '{{< gallery files="a.jpg b.jpg" caption="Shinjuku at night" >}}\n\n## Day 2', 1), encoding="utf-8")
        code, log, out = build_copy(edit)
        self.assertEqual(code, 0, log)
        html = (out / "trips" / "tokyo-2023" / "index.html").read_text(encoding="utf-8")
        fig = re.search(r'<figure class="gallery gallery-2">(.*?)</figure>', html, re.S).group(1)
        self.assertEqual(len(re.findall(r'<img [^>]*loading="lazy"', fig)), 2)
        self.assertEqual(len(re.findall(r'alt="Shinjuku at night"', fig)), 2)
        self.assertIn("<figcaption>Shinjuku at night</figcaption>", fig)

    def test_gallery_without_alt_or_caption_fails(self):
        def edit(src):
            add_photo(src)
            p = src / "content" / "trips" / "tokyo-2023" / "index.md"
            p.write_text(p.read_text(encoding="utf-8").replace("## Day 2", '{{< gallery files="a.jpg" >}}\n\n## Day 2', 1), encoding="utf-8")
        code, log, _ = build_copy(edit)
        self.assertNotEqual(code, 0)
        self.assertIn("gallery needs alt or caption", log)
```

- [ ] **Step 2: Run, and confirm they fail.**

- [ ] **Step 3: `layouts/shortcodes/gallery.html`**

```go-html-template
{{- $files := split (.Get "files" | default "") " " -}}
{{- $caption := .Get "caption" | default "" -}}
{{- $alt := .Get "alt" | default $caption -}}
{{- if not $alt }}{{ errorf "%s: gallery needs alt or caption" .Page.File.Path }}{{ end -}}
{{- $imgs := slice -}}
{{- range $files }}{{ with . }}
  {{- with $.Page.Resources.Get . }}{{ $imgs = $imgs | append . }}{{ else }}{{ errorf "%s: gallery image %q not found in bundle" $.Page.File.Path . }}{{ end -}}
{{ end }}{{ end -}}
<figure class="gallery gallery-{{ len $imgs }}">
  {{- range $imgs -}}
    {{- $big := .Resize "720x webp q75" -}}{{- $small := .Resize "360x webp q75" -}}
    <img src="{{ $big.RelPermalink }}" srcset="{{ $small.RelPermalink }} 360w, {{ $big.RelPermalink }} 720w" sizes="(max-width: 899px) 100vw, 560px" width="{{ $big.Width }}" height="{{ $big.Height }}" alt="{{ $alt }}" loading="lazy" decoding="async">
  {{- end -}}
  {{- with $caption }}<figcaption>{{ . }}</figcaption>{{ end }}
</figure>
```

- [ ] **Step 4: Gallery CSS**

```css
.gallery { margin: 1.5rem 0; display: grid; gap: 8px; grid-template-columns: repeat(2, minmax(0, 1fr)); }
.gallery-1 { grid-template-columns: minmax(0, 1fr); }
.gallery img { display: block; width: 100%; height: 100%; object-fit: cover; }
.gallery figcaption { grid-column: 1 / -1; font-family: var(--sans); font-size: 0.8125rem; color: var(--muted); }
```

- [ ] **Step 5: Add the missing-hero `errorf`** to `photo-or-fallback.html`:

```go-html-template
{{- with $p.Params.hero }}{{ $img = $p.Resources.Get . }}{{ if not $img }}{{ errorf "trip %s: hero %q not found in bundle" $p.File.Path . }}{{ end }}{{ end -}}
```

- [ ] **Step 6: Run the suite.** Then commit with the message "Add gallery shortcode and validate trip photos".

---

### Task 5: Trips index

**Files:**
- Create: `layouts/trips/list.html`
- Create: `layouts/partials/trips/trip-row.html`
- Modify: `assets/css/components/trips.css` (index block)
- Test: `tests/test_trips.py` (add `IndexTest`); update `tests/test_templates.py::test_trips_index_lists_all_six_trips` only if its markup assumption changes. It must keep asserting six trips.

- [ ] **Step 1: Write the failing tests**

```python
class TripsIndexTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/trips/")

    def test_lead_is_latest_done_trip(self):
        lead = re.search(r'<section class="trip-lead"[^>]*>(.*?)</section>', self.html, re.S).group(1)
        self.assertIn('href="/trips/umroh-2024/"', lead)
        self.assertIn("Saudi Arabia", lead)
        self.assertIn("October 2024", lead)
        self.assertIn('<div class="trip-band trip-band-lead" aria-hidden="true"><span>', lead)

    def test_grouped_by_year_newest_first(self):
        years = re.findall(r'<h2 id="y(\d{4})">', self.html)
        self.assertEqual(years, ["2024", "2023", "2020", "2019", "2018"])
        rows = re.findall(r'<li class="trip-row[^"]*">.*?href="/trips/([^/]+)/"', self.html, re.S)
        self.assertEqual(rows, ["umroh-2024", "tokyo-2023", "cancelled-singapore-2020", "osaka-kyoto-2019", "singapore-2019", "tokyo-2018"])

    def test_row_content(self):
        row = re.search(r'<li class="trip-row">(?:(?!</li>).)*tokyo-2023(?:(?!</li>).)*</li>', self.html, re.S).group(0)
        self.assertIn("Tokyo", row)
        self.assertIn("Japan", row)
        self.assertIn("Disneyland, Kawaguchiko, Coldplay", row)
        self.assertIn("4–11 November 2023", row)
        self.assertIn('trip-band-thumb', row)

    def test_cancelled_row_is_spelled_out(self):
        row = re.search(r'<li class="trip-row is-cancelled">(.*?)</li>', self.html, re.S).group(1)
        self.assertIn("<s>", row)
        self.assertIn('<span class="trip-status">Cancelled</span>', row)
```

- [ ] **Step 2: Run, and confirm they fail.**

- [ ] **Step 3: `layouts/partials/trips/trip-row.html`**

```go-html-template
{{- $p := . -}}{{- $t := partial "trips/trip.html" $p -}}
<li class="trip-row{{ if $t.cancelled }} is-cancelled{{ end }}">
  <a class="trip-row-link" href="{{ $p.RelPermalink }}">
    {{ partial "trips/photo-or-fallback.html" (dict "page" $p "size" "thumb") }}
    <span class="trip-row-text">
      <span class="trip-row-title">{{ if $t.cancelled }}<s>{{ $p.Params.city }}</s>{{ else }}{{ $p.Params.city }}{{ end }}<span class="meta"> · {{ $p.Params.country }}</span></span>
      <span class="meta">{{ $p.Params.highlights }}</span>
    </span>
  </a>
  <span class="trip-row-dates meta">{{ with $t.dates }}{{ . }}{{ end }}{{ if $t.cancelled }}<span class="trip-status">Cancelled</span>{{ end }}</span>
</li>
```

- [ ] **Step 4: `layouts/trips/list.html`**

```go-html-template
{{ define "main" }}
  {{- $trips := slice -}}
  {{- range .RegularPages }}{{ $t := partial "trips/trip.html" . }}{{ $trips = $trips | append (dict "page" . "trip" $t "key" (printf "%s|%s" (cond (ne .Params.start nil) (string .Params.start) (.Date.Format "2006-01-02")) .Title)) }}{{ end -}}
  {{- $trips = sort $trips "key" "desc" -}}
  {{- $lead := false -}}
  {{- range $trips }}{{ if and (not $lead) (not .trip.cancelled) }}{{ $lead = . }}{{ end }}{{ end -}}
  <header class="article-head">
    <p class="label">{{ .Title }}</p>
    <h1>{{ .Title }}</h1>
    {{ with .Params.summary }}<p class="section-copy">{{ . }}</p>{{ end }}
  </header>
  {{- with $lead }}{{ $p := .page }}
  <section class="trip-lead" aria-labelledby="lead-title">
    <a href="{{ $p.RelPermalink }}">{{ partial "trips/photo-or-fallback.html" (dict "page" $p "size" "lead") }}</a>
    <p class="label">Latest trip</p>
    <h2 id="lead-title"><a href="{{ $p.RelPermalink }}">{{ $p.Title }}</a></h2>
    <p class="meta">{{ $p.Params.country }} · {{ (time.AsTime $p.Params.start).Format "January 2006" }}</p>
    <p>{{ $p.Params.summary }}</p>
  </section>
  {{- end }}
  {{- $years := slice -}}
  {{- range $trips }}{{ if not (in $years .trip.year) }}{{ $years = $years | append .trip.year }}{{ end }}{{ end -}}
  {{- range $years }}{{ $y := . }}
  <section class="trip-year" aria-labelledby="y{{ $y }}">
    <h2 id="y{{ $y }}">{{ $y }}</h2>
    <ol class="trip-list">
      {{- range $trips }}{{ if eq .trip.year $y }}{{ partial "trips/trip-row.html" .page }}{{ end }}{{ end }}
    </ol>
  </section>
  {{- end }}
{{ end }}
```

The `sort` key for a trip without `start` uses `.Date`. Check that `cancelled-singapore-2020` lands in 2020, between the 2023 and 2019 groups. The test decides. The test expects `tokyo-2023` before `cancelled-singapore-2020`, and within 2019 `osaka-kyoto-2019` (September) before `singapore-2019` (February).

- [ ] **Step 5: Index CSS**

```css
.trip-lead { margin: 0 0 3rem; }
.trip-lead > a { display: block; margin-bottom: 14px; }
.trip-lead h2 { margin: 0.2rem 0; }
.trip-year h2 { font-size: 1.5rem; border-top: 1px solid var(--ink); padding-top: 10px; }
.trip-list { list-style: none; margin: 0 0 2rem; padding: 0; }
.trip-row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: 16px; align-items: center; padding: 12px 0; border-bottom: 1px solid var(--rule); }
.trip-row-link { display: grid; grid-template-columns: 80px minmax(0, 1fr); gap: 14px; align-items: center; color: var(--ink); text-decoration: none; }
.trip-row-link:hover .trip-row-title { color: var(--accent); text-decoration: underline; }
.trip-row-title { display: block; font-size: 1.125rem; }
.trip-row-dates { text-align: right; font-variant-numeric: tabular-nums; }
.trip-row .trip-status { display: block; }
.trip-row.is-cancelled s { text-decoration-color: var(--accent); text-decoration-thickness: 2px; }
.trip-photo-thumb { width: 80px; height: 60px; object-fit: cover; }
@media (max-width: 599px) {
  .trip-row { grid-template-columns: minmax(0, 1fr); gap: 4px; }
  .trip-row-dates { text-align: left; padding-left: 94px; }
}
```

- [ ] **Step 6: Run the suite.** Then commit with the message "Add trips index with lead trip, year groups and cancelled rows".

---

### Task 6: Cleanup and verification

**Files:**
- Modify: `README.md` (a "Trips and photos" section)
- Modify: `tests/test_templates.py` (only if an assertion still targets the old generic trip markup)

- [ ] **Step 1: Write the README section.** It covers:
  - the bundle layout;
  - every front matter key, with the `tokyo-2023` example;
  - how to add photos: drop JPEGs into `content/trips/<slug>/`, then set `hero` / `hero_caption` or use `{{</* gallery files="…" caption="…" */>}}` under a day;
  - the rule that photos are Bobby's own;
  - that alt or caption is required.
- [ ] **Step 2:** Run the full suite plus `tools/hugo/hugo --gc --minify --logLevel warn --destination "$TMPDIR/p3"`. Check there are 0 WARN lines.
- [ ] **Step 3:** Commit with the message "Document the trip bundle and photo workflow".
- [ ] **Step 4: Browser verification (controller).**
  - **Pages:** `/trips/`, `/trips/tokyo-2023/` and `/trips/cancelled-singapore-2020/`, at 1280px, 375px and 320px, in day and night themes.
  - **Checks:**
    - no horizontal scroll;
    - the summary card reflows 4 → 2 → 1;
    - the day index is sticky on desktop and becomes chips on mobile;
    - `aria-current` moves while scrolling;
    - keyboard tab order reaches every day link with focus visible;
    - with JS off, the index is still plain links.
- [ ] **Step 5:** Check the Vercel preview after the user pushes.
