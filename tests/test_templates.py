import re
import unittest

from tests import site


class ArticleTemplateTest(unittest.TestCase):
    def test_note_uses_article_template(self):
        html = site.read("/notes/it-project-paradox/")
        self.assertRegex(html, r'<article class="?article"?')
        self.assertRegex(html, r'<p class="?label"?>Notes</p>')
        self.assertRegex(html, r'<time datetime="?2020-03-23"?>23 March 2020</time>')
        self.assertRegex(html, r'<div class="?prose"?>')

    def test_trip_article_shows_country(self):
        html = site.read("/trips/tokyo-2023/")
        self.assertRegex(html, r'<nav class="?crumbs label"? aria-label="?Breadcrumb"?><a href="?/trips/"?>Trips</a> · Japan')
        self.assertIn("Japan", re.search(r'<header class="?article-head"?>(.*?)</header>', html, re.S).group(1))

    def test_standalone_page_has_no_date(self):
        html = site.read("/about/")
        head = re.search(r'<header class="?article-head"?>(.*?)</header>', html, re.S).group(1)
        self.assertNotIn("<time", head)
        self.assertIn("About", head)


class ArchiveTemplateTest(unittest.TestCase):
    def test_notes_index_is_grouped_by_year(self):
        html = site.read("/notes/")
        years = re.findall(r'<h2 class="?archive-year-label"?[^>]*>(\d{4})</h2>', html)
        self.assertEqual(years, ["2020", "2018"])
        self.assertEqual(len(re.findall(r'class="?archive-row"?', html)), 3)

    def test_taxonomy_lists_every_page_without_pagination(self):
        html = site.read("/categories/movies-and-series/")
        self.assertEqual(len(re.findall(r'<li class="archive-row">', html)), 8)
        self.assertNotIn('class="pagination"', html)

    def test_trips_index_lists_all_six_trips(self):
        html = site.read("/trips/")
        self.assertEqual(len(re.findall(r'<li class="?trip-row[ "]', html)), 6)

    def test_home_lists_recent_posts_without_pages(self):
        html = site.read("/")
        self.assertIn('href="/watchlist/2026/"', html)
        self.assertNotIn('class="archive-title" href="/about/"', html)
        self.assertIn('<h2 id="recent-title">Recently watched</h2>', html)

    def test_year_taxonomy_term_page(self):
        html = site.read("/years/2026/")
        self.assertRegex(html, r'class="?archive-row"?')

    def test_terms_page_lists_counts(self):
        html = site.read("/destinations/")
        self.assertRegex(html, r'class="?archive-row"?')


if __name__ == "__main__":
    unittest.main()
