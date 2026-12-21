import io
import pathlib
import tempfile
import unittest
import urllib.error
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

    def test_download_rejects_non_jpeg(self):
        def urlopen(request, timeout):
            return FakeResponse(b"<html>nope</html>")

        with tempfile.TemporaryDirectory() as tmp:
            dest = pathlib.Path(tmp) / "movie-1.jpg"
            with self.assertRaises(ValueError) as ctx:
                tmdb.Client("secret", urlopen=urlopen).download("/abc.jpg", dest)
            self.assertIn("/abc.jpg", str(ctx.exception))
            self.assertNotIn("secret", str(ctx.exception))
            self.assertFalse(dest.exists())
            self.assertFalse(dest.with_suffix(".part").exists())

    def test_retries_429_then_succeeds(self):
        calls = []

        def urlopen(request, timeout):
            calls.append(1)
            if len(calls) == 1:
                raise urllib.error.HTTPError(request.full_url, 429, "slow", {"Retry-After": "1"}, None)
            return FakeResponse(b'{"ok": true}')

        with mock.patch.object(tmdb.time, "sleep") as sleep:
            self.assertEqual(tmdb.Client("s", urlopen=urlopen).get("/x"), {"ok": True})
        sleep.assert_called_once_with(1)

    def test_retries_5xx_and_url_errors(self):
        calls = []

        def urlopen(request, timeout):
            calls.append(1)
            if len(calls) == 1:
                raise urllib.error.HTTPError(request.full_url, 503, "down", {}, None)
            if len(calls) == 2:
                raise urllib.error.URLError("reset")
            return FakeResponse(b'{"ok": true}')

        with mock.patch.object(tmdb.time, "sleep"):
            self.assertEqual(tmdb.Client("s", urlopen=urlopen).get("/x"), {"ok": True})
        self.assertEqual(len(calls), 3)

    def test_does_not_retry_404(self):
        def urlopen(request, timeout):
            raise urllib.error.HTTPError(request.full_url, 404, "nf", {}, None)

        with mock.patch.object(tmdb.time, "sleep") as sleep:
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                tmdb.Client("s", urlopen=urlopen).get("/x")
        ctx.exception.close()
        sleep.assert_not_called()

    def test_from_env_exits_without_token(self):
        with mock.patch.dict("os.environ", {}, clear=True), \
                mock.patch.object(wd, "load_env", return_value={}):
            with self.assertRaises(SystemExit) as ctx:
                tmdb.from_env()
        self.assertIn("TMDB_TOKEN", str(ctx.exception))


class SearchTitleTest(unittest.TestCase):
    def test_strips_season_and_years(self):
        self.assertEqual(find_tmdb.search_title("Young Sheldon: Season 7", "series"), "Young Sheldon")
        self.assertEqual(find_tmdb.search_title("Attack on Titan: Complete Series (2013–2023)", "series"), "Attack on Titan")
        self.assertEqual(find_tmdb.search_title("Exhuma (2024)", "movie"), "Exhuma")
        self.assertEqual(find_tmdb.search_title("Squid Game: Season 3", "series"), "Squid Game")
        self.assertEqual(find_tmdb.search_title("Na Willa", "movie"), "Na Willa")
        self.assertEqual(find_tmdb.search_title("Counterpart", "series"), "Counterpart")
        self.assertEqual(find_tmdb.search_title("Counterpart 2", "series"), "Counterpart 2")
        self.assertEqual(find_tmdb.search_title("Foo: Part 2", "series"), "Foo")
        self.assertEqual(find_tmdb.search_title("Money Heist: Part 3", "series"), "Money Heist")

    def test_movies_keep_volume_and_part(self):
        self.assertEqual(
            find_tmdb.search_title("Guardians of the Galaxy Vol. 3", "movie"),
            "Guardians of the Galaxy Vol. 3",
        )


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

    def test_single_non_matching_result_is_a_candidate(self):
        client = FakeClient({"/search/tv": {"results": [{"id": 9, "name": "Berapi", "first_air_date": "2020-01-01"}]}})
        entry = {"title": "GJLS: Berapi-Api", "kind": "series"}
        self.assertEqual(find_tmdb.resolve(client, entry), (None, [("tv/9", "Berapi", "2020")]))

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


class MainSavesProgressTest(unittest.TestCase):
    def _data(self, tmp):
        path = pathlib.Path(tmp) / "2024.yaml"
        data = {"entries": [
            {"title": "A", "kind": "movie"},
            {"title": "B", "kind": "movie"},
        ]}
        return path, data

    def test_find_tmdb_dumps_when_a_later_entry_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, data = self._data(tmp)
            path.write_text("x")

            def resolve(client, entry):
                if entry["title"] == "B":
                    raise RuntimeError("boom")
                return "movie/1", []

            with mock.patch.object(wd, "year_files", return_value=[path]), \
                    mock.patch.object(wd, "load", return_value=data), \
                    mock.patch.object(wd, "dump") as dump, \
                    mock.patch.object(tmdb, "from_env", return_value=object()), \
                    mock.patch.object(find_tmdb, "resolve", resolve):
                with self.assertRaises(RuntimeError):
                    find_tmdb.main([])
            dump.assert_called_once()
            self.assertEqual(data["entries"][0]["tmdb"], "movie/1")

    def test_fetch_posters_dumps_when_a_later_entry_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, data = self._data(tmp)
            for e in data["entries"]:
                e["tmdb"] = "movie/1"

            def fetch(client, entry):
                if entry["title"] == "B":
                    raise RuntimeError("boom")
                entry["imdb"] = "tt1"
                return ["imdb tt1"]

            with mock.patch.object(wd, "year_files", return_value=[path]), \
                    mock.patch.object(wd, "load", return_value=data), \
                    mock.patch.object(wd, "dump") as dump, \
                    mock.patch.object(tmdb, "from_env", return_value=object()), \
                    mock.patch.object(fetch_posters, "fetch", fetch):
                with self.assertRaises(RuntimeError):
                    fetch_posters.main()
            dump.assert_called_once()


if __name__ == "__main__":
    unittest.main()
