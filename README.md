# Bobby Dioriza

A personal Hugo blog for yearly movie and series reviews, trip itineraries, and a few personal notes.

## Stack

- [Hugo](https://gohugo.io/)
- Custom layouts in `layouts/`
- Custom styling in `assets/css/` (`tokens`, `base`, `layout`, `components/`), bundled and fingerprinted by Hugo Pipes
- WordPress import script in `scripts/import_wordpress.py`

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

The tests and the data scripts need a local Python environment once:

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

```powershell
hugo new watchlist/2027-movies-series.md
hugo new trips/seoul-2026.md
hugo new notes/my-new-note.md
```

## WordPress Import

This repo includes a small importer for WordPress XML exports.

Example:

```powershell
python .\scripts\import_wordpress.py .\your-wordpress-export.xml --copy-source
```

What it does:

- imports published posts and pages
- maps WordPress categories into Hugo sections
- preserves HTML content for posts that rely on rich formatting
- carries categories and tags into Hugo front matter
- supports yearly review and destination-based organization

## Deployment

A separate deployment guide for Vercel is available here:

- [docs-vercel-deploy.md](./docs-vercel-deploy.md)

## Notes

- The site uses a fully custom Hugo setup, not an external theme.
- HTML rendering is enabled in `hugo.toml` because some imported content still uses HTML.
- `public/` is ignored and should not be committed.
