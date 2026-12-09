import io
import pathlib
import tempfile
import unittest
from unittest import mock

import fetch_posters
import find_tmdb
import tmdb
import watchlist_data as wd


class FakeClient:
    def __init__(self, responses):
        self.responses = responses
        self.calls = []
        self.downloads = []

    def get(self, path, **params):
        self.calls.append((path, params))
        return self.responses[path]

    def download(self, poster_path, dest):
        self.downloads.append(poster_path)
        pathlib.Path(dest).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(dest).write_bytes(b"jpg")


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class ClientTest(unittest.TestCase):
    def test_get_sends_bearer_token_and_query(self):
        seen = {}

        def urlopen(request, timeout):
            seen["url"] = request.full_url
            seen["auth"] = request.get_header("Authorization")
            return FakeResponse(b'{"ok": true}')

        client = tmdb.Client("secret", urlopen=urlopen)
        self.assertEqual(client.get("/search/movie", query="Na Willa"), {"ok": True})
        self.assertEqual(seen["url"], "https://api.themoviedb.org/3/search/movie?query=Na+Willa")
        self.assertEqual(seen["auth"], "Bearer secret")

    def test_download_writes_w342_image_without_token(self):
        seen = {}

        def urlopen(request, timeout):
            seen["url"] = request.full_url
            seen["auth"] = request.get_header("Authorization")
            return FakeResponse(b"\xff\xd8jpeg")

        with tempfile.TemporaryDirectory() as tmp:
            dest = pathlib.Path(tmp) / "posters" / "movie-1.jpg"
            tmdb.Client("secret", urlopen=urlopen).download("/abc.jpg", dest)
            self.assertEqual(dest.read_bytes(), b"\xff\xd8jpeg")
        self.assertEqual(seen["url"], "https://image.tmdb.org/t/p/w342/abc.jpg")
        self.assertIsNone(seen["auth"])

    def test_from_env_exits_without_token(self):
        with mock.patch.dict("os.environ", {}, clear=True), \
                mock.patch.object(wd, "load_env", return_value={}):
            with self.assertRaises(SystemExit) as ctx:
                tmdb.from_env()
        self.assertIn("TMDB_TOKEN", str(ctx.exception))


class SearchTitleTest(unittest.TestCase):
    def test_strips_season_and_years(self):
        self.assertEqual(find_tmdb.search_title("Young Sheldon: Season 7"), "Young Sheldon")
        self.assertEqual(find_tmdb.search_title("Attack on Titan: Complete Series (2013–2023)"), "Attack on Titan")
        self.assertEqual(find_tmdb.search_title("Exhuma (2024)"), "Exhuma")
        self.assertEqual(find_tmdb.search_title("Squid Game: Season 3"), "Squid Game")
        self.assertEqual(find_tmdb.search_title("Na Willa"), "Na Willa")


class ResolveTest(unittest.TestCase):
    def test_imdb_lookup_wins(self):
        client = FakeClient({"/find/tt38607663": {"movie_results": [{"id": 101}], "tv_results": []}})
        entry = {"title": "Na Willa", "kind": "movie", "imdb": "tt38607663"}
        self.assertEqual(find_tmdb.resolve(client, entry), ("movie/101", []))
        self.assertEqual(client.calls, [("/find/tt38607663", {"external_source": "imdb_id"})])

    def test_imdb_lookup_can_return_the_other_media_type(self):
        client = FakeClient({"/find/tt1": {"movie_results": [], "tv_results": [{"id": 7}]}})
        self.assertEqual(find_tmdb.resolve(client, {"title": "X", "kind": "movie", "imdb": "tt1"}), ("tv/7", []))

    def test_single_search_result(self):
        client = FakeClient({"/search/tv": {"results": [{"id": 1429, "name": "Attack on Titan", "first_air_date": "2013-04-07"}]}})
        entry = {"title": "Attack on Titan: Complete Series (2013–2023)", "kind": "series"}
        self.assertEqual(find_tmdb.resolve(client, entry), ("tv/1429", []))
        self.assertEqual(client.calls, [("/search/tv", {"query": "Attack on Titan"})])

    def test_one_exact_title_among_many(self):
        client = FakeClient({"/search/movie": {"results": [
            {"id": 1, "title": "Exhuma: The Making Of", "release_date": "2024-05-01"},
            {"id": 2, "title": "Exhuma", "release_date": "2024-02-22"},
        ]}})
        self.assertEqual(find_tmdb.resolve(client, {"title": "Exhuma (2024)", "kind": "movie"}), ("movie/2", []))

    def test_ambiguous_returns_candidates(self):
        client = FakeClient({"/search/movie": {"results": [
            {"id": 1, "title": "Dune", "release_date": "1984-12-14"},
            {"id": 2, "title": "Dune", "release_date": "2021-09-15"},
        ]}})
        tmdb_id, candidates = find_tmdb.resolve(client, {"title": "Dune", "kind": "movie"})
        self.assertIsNone(tmdb_id)
        self.assertEqual(candidates, [("movie/1", "Dune", "1984"), ("movie/2", "Dune", "2021")])

    def test_no_results(self):
        client = FakeClient({"/search/movie": {"results": []}})
        self.assertEqual(find_tmdb.resolve(client, {"title": "Nothing", "kind": "movie"}), (None, []))


class FetchTest(unittest.TestCase):
    def test_downloads_missing_poster_and_fills_imdb(self):
        client = FakeClient({"/tv/1429": {"poster_path": "/aot.jpg", "external_ids": {"imdb_id": "tt2560140"}}})
        entry = {"title": "Attack on Titan", "kind": "series", "tmdb": "tv/1429"}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(wd, "POSTER_DIR", pathlib.Path(tmp)):
            notes = fetch_posters.fetch(client, entry)
            self.assertTrue((pathlib.Path(tmp) / "tv-1429.jpg").is_file())
        self.assertEqual(entry["imdb"], "tt2560140")
        self.assertEqual(client.downloads, ["/aot.jpg"])
        self.assertEqual(notes, ["imdb tt2560140", "poster tv-1429.jpg"])
        self.assertEqual(client.calls, [("/tv/1429", {"append_to_response": "external_ids"})])

    def test_skips_when_poster_exists_and_imdb_known(self):
        client = FakeClient({})
        entry = {"title": "Na Willa", "kind": "movie", "tmdb": "movie/101", "imdb": "tt38607663"}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(wd, "POSTER_DIR", pathlib.Path(tmp)):
            (pathlib.Path(tmp) / "movie-101.jpg").write_bytes(b"jpg")
            self.assertEqual(fetch_posters.fetch(client, entry), [])
        self.assertEqual(client.calls, [])

    def test_keeps_existing_imdb_and_reports_missing_poster(self):
        client = FakeClient({"/movie/5": {"poster_path": None, "imdb_id": "tt999"}})
        entry = {"title": "X", "kind": "movie", "tmdb": "movie/5", "imdb": "tt1"}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(wd, "POSTER_DIR", pathlib.Path(tmp)):
            self.assertEqual(fetch_posters.fetch(client, entry), ["no poster on TMDB"])
        self.assertEqual(entry["imdb"], "tt1")


if __name__ == "__main__":
    unittest.main()
