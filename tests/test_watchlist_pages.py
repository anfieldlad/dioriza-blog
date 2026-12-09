import pathlib
import json
import re
import shutil
import subprocess
import tempfile
import unittest

import yaml

from tests import site

COUNTS = {"2019": 17, "2020": 14, "2021": 17, "2022": 13, "2023": 22, "2024": 11, "2025": 31, "2026": 28}


def facts(html):
    return dict(re.findall(r"<dt>([^<]+)</dt>\s*<dd>([^<]+)</dd>", html))


class YearPageTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/watchlist/2026/")

    def test_every_year_renders_all_rows(self):
        for year, count in COUNTS.items():
            html = site.read(f"/watchlist/{year}/")
            self.assertEqual(len(re.findall(r'<li class="watch-row"', html)), count, year)

    def test_rows_are_in_watch_order_with_numbers(self):
        rows = re.findall(r'<li class="watch-row" id="e(\d+)" data-kind="(movie|series)" data-rating="([0-9.]+)" data-order="(\d+)"', self.html)
        self.assertEqual([int(r[0]) for r in rows], list(range(1, 29)))
        self.assertEqual(rows[0][1:], ("series", "7.5", "1"))

    def test_movies_and_series_interleave_in_watch_order(self):
        titles = re.findall(r'<h3 class="watch-title"><a [^>]*>([^<]+)</a>', self.html)
        self.assertEqual(titles[:5], ["Leanne: Season 1 (2025)", "Frieren: Season 2", "One Piece: Season 2", "Na Willa", "Tunggu Aku Sukses Nanti"])
        self.assertEqual(titles[-3:], ["The Hunger Games: Sunrise on the Reaping", "Attack on Titan: Complete Series (2013–2023)", "Pulang Kampung"])
        self.assertIn('<span class="watch-n">1</span>', self.html)

    def test_fact_row_is_computed_from_data(self):
        self.assertEqual(facts(self.html), {"Titles": "28", "Movies": "10", "Series": "18", "Average": "7.7", "Reviews": "4"})
        self.assertEqual(facts(site.read("/watchlist/2023/"))["Movies"], "20")

    def test_rating_bar(self):
        self.assertRegex(self.html, r'<span class="rating-fill" style="width: 80%"></span></span><span class="rating-num">8</span>')
        self.assertIn('<span class="visually-hidden"> out of 10</span>', self.html)

    def test_outbound_links(self):
        self.assertIn('<a href="https://www.imdb.com/title/tt38607663/">Na Willa</a>', self.html)
        self.assertIn('<a href="https://www.rottentomatoes.com/tv/attack_on_titan">Attack on Titan', self.html)

    def test_reviews_are_in_the_html_and_toggles_start_hidden(self):
        self.assertIn("best anime of all time", self.html)
        toggles = re.findall(r'<button class="watch-toggle" type="button" aria-expanded="true" aria-controls="review-(\d+)" hidden><span class="watch-toggle-text">Close review</span><span class="visually-hidden">: [^<]+</span></button>', self.html)
        self.assertEqual(len(toggles), 4)
        for n in toggles:
            self.assertIn(f'<div class="watch-review prose" id="review-{n}">', self.html)

    def test_every_row_has_a_poster_or_fallback(self):
        posters = len(re.findall(r'<picture class="poster poster-thumb"', self.html))
        fallbacks = len(re.findall(r'<span class="poster poster-thumb poster-fallback" aria-hidden="true">', self.html))
        self.assertEqual(posters + fallbacks, 28)

    def test_breadcrumb_and_year_navigation(self):
        self.assertRegex(self.html, r'<nav class="crumbs label" aria-label="Breadcrumb"><a href="/watchlist/">Watchlist</a> · 2026</nav>')
        self.assertIn('<a rel="prev" href="/watchlist/2025/">← 2025</a>', self.html)
        self.assertNotIn('rel="next"', self.html)
        first = site.read("/watchlist/2019/")
        self.assertNotIn('rel="prev"', first)
        self.assertIn('<a rel="next" href="/watchlist/2020/">2020 →</a>', first)

    def test_legacy_rendering_is_gone(self):
        self.assertNotIn("watch-entry", self.html)
        self.assertNotIn("legacy-watch", self.html)
        for path in (site.ROOT / "content" / "watchlist").glob("20*.md"):
            self.assertNotIn("My Rating", path.read_text(encoding="utf-8"), path.name)
        self.assertFalse((site.ROOT / "assets" / "js" / "legacy-watch.js").exists())

    def test_old_urls_still_redirect(self):
        self.assertTrue(site.is_alias("/reviews/2026-movies-series/"))


class ValidationTest(unittest.TestCase):
    def test_missing_rating_fails_the_build_with_a_clear_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "site"
            shutil.copytree(site.ROOT, src, ignore=shutil.ignore_patterns(
                ".git", ".venv", "tools", "public", "resources", ".superpowers", "__pycache__"))
            path = src / "data" / "watchlist" / "2026.yaml"
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            del data["entries"][0]["rating"]
            path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
            result = subprocess.run([site.HUGO, "--source", str(src), "--destination", str(pathlib.Path(tmp) / "out")],
                                    capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('watchlist 2026 entry 1 (Leanne: Season 1 (2025)): missing "rating"', result.stdout + result.stderr)


class ControlsTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/watchlist/2026/")

    def test_controls_are_hidden_until_script_runs(self):
        self.assertIn('<div class="watch-controls" hidden>', self.html)

    def test_filter_and_sort_buttons(self):
        self.assertIn('<div class="segmented" role="group" aria-label="Show">', self.html)
        self.assertIn('<div class="segmented" role="group" aria-label="Sort by">', self.html)
        filters = re.findall(r'<button type="button" data-filter="(\w+)" aria-pressed="(true|false)">([^<]+)</button>', self.html)
        self.assertEqual(filters, [("all", "true", "All"), ("movie", "false", "Movies"), ("series", "false", "Series")])
        sorts = re.findall(r'<button type="button" data-sort="(\w+)" aria-pressed="(true|false)">([^<]+)</button>', self.html)
        self.assertEqual(sorts, [("order", "true", "Watch order"), ("rating", "false", "Rating")])
        self.assertIn('<p class="watch-status meta" aria-live="polite"></p>', self.html)

    def test_toggle_accessible_name_includes_title(self):
        self.assertRegex(self.html, r'<span class="watch-toggle-text">Close review</span><span class="visually-hidden">: Na Willa</span>|<span class="watch-toggle-text">Close review</span><span class="visually-hidden">: [^<]+</span>')

    def test_script_updates_only_visible_word(self):
        js = (site.ROOT / "assets" / "js" / "watchlist.js").read_text(encoding="utf-8")
        self.assertNotIn("button.textContent", js)

    def test_script_only_on_year_pages(self):
        self.assertRegex(self.html, r'<script src="/js/watchlist(?:\.min)?\.[0-9a-f]+\.js" integrity="[^"]+" defer></script>')
        self.assertNotRegex(site.read("/notes/it-project-paradox/"), r"/js/watchlist")

    def test_script_source_handles_toggle_filter_sort_and_hash(self):
        js = (site.ROOT / "assets" / "js" / "watchlist.js").read_text(encoding="utf-8")
        for needle in ('aria-expanded', 'aria-pressed', 'dataset.rating', 'dataset.order', 'location.hash', 'Read review', '.watch-toggle-text', 'by rating', 'in watch order', 'hashchange'):
            self.assertIn(needle, js)


class TidyTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/watchlist/2026/")

    def test_fallback_initials_are_letters_only(self):
        # Every real entry has a poster now, so build a copy whose 2026 entries have no tmdb id.
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "site"
            shutil.copytree(site.ROOT, src, ignore=shutil.ignore_patterns(
                ".git", ".venv", "tools", "public", "resources", ".superpowers", "__pycache__", "posters"))
            path = src / "data" / "watchlist" / "2026.yaml"
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            for entry in data["entries"]:
                entry.pop("tmdb", None)
            data["entries"][3]["title"] = "Exhuma (2024)"
            data["entries"][4]["title"] = "1899"
            path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
            out = pathlib.Path(tmp) / "out"
            result = subprocess.run([site.HUGO, "--source", str(src), "--destination", str(out), "--quiet"],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            html = (out / "watchlist" / "2026" / "index.html").read_text(encoding="utf-8")
        found = re.findall(r'poster-fallback" aria-hidden="true">([^<]*)<', html)
        self.assertEqual(len(found), len(data["entries"]))
        self.assertEqual(found[3], "E")
        self.assertEqual(found[4], "•")
        for text in found:
            self.assertRegex(text, r"^(?:[^\W\d_]{1,2}|•)$")
            self.assertEqual(text, text.upper())

    def test_every_entry_has_a_poster(self):
        self.assertNotIn("poster-fallback", self.html)
        self.assertRegex(self.html, r'<source srcset="/posters/movie-1476928_hu_[0-9a-f]+\.webp" type="image/webp">')

    def test_reviews_start_with_a_paragraph(self):
        reviews = re.findall(r'<div class="watch-review prose" id="review-\d+">(\s*<?[^>]{0,3})', self.html)
        self.assertTrue(reviews)
        for r in reviews:
            self.assertTrue(r.strip().startswith("<p"), r)

    def test_titles_heading_precedes_list(self):
        h = '<h2 class="visually-hidden">Titles</h2>'
        self.assertIn(h, self.html)
        self.assertLess(self.html.index(h), self.html.index('<ol class="watch-list">'))


class IndexTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/watchlist/")

    def test_years_newest_first_with_fact_rows(self):
        years = re.findall(r'<a class="year-link" href="/watchlist/(\d{4})/">', self.html)
        self.assertEqual(years, ["2026", "2025", "2024", "2023", "2022", "2021", "2020", "2019"])
        self.assertEqual(self.html.count('<dl class="fact-row fact-row-compact">'), 8)

    def test_all_time_top_rated(self):
        top = re.search(r'<ol class="top-list">(.*?)</ol>', self.html, re.S).group(1)
        links = re.findall(r'<a class="top-title" href="/watchlist/(\d{4})/#e(\d+)">', top)
        self.assertEqual(len(links), 15)
        self.assertEqual(links[0][0], "2026")
        years = [y for y, _ in links]
        self.assertEqual(years, sorted(years, reverse=True))

    def test_written_reviews(self):
        reviews = re.search(r'<ol class="review-list">(.*?)</ol>', self.html, re.S).group(1)
        self.assertEqual(len(re.findall(r'<li class="review-item">', reviews)), 4)
        self.assertIn('href="/watchlist/2026/#e', reviews)
        self.assertIn("For me, it&rsquo;s the best anime of all time.", reviews)
        self.assertIn("Finally, after years, I&rsquo;ve finished this series.", reviews)

    def test_tmdb_credit_in_footer(self):
        for path in ("/", "/watchlist/", "/notes/"):
            self.assertIn("This product uses the TMDB API but is not endorsed or certified by TMDB.", site.read(path))

    def test_tmdb_logo_in_footer(self):
        html = site.read("/")
        self.assertRegex(html, r'<a class="tmdb-logo" href="https://www.themoviedb.org/"><img src="/images/tmdb(?:\.[0-9a-f]+)?\.svg" alt="TMDB" width="\d+" height="\d+"></a>')
        svg = (site.ROOT / "assets" / "images" / "tmdb.svg").read_text(encoding="utf-8")
        self.assertNotIn("<script", svg)

    def test_anchor_offset_for_sticky_bar(self):
        css = (site.ROOT / "assets" / "css" / "layout.css").read_text(encoding="utf-8")
        self.assertIn("scroll-margin-top: 4.5rem", css)


if __name__ == "__main__":
    unittest.main()


class JsonLdWordCountTest(unittest.TestCase):
    @staticmethod
    def page_schema(path):
        html = site.read(path)
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        return json.loads(blocks[-1])

    def test_watchlist_year_page_omits_zero_word_count(self):
        self.assertNotIn('"wordCount":0', site.read("/watchlist/2026/").replace(" ", ""))
        self.assertNotIn("wordCount", self.page_schema("/watchlist/2026/"))

    def test_note_page_keeps_word_count(self):
        self.assertGreater(self.page_schema("/notes/it-project-paradox/")["wordCount"], 0)
