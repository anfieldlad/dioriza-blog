import pathlib
import tempfile
import unittest

import watchlist_data as wd


class DumpTest(unittest.TestCase):
    def test_field_order_and_literal_review(self):
        data = {"entries": [{
            "review": "First paragraph.\n\nSecond paragraph.\n",
            "rating": 9, "where": "Netflix", "kind": "series", "title": "Attack on Titan",
            "link": "https://example.org/aot",
        }]}
        text = wd.dumps(data)
        self.assertEqual(
            text,
            "entries:\n"
            "  - title: Attack on Titan\n"
            "    kind: series\n"
            "    rating: 9\n"
            "    where: Netflix\n"
            "    link: https://example.org/aot\n"
            "    review: |\n"
            "      First paragraph.\n"
            "\n"
            "      Second paragraph.\n",
        )

    def test_round_trip(self):
        data = {"entries": [{"title": "Na Willa", "kind": "movie", "rating": 7.5,
                             "where": "Trans Studio Mall Bandung XXI", "imdb": "tt38607663"}]}
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "2026.yaml"
            wd.dump(data, path)
            self.assertEqual(wd.load(path), data)

    def test_load_empty_file_has_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "2030.yaml"
            path.write_text("", encoding="utf-8")
            self.assertEqual(wd.load(path), {"entries": []})


class CommittedDataTest(unittest.TestCase):
    def test_committed_yaml_is_dump_stable(self):
        for p in wd.year_files():
            self.assertEqual(wd.dumps(wd.load(p)), p.read_text(encoding="utf-8"), p.name)


class ValidateTest(unittest.TestCase):
    def good(self, **extra):
        entry = {"title": "Na Willa", "kind": "movie", "rating": 8, "where": "XXI"}
        entry.update(extra)
        return entry

    def test_valid_entry_has_no_errors(self):
        self.assertEqual(wd.validate_entry(self.good(tmdb="movie/12", imdb="tt1"), "2026", 1), [])

    def test_missing_required_field_names_year_entry_and_field(self):
        entry = self.good()
        del entry["rating"]
        self.assertEqual(wd.validate_entry(entry, "2026", 3),
                         ["2026 entry 3 (Na Willa): missing 'rating'"])

    def test_bad_values(self):
        self.assertTrue(wd.validate_entry(self.good(kind="film"), "2026", 1))
        self.assertTrue(wd.validate_entry(self.good(rating=7.3), "2026", 1))
        self.assertTrue(wd.validate_entry(self.good(rating=11), "2026", 1))
        self.assertTrue(wd.validate_entry(self.good(rating=True), "2026", 1))
        self.assertTrue(wd.validate_entry(self.good(tmdb="1429"), "2026", 1))
        self.assertTrue(wd.validate_entry(self.good(imdb="38607663"), "2026", 1))


class EnvTest(unittest.TestCase):
    def test_reads_key_values_and_ignores_comments(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / ".env"
            path.write_text("# comment\nTMDB_TOKEN=\"abc.def\"\n\nOTHER = 1\n", encoding="utf-8")
            self.assertEqual(wd.load_env(path), {"TMDB_TOKEN": "abc.def", "OTHER": "1"})

    def test_missing_file_is_empty(self):
        self.assertEqual(wd.load_env(pathlib.Path("/nonexistent/.env")), {})


if __name__ == "__main__":
    unittest.main()
