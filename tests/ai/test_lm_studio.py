import os
import unittest
from unittest.mock import patch

from ademdb.ai.providers.lm_studio import LMStudioProvider


class LMStudioProviderTests(unittest.TestCase):
    def test_default_configuration(self):
        with patch.dict(os.environ, {}, clear=True):
            provider = LMStudioProvider()

        self.assertEqual(provider.name, "lm_studio")
        self.assertEqual(
            provider.base_url,
            "http://127.0.0.1:1234/v1",
        )
        self.assertEqual(provider.model, "local-model")

    def test_remote_endpoint_from_environment(self):
        settings = {
            "ADEMDB_LMSTUDIO_BASE_URL": "http://192.168.1.50:1234/v1/",
            "ADEMDB_LMSTUDIO_MODEL": "qwen-local",
            "ADEMDB_LMSTUDIO_API_KEY": "test-key",
        }

        with patch.dict(os.environ, settings, clear=True):
            provider = LMStudioProvider()

        self.assertEqual(
            provider.base_url,
            "http://192.168.1.50:1234/v1",
        )
        self.assertEqual(provider.model, "qwen-local")
        self.assertEqual(provider.api_key, "test-key")


if __name__ == "__main__":
    unittest.main()
