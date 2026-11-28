"""Tests for compatibility between the legacy scraper and the Core."""

import sqlite3
import unittest

import adem_scraper
from ademdb.core.database import default_database_path


class LegacyScraperCompatibilityTests(unittest.TestCase):
    def test_init_db_uses_core_schema(self):
        connection = sqlite3.connect(":memory:")
        connection.row_factory = sqlite3.Row

        try:
            adem_scraper.init_db(connection)

            tables = {
                row["name"]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            temp_tables = {
                row["name"]
                for row in connection.execute(
                    "SELECT name FROM sqlite_temp_master WHERE type='table'"
                )
            }

            self.assertIn("offers", tables)
            self.assertIn("scan_log", tables)
            self.assertIn("current_refs", temp_tables)
        finally:
            connection.close()

    def test_legacy_db_path_uses_core_default(self):
        self.assertEqual(
            adem_scraper._resolve_db_path(),
            str(default_database_path()),
        )


if __name__ == "__main__":
    unittest.main()
