import unittest

import migrate_watchlist as mw
import watchlist_data as wd

PLAIN = '<p><a href="https://www.imdb.com/title/tt38607663/"><strong>Na Willa</strong></a><br />My Rating: 8<br />Trans Studio Mall Bandung XXI</p>'

FEATURED = '''<article class="watch-entry watch-entry-featured">
  <div class="watch-entry-main">
    <h3 class="watch-title"><a href="https://www.rottentomatoes.com/tv/attack_on_titan"><strong>Attack on Titan: Complete Series (2013–2023)</strong></a></h3>
    <div class="watch-meta">
      <span class="watch-rating">&#9733; 9</span>
      <span class="watch-source">Netflix</span>
    </div>
  </div>
  <div class="watch-review">
    <p>Years after its release, I finally <em>watched</em> it.</p>

    <p>For me, it's the best anime of all time.</p>
  </div>
</article>'''


class ParseTest(unittest.TestCase):
    def test_plain_entry_with_imdb_link(self):
        self.assertEqual(mw.parse_body(PLAIN), [{
            "title": "Na Willa", "rating": 8, "where": "Trans Studio Mall Bandung XXI",
            "imdb": "tt38607663", "kind": "movie",
        }])

    def test_br_without_slash_entities_and_half_ratings(self):
        body = '<p><a href="https://m.imdb.com/title/tt6263850/"><strong>Deadpool &amp; Wolverine</strong></a><br>My Rating: 7.5<br>Living World Kota Wisata XXI - IMAX</p>'
        entry = mw.parse_body(body)[0]
        self.assertEqual(entry["title"], "Deadpool & Wolverine")
        self.assertEqual(entry["rating"], 7.5)
        self.assertEqual(entry["imdb"], "tt6263850")
        self.assertEqual(entry["where"], "Living World Kota Wisata XXI - IMAX")

    def test_multiline_title_and_missing_closing_p(self):
        body = ('<!-- wp:paragraph -->\n<p><a href="https://www.rottentomatoes.com/tv/young_sheldon/s07"><strong>Young Sheldon: Season 7\n'
                '</strong></a><br>My Rating: 8<br>Netflix\n<!-- /wp:paragraph -->')
        entry = mw.parse_body(body)[0]
        self.assertEqual(entry["title"], "Young Sheldon: Season 7")
        self.assertEqual(entry["where"], "Netflix")
        self.assertEqual(entry["link"], "https://www.rottentomatoes.com/tv/young_sheldon/s07")
        self.assertNotIn("imdb", entry)

    def test_static_rotten_tomatoes_host_is_fixed(self):
        body = '<p><a href="https://static.rottentomatoes.com/tv/one_piece_2023/s02"><strong>One Piece: Season 2</strong></a><br />My Rating: 8<br />Netflix</p>'
        self.assertEqual(mw.parse_body(body)[0]["link"], "https://www.rottentomatoes.com/tv/one_piece_2023/s02")

    def test_kind_comes_from_the_last_hr(self):
        body = PLAIN + "\n<hr />\n" + PLAIN.replace("Na Willa", "Two") + "\n<hr />\n" + PLAIN.replace("Na Willa", "Three")
        kinds = [(e["title"], e["kind"]) for e in mw.parse_body(body)]
        self.assertEqual(kinds, [("Na Willa", "movie"), ("Two", "movie"), ("Three", "series")])

    def test_no_hr_means_all_movies(self):
        self.assertEqual(mw.parse_body(PLAIN)[0]["kind"], "movie")

    def test_featured_entry_keeps_review_as_markdown_in_document_order(self):
        body = "<hr />\n" + PLAIN + "\n" + FEATURED
        entries = mw.parse_body(body)
        self.assertEqual([e["title"] for e in entries], ["Na Willa", "Attack on Titan: Complete Series (2013–2023)"])
        aot = entries[1]
        self.assertEqual(aot["kind"], "series")
        self.assertEqual(aot["rating"], 9)
        self.assertEqual(aot["where"], "Netflix")
        self.assertEqual(aot["link"], "https://www.rottentomatoes.com/tv/attack_on_titan")
        self.assertEqual(aot["review"], "Years after its release, I finally *watched* it.\n\nFor me, it's the best anime of all time.\n")


EXPECTED = {
    "2019": (17, 8, 7.5), "2020": (14, 7, 7.4), "2021": (17, 8, 7.7), "2022": (13, 9, 8.1),
    "2023": (22, 20, 7.5), "2024": (11, 5, 8.2), "2025": (31, 20, 7.7), "2026": (28, 10, 7.7),
}


class MigratedDataTest(unittest.TestCase):
    def test_every_year_matches_the_old_content(self):
        found = {}
        for path in wd.year_files():
            entries = wd.load(path)["entries"]
            movies = sum(1 for e in entries if e["kind"] == "movie")
            avg = round(sum(e["rating"] for e in entries) / len(entries), 1)
            found[path.stem] = (len(entries), movies, avg)
        self.assertEqual(found, EXPECTED)

    def test_every_entry_is_valid(self):
        for path in wd.year_files():
            for n, entry in enumerate(wd.load(path)["entries"], 1):
                self.assertEqual(wd.validate_entry(entry, path.stem, n), [])

    def test_2026_reviews_survive(self):
        entries = wd.load(wd.DATA_DIR / "2026.yaml")["entries"]
        reviews = [e for e in entries if "review" in e]
        self.assertEqual(len(reviews), 4)
        self.assertTrue(any("best anime of all time" in e["review"] for e in reviews))


if __name__ == "__main__":
    unittest.main()
