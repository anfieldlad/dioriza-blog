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
        try:
            for n, entry in enumerate(data["entries"], 1):
                if not entry.get("tmdb"):
                    continue
                before = entry.get("imdb")
                try:
                    notes = fetch(client, entry)
                finally:
                    changed = changed or entry.get("imdb") != before
                if notes:
                    print(f"{path.stem} #{n} {entry['title']}: {', '.join(notes)}")
        finally:
            if changed:
                wd.dump(data, path)


if __name__ == "__main__":
    main()
