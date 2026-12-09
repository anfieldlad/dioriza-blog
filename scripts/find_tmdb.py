"""Fill in `tmdb` ids for watchlist entries that do not have one yet.

Usage: python scripts/find_tmdb.py [YEAR ...]

IMDb ids are looked up first (exact). Otherwise the title is searched; a single exact-title match is accepted. Everything else is printed under CHECK with
candidates, for you to settle by editing data/watchlist/<year>.yaml.
"""
from __future__ import annotations

import re
import sys

import tmdb
import watchlist_data as wd

SERIES_SUFFIX = re.compile(
    r"\s*(?::|-|–)?\s*\b(?:Season|Part|Volume|Vol\.)\s+\d+.*$"
    r"|\s*:\s*Complete Series.*$",
    re.I,
)
YEAR_SUFFIX = re.compile(r"\s*\(\d{4}(?:\s*[–-]\s*\d{4})?\)\s*$")


def search_title(title: str, kind: str) -> str:
    previous = None
    while previous != title:
        previous, title = title, YEAR_SUFFIX.sub("", title).strip()
        if kind == "series":
            title = SERIES_SUFFIX.sub("", title).strip()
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
    query = search_title(entry["title"], entry["kind"])
    results = client.get(f"/search/{media}", query=query).get("results", [])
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
        try:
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
        finally:
            if changed:
                wd.dump(data, path)
    print(f"resolved {resolved}, needs a manual check {unresolved}")


if __name__ == "__main__":
    main(sys.argv[1:])
