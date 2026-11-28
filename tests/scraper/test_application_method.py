"""Tests for application method classification."""

import unittest

from adem_scraper import _extract_application_info


class ApplicationMethodTests(unittest.TestCase):
    def test_direct_application(self):
        result = _extract_application_info(
            {"offerType": "Candidature directe"},
            None,
            "",
        )
        self.assertEqual(result["method"], "direct_employer")

    def test_indirect_application_is_not_direct(self):
        result = _extract_application_info(
            {"offerType": "Candidature indirecte"},
            None,
            "",
        )
        self.assertNotEqual(result["method"], "direct_employer")


if __name__ == "__main__":
    unittest.main()
