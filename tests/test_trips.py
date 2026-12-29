"""Trip bundles, trip pages, the trips index and the gallery shortcode."""
import pathlib
import re
import shutil
import subprocess
import tempfile
import tomllib
import unittest

from tests import site

TRIPS = ["tokyo-2018", "singapore-2019", "osaka-kyoto-2019", "cancelled-singapore-2020", "tokyo-2023", "umroh-2024", "around-java"]


def front_matter(slug):
    text = (site.ROOT / "content" / "trips" / slug / "index.md").read_text(encoding="utf-8-sig")
    return tomllib.loads(text.split("+++")[1])


class BundleTest(unittest.TestCase):
    def test_every_trip_is_a_bundle(self):
        for slug in TRIPS:
            self.assertTrue((site.ROOT / "content" / "trips" / slug / "index.md").exists(), slug)
            self.assertFalse((site.ROOT / "content" / "trips" / f"{slug}.md").exists(), slug)

    def test_front_matter_fields(self):
        for slug in TRIPS:
            fm = front_matter(slug)
            for key in ("title", "slug", "summary", "country", "city", "highlights", "status"):
                self.assertIn(key, fm, f"{slug}: {key}")
            self.assertIn(fm["status"], ("done", "cancelled"))
            if fm["status"] == "done":
                self.assertLessEqual(fm["start"], fm["end"], slug)
                if "compilation" not in fm:
                    self.assertGreaterEqual(len(fm["route"]), 2, slug)

    def test_tokyo_2023_matches_the_spec(self):
        fm = front_matter("tokyo-2023")
        self.assertEqual(str(fm["start"]), "2023-11-04")
        self.assertEqual(str(fm["end"]), "2023-11-11")
        self.assertEqual(fm["route"], ["Jakarta", "Bali", "Hanoi", "Tokyo", "Singapore", "Jakarta"])
        self.assertEqual(fm["stays"], ["G-Stays Shinjuku", "Hotel Amanek Asakusa Ekimae"])
        self.assertEqual(len(fm["booked"]), 4)

    def test_summary_block_section_is_gone_and_costs_kept(self):
        body = (site.ROOT / "content" / "trips" / "tokyo-2023" / "index.md").read_text(encoding="utf-8")
        self.assertNotIn("## Tokyo Trip", body)
        self.assertNotIn("summary-block", body)
        self.assertIn("## Costs", body)
        self.assertIn("Rp 1.763.156", body)
        self.assertLess(body.index("## Costs"), body.index("## Day 0"))

    def test_trip_urls_unchanged(self):
        for slug in TRIPS:
            self.assertIn("<h1", site.read(f"/trips/{slug}/"), slug)


def build_copy(edit):
    tmp = tempfile.mkdtemp(prefix="dioriza-trip-")
    src = pathlib.Path(tmp) / "site"
    shutil.copytree(site.ROOT, src, ignore=shutil.ignore_patterns(
        ".git", ".venv", "tools", "public", "resources", ".superpowers", "__pycache__"))
    edit(src)
    out = pathlib.Path(tmp) / "out"
    r = subprocess.run([site.HUGO, "--source", str(src), "--destination", str(out)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr, out


class TripPageTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/trips/tokyo-2023/")

    def test_breadcrumb_and_title(self):
        self.assertRegex(self.html, r'<nav class="crumbs label" aria-label="Breadcrumb"><a href="/trips/">Trips</a> · Japan · 2023</nav>')
        self.assertIn("<h1>Tokyo 2023</h1>", self.html)

    def test_fallback_band_without_photos(self):
        self.assertRegex(self.html, r'<div class="trip-band trip-band-hero" aria-hidden="true"><span>Tokyo</span></div>')

    def test_no_photo_hero_is_div_not_figure(self):
        self.assertIn('<div class="trip-hero">', self.html)
        self.assertNotIn('<figure class="trip-hero">', self.html)

    def test_missing_hero_fails_build(self):
        def edit(src):
            f = src / "content" / "trips" / "tokyo-2023" / "index.md"
            text = f.read_text(encoding="utf-8")
            self.assertIn('status = "done"', text)
            f.write_text(text.replace('status = "done"', 'status = "done"\nhero = "nope.jpg"', 1), encoding="utf-8")
        code, out, _ = build_copy(edit)
        self.assertNotEqual(code, 0)
        self.assertIn('hero "nope.jpg" not found', out)

    def test_band_padding_clears_card_overlap(self):
        css = (site.ROOT / "assets" / "css" / "components" / "trips.css").read_text(encoding="utf-8")
        self.assertIn("padding: 24px 28px 56px", css)
        self.assertNotIn("!important", css)

    def test_day_index_lists_keep_role(self):
        self.assertIn('<ol role="list">', self.html)

    def test_summary_card_cells(self):
        card = re.search(r'<dl class="trip-card">(.*?)</dl>', self.html, re.S).group(1)
        self.assertEqual(re.findall(r"<dt>([^<]+)</dt>", card), ["Dates", "Route", "Stays", "Booked ahead"])
        self.assertIn("4–11 November 2023", card)
        self.assertIn("8 days", card)
        self.assertIn("Jakarta → Bali → Hanoi → Tokyo → Singapore → Jakarta", card)

    def test_card_omits_empty_cells(self):
        card = re.search(r'<dl class="trip-card">(.*?)</dl>', site.read("/trips/tokyo-2018/"), re.S).group(1)
        self.assertNotIn("<dt>Booked ahead</dt>", card)

    def test_day_index_from_headings(self):
        nav = re.search(r'<nav class="trip-day-index" aria-label="On this page">(.*?)</nav>', self.html, re.S).group(1)
        links = re.findall(r'<a href="#([^"]+)">([^<]+)</a>', nav)
        self.assertEqual(links[0], ("day-0-departure-and-transit", "Day 0"))
        self.assertEqual(len([l for l in links if l[1].startswith("Day ")]), 8)
        for anchor, _ in links:
            self.assertIn(f'id="{anchor}"', self.html)

    def test_cancelled_trip_page(self):
        html = site.read("/trips/cancelled-singapore-2020/")
        self.assertIn('<p class="trip-status">Cancelled</p>', html)
        self.assertNotIn("<dt>Dates</dt>", html)
        self.assertRegex(html, r'<nav class="crumbs label"[^>]*>.*· 2020</nav>')

    def test_no_horizontal_layout_assumptions_in_css(self):
        css = (site.ROOT / "assets" / "css" / "components" / "trips.css").read_text(encoding="utf-8")
        self.assertIn("@media (max-width: 899px)", css)
        self.assertNotRegex(css, r"gradient")

    def test_date_labels_rendered(self):
        card = lambda slug: re.search(r'<dl class="trip-card">(.*?)</dl>', site.read(f"/trips/{slug}/"), re.S).group(1)
        c = card("osaka-kyoto-2019")
        self.assertIn("1–6 September 2019", c)
        self.assertIn("6 days", c)
        self.assertIn("28 February – 3 March 2019", card("singapore-2019"))

    def test_single_day_trip(self):
        def edit(src):
            f = src / "content" / "trips" / "tokyo-2018" / "index.md"
            text = f.read_text(encoding="utf-8")
            start = text.split("+++")[1]
            new = re.sub(r"(?m)^end\s*=.*$", lambda m: "end = " + re.search(r"(?m)^start\s*=\s*(.*)$", start).group(1), start)
            f.write_text(text.replace(start, new), encoding="utf-8")
        code, out, dest = build_copy(edit)
        self.assertEqual(code, 0, out)
        html = (dest / "trips" / "tokyo-2018" / "index.html").read_text(encoding="utf-8")
        card = re.search(r'<dl class="trip-card">(.*?)</dl>', html, re.S).group(1)
        self.assertRegex(card, r"<dd>\d{1,2} \w+ 2018<span class=\"meta\"> · 1 day</span>")


class TripNavTest(unittest.TestCase):
    def test_script_only_on_trip_pages(self):
        self.assertRegex(site.read("/trips/tokyo-2023/"), r'<script src="/js/trip-nav\.[0-9a-f]+\.js" integrity="[^"]+" defer></script>')
        self.assertNotIn("trip-nav", site.read("/trips/"))
        self.assertNotIn("trip-nav", site.read("/watchlist/2026/"))

    def test_script_source(self):
        js = (site.ROOT / "assets" / "js" / "trip-nav.js").read_text(encoding="utf-8")
        for needle in ("IntersectionObserver", "aria-current", ".trip-day-index", "compareDocumentPosition"):
            self.assertIn(needle, js)


def add_photo(src, name="a.jpg"):
    shutil.copy(src / "assets" / "posters" / "movie-1476928.jpg", src / "content" / "trips" / "tokyo-2023" / name)


class PhotoTest(unittest.TestCase):
    def test_hero_photo_replaces_band(self):
        def edit(src):
            add_photo(src)
            p = src / "content" / "trips" / "tokyo-2023" / "index.md"
            p.write_text(p.read_text(encoding="utf-8").replace('status = "done"', 'status = "done"\nhero = "a.jpg"\nhero_caption = "Kawaguchiko, Day 4"', 1), encoding="utf-8")
        code, log, out = build_copy(edit)
        self.assertEqual(code, 0, log)
        html = (out / "trips" / "tokyo-2023" / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("trip-band-hero", html)
        self.assertIn('<figure class="trip-hero">', html)
        self.assertRegex(html, r'<img class="trip-photo trip-photo-hero" src="/trips/tokyo-2023/a_hu_[0-9a-f]+\.webp" srcset="[^"]+ \d+w, [^"]+ \d+w"[^>]* alt="" fetchpriority="high"')
        self.assertIn('<figcaption class="meta">Kawaguchiko, Day 4</figcaption>', html)

    def test_gallery_shortcode(self):
        def edit(src):
            add_photo(src, "a.jpg"); add_photo(src, "b.jpg")
            p = src / "content" / "trips" / "tokyo-2023" / "index.md"
            text = p.read_text(encoding="utf-8")
            p.write_text(text.replace("## Day 2", '{{< gallery files="a.jpg b.jpg" caption="Shinjuku at night" >}}\n\n## Day 2', 1), encoding="utf-8")
        code, log, out = build_copy(edit)
        self.assertEqual(code, 0, log)
        html = (out / "trips" / "tokyo-2023" / "index.html").read_text(encoding="utf-8")
        fig = re.search(r'<figure class="gallery gallery-2">(.*?)</figure>', html, re.S).group(1)
        self.assertEqual(len(re.findall(r'<img [^>]*loading="lazy"', fig)), 2)
        self.assertEqual(len(re.findall(r'alt="Shinjuku at night"', fig)), 2)
        self.assertIn("<figcaption>Shinjuku at night</figcaption>", fig)

    def test_gallery_without_alt_or_caption_fails(self):
        def edit(src):
            add_photo(src)
            p = src / "content" / "trips" / "tokyo-2023" / "index.md"
            p.write_text(p.read_text(encoding="utf-8").replace("## Day 2", '{{< gallery files="a.jpg" >}}\n\n## Day 2', 1), encoding="utf-8")
        code, log, _ = build_copy(edit)
        self.assertNotEqual(code, 0)
        self.assertIn("gallery needs alt or caption", log)


def edit_trip(slug, fn):
    def edit(src):
        f = src / "content" / "trips" / slug / "index.md"
        f.write_text(fn(f.read_text(encoding="utf-8")), encoding="utf-8")
    return edit


class ErrorPathTest(unittest.TestCase):
    def assert_fails(self, fn, message, slug="tokyo-2023"):
        code, log, _ = build_copy(edit_trip(slug, fn))
        self.assertNotEqual(code, 0, log)
        self.assertIn(message, log)

    def test_bad_status(self):
        self.assert_fails(lambda t: t.replace('status = "done"', 'status = "maybe"'), 'status must be "done" or "cancelled"')

    def test_missing_city(self):
        self.assert_fails(lambda t: t.replace('city = "Tokyo"\n', ""), 'missing "city"')

    def test_start_without_end(self):
        self.assert_fails(lambda t: t.replace("end = 2023-11-11\n", ""), '"start" without "end"')

    def test_end_before_start(self):
        self.assert_fails(lambda t: t.replace("end = 2023-11-11", "end = 2023-11-01"), '"end" is before "start"')

    def test_done_trip_without_start(self):
        self.assert_fails(lambda t: t.replace("start = 2023-11-04\n", "").replace("end = 2023-11-11\n", ""), 'missing "start"')

    def test_gallery_missing_file(self):
        self.assert_fails(lambda t: t.replace("## Day 2", '{{< gallery files="nope.jpg" caption="x" >}}\n\n## Day 2', 1), 'gallery image "nope.jpg" not found')

    def test_gallery_without_images(self):
        self.assert_fails(lambda t: t.replace("## Day 2", '{{< gallery files="" caption="x" >}}\n\n## Day 2', 1), "gallery has no images")

    def test_start_without_end_is_the_only_error(self):
        code, log, _ = build_copy(edit_trip("tokyo-2023", lambda t: t.replace("end = 2023-11-11\n", "")))
        self.assertEqual(log.count("ERROR trip "), 1, log)
        self.assertNotIn("nil", log)


class CancelledSingaporeBoardTest(unittest.TestCase):
    def test_page_shows_the_board_with_a_caption(self):
        html = site.read("/trips/cancelled-singapore-2020/")
        figure = re.search(r'<figure class="trip-hero">(.*?)</figure>', html, re.S).group(1)
        self.assertRegex(figure, r'<img class="trip-photo trip-photo-hero" src="/trips/cancelled-singapore-2020/departure-board_[^"]+\.webp"')
        self.assertIn('<figcaption class="meta">No photos from this one, so here is a departure board instead.</figcaption>', figure)


class TripBodyLayoutTest(unittest.TestCase):
    def test_trip_without_days_has_no_index_column(self):
        html = site.read("/trips/cancelled-singapore-2020/")
        self.assertNotIn("trip-day-index", html)
        self.assertIn('<div class="trip-body">', html)
        self.assertNotIn("has-index", html)

    def test_trip_with_days_has_index_column(self):
        self.assertIn('<div class="trip-body has-index">', site.read("/trips/tokyo-2023/"))

    def test_thumbnail_image_has_empty_alt(self):
        def edit(src):
            add_photo(src)
            edit_trip("tokyo-2023", lambda t: t.replace('status = "done"', 'status = "done"\nhero = "a.jpg"', 1))(src)
        code, log, out = build_copy(edit)
        self.assertEqual(code, 0, log)
        html = (out / "trips" / "index.html").read_text(encoding="utf-8")
        row = re.search(r'<li class="trip-row">(?:(?!</li>).)*tokyo-2023(?:(?!</li>).)*</li>', html, re.S).group(0)
        self.assertRegex(row, r'<img class="trip-photo trip-photo-thumb"[^>]* alt=""')


class TripsIndexTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/trips/")

    def test_lead_is_latest_done_trip(self):
        lead = re.search(r'<section class="trip-lead"[^>]*>(.*?)</section>', self.html, re.S).group(1)
        self.assertIn('href="/trips/umroh-2024/"', lead)
        self.assertIn("Saudi Arabia", lead)
        self.assertIn("October 2024", lead)
        self.assertRegex(lead, r'<img class="trip-photo trip-photo-lead" src="/trips/umroh-2024/jabal-khandamah_hu_[0-9a-f]+\.webp"[^>]* alt=""')

    def test_lead_image_link_is_hidden_from_assistive_tech(self):
        lead = re.search(r'<section class="trip-lead"[^>]*>(.*?)</section>', self.html, re.S).group(1)
        self.assertRegex(lead, r'<a href="/trips/umroh-2024/" aria-hidden="true" tabindex="-1">\s*<img class="trip-photo trip-photo-lead"')
        self.assertRegex(lead, r'<h2 id="lead-title"><a href="/trips/umroh-2024/">')

    def test_grouped_by_year_newest_first(self):
        years = re.findall(r'<h2 id="y(\d{4})">', self.html)
        self.assertEqual(years, ["2026", "2024", "2023", "2020", "2019", "2018"])
        rows = re.findall(r'<li class="trip-row[^"]*">.*?href="/trips/([^/]+)/"', self.html, re.S)
        self.assertEqual(rows, ["around-java", "umroh-2024", "tokyo-2023", "cancelled-singapore-2020", "osaka-kyoto-2019", "singapore-2019", "tokyo-2018"])

    def test_row_content(self):
        row = re.search(r'<li class="trip-row">(?:(?!</li>).)*tokyo-2023(?:(?!</li>).)*</li>', self.html, re.S).group(0)
        self.assertIn("Tokyo", row)
        self.assertIn("Japan", row)
        self.assertIn("Disneyland, Kawaguchiko, Coldplay", row)
        self.assertIn("4–11 November 2023", row)
        self.assertIn('trip-band-thumb', row)

    def test_cancelled_row_is_spelled_out(self):
        row = re.search(r'<li class="trip-row is-cancelled">(.*?)</li>', self.html, re.S).group(1)
        self.assertIn("<s>", row)
        self.assertIn('<span class="trip-status">Cancelled</span>', row)


class CompilationTest(unittest.TestCase):
    PLACES = ["Kediri and Surakarta", "Tawangmangu and Semarang", "Lembang", "Yogyakarta, Surabaya, and Batu", "Pangalengan",
              "Bandung, Magetan, Madiun, and Surakarta", "Sukabumi", "Salatiga, Magetan, and Yogyakarta", "Bogor"]

    def setUp(self):
        self.html = site.read("/trips/around-java/")

    def test_index_lists_every_trip_with_its_year(self):
        nav = re.search(r'<nav class="trip-day-index"[^>]*>(.*?)</nav>', self.html, re.S).group(1)
        items = re.findall(r'<a href="#([^"]+)">([^<]+)</a><span class="meta">(\d{4})</span>', nav)
        self.assertEqual([name for _, name, _ in items], self.PLACES)
        self.assertEqual([year for _, _, year in items], ["2024"] * 2 + ["2025"] * 3 + ["2026"] * 4)
        for anchor, _, _ in items:
            self.assertIn(f'<h3 id="{anchor}">', self.html)

    def test_card_counts_trips_instead_of_one_long_trip(self):
        card = re.search(r'<dl class="trip-card">(.*?)</dl>', self.html, re.S).group(1)
        self.assertEqual(re.findall(r"<dt>([^<]+)</dt>", card), ["Dates", "Trips", "Regions"])
        self.assertIn("April 2024 – November 2026", card)
        self.assertIn('9<span class="meta"> · 39 days in total</span>', card)
        self.assertNotIn("962", card)

    def test_every_trip_has_a_date_line(self):
        self.assertEqual(self.html.count('<p class="trip-meta">'), 9)
        self.assertNotIn("{.trip-meta}", self.html)

    def test_row_uses_the_title_and_it_is_never_the_latest_trip(self):
        index = site.read("/trips/")
        self.assertRegex(index, r'<span class="trip-row-title">Around Java: 2024, 2025 and 2026<')
        lead = re.search(r'<section class="trip-lead"[^>]*>(.*?)</section>', index, re.S).group(1)
        self.assertNotIn("/trips/around-java/", lead)
        self.assertNotIn("/trips/around-java/", site.read("/"))

    def test_incomplete_compilation_fails_build(self):
        code, log, _ = build_copy(edit_trip("around-java", lambda t: t.replace("trips = 9\n", "", 1)))
        self.assertNotEqual(code, 0)
        self.assertIn('compilation needs "trips", "days" and "regions"', log)


class UmrohHeroTest(unittest.TestCase):
    def setUp(self):
        self.html = site.read("/trips/umroh-2024/")

    def test_hero_figure_with_caption(self):
        self.assertRegex(self.html, r'<figure class="trip-hero">\s*<img class="trip-photo trip-photo-hero" src="/trips/umroh-2024/jabal-khandamah_hu_[0-9a-f]+\.webp"[^>]* alt="" fetchpriority="high"')
        self.assertIn('<figcaption class="meta">With my family on Jabal Khandamah, Mecca</figcaption>', self.html)

    def test_never_upscaled_beyond_the_source_width(self):
        widths = [int(w) for w in re.findall(r'\.webp (\d+)w', re.search(r'<img class="trip-photo trip-photo-hero"[^>]*>', self.html).group(0))]
        self.assertEqual(widths, [750, 1500])

    def test_photos_crop_to_four_by_three(self):
        css = (site.ROOT / "assets/css/components/trips.css").read_text()
        self.assertIn(".trip-photo-hero, .trip-photo-lead { aspect-ratio: 4 / 3; object-fit: cover; }", css)


class OriginalsNotPublishedTest(unittest.TestCase):
    def test_bundle_originals_stay_private(self):
        import subprocess, tempfile, pathlib
        dest = pathlib.Path(tempfile.mkdtemp(prefix="dioriza-pub-"))
        subprocess.run([site.HUGO, "--source", str(site.ROOT), "--destination", str(dest), "--quiet"], check=True)
        bundle = dest / "trips/umroh-2024"
        self.assertFalse((bundle / "jabal-khandamah.jpg").exists())
        self.assertTrue(list(bundle.glob("jabal-khandamah_hu_*.webp")))
