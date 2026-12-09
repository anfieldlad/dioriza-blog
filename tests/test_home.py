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
        self.assertEqual(links, [("2026", str(n)) for n in (28, 27, 26, 25, 24, 23)])

    def test_card_content(self):
        card = re.search(r'<li class="recent-item">(.*?)</li>', self.block, re.S).group(1)
        self.assertIn("Pulang Kampung", card)
        self.assertRegex(card, r'<span class="rating-chip"><span class="visually-hidden">Rated </span>[0-9.]+<span class="visually-hidden"> out of 10</span></span>')
        self.assertRegex(card, r'class="recent-where meta">[^<]+<')
        self.assertRegex(card, r'<img [^>]*alt=""')


class LatestReviewTest(unittest.TestCase):
    def setUp(self):
        self.block = section(site.read("/"), "review-title")

    def test_latest_review_is_attack_on_titan(self):
        self.assertIn('<h2 id="review-title">Latest review</h2>', self.block)
        self.assertIn("Attack on Titan: Complete Series (2013–2023)", self.block)
        self.assertIn('href="/watchlist/2026/#e27"', self.block)
        self.assertIn(">Read the review →</a>", self.block)

    def test_pull_quote_is_first_sentence(self):
        quote = re.search(r'<blockquote class="pull">\s*<p>(.*?)</p>', self.block, re.S).group(1)
        self.assertTrue(quote.startswith("Years after its release"), quote)
        self.assertTrue(quote.rstrip().endswith((".", "!", "?")), quote)
        self.assertNotIn("<", quote)
