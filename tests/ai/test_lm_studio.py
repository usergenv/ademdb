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



    def test_generate_text_uses_lm_studio_api(self):
        provider = LMStudioProvider(
            base_url="http://localhost:1234/v1",
            model="qwen-test",
        )

        mock_response = unittest.mock.Mock()
        mock_response.json.return_value = {
            "choices": [
                {"message": {"content": "  CV adaptado fictício  "}}
            ]
        }

        with patch(
            "ademdb.ai.providers.lm_studio.httpx.post",
            return_value=mock_response,
        ) as mock_post:
            result = provider.generate_text(
                prompt="Adaptar CV para vaga de teste",
                system_prompt="Não inventar dados.",
            )

        mock_response.raise_for_status.assert_called_once()
        self.assertEqual(result, "CV adaptado fictício")

        call_args = mock_post.call_args
        self.assertEqual(
            call_args.args[0],
            "http://localhost:1234/v1/chat/completions",
        )
        self.assertEqual(call_args.kwargs["json"]["model"], "qwen-test")
        self.assertEqual(
            call_args.kwargs["json"]["messages"][1]["content"],
            "Adaptar CV para vaga de teste",
        )


if __name__ == "__main__":
    unittest.main()
