
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from memory.memory_manager import MemoryManager
from ui.dashboard_controller import DashboardController


class TestDashboardRouting(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_directory.cleanup)

        database_path = (
            Path(self.temp_directory.name) / "dashboard_test.db"
        )
        self.memory = MemoryManager(database_path)

        settings = SimpleNamespace(
            ai_provider="gemini",
            gemini_api_key="",
            gemini_model="gemini-test",
        )

        settings_patcher = patch(
            "ui.dashboard_controller.get_settings",
            return_value=settings,
        )
        settings_patcher.start()
        self.addCleanup(settings_patcher.stop)

        memory_patcher = patch(
            "ui.dashboard_controller.MemoryManager",
            return_value=self.memory,
        )
        memory_patcher.start()
        self.addCleanup(memory_patcher.stop)

        self.controller = DashboardController()

        # Preserve the real controller for the permission test.
        self.real_computer = self.controller.computer_controller

        # Use a mock computer interface for routing tests.
        self.computer = MagicMock()
        self.computer.get_screen_size.return_value = (1366, 768)

        self.controller.computer_controller = self.computer
        self.controller.command_router.computer = self.computer

    def test_memory_command_works_without_gemini(self):
        result = self.controller.process_message(
            "Remember that my favorite color is blue"
        )

        self.assertEqual(result["status"], "memory_command")
        self.assertEqual(result["agent"], "memory")
        self.assertEqual(
            self.memory.get("favorite color"),
            "blue",
        )

    def test_computer_command_is_routed(self):
        result = self.controller.process_message(
            "What is my screen size?"
        )

        self.assertEqual(result["status"], "computer_command")
        self.assertEqual(result["agent"], "computer")
        self.assertIn("1366 by 768", result["answer"])
        self.computer.get_screen_size.assert_called_once()

    def test_unsupported_computer_command_is_blocked(self):
        self.controller.coordinator = MagicMock()

        result = self.controller.process_message("Click the moon")

        self.assertEqual(
            result["status"],
            "computer_command_unsupported",
        )
        self.controller.coordinator.execute.assert_not_called()

    def test_normal_message_uses_ai_coordinator(self):
        self.controller.coordinator = MagicMock()
        self.controller.coordinator.execute.return_value = {
            "status": "success",
            "agent": "general",
            "answer": "Hello!",
        }

        result = self.controller.process_message("Hello JARVIS")

        self.controller.coordinator.execute.assert_called_once_with(
            "Hello JARVIS"
        )
        self.assertEqual(result["answer"], "Hello!")
        self.assertEqual(result["sources"], [])

    def test_memory_count_reports_saved_memories(self):
        self.memory.save("favorite color", "blue")
        self.memory.save("favorite food", "pizza")

        self.assertEqual(self.controller.memory_count, 2)
        self.assertEqual(
            self.controller.get_status()["memory_count"],
            2,
        )

    def test_sensitive_computer_action_is_denied_without_callback(self):
        # Use the real ComputerController and PermissionManager.
        self.controller.command_router.computer = self.real_computer

        result = self.controller.process_message("Open Notepad")

        self.assertEqual(result["status"], "computer_command")
        self.assertIn("denied", result["answer"].lower())


if __name__ == "__main__":
    unittest.main()
