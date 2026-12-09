import re
import unittest

from tests import site


def stylesheet_path(html: str) -> str:
    m = re.search(r'<link rel=stylesheet href=(/css/site\.min\.[0-9a-f]+\.css)', html)
    if not m:
        m = re.search(r'<link rel="stylesheet" href="(/css/site\.min\.[0-9a-f]+\.css)"', html)
    assert m, "fingerprinted stylesheet link not found"
    return m.group(1)


class AssetTest(unittest.TestCase):
    def setUp(self):
        self.home = site.read("/")

    def test_css_is_bundled_and_fingerprinted(self):
        css = site.read(stylesheet_path(self.home))
        self.assertIn("--paper:#efeae0", css)
        self.assertIn("--paper:#141a17", css)
        self.assertIn('[data-theme=night]', css.replace('"', ""))
        self.assertIn("font-display:swap", css)

    def test_no_negative_outline_offset(self):
        css = site.read(stylesheet_path(self.home))
        self.assertNotIn("outline-offset:-", css.replace(" ", ""))

    def test_open_featured_entry_keeps_muted_text_contrast(self):
        css = site.read(stylesheet_path(self.home)).replace(" ", "")
        self.assertNotIn("var(--paper)92%", css)
        self.assertIn("var(--paper)95%,var(--ink)", css)

    def test_print_resets_night_tokens_to_day(self):
        css = site.read(stylesheet_path(self.home)).replace(" ", "").replace('"', "")
        m = re.search(r'@mediaprint\{.*', css)
        self.assertIsNotNone(m, "@media print block not found")
        self.assertRegex(m.group(0), r':root\[data-theme=night\]\{[^}]*--ink:#1d2a24')

    def test_old_static_stylesheet_is_gone(self):
        self.assertFalse(site.exists("/css/site.css"))

    def test_fonts_are_self_hosted_and_preloaded(self):
        for name in ["newsreader-latin-opsz-normal", "newsreader-latin-opsz-italic",
                     "instrument-sans-latin-wght-normal"]:
            with self.subTest(font=name):
                self.assertTrue(site.exists(f"/fonts/{name}.woff2"))
        self.assertIn("/fonts/newsreader-latin-opsz-normal.woff2", self.home)
        self.assertNotIn("fonts.googleapis.com", self.home)

    def test_theme_is_set_before_paint(self):
        head = self.home.split("</head>")[0]
        self.assertIn("theme-preference", head)
        self.assertIn("prefers-color-scheme: dark", head)
        self.assertIn("try{", head.replace(" ", ""))

    def test_js_is_bundled_and_fingerprinted(self):
        m = re.search(r'src="?(/js/site(?:\.min)?\.[0-9a-f]+\.js)', self.home)
        self.assertIsNotNone(m, "fingerprinted script not found")
        self.assertTrue(site.exists(m.group(1)))


if __name__ == "__main__":
    unittest.main()
