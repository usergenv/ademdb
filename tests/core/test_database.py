import tempfile
import unittest
from pathlib import Path

from ademdb.core.database import connect, initialize_schema
from ademdb.core.offer import Offer


class CoreDatabaseTests(unittest.TestCase):
    def test_initialize_and_read_offer(self):
        with tempfile.TemporaryDirectory() as temp:
            database_path = Path(temp) / "test.sqlite3"

            connection = connect(database_path)
            try:
                initialize_schema(connection)

                current_refs = connection.execute(
                    "SELECT name FROM sqlite_temp_master "
                    "WHERE type='table' AND name='current_refs'"
                ).fetchone()
                self.assertIsNotNone(current_refs)

                connection.execute(
                    """
                    INSERT INTO offers (
                        ref, title, url, listing_json,
                        first_seen, last_seen
                    ) VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "TEST-1",
                        "Test job",
                        "https://example.com/job",
                        "{}",
                        "2026-01-01",
                        "2026-01-01",
                    ),
                )

                row = connection.execute(
                    "SELECT * FROM offers WHERE ref = ?",
                    ("TEST-1",),
                ).fetchone()

                offer = Offer.from_row(row)

                self.assertEqual(offer.ref, "TEST-1")
                self.assertEqual(offer.title, "Test job")
                self.assertTrue(offer.active)
                self.assertEqual(offer.notification_state, "pending")
            finally:
                connection.close()



    def test_save_listing_updates_active_offers_and_rejects_empty(self):
        from ademdb.core.database import save_listing

        with tempfile.TemporaryDirectory() as temp:
            conn = connect(Path(temp) / "test.sqlite3")
            try:
                initialize_schema(conn)
                conn.execute("""
                    INSERT INTO offers (
                        ref, title, url, listing_json,
                        first_seen, last_seen, active
                    ) VALUES (?, ?, ?, ?, ?, ?, 1)
                """, (
                    "OLD-1", "Old job", "https://example.com/old",
                    "{}", "2026-01-01", "2026-01-01",
                ))
                conn.commit()

                save_listing(conn, [{
                    "ref": "NEW-1",
                    "title": "New job",
                    "url": "https://example.com/new",
                    "listing_json": {"ref": "NEW-1"},
                }])

                self.assertEqual(
                    conn.execute(
                        "SELECT active FROM offers WHERE ref='NEW-1'"
                    ).fetchone()["active"],
                    1,
                )
                self.assertEqual(
                    conn.execute(
                        "SELECT active FROM offers WHERE ref='OLD-1'"
                    ).fetchone()["active"],
                    0,
                )

                with self.assertRaises(ValueError):
                    save_listing(conn, [])
            finally:
                conn.close()

if __name__ == "__main__":
    unittest.main()
