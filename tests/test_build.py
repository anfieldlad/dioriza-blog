import unittest

from tests import site


class BuildTest(unittest.TestCase):
    def test_build_succeeds_and_has_home(self):
        self.assertTrue(site.exists("/"), "home page missing")

    def test_build_has_no_warnings(self):
        warnings = [l for l in site.build_log().splitlines() if "WARN" in l]
        self.assertEqual(warnings, [], "\n".join(warnings))


if __name__ == "__main__":
    unittest.main()
