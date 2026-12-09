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
