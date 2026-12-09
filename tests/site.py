"""Builds the site once per test run and gives tests read access to the output."""
import functools
import os
import pathlib
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
HUGO = os.environ.get("HUGO_BIN", str(ROOT / "tools" / "hugo" / "hugo"))


@functools.lru_cache(maxsize=1)
def _build():
    out = pathlib.Path(tempfile.mkdtemp(prefix="dioriza-build-"))
    result = subprocess.run(
        [HUGO, "--gc", "--logLevel", "warn",
         "--source", str(ROOT), "--destination", str(out)],
        capture_output=True, text=True,
    )
    log = result.stdout + result.stderr
    if result.returncode != 0:
        raise RuntimeError(f"hugo build failed:\n{log}")
    return out, log


def build_dir() -> pathlib.Path:
    return _build()[0]


def build_log() -> str:
    return _build()[1]


def _file_for(path: str) -> pathlib.Path:
    rel = path.lstrip("/")
    target = build_dir() / rel
    if path.endswith("/") or rel == "":
        target = target / "index.html"
    return target


def exists(path: str) -> bool:
    return _file_for(path).is_file()


def read(path: str) -> str:
    return _file_for(path).read_text(encoding="utf-8")


def is_alias(path: str) -> bool:
    """True when the page is a Hugo alias redirect stub."""
    return 'http-equiv="refresh"' in read(path) or "http-equiv=refresh" in read(path)
