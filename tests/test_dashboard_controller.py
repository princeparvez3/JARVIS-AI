
import unittest
from unittest.mock import MagicMock, patch

from ui.dashboard_controller import DashboardController


class TestDashboardController(unittest.TestCase):

    @patch("ui.dashboard_controller.get_settings")
    def test_missing_api_key_keeps_ai_unavailable(
        self,
        mock_get_settings,
    ):
        settings = MagicMock()
        settings.ai_provider = "gemini"
        settings.gemini_api_key = ""
        settings.gemini_model = "gemini-test"
        mock_get_settings.return_value = settings

        controller = DashboardController()

        self.assertFalse(controller.is_ai_available)

        result = controller.process_message("Hello JARVIS")

        self.assertEqual(
            result["status"],
            "gemini_unavailable",
        )
        self.assertEqual(result["sources"], [])

    @patch("ui.dashboard_controller.AgentCoordinator")
    @patch("ui.dashboard_controller.GeminiClient")
    @patch("ui.dashboard_controller.get_settings")
    def test_agents_initialize_when_gemini_is_configured(
        self,
        mock_get_settings,
        mock_gemini_client,
        mock_coordinator,
    ):
        settings = MagicMock()
        settings.ai_provider = "gemini"
        settings.gemini_api_key = "test-key"
        settings.gemini_model = "gemini-test"
        mock_get_settings.return_value = settings

        controller = DashboardController()

        self.assertTrue(controller.is_ai_available)
        mock_gemini_client.assert_called_once()
        mock_coordinator.assert_called_once()

    @patch("ui.dashboard_controller.get_settings")
    def test_empty_message_is_rejected(
        self,
        mock_get_settings,
    ):
        settings = MagicMock()
        settings.ai_provider = "gemini"
        settings.gemini_api_key = ""
        settings.gemini_model = "gemini-test"
        mock_get_settings.return_value = settings

        controller = DashboardController()

        with self.assertRaises(ValueError):
            controller.process_message("   ")

    @patch("ui.dashboard_controller.get_settings")
    def test_oversized_message_is_rejected(
        self,
        mock_get_settings,
    ):
        settings = MagicMock()
        settings.ai_provider = "gemini"
        settings.gemini_api_key = ""
        settings.gemini_model = "gemini-test"
        mock_get_settings.return_value = settings

        controller = DashboardController()

        with self.assertRaises(ValueError):
            controller.process_message("A" * 10001)

    @patch("ui.dashboard_controller.get_settings")
    def test_api_key_is_not_exposed_in_status(
        self,
        mock_get_settings,
    ):
        settings = MagicMock()
        settings.ai_provider = "gemini"
        settings.gemini_api_key = "secret-test-key"
        settings.gemini_model = "gemini-test"
        mock_get_settings.return_value = settings

        controller = DashboardController()
        status = controller.get_status()

        self.assertNotIn(
            "secret-test-key",
            str(status),
        )


    @patch("ui.dashboard_controller.get_settings")
    def test_memory_command_works_without_gemini(
        self,
        mock_get_settings,
    ):
        settings = MagicMock()
        settings.ai_provider = "gemini"
        settings.gemini_api_key = ""
        settings.gemini_model = "gemini-test"
        mock_get_settings.return_value = settings

        controller = DashboardController()
        controller.memory_handler.handle = MagicMock(
            return_value="Your favorite color is blue."
        )

        result = controller.process_message(
            "What is my favorite color?"
        )

        self.assertEqual(result["status"], "memory_command")
        self.assertEqual(result["agent"], "memory")
        self.assertEqual(
            result["answer"],
            "Your favorite color is blue.",
        )
        self.assertEqual(result["sources"], [])

    @patch("ui.dashboard_controller.get_settings")
    def test_computer_command_works_without_gemini(
        self,
        mock_get_settings,
    ):
        settings = MagicMock()
        settings.ai_provider = "gemini"
        settings.gemini_api_key = ""
        settings.gemini_model = "gemini-test"
        mock_get_settings.return_value = settings

        controller = DashboardController()
        controller.memory_handler.handle = MagicMock(
            return_value=None
        )
        controller.command_router.handle = MagicMock(
            return_value="Notepad opened successfully."
        )

        result = controller.process_message("Open Notepad")

        self.assertEqual(result["status"], "computer_command")
        self.assertEqual(result["agent"], "computer")
        self.assertEqual(
            result["answer"],
            "Notepad opened successfully.",
        )
        self.assertEqual(result["sources"], [])

    @patch("ui.dashboard_controller.get_settings")
    def test_unsupported_computer_command_is_not_sent_to_ai(
        self,
        mock_get_settings,
    ):
        settings = MagicMock()
        settings.ai_provider = "gemini"
        settings.gemini_api_key = ""
        settings.gemini_model = "gemini-test"
        mock_get_settings.return_value = settings

        controller = DashboardController()
        controller.memory_handler.handle = MagicMock(
            return_value=None
        )
        controller.command_router.handle = MagicMock(
            return_value=None
        )
        controller.command_router.is_computer_intent = MagicMock(
            return_value=True
        )

        result = controller.process_message(
            "Delete all files on my computer"
        )

        self.assertEqual(
            result["status"],
            "computer_command_unsupported",
        )
        self.assertEqual(result["agent"], "computer")
        self.assertEqual(result["sources"], [])



if __name__ == "__main__":
    unittest.main()
