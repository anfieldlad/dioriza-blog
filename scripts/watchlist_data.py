"""Shared helpers for data/watchlist/<year>.yaml: paths, load/dump, validation, .env."""
from __future__ import annotations

import pathlib
import re

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "watchlist"
POSTER_DIR = ROOT / "assets" / "posters"

FIELD_ORDER = ["title", "label", "kind", "rating", "where", "tmdb", "imdb", "link", "review", "quote"]
REQUIRED = ["title", "kind", "rating", "where"]
TMDB_RE = re.compile(r"^(movie|tv)/\d+$")
IMDB_RE = re.compile(r"^tt\d+$")


class _Dumper(yaml.SafeDumper):
    """Indents list items under their key and writes multi-line strings as | blocks."""

    def increase_indent(self, flow=False, indentless=False):
        return super().increase_indent(flow, False)


def _represent_str(dumper, value):
    style = "|" if "\n" in value else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


_Dumper.add_representer(str, _represent_str)


def ordered(entry: dict) -> dict:
    known = {key: entry[key] for key in FIELD_ORDER if key in entry}
    extra = {key: value for key, value in entry.items() if key not in FIELD_ORDER}
    return {**known, **extra}


def year_files() -> list[pathlib.Path]:
    return sorted(DATA_DIR.glob("*.yaml"))


def load(path) -> dict:
    with open(path, encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    data.setdefault("entries", [])
    return data


def dumps(data: dict) -> str:
    out = dict(data)
    out["entries"] = [ordered(entry) for entry in data.get("entries", [])]
    return yaml.dump(out, Dumper=_Dumper, sort_keys=False, allow_unicode=True, width=1000)


def dump(data: dict, path) -> None:
    pathlib.Path(path).write_text(dumps(data), encoding="utf-8")


def _is_half_step(value) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return 0 <= value <= 10 and float(value * 2).is_integer()


def validate_entry(entry: dict, year: str, number: int) -> list[str]:
    where = f"{year} entry {number} ({entry.get('title', 'untitled')})"
    errors = [f"{where}: missing {field!r}" for field in REQUIRED if field not in entry]
    if "kind" in entry and entry["kind"] not in ("movie", "series"):
        errors.append(f"{where}: kind must be movie or series")
    if "rating" in entry and not _is_half_step(entry["rating"]):
        errors.append(f"{where}: rating must be 0-10 in half steps")
    if "tmdb" in entry and not TMDB_RE.match(str(entry["tmdb"])):
        errors.append(f"{where}: tmdb must look like movie/123 or tv/123")
    if "imdb" in entry and not IMDB_RE.match(str(entry["imdb"])):
        errors.append(f"{where}: imdb must look like tt123")
    return errors


def load_env(path=ROOT / ".env") -> dict:
    env = {}
    path = pathlib.Path(path)
    if not path.is_file():
        return env
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        env[key.strip()] = value.strip().strip('"').strip("'")
    return env
