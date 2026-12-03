
import unittest
from unittest.mock import patch

from core.config import get_settings


class TestFoundation(unittest.TestCase):

    def test_default_settings(self):
        with patch.dict("os.environ", {}, clear=True):
            settings = get_settings()

        self.assertEqual(settings.app_name, "JARVIS AI")
        self.assertEqual(settings.log_level, "INFO")
        self.assertEqual(settings.ai_provider, "gemini")
        self.assertEqual(settings.gemini_api_key, "")
        self.assertEqual(settings.openai_api_key, "")

    def test_log_level_is_normalized(self):
        with patch.dict(
            "os.environ",
            {"JARVIS_LOG_LEVEL": "debug"},
            clear=True,
        ):
            settings = get_settings()

        self.assertEqual(settings.log_level, "DEBUG")

    def test_invalid_log_level_uses_info(self):
        with patch.dict(
            "os.environ",
            {"JARVIS_LOG_LEVEL": "INVALID"},
            clear=True,
        ):
            settings = get_settings()

        self.assertEqual(settings.log_level, "INFO")

    def test_empty_app_name_uses_default(self):
        with patch.dict(
            "os.environ",
            {"JARVIS_APP_NAME": "   "},
            clear=True,
        ):
            settings = get_settings()

        self.assertEqual(settings.app_name, "JARVIS AI")


if __name__ == "__main__":
    unittest.main()
