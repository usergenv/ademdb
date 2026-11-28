import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ademdb.config import load_env


class ConfigTests(unittest.TestCase):
    def test_load_env_file(self):
        with tempfile.TemporaryDirectory() as temp:
            env_file = Path(temp) / ".env"
            env_file.write_text(
                "ADEMDB_TEST_VALUE=from_file\n",
                encoding="utf-8",
            )

            with patch.dict(os.environ, {}, clear=True):
                load_env(env_file)
                self.assertEqual(
                    os.environ["ADEMDB_TEST_VALUE"],
                    "from_file",
                )

    def test_existing_environment_value_wins(self):
        with tempfile.TemporaryDirectory() as temp:
            env_file = Path(temp) / ".env"
            env_file.write_text(
                "ADEMDB_TEST_VALUE=from_file\n",
                encoding="utf-8",
            )

            with patch.dict(
                os.environ,
                {"ADEMDB_TEST_VALUE": "from_system"},
                clear=True,
            ):
                load_env(env_file)
                self.assertEqual(
                    os.environ["ADEMDB_TEST_VALUE"],
                    "from_system",
                )


if __name__ == "__main__":
    unittest.main()
