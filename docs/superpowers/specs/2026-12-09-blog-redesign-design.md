# Blog Redesign: Festival Programme

Date: 2026-12-09
Branch: `redesign/editorial-programme`
Status: approved in brainstorming, awaiting spec review

## Goal

Make the blog look distinctive and intentional, with each of its three kinds of content presented in a way that fits it:

- **Watchlist**: yearly movie and series logs with ratings and occasional written reviews
- **Trips**: travel itineraries
- **Notes**: generic essays

The chosen direction is "A2 · Festival Programme": an editorial layout modelled on a film-festival programme booklet. It has a fixed forest-green sidebar, numbered lists with rating bars, and quiet typographic hierarchy.

## Hard constraints

- No generic AI tropes: no purple/blue gradients, no 3-card feature rows with icons, no marketing filler copy, and no invented numbers. Every figure shown is computed from real data.
- Deliberate, domain-fit choices over defaults.
- Layout rhythm is varied and purposeful. Decoration earns its place by aiding hierarchy.
- Strong contrast (WCAG AA minimum for all text), visible hover and focus states, responsive reflow, and semantic HTML.
- Trip photos come **only from the author**. They will be added later, so every trip view must look complete without them. No stock or scraped images.

## Information architecture

| New URL | Content | Old URL (kept as alias) |
|---|---|---|
| `/` | Home | `/` |
| `/watchlist/` | All years + all-time top rated | `/reviews/` |
| `/watchlist/2026/` | One year | `/reviews/2026-movies-series/` |
| `/trips/` | All trips by year | `/itineraries/` |
| `/trips/tokyo-2023/` | One trip | `/itineraries/tokyo-2023/` (+ its existing aliases) |
| `/notes/` | All notes by year | `/thoughts/` |
| `/notes/<slug>/` | One note | `/thoughts/<slug>/` |
| `/about/`, `/contact/` | Standalone pages | unchanged |

Every old URL must keep working through Hugo `aliases`. Taxonomies (`years`, `destinations`, `tags`, `categories`) stay working, restyled.

## Design system

### Color tokens

Day (default):

| Token | Value | Contrast on its background |
|---|---|---|
| `--paper` | `#efeae0` | |
| `--ink` | `#1d2a24` | 12.4:1 |
| `--muted` | `#5b6560` | 5.0:1 |
| `--accent` (oxblood) | `#8b3a2b` | 6.4:1 |
| `--rule` | `#cfc7b6` | decorative only |
| `--bar-track` | `#d9d1c1` | decorative only |
| `--side` (forest) | `#1d3b32` | |
| `--side-ink` | `#e9e3d3` | 9.5:1 on `--side` |
| `--side-accent` | `#f0b37e` | 6.6:1 on `--side` |
| `--side-muted` | `#b9c4bd` | 6.8:1 on `--side` |

Night:

| Token | Value | Contrast on its background |
|---|---|---|
| `--paper` | `#141a17` | |
| `--ink` | `#ece6d8` | 14.2:1 |
| `--muted` | `#a9b3ad` | 8.2:1 |
| `--accent` (terracotta) | `#e0896b` | 6.7:1 |
| `--rule`, `--bar-track` | `#2e3832` | decorative only |
| `--side` | `#0e2a22` | |
| `--side-ink` | `#e9e3d3` | 11.9:1 |
| `--side-accent` | `#f0b37e` | 8.3:1 |

Night mode follows `prefers-color-scheme` on the first visit. A manual toggle overrides it and is remembered in `localStorage`, wrapped in try/catch with the system setting as fallback. Setting the theme before first paint avoids a flash.

### Typography

- **Newsreader** (variable, with optical size) for headings and body. Body text is 18px at 1.6 line-height, with a measure of about 65 characters.
- **Instrument Sans** for labels, meta, navigation, and numbers, with `font-variant-numeric: tabular-nums` for ratings and counts.
- Both fonts are self-hosted as WOFF2 in `static/fonts/`, preloaded, and use `font-display: swap`. There are no requests to Google Fonts.
- Section labels are small uppercase Instrument Sans with 1.5px letter-spacing, in `--accent`.

### Interaction and accessibility

- A "Skip to content" link appears first in the tab order.
- Focus is always visible: a 2px `--accent` outline with a 3px offset. Never `outline: none` without a replacement.
- Links are underlined with an `--accent` underline. On hover the text takes the accent color and the underline gets thicker.
- Filter and sort controls are real `<button>`s with `aria-pressed`, grouped with `role="group"` and `aria-label`.
- Ratings always show the number. The bar is supplementary.
- Animations respect `prefers-reduced-motion`.
- Landmarks: `<header>`/`<nav>` (sidebar), `<main id="content">`, `<footer>`.

### Layout shell

- **Desktop (≥ 900px):** a fixed left sidebar about 190px wide in `--side`. It holds the name, a one-line tagline ("Films, series & trips, written down so I remember them."), the main nav (Home, Watchlist, Trips, Notes, About) with an arrow marking the active item, the list of watchlist years, and the theme toggle. Content sits in a frame up to 1200px wide, centred in the space right of the sidebar. Reading pages (notes, about, trip pages, taxonomy lists) keep a 760px column at the frame's left edge. List pages (Home, the watchlist index and year pages, the trips index) use the full frame, with extra columns from 1400px.
- **Mobile (< 900px):** the sidebar collapses into a top bar with the name and a menu button. The menu opens as a full-width panel. Content runs in a single column with 16px gutters and no horizontal scroll.
- **Footer:** the existing link to bobby.dioriza.com, plus TMDB attribution ("Posters via TMDB", with the logo), as TMDB's terms require.

## Watchlist

### Data model

Each year has one file: `data/watchlist/<year>.yaml`.

```yaml
summary: A warm start to my 2026 watchlist, with Na Willa standing out…
entries:            # oldest first; list order = watch order
  - title: Pulang Kampung
    kind: movie            # movie | series
    rating: 7.5            # 0–10, half steps
    where: Plaza Senayan XXI
    tmdb: movie/1590752    # "movie/<id>" or "tv/<id>"
    imdb: tt39073352       # optional; filled by the fetch script when TMDB has it
  - title: Attack on Titan
    label: Complete series # optional subtitle (e.g. "Season 2", "Limited series")
    kind: series
    rating: 9
    where: Netflix
    tmdb: tv/1429
    link: https://…        # optional override of the outbound link
    review: |              # optional Markdown
      Years after its release, I finally watched the whole series…
    quote: I've always loved stories with no pure good or evil…  # optional pull quote for Home
```

Rules:
- `title`, `kind`, `rating`, and `where` are required. A missing field fails the build with a clear `errorf` naming the year and the entry.
- The outbound link is `link` if set. Otherwise it is IMDb if `imdb` is set, then TMDB if `tmdb` is set. With none of them the title has no link.
- A year page exists as content (`content/watchlist/2026.md`) holding only front matter (`title`, `date`, `year`, `aliases`). The entries come from the data file.

### Posters

- `scripts/fetch_posters.py` reads every `data/watchlist/*.yaml`. For any entry with `tmdb` and no poster on disk, it downloads the `w342` poster to `assets/posters/<kind>-<id>.jpg`. It also fills `imdb` when TMDB provides one.
- `scripts/find_tmdb.py` takes an entry's title, year, and kind, queries TMDB search, and writes the best match's `tmdb` id back. It flags anything ambiguous for a manual check, and is used for migration and for new entries.
- Authentication uses `TMDB_TOKEN` (the API Read Access Token) from a git-ignored `.env`, sent as `Authorization: Bearer`. The token never reaches Vercel. The build is fully offline.
- Hugo resizes posters (thumbnail about 68px wide for list rows, about 240px for strips, both at 2x) and serves them as WebP with JPEG fallback, plus `width`/`height` and `loading="lazy"`.
- **No-poster fallback:** a 2:3 block in a muted tone with the title's initials. The layout never collapses.

### `/watchlist/<year>/` page

1. Breadcrumb "Watchlist · 2026" with links to the previous and next year.
2. Title and the year's `summary`.
3. A fact row computed at build time: total titles, movies, series, average rating (1 decimal), and number of written reviews.
4. Controls: filter (All / Movies / Series) and sort (Watch order / Rating). Without JavaScript, the page shows all entries in watch order.
5. An ordered list of rows, each with: watch-order number, poster thumbnail, title + kind label, `label` and `where` as meta, and a rating bar with the number. Rows with a `review` show a "Read review" button (`aria-expanded`) that opens the review inline below the row. Review text is in the HTML (not fetched), so it is readable without JavaScript and indexable.

### `/watchlist/` page

- Years listed newest first, each with its fact row and a link.
- "All-time top rated": every entry rated ≥ 9 across all years, sorted by rating and then by year.
- "Written reviews": every entry with a review, newest first.

### Adding a title (new workflow)

1. Append an entry to `data/watchlist/<year>.yaml`.
2. Run `python scripts/find_tmdb.py` (if no `tmdb`), then `python scripts/fetch_posters.py`.
3. Commit the YAML and the new poster.

## Trips

### Content model

Each trip is a page bundle, `content/trips/<slug>/index.md`, with photos in the same folder.

Front matter (new fields; existing ones kept):

```toml
title = "Tokyo 2023"
country = "Japan"
city = "Tokyo"
start = 2023-11-04
end = 2023-11-11
highlights = "Disneyland, Kawaguchiko, Coldplay"
status = "done"            # done | cancelled
hero = "kawaguchiko.jpg"   # optional, file in the bundle
hero_caption = "Kawaguchiko, Day 4"
route = ["Jakarta", "Bali", "Hanoi", "Tokyo", "Singapore", "Jakarta"]
stays = ["G-Stays Shinjuku", "Hotel Amanek Asakusa Ekimae"]
booked = ["Tokyo Disneyland 1-Day Passport", "Shibuya Sky", "Tokyo Subway Ticket 48h", "Coldplay at Tokyo Dome"]
```

The body stays Markdown. Each day is an `## Day N: Title` heading followed by a date line, as today. Prices and other detail lines that do not fit the summary card stay in the body.

Photos for a day use a `gallery` shortcode: `{{< gallery "a.jpg" "b.jpg" "c.jpg" caption="…" >}}`. Hugo resizes the images to WebP, with `alt` text required (taken from the caption when not given).

### `/trips/<slug>/` page

1. Breadcrumb "Trips · Japan · 2023", then the title.
2. Hero photo at full content width. **Fallback:** a `--side`-colored band with the city name set large in Newsreader.
3. A summary card overlapping the hero's bottom edge, with four cells: Dates (range + day count), Route, Stays, Booked ahead. Empty cells are omitted, and the grid reflows to 2×2 and then 1 column on narrow screens.
4. Two columns: a sticky day index (built from the page's `## Day` headings via `.Fragments`), with the current day highlighted using `IntersectionObserver` and `aria-current`; and the body text. On mobile the index becomes a horizontal scrolling row of chips under the card.

### `/trips/` page

- The latest trip as a lead block: photo (or fallback band) with title, country, month, and summary.
- Then all trips grouped by year, newest first. Each row has a thumbnail (or a small color block), the city with country and highlights, and the date range.
- `status = "cancelled"` shows the title struck through in `--accent` and the note "cancelled" spelled out (meaning not carried by styling alone).

## Notes and standalone pages

- `/notes/<slug>/` and About/Contact share one article template: label, title, date meta, and body at an 18px, about 65-character measure.
- `/notes/` lists notes grouped by year (title, summary, date), with no thumbnails.

## Home

Built last, from data the other sections already expose:

1. **Recently watched:** the last 6 entries across the current year's data file (falling back to the previous year when fewer than 6 exist). Each shows its poster, rating chip, title, and `where`. A "2026 watchlist →" link leads to the year page.
2. **Latest review:** the most recent entry with a `review`. It shows its poster, a pull quote (the `quote` field if set, otherwise the review's first sentence), the title, and a "Read the review →" link to the year page anchored at that entry.
3. Two columns. On the left, **Latest trip** with its hero or fallback band, title, country, and month. On the right, **Notes**: the latest 3, each with its year.

## Code structure

- `assets/css/` split by concern (`tokens.css`, `base.css`, `layout.css`, `components/*.css`) and bundled and fingerprinted with Hugo Pipes. Replaces `static/css/site.css`.
- `assets/js/` holds small modules (`theme.js`, `watchlist.js`, `trip-nav.js`, `menu.js`), each enhancing markup that already works without it.
- `layouts/partials/` gets one partial per component: `sidebar`, `poster`, `rating-bar`, `watch-row`, `fact-row`, `trip-card`, `trip-row`, `photo-or-fallback`, `gallery`.
- `layouts/watchlist/`, `layouts/trips/`, and `layouts/notes/` hold section templates. `layouts/_default/single.html` becomes the generic article template.
- The regex-based review parsing and inline script in the current `single.html` are removed once the migration is done.

## Migration

1. A one-off script `scripts/migrate_watchlist.py` parses each `content/reviews/<year>-movies-series.md`:
   - Entries before `<hr />` become `kind: movie`, and entries after become `kind: series`.
   - Both the `<p>…My Rating…</p>` and the `<article class="watch-entry-featured">` formats are handled. Review HTML is converted back to Markdown paragraphs.
   - IMDb links give the `imdb` id directly. Rotten Tomatoes and TMDB links are kept as `link` until `find_tmdb.py` resolves them.
   - Order: movies in file order, then series in file order. The true interleaving between movies and series cannot be recovered and is accepted as lost. From now on, list order is watch order.
2. Itineraries move to `content/trips/<slug>/index.md`, with summary blocks converted to front matter. Thoughts move to `content/notes/`. Each gets an `aliases` entry for its old URL.
3. The old `content/reviews/*.md` are replaced by the per-year front-matter-only pages, with aliases.

## Phases

Each phase builds cleanly and can be merged on its own.

1. **Foundation:** Hugo installed locally (pinned to `0.159.1`, matching Vercel), tokens, fonts, layout shell, night mode, article template for Notes and About, section renames, and aliases. The old review pages render inside the new shell, unchanged.
2. **Watchlist:** data model, migration, TMDB scripts, year page, watchlist index.
3. **Trips:** bundles, front matter, trip page, trips index, gallery shortcode, fallbacks.
4. **Home.**

## Verification (each phase)

- `hugo --gc --minify` builds with no errors or warnings.
- Every old URL from the current sitemap resolves (directly or via alias). The check is a script that diffs the old `public/sitemap.xml` against the new build.
- Migration preserves every entry: per-year counts and average ratings before and after must match (2026: 28 titles, 10 movies, 18 series, avg 7.7 before any new additions).
- A visual check in the browser at 375px and 1280px, in both themes, for Home, a year page, a trip page, and a note.
- Keyboard-only pass: skip link, nav, filter/sort, review toggle, and day index all reachable, with focus visible.
- No horizontal scroll at 320px.

## Out of scope

- Search, comments, newsletter, and analytics changes.
- Per-title standalone pages (can be added later for long reviews without changing the data model).
- Stock or scraped trip photos.
