"""Safety tests for saving scraper listings."""

import sqlite3
import unittest

import adem_scraper


class ListingSafetyTests(unittest.TestCase):
    def test_empty_listing_does_not_deactivate_existing_offers(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row

        try:
            adem_scraper.init_db(connection)

            connection.execute(
                """
                INSERT INTO offers (
                    ref, title, url, listing_json,
                    first_seen, last_seen, active
                )
                VALUES (?, ?, ?, ?, ?, ?, 1)
                """,
                (
                    "TEST-1",
                    "Test offer",
                    "https://example.test/offer",
                    "{}",
                    "2026-01-01",
                    "2026-01-01",
                ),
            )
            connection.commit()

            with self.assertRaises(ValueError):
                adem_scraper.save_listing(connection, [])

            active = connection.execute(
                "SELECT active FROM offers WHERE ref = ?",
                ("TEST-1",),
            ).fetchone()["active"]

            self.assertEqual(active, 1)
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
