# Bobby Dioriza

A personal Hugo blog for yearly movie and series reviews, trip itineraries, and a few personal notes.

## Stack

- [Hugo](https://gohugo.io/)
- Custom layouts in `layouts/`
- Custom styling in `assets/css/` (`tokens`, `base`, `layout`, `components/`), bundled and fingerprinted by Hugo Pipes
- Watchlist data in `data/watchlist/<year>.yaml`, with TMDB posters in `assets/posters/`

## Content Structure

- `content/watchlist/` for yearly movies and series pages
- `content/trips/` for trip plans and travel notes
- `content/notes/` for essays and personal writing
- `content/pages/` for standalone pages such as About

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

The tests and the data scripts need Python 3.11 or newer (`scripts/migrate_watchlist.py` uses `tomllib`) and a local environment, set up once:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
```

Then run:

```bash
.venv/bin/python -m unittest discover -s tests -t . -v
```

## Create New Posts

Examples:

```bash
tools/hugo/hugo new trips/seoul-2026.md
tools/hugo/hugo new notes/my-new-note.md
```

## Watchlist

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

A new year needs two files: `data/watchlist/<year>.yaml` starting with `entries:`, and `content/watchlist/<year>.md` with front matter only. Mirror an existing year, for example `content/watchlist/2026.md`, and change `title`, `date`, `slug`, `year`, `years`, `summary`, and drop `aliases`.

`scripts/migrate_watchlist.py` is the one-off script that produced the YAML from the original Markdown pages; it is kept as a record of how the data was made.

## Trips and photos

### Trip bundles

Each trip is a page bundle: `content/trips/<slug>/index.md`, with its photos next to it in the same folder. `content/trips/tokyo-2023/index.md` is the example to copy. Its front matter:

```toml
title = "Tokyo 2023"
date = 2023-11-12T11:29:15+00:00
draft = false
type = "trips"
slug = "tokyo-2023"
summary = "My first trip abroad with my wife, with Tokyo Disneyland, Kawaguchiko, and Coldplay at Tokyo Dome as the highlights."
aliases = ["/itineraries/tokyo-itinerary-2023/", "/itineraries/tokyo-2023/"]
categories = ["travel"]
destinations = ["tokyo"]
country = "Japan"
city = "Tokyo"
start = 2023-11-04
end = 2023-11-11
highlights = "Disneyland, Kawaguchiko, Coldplay"
status = "done"
route = ["Jakarta", "Bali", "Hanoi", "Tokyo", "Singapore", "Jakarta"]
stays = ["G-Stays Shinjuku", "Hotel Amanek Asakusa Ekimae"]
booked = ["Tokyo Disneyland 1-Day Passport", "Shibuya Sky", "Tokyo Subway Ticket 48h", "Coldplay at Tokyo Dome"]
```

Keep `aliases`: it makes the old `/itineraries/` URLs keep working.

The build checks these keys (`layouts/partials/trips/trip.html`) and fails with a clear message if they are wrong:

- `status` must be `done` or `cancelled`.
- `city` is required.
- `start` and `end` are required for `done` trips, and `end` must not be before `start`.

### Several trips on one page

`content/trips/around-java/index.md` collects short local trips. A page like this has a `[compilation]` table, which must come last in the front matter:

```toml
[compilation]
trips = 9
days = 39
regions = ["West Java", "Central Java", "Yogyakarta", "East Java"]
```

`start` and `end` cover the first and last trip. The page is listed under the year it ends and is never picked as "Latest trip". Use `## 2026` for years and `### Bogor` for trips; the trips become the sticky index. Put the date line under each heading, followed by `{.trip-meta}` on the next line. When you add a trip, update `trips`, `days`, `end`, the title and `CompilationTest`.

### Day index and sections

Write each day as a `## Day N: Title` heading. The headings become the sticky day index (chips on mobile), and the current day is highlighted while you scroll. Costs go under `## Costs` and practical notes under `## Details`.

### Adding photos

Photos are my own. No stock or scraped images.

1. Drop JPEGs into `content/trips/<slug>/`.
2. For a hero image, set `hero = "tokyo-hero.jpg"` in the front matter. The file must be in the bundle, otherwise the build fails. Hero and lead photos are cropped to 4:3 around the centre, so portrait and landscape photos both work; keep the important part near the middle. Photos are never enlarged beyond their own width. Without `hero`, the page shows a colored band with the city name. If `hero_caption` is set, it is shown as the visible caption.
3. For photos inside a day, add a gallery under that day's heading:

   ```
   {{< gallery files="a.jpg b.jpg" caption="Shibuya at night" alt="Crowds crossing Shibuya" >}}
   ```

   Separate files with spaces. Every file must be in the bundle. `alt` defaults to `caption`, and a gallery with neither fails the build. Images are resized to WebP automatically.

## Deployment

A separate deployment guide for Vercel is available here:

- [docs-vercel-deploy.md](./docs-vercel-deploy.md)

## Notes

- The site uses a fully custom Hugo setup, not an external theme.
- HTML rendering is enabled in `hugo.toml` because some imported content still uses HTML.
- `public/` is ignored and should not be committed.
