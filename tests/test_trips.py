"""Trip bundles, trip pages, the trips index and the gallery shortcode."""
import pathlib
import re
import shutil
import subprocess
import tempfile
import tomllib
import unittest

from tests import site

TRIPS = ["tokyo-2018", "singapore-2019", "osaka-kyoto-2019", "cancelled-singapore-2020", "tokyo-2023", "umroh-2024"]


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
            for key in ("title", "slug", "summary", "aliases", "country", "city", "highlights", "status"):
                self.assertIn(key, fm, f"{slug}: {key}")
            self.assertIn(fm["status"], ("done", "cancelled"))
            if fm["status"] == "done":
                self.assertLessEqual(fm["start"], fm["end"], slug)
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
