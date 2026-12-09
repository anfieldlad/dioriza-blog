import re
import unittest

from tests import site


def body(path):
    return site.read(path).split("<body>", 1)[1]


class ShellTest(unittest.TestCase):
    def test_brand_link_text_keeps_its_space(self):
        html = site.read("/")
        brand = re.search(r'<a class="?brand"?[^>]*>(.*?)</a>', html, re.S).group(1)
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", brand)).strip()
        self.assertEqual(text, "Bobby Dioriza")

    def test_skip_link_is_first_focusable_element(self):
        html = body("/")
        first_link = re.search(r"<a [^>]*>", html).group(0)
        self.assertIn("skip-link", first_link)
        self.assertIn('href="#content"', first_link)
        self.assertRegex(site.read("/"), r'<main[^>]*id="?content"?')

    def test_sidebar_has_main_nav_in_order(self):
        html = site.read("/")
        nav = re.search(r'<nav[^>]*aria-label="?Main"?[^>]*>(.*?)</nav>', html, re.S).group(1)
        labels = re.findall(r">([^<]+)</a>", nav)
        self.assertEqual([l.strip() for l in labels], ["Home", "Watchlist", "Trips", "Notes", "About"])

    def test_active_section_is_marked(self):
        html = site.read("/notes/it-project-paradox/")
        nav = re.search(r'<nav[^>]*aria-label="?Main"?[^>]*>(.*?)</nav>', html, re.S).group(1)
        notes_link = re.search(r"<a [^>]*>\s*Notes\s*</a>", nav).group(0)
        self.assertIn("is-active", notes_link)
        home = site.read("/")
        home_nav = re.search(r'<nav[^>]*aria-label="?Main"?[^>]*>(.*?)</nav>', home, re.S).group(1)
        self.assertRegex(re.search(r"<a [^>]*>\s*Home\s*</a>", home_nav).group(0), r'aria-current="?page"?')

    def test_watchlist_years_are_listed_newest_first(self):
        html = site.read("/")
        years = re.findall(r'href="?/watchlist/(20\d\d)/"?', html.split("sidebar-years", 1)[1].split("</ul>", 1)[0])
        self.assertEqual(years, ["2026", "2025", "2024", "2023", "2022", "2021", "2020", "2019"])

    def test_theme_toggle_and_menu_button(self):
        html = site.read("/")
        self.assertRegex(html, r'<button[^>]*data-theme-toggle[^>]*aria-pressed="?false"?')
        self.assertRegex(html, r'<button[^>]*class="?menu-toggle"?[^>]*aria-expanded="?false"?[^>]*aria-controls="?site-menu"?')
        self.assertRegex(html, r'id="?site-menu"?')

    def test_footer_links_resume_site(self):
        self.assertIn("https://bobby.dioriza.com", site.read("/").split("site-footer", 1)[1])

    def test_old_header_is_gone(self):
        self.assertNotIn("site-header", site.read("/"))


if __name__ == "__main__":
    unittest.main()


class FaviconTest(unittest.TestCase):
    def test_ico_entries_are_pngs_matching_their_declared_size(self):
        import struct
        data = (site.ROOT / "static/favicon.ico").read_bytes()
        _, kind, count = struct.unpack_from("<HHH", data, 0)
        self.assertEqual((kind, count), (1, 3))
        for i in range(count):
            w, h, _, _, _, _, size, off = struct.unpack_from("<BBBBHHII", data, 6 + 16 * i)
            png = data[off:off + size]
            self.assertEqual(len(png), size)
            self.assertTrue(png.startswith(b"\x89PNG"))
            self.assertEqual(struct.unpack(">II", png[16:24]), (w, h))
