
import threading
import unittest
from unittest.mock import MagicMock, patch

from ui.dashboard_runtime import DashboardRuntime


class TestDashboardRuntime(unittest.TestCase):

    def setUp(self):
        self.root = MagicMock()
        self.dashboard = MagicMock()

        self.dashboard.GREEN = "#34D399"
        self.dashboard.ORANGE = "#FBBF24"

        self.dashboard.message_input.get.return_value = "Hello JARVIS"

        self.controller_patcher = patch(
            "ui.dashboard_runtime.DashboardController"
        )
        self.mock_controller_class = self.controller_patcher.start()
        self.addCleanup(self.controller_patcher.stop)

        self.controller = self.mock_controller_class.return_value
        self.controller.is_ai_available = True
        self.controller.memory_count = 0

        self.controller.get_status.return_value = {
            "ai_available": True,
            "provider": "gemini",
            "model": "gemini-test",
            "message": "Gemini connected.",
        }

        self.runtime = DashboardRuntime(
            self.root,
            self.dashboard,
        )

    def test_available_ai_enables_send_button(self):
        self.dashboard.send_button.configure.assert_any_call(
            state="normal"
        )
        self.assertTrue(self.controller.is_ai_available)

    def test_unavailable_ai_keeps_send_button_enabled(self):
        self.runtime.shutdown()

        self.controller.is_ai_available = False
        self.controller.get_status.return_value = {
            "ai_available": False,
            "provider": "gemini",
            "model": "gemini-test",
            "message": "API key missing.",
        }

        runtime = DashboardRuntime(
            self.root,
            self.dashboard,
        )

        self.dashboard.send_button.configure.assert_any_call(
            state="normal"
        )

        voice_calls = (
            self.dashboard.voice_button.configure.call_args_list
        )

        self.assertTrue(
            any(
                call.kwargs.get("state") == "normal"
                for call in voice_calls
            )
        )

        runtime.shutdown()

    def test_initial_memory_count_is_displayed(self):
        self.controller.memory_count = 3

        self.runtime._refresh_memory_count()

        self.dashboard.memory_count.configure.assert_called_with(
            text="3"
        )

    def test_memory_count_refreshes_after_completed_request(self):
        self.controller.memory_count = 5

        result = {
            "status": "success",
            "agent": "memory",
            "answer": "Memory saved successfully.",
            "sources": [],
        }

        self.runtime._display_result(result)

        self.dashboard.memory_count.configure.assert_called_with(
            text="5"
        )

    @patch("ui.dashboard_runtime.threading.Thread")
    def test_send_message_starts_background_worker(self, mock_thread):
        self.runtime.send_message()

        mock_thread.assert_called_once()

        worker = mock_thread.return_value
        worker.start.assert_called_once()

        self.assertTrue(self.runtime.busy)
        self.dashboard.message_input.delete.assert_called_once_with(
            0,
            "end",
        )

    @patch("ui.dashboard_runtime.threading.Thread")
    def test_empty_message_is_not_submitted(self, mock_thread):
        self.dashboard.message_input.get.return_value = "   "

        self.runtime.send_message()

        mock_thread.assert_not_called()
        self.assertFalse(self.runtime.busy)

    @patch("ui.dashboard_runtime.threading.Thread")
    def test_busy_runtime_does_not_start_another_worker(self, mock_thread):
        self.runtime.busy = True

        self.runtime.send_message()

        mock_thread.assert_not_called()

    @patch("ui.dashboard_runtime.threading.Thread")
    def test_worker_result_is_displayed(self, mock_thread):
        self.controller.process_message.return_value = {
            "status": "success",
            "agent": "general",
            "answer": "Hello! How can I help?",
            "sources": [],
        }

        self.runtime.send_message()

        worker_args = mock_thread.call_args.kwargs
        worker_args["target"](*worker_args["args"])

        self.runtime._poll_results()

        self.dashboard.chat_display.insert.assert_any_call(
            "end",
            "Hello! How can I help?\n",
        )
        self.assertFalse(self.runtime.busy)

    def test_shutdown_stops_future_polling(self):
        self.runtime.shutdown()

        self.assertTrue(self.runtime.closing)

        initial_calls = self.root.after.call_count
        self.runtime._poll_results()

        self.assertEqual(
            self.root.after.call_count,
            initial_calls,
        )

    def test_research_sources_are_displayed(self):
        result = {
            "status": "success",
            "agent": "research",
            "answer": "Research completed.",
            "sources": [
                {
                    "title": "Python Official Documentation",
                    "url": "https://docs.python.org/",
                }
            ],
        }

        self.runtime._display_result(result)

        self.dashboard.chat_display.insert.assert_any_call(
            "end",
            "Python Official Documentation\nhttps://docs.python.org/\n",
        )

    def test_worker_exception_is_added_to_result_queue(self):
        self.controller.process_message.side_effect = RuntimeError(
            "Test worker failure"
        )

        self.runtime._process_message("Hello JARVIS")

        result = self.runtime.result_queue.get_nowait()

        self.assertEqual(result["status"], "processing_failed")
        self.assertIn("Test worker failure", result["answer"])
        self.assertEqual(result["sources"], [])

    @patch("ui.dashboard_runtime.messagebox.askyesno")
    def test_permission_approval_returns_true(self, mock_askyesno):
        mock_askyesno.return_value = True

        request = {
            "prompt": "Open Notepad?",
            "event": threading.Event(),
            "approved": False,
        }

        self.runtime.permission_queue.put(request)
        self.runtime._process_permission_requests()

        mock_askyesno.assert_called_once()
        self.assertTrue(request["approved"])
        self.assertTrue(request["event"].is_set())

        self.dashboard.security_status.configure.assert_any_call(
            text=(
                "Permission protection active.\n"
                "Last decision: APPROVED"
            ),
            fg=self.dashboard.GREEN,
        )

    @patch("ui.dashboard_runtime.messagebox.askyesno")
    def test_permission_rejection_returns_false(self, mock_askyesno):
        mock_askyesno.return_value = False

        request = {
            "prompt": "Open Notepad?",
            "event": threading.Event(),
            "approved": True,
        }

        self.runtime.permission_queue.put(request)
        self.runtime._process_permission_requests()

        self.assertFalse(request["approved"])
        self.assertTrue(request["event"].is_set())

        self.dashboard.security_status.configure.assert_any_call(
            text=(
                "Permission protection active.\n"
                "Last decision: DENIED"
            ),
            fg=self.dashboard.ORANGE,
        )

    @patch("ui.dashboard_runtime.messagebox.askyesno")
    def test_permission_dialog_error_denies_action(self, mock_askyesno):
        mock_askyesno.side_effect = RuntimeError("Dialog failed")

        request = {
            "prompt": "Open Notepad?",
            "event": threading.Event(),
            "approved": True,
        }

        self.runtime.permission_queue.put(request)
        self.runtime._process_permission_requests()

        self.assertFalse(request["approved"])
        self.assertTrue(request["event"].is_set())

    def test_shutdown_denies_pending_permissions(self):
        request = {
            "prompt": "Open Notepad?",
            "event": threading.Event(),
            "approved": True,
        }

        self.runtime.permission_queue.put(request)
        self.runtime.shutdown()

        self.assertTrue(self.runtime.closing)
        self.assertFalse(request["approved"])
        self.assertTrue(request["event"].is_set())

    @patch(
        "ui.dashboard_runtime.threading.Event.wait",
        return_value=False,
    )
    def test_permission_timeout_denies_action(self, mock_wait):
        result = self.runtime._request_permission_from_worker(
            "Open Notepad?"
        )

        self.assertFalse(result)
        mock_wait.assert_called_once_with(timeout=120)


if __name__ == "__main__":
    unittest.main()
