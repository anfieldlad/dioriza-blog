"""Minimal TMDB v3 client using the API Read Access Token (Bearer). Local use only."""
from __future__ import annotations

import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import watchlist_data as wd

API = "https://api.themoviedb.org/3"
IMAGE = "https://image.tmdb.org/t/p/w342"


class Client:
    def __init__(self, token: str, urlopen=urllib.request.urlopen):
        self._token = token
        self._urlopen = urlopen

    def _request(self, url: str, auth: bool) -> bytes:
        headers = {"User-Agent": "dioriza-blog-scripts", "Accept": "application/json"}
        if auth:
            headers["Authorization"] = f"Bearer {self._token}"
        request = urllib.request.Request(url, headers=headers)
        for attempt in range(3):
            try:
                with self._urlopen(request, timeout=30) as response:
                    return response.read()
            except urllib.error.HTTPError as error:
                if attempt < 2 and (error.code == 429 or error.code >= 500):
                    delay = self._delay(error)
                    error.close()  # release the response before retrying
                    time.sleep(delay)
                    continue
                raise
            except urllib.error.URLError:
                if attempt < 2:
                    time.sleep(2)
                    continue
                raise
        raise RuntimeError("unreachable")

    @staticmethod
    def _delay(error: urllib.error.HTTPError) -> float:
        retry_after = error.headers.get("Retry-After") if error.code == 429 and error.headers else None
        try:
            return min(float(retry_after), 10) if retry_after is not None else 2
        except ValueError:
            return 2

    def get(self, path: str, **params) -> dict:
        query = f"?{urllib.parse.urlencode(params)}" if params else ""
        return json.loads(self._request(f"{API}{path}{query}", auth=True))

    def download(self, poster_path: str, dest) -> None:
        dest = pathlib.Path(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = self._request(f"{IMAGE}{poster_path}", auth=False)
        part = dest.with_suffix(".part")
        part.write_bytes(data)
        if not data.startswith(b"\xff\xd8"):
            part.unlink()
            raise ValueError(f"poster {poster_path} is not a JPEG")
        os.replace(part, dest)


def from_env() -> Client:
    token = os.environ.get("TMDB_TOKEN") or wd.load_env().get("TMDB_TOKEN")
    if not token:
        sys.exit("TMDB_TOKEN is not set. Put your TMDB API Read Access Token in .env (see .env.example).")
    return Client(token)
