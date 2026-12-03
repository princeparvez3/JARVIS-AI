
import unittest
from unittest.mock import MagicMock

from tools.computer_controller import ComputerController


class TestComputerController(unittest.TestCase):

    def setUp(self):
        self.apps = MagicMock()
        self.desktop = MagicMock()
        self.permissions = MagicMock()
        self.permissions.request_permission.return_value = True
        self.desktop.get_screen_size.return_value = (1366, 768)

        self.controller = ComputerController(
            app_controller=self.apps,
            desktop_controller=self.desktop,
            permission_manager=self.permissions,
        )

    def test_open_app(self):
        self.apps.open_app.return_value = "Opening notepad."

        result = self.controller.open_app("notepad")

        self.permissions.request_permission.assert_called_once_with(
            "open_app", "Open application: notepad"
        )
        self.apps.open_app.assert_called_once_with("notepad")
        self.assertEqual(result, "Opening notepad.")

    def test_close_app(self):
        self.apps.close_app.return_value = "Closing notepad."

        result = self.controller.close_app("notepad")

        self.permissions.request_permission.assert_called_once_with(
            "close_app", "Close application: notepad"
        )
        self.apps.close_app.assert_called_once_with("notepad")
        self.assertEqual(result, "Closing notepad.")

    def test_open_path(self):
        self.controller.files = MagicMock()
        expected = {
            "path": "notes.txt",
            "type": "file",
            "message": "Opened: notes.txt",
        }
        self.controller.files.open_path.return_value = expected

        result = self.controller.open_path("notes.txt")

        self.permissions.request_permission.assert_called_once_with(
            "open_path",
            "Open file or folder inside exports: notes.txt",
        )
        self.controller.files.open_path.assert_called_once_with("notes.txt")
        self.assertEqual(result, expected)

    def test_denied_open_path_does_not_open(self):
        self.controller.files = MagicMock()
        self.permissions.request_permission.return_value = False

        result = self.controller.open_path("notes.txt")

        self.controller.files.open_path.assert_not_called()
        self.assertIn("Permission denied", result)

    def test_copy_path(self):
        self.controller.files = MagicMock()
        expected = {
            "success": True,
            "source": "notes.txt",
            "destination": "notes_copy.txt",
            "type": "file",
            "message": "File copied successfully.",
        }
        self.controller.files.copy_path.return_value = expected

        result = self.controller.copy_path("notes.txt", "notes_copy.txt")

        self.permissions.request_permission.assert_called_once_with(
            "copy_path",
            "Copy inside exports: notes.txt -> notes_copy.txt",
        )
        self.controller.files.copy_path.assert_called_once_with(
            "notes.txt", "notes_copy.txt"
        )
        self.assertEqual(result, expected)

    def test_denied_copy_path_does_not_copy(self):
        self.controller.files = MagicMock()
        self.permissions.request_permission.return_value = False

        result = self.controller.copy_path("notes.txt", "notes_copy.txt")

        self.controller.files.copy_path.assert_not_called()
        self.assertIn("Permission denied", result)

    def test_move_path(self):
        self.controller.files = MagicMock()
        expected = {
            "success": True,
            "source": "notes.txt",
            "destination": "notes_moved.txt",
            "type": "file",
            "message": "Moved: notes.txt",
        }
        self.controller.files.move_path.return_value = expected

        result = self.controller.move_path(
            "notes.txt",
            "notes_moved.txt",
        )

        self.permissions.request_permission.assert_called_once_with(
            "move_path",
            "Move inside exports: notes.txt -> notes_moved.txt",
        )
        self.controller.files.move_path.assert_called_once_with(
            "notes.txt",
            "notes_moved.txt",
        )
        self.assertEqual(result, expected)

    def test_denied_move_path_does_not_move(self):
        self.controller.files = MagicMock()
        self.permissions.request_permission.return_value = False

        result = self.controller.move_path(
            "notes.txt",
            "notes_moved.txt",
        )

        self.controller.files.move_path.assert_not_called()
        self.assertIn("Permission denied", result)

    def test_rename_path(self):
        self.controller.files = MagicMock()
        expected = {
            "success": True,
            "source": "notes.txt",
            "destination": "notes_renamed.txt",
            "type": "file",
            "message": "Renamed: notes.txt to notes_renamed.txt",
        }
        self.controller.files.rename_path.return_value = expected

        result = self.controller.rename_path(
            "notes.txt",
            "notes_renamed.txt",
        )

        self.permissions.request_permission.assert_called_once_with(
            "rename_path",
            "Rename inside exports: notes.txt -> notes_renamed.txt",
        )
        self.controller.files.rename_path.assert_called_once_with(
            "notes.txt",
            "notes_renamed.txt",
        )
        self.assertEqual(result, expected)

    def test_denied_rename_path_does_not_rename(self):
        self.controller.files = MagicMock()
        self.permissions.request_permission.return_value = False

        result = self.controller.rename_path(
            "notes.txt",
            "notes_renamed.txt",
        )

        self.controller.files.rename_path.assert_not_called()
        self.assertIn("Permission denied", result)


    def test_delete_path(self):
        self.controller.files = MagicMock()
        expected = {
            "success": True,
            "path": "notes.txt",
            "type": "file",
            "message": "Deleted: notes.txt",
        }
        self.controller.files.delete_path.return_value = expected

        result = self.controller.delete_path("notes.txt")

        self.permissions.request_permission.assert_called_once_with(
            "delete_path",
            "Permanently delete inside exports: notes.txt",
        )
        self.controller.files.delete_path.assert_called_once_with(
            "notes.txt",
        )
        self.assertEqual(result, expected)

    def test_denied_delete_path_does_not_delete(self):
        self.controller.files = MagicMock()
        self.permissions.request_permission.return_value = False

        result = self.controller.delete_path("notes.txt")

        self.controller.files.delete_path.assert_not_called()
        self.assertIn("Permission denied", result)

    def test_create_file(self):
        self.controller.files = MagicMock()
        expected = {
            "success": True,
            "path": "notes.txt",
            "message": "File created successfully.",
        }
        self.controller.files.create_file.return_value = expected

        result = self.controller.create_file("notes.txt")

        self.permissions.request_permission.assert_called_once_with(
            "create_file",
            "Create file inside exports: notes.txt",
        )
        self.controller.files.create_file.assert_called_once_with("notes.txt")
        self.assertEqual(result, expected)

    def test_denied_create_file_does_not_create(self):
        self.controller.files = MagicMock()
        self.permissions.request_permission.return_value = False

        result = self.controller.create_file("notes.txt")

        self.controller.files.create_file.assert_not_called()
        self.assertIn("Permission denied", result)

    def test_write_file(self):
        self.controller.files = MagicMock()
        expected = {
            "success": True,
            "path": "notes.txt",
            "message": "File updated successfully.",
        }
        self.controller.files.write_file.return_value = expected

        result = self.controller.write_file("notes.txt", "Hello JARVIS")

        self.permissions.request_permission.assert_called_once_with(
            "write_file",
            "Replace file contents inside exports: notes.txt",
        )
        self.controller.files.write_file.assert_called_once_with(
            "notes.txt",
            "Hello JARVIS",
        )
        self.assertEqual(result, expected)

    def test_denied_write_file_does_not_write(self):
        self.controller.files = MagicMock()
        self.permissions.request_permission.return_value = False

        result = self.controller.write_file("notes.txt", "New content")

        self.controller.files.write_file.assert_not_called()
        self.assertIn("Permission denied", result)


    def test_get_screen_size(self):
        self.desktop.get_screen_size.return_value = (1366, 768)

        result = self.controller.get_screen_size()

        self.desktop.get_screen_size.assert_called_once_with()
        self.assertEqual(result, (1366, 768))
        self.permissions.request_permission.assert_not_called()

    def test_get_mouse_position(self):
        self.desktop.get_mouse_position.return_value = (500, 300)

        result = self.controller.get_mouse_position()

        self.desktop.get_mouse_position.assert_called_once_with()
        self.assertEqual(result, (500, 300))
        self.permissions.request_permission.assert_not_called()

    def test_move_mouse(self):
        self.desktop.move_mouse.return_value = "Mouse moved."

        result = self.controller.move_mouse(500, 300)

        self.permissions.request_permission.assert_called_once()
        self.desktop.move_mouse.assert_called_once_with(500, 300)
        self.assertEqual(result, "Mouse moved.")

    def test_click_mouse(self):
        self.desktop.click_mouse.return_value = "Clicked."

        result = self.controller.click_mouse(
            500, 300, button="right", clicks=2
        )

        self.permissions.request_permission.assert_called_once()
        self.desktop.click_mouse.assert_called_once_with(
            x=500, y=300, button="right", clicks=2
        )
        self.assertEqual(result, "Clicked.")

    def test_type_text(self):
        self.desktop.type_text.return_value = "Typed 5 characters."

        result = self.controller.type_text("Hello")

        self.permissions.request_permission.assert_called_once()
        self.desktop.type_text.assert_called_once_with("Hello")
        self.assertEqual(result, "Typed 5 characters.")

    def test_press_key(self):
        self.desktop.press_key.return_value = "Pressed enter."

        result = self.controller.press_key("enter")

        self.permissions.request_permission.assert_called_once()
        self.desktop.press_key.assert_called_once_with("enter")
        self.assertEqual(result, "Pressed enter.")


    def test_invalid_app_name_rejected_before_permission(self):
        with self.assertRaises(TypeError):
            self.controller.open_app(None)

        self.permissions.request_permission.assert_not_called()
        self.apps.open_app.assert_not_called()

    def test_empty_app_name_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.open_app("   ")

        self.permissions.request_permission.assert_not_called()

    def test_invalid_mouse_coordinates_rejected(self):
        with self.assertRaises(TypeError):
            self.controller.move_mouse(True, 300)

        self.permissions.request_permission.assert_not_called()
        self.desktop.move_mouse.assert_not_called()

    def test_out_of_screen_coordinates_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.move_mouse(1400, 300)

        self.permissions.request_permission.assert_not_called()
        self.desktop.move_mouse.assert_not_called()

    def test_invalid_click_button_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.click_mouse(500, 300, button="middle")

        self.permissions.request_permission.assert_not_called()
        self.desktop.click_mouse.assert_not_called()

    def test_invalid_click_count_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.click_mouse(500, 300, clicks=3)

        self.permissions.request_permission.assert_not_called()

    def test_boolean_click_count_rejected(self):
        with self.assertRaises(TypeError):
            self.controller.click_mouse(500, 300, clicks=True)

        self.permissions.request_permission.assert_not_called()

    def test_non_string_text_rejected(self):
        with self.assertRaises(TypeError):
            self.controller.type_text(None)

        self.permissions.request_permission.assert_not_called()
        self.desktop.type_text.assert_not_called()

    def test_empty_text_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.type_text("   ")

        self.permissions.request_permission.assert_not_called()

    def test_text_over_1000_characters_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.type_text("A" * 1001)

        self.permissions.request_permission.assert_not_called()

    def test_invalid_key_rejected(self):
        with self.assertRaises(ValueError):
            self.controller.press_key("win")

        self.permissions.request_permission.assert_not_called()
        self.desktop.press_key.assert_not_called()

    def test_non_string_key_rejected(self):
        with self.assertRaises(TypeError):
            self.controller.press_key(None)

        self.permissions.request_permission.assert_not_called()


    def test_denied_open_app_does_not_launch(self):
        self.permissions.request_permission.return_value = False

        result = self.controller.open_app("notepad")

        self.apps.open_app.assert_not_called()
        self.assertIn("Permission denied", result)

    def test_denied_close_app_does_not_close(self):
        self.permissions.request_permission.return_value = False

        result = self.controller.close_app("notepad")

        self.apps.close_app.assert_not_called()
        self.assertIn("Permission denied", result)

    def test_denied_mouse_move_does_not_move(self):
        self.permissions.request_permission.return_value = False

        result = self.controller.move_mouse(500, 300)

        self.desktop.move_mouse.assert_not_called()
        self.assertIn("Permission denied", result)

    def test_denied_click_does_not_click(self):
        self.permissions.request_permission.return_value = False

        result = self.controller.click_mouse(500, 300)

        self.desktop.click_mouse.assert_not_called()
        self.assertIn("Permission denied", result)

    def test_denied_typing_does_not_type(self):
        self.permissions.request_permission.return_value = False

        result = self.controller.type_text("Hello")

        self.desktop.type_text.assert_not_called()
        self.assertIn("Permission denied", result)

    def test_denied_key_press_does_not_press(self):
        self.permissions.request_permission.return_value = False

        result = self.controller.press_key("enter")

        self.desktop.press_key.assert_not_called()
        self.assertIn("Permission denied", result)

    def test_execute_logs_successful_action(self):
        self.controller.logger = MagicMock()

        result = self.controller._execute(
            "open_app",
            lambda: "Opening notepad."
        )

        self.assertEqual(result, "Opening notepad.")
        self.controller.logger.info.assert_called_once_with(
            "Computer action completed: %s",
            "open_app",
        )
        self.controller.logger.exception.assert_not_called()

    def test_execute_logs_failed_action(self):
        self.controller.logger = MagicMock()

        def failing_operation():
            raise RuntimeError("Operation failed.")

        with self.assertRaises(RuntimeError):
            self.controller._execute("open_app", failing_operation)

        self.controller.logger.exception.assert_called_once_with(
            "Computer action failed: %s",
            "open_app",
        )
        self.controller.logger.info.assert_not_called()


if __name__ == "__main__":
    unittest.main()
