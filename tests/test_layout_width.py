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
