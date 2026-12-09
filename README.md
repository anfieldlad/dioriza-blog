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

## Deployment

A separate deployment guide for Vercel is available here:

- [docs-vercel-deploy.md](./docs-vercel-deploy.md)

## Notes

- The site uses a fully custom Hugo setup, not an external theme.
- HTML rendering is enabled in `hugo.toml` because some imported content still uses HTML.
- `public/` is ignored and should not be committed.
