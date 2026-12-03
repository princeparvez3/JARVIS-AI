
import unittest
from unittest.mock import patch, MagicMock

from tools.desktop_controller import DesktopController


class TestDesktopController(unittest.TestCase):

    def setUp(self):
        self.controller = DesktopController(duration=0)

    @patch("tools.desktop_controller.pyautogui.size")
    def test_get_screen_size(self, mock_size):
        mock_size.return_value = MagicMock(width=1366, height=768)

        self.assertEqual(
            self.controller.get_screen_size(),
            (1366, 768),
        )

    @patch("tools.desktop_controller.pyautogui.position")
    def test_get_mouse_position(self, mock_position):
        mock_position.return_value = MagicMock(x=500, y=300)

        self.assertEqual(
            self.controller.get_mouse_position(),
            (500, 300),
        )

    @patch("tools.desktop_controller.pyautogui.size")
    @patch("tools.desktop_controller.pyautogui.moveTo")
    def test_move_mouse(self, mock_move, mock_size):
        mock_size.return_value = MagicMock(width=1366, height=768)

        result = self.controller.move_mouse(500, 300)

        mock_move.assert_called_once_with(500, 300, duration=0)
        self.assertEqual(result, "Mouse moved to (500, 300).")

    @patch("tools.desktop_controller.pyautogui.size")
    @patch("tools.desktop_controller.pyautogui.click")
    def test_left_click(self, mock_click, mock_size):
        mock_size.return_value = MagicMock(width=1366, height=768)

        self.controller.click_mouse(500, 300)

        mock_click.assert_called_once_with(
            x=500,
            y=300,
            clicks=1,
            interval=0.2,
            button="left",
        )

    @patch("tools.desktop_controller.pyautogui.size")
    @patch("tools.desktop_controller.pyautogui.click")
    def test_right_click(self, mock_click, mock_size):
        mock_size.return_value = MagicMock(width=1366, height=768)

        self.controller.click_mouse(500, 300, button="right")

        mock_click.assert_called_once_with(
            x=500,
            y=300,
            clicks=1,
            interval=0.2,
            button="right",
        )

    @patch("tools.desktop_controller.pyautogui.size")
    @patch("tools.desktop_controller.pyautogui.click")
    def test_double_click(self, mock_click, mock_size):
        mock_size.return_value = MagicMock(width=1366, height=768)

        self.controller.click_mouse(500, 300, clicks=2)

        mock_click.assert_called_once_with(
            x=500,
            y=300,
            clicks=2,
            interval=0.2,
            button="left",
        )

    @patch("tools.desktop_controller.pyautogui.size")
    def test_reject_out_of_screen_click(self, mock_size):
        mock_size.return_value = MagicMock(width=1366, height=768)

        with self.assertRaises(ValueError):
            self.controller.click_mouse(1500, 300)

    def test_reject_invalid_button(self):
        with self.assertRaises(ValueError):
            self.controller.click_mouse(500, 300, button="middle")

    def test_reject_invalid_click_count(self):
        with self.assertRaises(ValueError):
            self.controller.click_mouse(500, 300, clicks=3)

    def test_reject_non_integer_coordinates(self):
        with self.assertRaises(TypeError):
            self.controller.move_mouse(10.5, 300)

    def test_reject_negative_duration(self):
        with self.assertRaises(ValueError):
            DesktopController(duration=-1)

    # Keyboard tests

    @patch("tools.desktop_controller.pyautogui.write")
    def test_type_text(self, mock_write):
        result = self.controller.type_text("Hello JARVIS")

        mock_write.assert_called_once_with(
            "Hello JARVIS",
            interval=0.02,
        )
        self.assertEqual(result, "Typed 12 characters.")

    def test_reject_non_string_text(self):
        with self.assertRaises(TypeError):
            self.controller.type_text(123)

    def test_reject_empty_text(self):
        with self.assertRaises(ValueError):
            self.controller.type_text("")

    def test_reject_whitespace_text(self):
        with self.assertRaises(ValueError):
            self.controller.type_text("   ")

    def test_reject_text_over_1000_characters(self):
        with self.assertRaises(ValueError):
            self.controller.type_text("A" * 1001)

    @patch("tools.desktop_controller.pyautogui.press")
    def test_press_key(self, mock_press):
        result = self.controller.press_key("ENTER")

        mock_press.assert_called_once_with("enter")
        self.assertEqual(result, "Pressed enter.")

    def test_reject_invalid_key(self):
        with self.assertRaises(ValueError):
            self.controller.press_key("f12")

    def test_reject_non_string_key(self):
        with self.assertRaises(TypeError):
            self.controller.press_key(123)


if __name__ == "__main__":
    unittest.main()
