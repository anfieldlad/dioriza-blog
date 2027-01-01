"""Home page blocks."""
import re
import unittest

from tests import site


def section(html, label_id):
    return re.search(rf'<section class="home-block[^"]*" aria-labelledby="{label_id}">(.*?)</section>', html, re.S).group(1)


class RecentTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/")
        self.block = section(self.html, "recent-title")

    def test_heading_and_year_link(self):
        self.assertIn('<h2 id="recent-title">Recently watched</h2>', self.block)
        self.assertIn('<a class="more" href="/watchlist/2026/">2026 watchlist →</a>', self.block)

    def test_six_newest_entries_latest_first(self):
        links = re.findall(r'<a class="recent-card" href="/watchlist/(\d{4})/#e(\d+)">', self.block)
        self.assertEqual(links, [("2026", str(n)) for n in (32, 31, 30, 29, 28, 27)])

    def test_card_content(self):
        card = re.search(r'<li class="recent-item">(.*?)</li>', self.block, re.S).group(1)
        self.assertIn("Stuart Fails to Save the Universe: Season 1", card)
        self.assertRegex(card, r'<span class="rating-chip"><span class="visually-hidden">Rated </span>[0-9.]+<span class="visually-hidden"> out of 10</span></span>')
        self.assertRegex(card, r'class="recent-where meta">[^<]+<')
        self.assertRegex(card, r'<img [^>]*alt=""')


class LatestReviewTest(unittest.TestCase):
    def setUp(self):
        self.block = section(site.read("/"), "review-title")

    def test_latest_review_is_stuart_fails(self):
        self.assertIn('<h2 id="review-title">Latest review</h2>', self.block)
        self.assertIn("Stuart Fails to Save the Universe: Season 1", self.block)
        self.assertIn('href="/watchlist/2026/#e32"', self.block)
        self.assertIn(">Read the review →</a>", self.block)

    def test_pull_quote_uses_the_entry_quote(self):
        from tests.test_trips import build_copy

        def add_quote(src):
            f = src / "data/watchlist/2026.yaml"
            f.write_text(f.read_text().replace(
                "    link: https://www.rottentomatoes.com/tv/stuart_fails_to_save_the_universe/s01\n",
                "    link: https://www.rottentomatoes.com/tv/stuart_fails_to_save_the_universe/s01\n    quote: Creativity is good, but the comedy is too thin.\n"))

        code, log, out = build_copy(add_quote)
        self.assertEqual(code, 0, log)
        block = section((out / "index.html").read_text(), "review-title")
        quote = re.search(r'<blockquote class="pull">\s*<p>(.*?)</p>', block, re.S).group(1)
        self.assertEqual(quote.strip(), "Creativity is good, but the comedy is too thin.")

    def test_pull_quote_falls_back_to_first_sentence(self):
        from tests.test_trips import build_copy

        def drop_quote(src):
            f = src / "data/watchlist/2026.yaml"
            f.write_text(re.sub(r"\n    quote: [^\n]*", "", f.read_text()))

        code, log, out = build_copy(drop_quote)
        self.assertEqual(code, 0, log)
        block = section((out / "index.html").read_text(), "review-title")
        quote = re.search(r'<blockquote class="pull">\s*<p>(.*?)</p>', block, re.S).group(1)
        self.assertTrue(quote.startswith("Having watched all of The Big Bang Theory"), quote)
        self.assertTrue(quote.rstrip().endswith((".", "!", "?")), quote)
        self.assertNotIn("<", quote)


class TripNotesTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/")

    def test_latest_trip(self):
        block = section(self.html, "trip-title")
        self.assertIn('<h2 id="trip-title">Latest trip</h2>', block)
        self.assertIn('href="/trips/umroh-2024/"', block)
        self.assertIn("Umroh 2024", block)
        self.assertIn("Saudi Arabia · October 2024", block)
        self.assertRegex(block, r'<a href="/trips/umroh-2024/" aria-hidden="true" tabindex="-1"><img class="trip-photo trip-photo-lead" [^>]*alt=""')

    def test_latest_three_notes_with_year(self):
        block = section(self.html, "notes-title")
        items = re.findall(r'<li><a href="(/notes/[^"]+/)">([^<]+)</a>\s*<span class="meta">(\d{4})</span></li>', block)
        self.assertEqual(len(items), 3)
        self.assertEqual([y for _, _, y in items], sorted([y for _, _, y in items], reverse=True))
        self.assertIn('<a class="more" href="/notes/">All notes →</a>', block)

    def test_lower_wrapper(self):
        self.assertRegex(self.html, r'<div class="home-lower">\s*<section class="home-block home-review" aria-labelledby="review-title">')

    def test_old_latest_list_is_gone(self):
        self.assertNotIn('class="archive-row"', self.html)


class ReviewPosterCssTest(unittest.TestCase):
    def test_review_poster_fills_its_grid_column(self):
        # .poster-strip is a fixed 120px; the review column narrows to 80px on small screens.
        css = (site.ROOT / "assets/css/components/home.css").read_text()
        self.assertIn(".review-feature .poster-strip { width: 100%; }", css)
