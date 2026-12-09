#!/usr/bin/env python3
"""One-off: move reviews/itineraries/thoughts to watchlist/trips/notes.

For each moved page it:
- sets `type` to the new section name,
- for watchlist year pages, sets `slug` to the year (so the URL is /watchlist/<year>/),
- appends the page's old URL to `aliases` (keeping existing aliases),
- rewrites internal links in the body from the old section paths to the new ones.
Section _index.md files get a new title and an alias for the old section URL.
"""
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
MOVES = {"reviews": "watchlist", "itineraries": "trips", "thoughts": "notes"}
SECTION_TITLES = {"watchlist": "Watchlist", "trips": "Trips", "notes": "Notes"}
FM = re.compile(r"\A(﻿?)\+\+\+\n(.*?)\n\+\+\+\n", re.S)


def get(fm: str, key: str):
    m = re.search(rf'^{key}\s*=\s*"([^"]*)"', fm, re.M)
    return m.group(1) if m else None


def set_value(fm: str, key: str, value: str) -> str:
    line = f'{key} = "{value}"'
    if re.search(rf"^{key}\s*=", fm, re.M):
        return re.sub(rf"^{key}\s*=.*$", line, fm, count=1, flags=re.M)
    return fm + "\n" + line


def add_alias(fm: str, alias: str) -> str:
    m = re.search(r"^aliases\s*=\s*\[(.*?)\]", fm, re.M)
    existing = re.findall(r'"([^"]+)"', m.group(1)) if m else []
    if alias not in existing:
        existing.append(alias)
    line = "aliases = [" + ", ".join(f'"{a}"' for a in existing) + "]"
    if m:
        return fm[: m.start()] + line + fm[m.end():]
    return fm + "\n" + line


def rewrite_links(body: str) -> str:
    for old, new in MOVES.items():
        body = body.replace(f"](/{old}/", f"](/{new}/").replace(f'href="/{old}/', f'href="/{new}/')
    return body


def main():
    for old, new in MOVES.items():
        subprocess.run(["git", "mv", f"content/{old}", f"content/{new}"], cwd=ROOT, check=True)
        for path in sorted((CONTENT / new).glob("*.md")):
            text = path.read_text(encoding="utf-8")
            m = FM.match(text)
            if not m:
                raise SystemExit(f"no TOML front matter in {path}")
            bom, fm, body = m.group(1), m.group(2), text[m.end():]
            if path.name == "_index.md":
                fm = set_value(fm, "title", SECTION_TITLES[new])
                fm = add_alias(fm, f"/{old}/")
            else:
                old_slug = get(fm, "slug") or path.stem
                fm = set_value(fm, "type", new)
                if new == "watchlist":
                    year = get(fm, "year")
                    if not year:
                        raise SystemExit(f"watchlist page without year: {path}")
                    fm = set_value(fm, "slug", year)
                fm = add_alias(fm, f"/{old}/{old_slug}/")
            path.write_text(f"{bom}+++\n{fm}\n+++\n{rewrite_links(body)}", encoding="utf-8")
            print(f"updated {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
