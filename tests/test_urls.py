import json
import pathlib
import unittest

from tests import site

FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "old-urls.txt"
OLD_URLS = [l.strip() for l in FIXTURE.read_text().splitlines() if l.strip()]

NEW_PAGES = [
    "/watchlist/", "/watchlist/2026/", "/watchlist/2019/",
    "/trips/", "/trips/around-java/", "/trips/tokyo-2023/", "/trips/cancelled-singapore-2020/",
    "/notes/", "/notes/it-project-paradox/",
]

REDIRECTS = {
    "/reviews/2026-movies-series/": "/watchlist/2026/",
    "/reviews/2019-movies/": "/watchlist/2019/",
    "/itineraries/tokyo-2023/": "/trips/tokyo-2023/",
    "/itineraries/tokyo-itinerary-2023/": "/trips/tokyo-2023/",
    "/thoughts/it-project-paradox/": "/notes/it-project-paradox/",
    "/reviews/": "/watchlist/",
    "/itineraries/": "/trips/",
    "/thoughts/": "/notes/",
}


class UrlTest(unittest.TestCase):
    def test_every_old_url_still_resolves(self):
        missing = [u for u in OLD_URLS if not site.exists(u)]
        self.assertEqual(missing, [])

    def test_new_section_urls_are_real_pages(self):
        for url in NEW_PAGES:
            with self.subTest(url=url):
                self.assertTrue(site.exists(url), f"{url} missing")
                self.assertFalse(site.is_alias(url), f"{url} is only a redirect")

    def test_old_urls_redirect_to_new_ones(self):
        for old, new in REDIRECTS.items():
            with self.subTest(old=old):
                self.assertTrue(site.is_alias(old), f"{old} is not a redirect")
                self.assertIn(f"blog.dioriza.com{new}", site.read(old))

    def test_internal_links_use_new_paths(self):
        html = site.read("/trips/tokyo-2023/")
        self.assertIn('href="/trips/tokyo-2018/"', html)
        self.assertNotIn('href="/itineraries/', html)


class VercelRedirectTest(unittest.TestCase):
    def test_old_section_feeds_redirect(self):
        config = json.loads((site.ROOT / "vercel.json").read_text(encoding="utf-8"))
        redirects = {r["source"]: r["destination"] for r in config["redirects"]}
        self.assertEqual(redirects, {
            "/reviews/index.xml": "/watchlist/index.xml",
            "/itineraries/index.xml": "/trips/index.xml",
            "/thoughts/index.xml": "/notes/index.xml",
        })
        self.assertTrue(all(r["permanent"] for r in config["redirects"]))
        self.assertEqual(set(config), {"redirects"})


if __name__ == "__main__":
    unittest.main()
