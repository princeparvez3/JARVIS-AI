
import unittest
from unittest.mock import patch

from tools.app_controller import AppController


class TestAppController(unittest.TestCase):

    def setUp(self):
        self.controller = AppController()

    def test_notepad_command(self):
        command = self.controller._get_command("notepad")
        self.assertEqual(command, ["notepad.exe"])

    def test_calculator_command(self):
        command = self.controller._get_command("calculator")
        self.assertEqual(command, ["calc.exe"])

    def test_unknown_app_is_rejected(self):
        with self.assertRaises(ValueError):
            self.controller._get_command("unknown app")

    def test_empty_app_name_is_rejected(self):
        with self.assertRaises(ValueError):
            self.controller._get_command(" ")

    @patch("tools.app_controller.subprocess.Popen")
    def test_open_notepad(self, mock_popen):
        result = self.controller.open_app("notepad")

        mock_popen.assert_called_once_with(
            ["notepad.exe"],
            shell=False,
        )
        self.assertEqual(result, "Opening notepad.")

    @patch("tools.app_controller.subprocess.Popen")
    def test_opening_uses_no_shell(self, mock_popen):
        self.controller.open_app("calculator")

        self.assertFalse(mock_popen.call_args.kwargs["shell"])


    @patch("tools.app_controller.subprocess.run")
    def test_close_notepad(self, mock_run):
        mock_run.return_value.returncode = 0

        result = self.controller.close_app("notepad")

        mock_run.assert_called_once_with(
            ["taskkill", "/IM", "notepad.exe", "/T"],
            capture_output=True,
            text=True,
            shell=False,
            check=False,
        )
        self.assertEqual(result, "Closing notepad.")

    @patch("tools.app_controller.subprocess.run")
    def test_close_calculator(self, mock_run):
        mock_run.return_value.returncode = 0

        result = self.controller.close_app("calculator")

        self.assertEqual(result, "Closing calculator.")
        self.assertEqual(
            mock_run.call_args.args[0],
            ["taskkill", "/IM", "CalculatorApp.exe", "/T"],
        )

    @patch("tools.app_controller.subprocess.run")
    def test_close_vscode(self, mock_run):
        mock_run.return_value.returncode = 0

        result = self.controller.close_app("vscode")

        self.assertEqual(result, "Closing vscode.")
        self.assertEqual(
            mock_run.call_args.args[0],
            ["taskkill", "/IM", "Code.exe", "/T"],
        )

    def test_close_unknown_app_is_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.close_app("unknown app")

    def test_close_empty_app_name_is_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.close_app(" ")

    def test_close_non_string_is_rejected(self):
        with self.assertRaises(TypeError):
            self.controller.close_app(None)

    @patch("tools.app_controller.subprocess.run")
    def test_close_does_not_force_terminate(self, mock_run):
        mock_run.return_value.returncode = 0

        self.controller.close_app("notepad")

        command = mock_run.call_args.args[0]
        self.assertNotIn("/F", command)
        self.assertFalse(mock_run.call_args.kwargs["shell"])

    @patch("tools.app_controller.subprocess.run")
    def test_close_failure_raises_runtime_error(self, mock_run):
        mock_run.return_value.returncode = 1
        mock_run.return_value.stderr = "Process not found"
        mock_run.return_value.stdout = ""

        with self.assertRaises(RuntimeError):
            self.controller.close_app("notepad")


if __name__ == "__main__":
    unittest.main()
