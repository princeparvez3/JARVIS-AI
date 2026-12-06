
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.config import Settings
from core.llm_client import GeminiClient


def make_settings(api_key="test-key"):
    return Settings(
        app_name="JARVIS AI",
        log_level="INFO",
        ai_provider="gemini",
        gemini_api_key=api_key,
        openai_api_key="",
        gemini_model="gemini-3.8-flash",
    )


class TemporaryAPIError(Exception):
    def __init__(self, code, status):
        super().__init__(status)
        self.code = code
        self.status = status


class TestGeminiClient(unittest.TestCase):

    def setUp(self):
        self.fake_client = Mock()
        self.jarvis = GeminiClient(
            settings=make_settings(),
            client=self.fake_client,
        )

    def test_missing_api_key_raises_error(self):
        with self.assertRaisesRegex(ValueError, "GEMINI_API_KEY"):
            GeminiClient(settings=make_settings(api_key=""))

    def test_empty_prompt_raises_error(self):
        with self.assertRaisesRegex(ValueError, "non-empty"):
            self.jarvis.generate_response("   ")

        self.fake_client.models.generate_content.assert_not_called()

    def test_generate_response_returns_text(self):
        self.fake_client.models.generate_content.return_value = (
            SimpleNamespace(text="  Hello from Gemini!  ")
        )

        result = self.jarvis.generate_response("  Hello  ")

        self.assertEqual(result, "Hello from Gemini!")

        self.fake_client.models.generate_content.assert_called_once()

        call_kwargs = (
            self.fake_client.models.generate_content.call_args.kwargs
        )

        self.assertEqual(
            call_kwargs["model"],
            "gemini-3.8-flash",
        )
        self.assertIn("Hello", call_kwargs["contents"])
        self.assertIn("Roman Urdu", call_kwargs["contents"])


    @patch("core.llm_client.types.Part.from_bytes")
    def test_transcribe_audio_returns_text(self, mock_from_bytes):
        mock_audio_part = object()
        mock_from_bytes.return_value = mock_audio_part

        self.fake_client.models.generate_content.return_value = (
            SimpleNamespace(text="  Assalam o Alaikum  ")
        )

        result = self.jarvis.transcribe_audio(
            b"fake audio data",
            mime_type="audio/webm",
        )

        self.assertEqual(result, "Assalam o Alaikum")

        mock_from_bytes.assert_called_once_with(
            data=b"fake audio data",
            mime_type="audio/webm",
        )

        call_kwargs = (
            self.fake_client.models.generate_content.call_args.kwargs
        )

        self.assertEqual(call_kwargs["model"], "gemini-3.8-flash")
        self.assertIs(call_kwargs["contents"][1], mock_audio_part)

    def test_transcribe_audio_rejects_empty_data(self):
        with self.assertRaisesRegex(ValueError, "non-empty bytes"):
            self.jarvis.transcribe_audio(b"")

        self.fake_client.models.generate_content.assert_not_called()

    def test_transcribe_audio_rejects_invalid_mime_type(self):
        with self.assertRaisesRegex(ValueError, "MIME type"):
            self.jarvis.transcribe_audio(
                b"fake audio",
                mime_type="text/plain",
            )

        self.fake_client.models.generate_content.assert_not_called()

    def test_transcribe_audio_rejects_empty_response(self):
        self.fake_client.models.generate_content.return_value = (
            SimpleNamespace(text="   ")
        )

        with self.assertRaisesRegex(RuntimeError, "empty transcript"):
            self.jarvis.transcribe_audio(b"fake audio")


    def test_empty_model_response_raises_error(self):
        self.fake_client.models.generate_content.return_value = (
            SimpleNamespace(text="   ")
        )

        with self.assertRaisesRegex(RuntimeError, "empty response"):
            self.jarvis.generate_response("Hello")

    @patch("core.llm_client.time.sleep")
    def test_503_error_retries_and_succeeds(self, mock_sleep):
        self.fake_client.models.generate_content.side_effect = [
            TemporaryAPIError(503, "UNAVAILABLE"),
            SimpleNamespace(text="Recovered successfully"),
        ]

        result = self.jarvis.generate_response("Hello")

        self.assertEqual(result, "Recovered successfully")
        self.assertEqual(
            self.fake_client.models.generate_content.call_count,
            2,
        )
        mock_sleep.assert_called_once_with(1)

    @patch("core.llm_client.time.sleep")
    def test_429_error_retries_and_succeeds(self, mock_sleep):
        self.fake_client.models.generate_content.side_effect = [
            TemporaryAPIError(429, "RESOURCE_EXHAUSTED"),
            SimpleNamespace(text="Recovered from rate limit"),
        ]

        result = self.jarvis.generate_response("Hello")

        self.assertEqual(result, "Recovered from rate limit")
        self.assertEqual(
            self.fake_client.models.generate_content.call_count,
            2,
        )
        mock_sleep.assert_called_once_with(1)

    @patch("core.llm_client.time.sleep")
    def test_connection_error_retries_and_succeeds(self, mock_sleep):
        self.fake_client.models.generate_content.side_effect = [
            ConnectionError("Network unavailable"),
            SimpleNamespace(text="Hello from Gemini"),
        ]

        result = self.jarvis.generate_response("Hello")

        self.assertEqual(result, "Hello from Gemini")
        self.assertEqual(
            self.fake_client.models.generate_content.call_count,
            2,
        )
        mock_sleep.assert_called_once_with(1)

    @patch("core.llm_client.time.sleep")
    def test_timeout_error_retries_and_succeeds(self, mock_sleep):
        self.fake_client.models.generate_content.side_effect = [
            TimeoutError("Request timed out"),
            SimpleNamespace(text="Hello from Gemini"),
        ]

        result = self.jarvis.generate_response("Hello")

        self.assertEqual(result, "Hello from Gemini")
        self.assertEqual(
            self.fake_client.models.generate_content.call_count,
            2,
        )
        mock_sleep.assert_called_once_with(1)

    @patch("core.llm_client.time.sleep")
    def test_wrapped_timeout_error_is_retryable(self, mock_sleep):
        error = RuntimeError("Request failed")
        error.__cause__ = TimeoutError("Connection timed out")

        self.fake_client.models.generate_content.side_effect = [
            error,
            SimpleNamespace(text="Hello from Gemini"),
        ]

        result = self.jarvis.generate_response("Hello")

        self.assertEqual(result, "Hello from Gemini")
        self.assertEqual(
            self.fake_client.models.generate_content.call_count,
            2,
        )
        mock_sleep.assert_called_once_with(1)

    @patch("core.llm_client.time.sleep")
    def test_permanent_error_does_not_retry(self, mock_sleep):
        error = TemporaryAPIError(400, "INVALID_ARGUMENT")

        self.fake_client.models.generate_content.side_effect = error

        with self.assertRaises(TemporaryAPIError):
            self.jarvis.generate_response("Hello")

        self.fake_client.models.generate_content.assert_called_once()
        mock_sleep.assert_not_called()

    @patch("core.llm_client.time.sleep")
    def test_retry_stops_after_maximum_attempts(self, mock_sleep):
        error = TemporaryAPIError(503, "UNAVAILABLE")

        self.fake_client.models.generate_content.side_effect = error

        with self.assertRaises(TemporaryAPIError):
            self.jarvis.generate_response("Hello")

        self.assertEqual(
            self.fake_client.models.generate_content.call_count,
            3,
        )

        self.assertEqual(
            [call.args[0] for call in mock_sleep.call_args_list],
            [1, 2],
        )


if __name__ == "__main__":
    unittest.main()
