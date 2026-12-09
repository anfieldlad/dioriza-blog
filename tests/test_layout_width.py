"""Desktop widths: wide list pages, reading-width pages."""
import re
import unittest

from tests import site

WIDE = ["/", "/watchlist/", "/watchlist/2026/", "/trips/"]
READING = ["/notes/it-project-paradox/", "/trips/tokyo-2023/", "/about/", "/notes/", "/years/2026/"]


def main_tag(path):
    return re.search(r"<main [^>]*>", site.read(path)).group(0)


class WidthOptInTest(unittest.TestCase):
    def test_wide_pages(self):
        for path in WIDE:
            with self.subTest(path=path):
                self.assertRegex(main_tag(path), r'class="?main main-wide"?[ >]')

    def test_reading_pages(self):
        for path in READING:
            with self.subTest(path=path):
                self.assertRegex(main_tag(path), r'class="?main"?[ >]')

    def test_frame_wraps_main_and_footer(self):
        html = site.read("/")
        frame = html.split('class="main-frame"', 1)[1]
        self.assertLess(frame.index("<main "), frame.index("site-footer"))


class WidthCssTest(unittest.TestCase):
    def css(self, name):
        return (site.ROOT / "assets/css" / name).read_text()

    def test_tokens(self):
        tokens = self.css("tokens.css")
        self.assertIn("--read-w: 760px;", tokens)
        self.assertIn("--wide-w: 1200px;", tokens)

    def test_no_hard_coded_760(self):
        for path in (site.ROOT / "assets/css").rglob("*.css"):
            if path.name == "tokens.css":
                continue
            with self.subTest(path=path.name):
                self.assertNotIn("760px", path.read_text())

    def test_layout_rules(self):
        layout = self.css("layout.css")
        self.assertRegex(layout, r"\.main-frame \{[^}]*max-width: var\(--wide-w\);[^}]*margin-inline: auto;")
        self.assertRegex(layout, r"\.main \{[^}]*max-width: var\(--read-w\);")
        self.assertRegex(layout, r"\.main-wide \{ max-width: none; \}")


class MobileFrameTest(unittest.TestCase):
    def test_below_900_frame_keeps_old_760_left_aligned_cap(self):
        layout = (site.ROOT / "assets/css/layout.css").read_text()
        mobile = layout.split("@media (max-width: 899px)", 1)[1].split("\n}\n", 1)[0]
        self.assertIn(".main-frame { max-width: var(--read-w); margin-inline: 0; }", mobile)


class HomeWideTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/")

    def test_recent_posters_use_card_size(self):
        cards = re.findall(r'<a class="recent-card"[^>]*>\s*<picture class="poster poster-card">.*?<img [^>]*width="180" height="270"', self.html, re.S)
        self.assertEqual(len(cards), 6)

    def test_lower_grid_holds_review_trip_notes_in_order(self):
        lower = self.html.split('<div class="home-lower">', 1)[1]
        ids = re.findall(r'<section class="home-block[^"]*" aria-labelledby="([a-z-]+)">', lower)
        self.assertEqual(ids, ["review-title", "trip-title", "notes-title"])
        self.assertNotIn("home-split", self.html)

    def test_three_columns_from_1400(self):
        css = (site.ROOT / "assets/css/components/home.css").read_text()
        wide = css.split("@media (min-width: 1400px)", 1)[1]
        self.assertIn(".home-lower { grid-template-columns: minmax(0, 5fr) minmax(0, 4fr) minmax(0, 3fr);", wide)


class YearAsideTest(unittest.TestCase):
    def test_aside_holds_head_facts_controls_before_list(self):
        html = site.read("/watchlist/2026/")
        aside = re.search(r'<div class="year-aside">(.*?)</div>\s*<h2 class="visually-hidden">Titles</h2>', html, re.S)
        self.assertIsNotNone(aside)
        block = aside.group(1)
        for needle in ('class="article-head"', 'class="fact-row', 'class="watch-controls"'):
            self.assertIn(needle, block)

    def test_css(self):
        css = (site.ROOT / "assets/css/components/watchlist.css").read_text()
        wide = css.split("@media (min-width: 1400px)", 1)[1]
        self.assertIn(".watchlist-year { display: grid; grid-template-columns: 300px minmax(0, 1fr);", wide)
        self.assertRegex(wide, r"\.year-aside \{[^}]*position: sticky;[^}]*max-height: calc\(100vh - 48px\);")


class TripsIndexWideTest(unittest.TestCase):
    def test_lead_then_years_inside_grid(self):
        html = site.read("/trips/")
        grid = html.split('<div class="trips-index">', 1)[1]
        self.assertLess(grid.index('class="trip-lead"'), grid.index('<div class="trip-years">'))
        years = grid.split('<div class="trip-years">', 1)[1]
        self.assertEqual(len(re.findall(r'<section class="trip-year"', years)), len(re.findall(r'<section class="trip-year"', html)))

    def test_css(self):
        css = (site.ROOT / "assets/css/components/trips.css").read_text()
        wide = css.split("@media (min-width: 1400px)", 1)[1]
        self.assertIn(".trips-index { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr);", wide)
        self.assertRegex(wide, r"\.trips-index > \.trip-lead \{[^}]*position: sticky;")


class FinalReviewFixesTest(unittest.TestCase):
    def css(self, name):
        return (site.ROOT / "assets/css/components" / name).read_text()

    def test_pull_quote_keeps_reading_measure(self):
        self.assertRegex(self.css("home.css"), r"\.pull \{ max-width: var\(--measure\);")

    def test_year_page_and_trips_index_keep_read_width_below_1400(self):
        for name, selector in (("watchlist.css", ".watchlist-year"), ("trips.css", ".trips-index")):
            narrow = self.css(name).split("@media (max-width: 1399px)", 1)[1]
            self.assertIn(f"{selector} {{ max-width: var(--read-w); }}", narrow)

    def test_lead_photo_sizes_follow_the_lead_column(self):
        def add_photo(src):
            import shutil
            bundle = src / "content/trips/umroh-2024"
            shutil.copy(src / "assets/posters/movie-1476928.jpg", bundle / "a.jpg")
            md = bundle / "index.md"
            md.write_text(md.read_text().replace('city = "Madinah & Mecca"', 'city = "Madinah & Mecca"\nhero = "a.jpg"', 1))

        from tests.test_trips import build_copy
        code, log, out = build_copy(add_photo)
        self.assertEqual(code, 0, log)
        html = (out / "trips/index.html").read_text()
        self.assertIn('sizes="(max-width: 899px) 100vw, (max-width: 1399px) 760px, 480px"', html)
        page = (out / "trips/umroh-2024/index.html").read_text()
        self.assertIn('sizes="(max-width: 899px) 100vw, 760px"', page)
