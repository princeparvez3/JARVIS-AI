
import unittest
from unittest.mock import MagicMock

from ui.dashboard import JarvisDashboard


class TestDashboardShutdown(unittest.TestCase):

    def setUp(self):
        self.dashboard = JarvisDashboard.__new__(
            JarvisDashboard
        )

        self.dashboard.root = MagicMock()
        self.dashboard.runtime = MagicMock()

        self.dashboard._close_requested = False
        self.dashboard._shutdown_wait_attempts = 0

    def test_close_dashboard_destroys_root_when_worker_is_idle(self):
        self.dashboard.runtime.is_worker_running.return_value = False

        self.dashboard.close_dashboard()

        self.dashboard.runtime.shutdown.assert_called_once()
        self.dashboard.root.destroy.assert_called_once()
        self.dashboard.root.after.assert_not_called()

    def test_close_dashboard_waits_when_worker_is_running(self):
        self.dashboard.runtime.is_worker_running.return_value = True

        self.dashboard.close_dashboard()

        self.dashboard.runtime.shutdown.assert_called_once()
        self.dashboard.root.destroy.assert_not_called()

        self.dashboard.root.after.assert_called_once_with(
            self.dashboard.SHUTDOWN_POLL_INTERVAL_MS,
            self.dashboard._wait_for_worker_shutdown,
        )

        self.assertEqual(
            self.dashboard._shutdown_wait_attempts,
            1,
        )

    def test_worker_completion_destroys_root(self):
        self.dashboard.runtime.is_worker_running.return_value = False

        self.dashboard._wait_for_worker_shutdown()

        self.dashboard.root.destroy.assert_called_once()
        self.dashboard.root.after.assert_not_called()

    def test_shutdown_timeout_destroys_root(self):
        self.dashboard.runtime.is_worker_running.return_value = True

        self.dashboard._shutdown_wait_attempts = (
            self.dashboard.SHUTDOWN_MAX_WAIT_ATTEMPTS
        )

        self.dashboard._wait_for_worker_shutdown()

        self.dashboard.root.destroy.assert_called_once()
        self.dashboard.root.after.assert_not_called()

    def test_repeated_close_request_does_not_start_shutdown_again(self):
        self.dashboard.runtime.is_worker_running.return_value = True

        self.dashboard.close_dashboard()
        self.dashboard.close_dashboard()

        self.dashboard.runtime.shutdown.assert_called_once()

        self.assertEqual(
            self.dashboard._shutdown_wait_attempts,
            1,
        )


if __name__ == "__main__":
    unittest.main()
