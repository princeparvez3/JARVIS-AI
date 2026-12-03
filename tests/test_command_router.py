
import unittest
from unittest.mock import Mock

from tools.command_router import CommandRouter
from tools.computer_controller import ComputerController


class TestCommandRouter(unittest.TestCase):

    def setUp(self):
        self.computer = Mock(spec=ComputerController)
        self.router = CommandRouter(computer=self.computer)

    def test_open_notepad(self):
        self.computer.open_app.return_value = "Opening notepad."

        result = self.router.handle("open notepad")

        self.computer.open_app.assert_called_once_with("notepad")
        self.assertEqual(result, "Opening notepad.")

    def test_open_calculator_with_wake_word(self):
        self.computer.open_app.return_value = "Opening calculator."

        result = self.router.handle("Hey JARVIS, open calculator")

        self.computer.open_app.assert_called_once_with("calculator")
        self.assertEqual(result, "Opening calculator.")

    def test_open_vscode(self):
        self.router.handle("open visual studio code")

        self.computer.open_app.assert_called_once_with("vs code")

    def test_close_notepad(self):
        self.computer.close_app.return_value = "Closing notepad."

        result = self.router.handle("close notepad")

        self.computer.close_app.assert_called_once_with("notepad")
        self.assertEqual(result, "Closing notepad.")

    def test_close_calculator(self):
        self.computer.close_app.return_value = "Closing calculator."

        result = self.router.handle("calculator band karo")

        self.computer.close_app.assert_called_once_with("calculator")
        self.assertEqual(result, "Closing calculator.")

    def test_close_vscode(self):
        self.computer.close_app.return_value = "Closing vs code."

        result = self.router.handle("vs code close karo")

        self.computer.close_app.assert_called_once_with("vs code")
        self.assertEqual(result, "Closing vs code.")

    def test_close_notepad_with_wake_word(self):
        self.computer.close_app.return_value = "Closing notepad."

        result = self.router.handle("Hey JARVIS, Notepad band karo")

        self.computer.close_app.assert_called_once_with("notepad")
        self.assertEqual(result, "Closing notepad.")

    def test_close_vscode_with_english_command(self):
        self.computer.close_app.return_value = "Closing vs code."

        result = self.router.handle("close visual studio code")

        self.computer.close_app.assert_called_once_with("vs code")
        self.assertEqual(result, "Closing vs code.")

    def test_unrelated_command_does_not_close_app(self):
        self.computer.get_screen_size.return_value = (1366, 768)

        self.router.handle("what is my screen size")

        self.computer.close_app.assert_not_called()

    def test_screen_size(self):
        self.computer.get_screen_size.return_value = (1920, 1080)

        result = self.router.handle("what is my screen size")

        self.assertEqual(
            result,
            "Your screen size is 1920 by 1080 pixels."
        )

    def test_mouse_position(self):
        self.computer.get_mouse_position.return_value = (500, 300)

        result = self.router.handle("mouse position")

        self.assertEqual(
            result,
            "Your mouse position is X 500, Y 300."
        )

    def test_move_mouse_with_spaces(self):
        self.computer.move_mouse.return_value = "Mouse moved to (500, 300)."

        result = self.router.handle("move mouse to 500 300")

        self.computer.move_mouse.assert_called_once_with(500, 300)
        self.assertEqual(result, "Mouse moved to (500, 300).")

    def test_move_mouse_with_comma(self):
        self.computer.move_mouse.return_value = "Mouse moved to (500, 300)."

        result = self.router.handle("move mouse to 500, 300")

        self.computer.move_mouse.assert_called_once_with(500, 300)
        self.assertEqual(result, "Mouse moved to (500, 300).")

    def test_move_mouse_with_wake_word(self):
        self.computer.move_mouse.return_value = "Mouse moved to (400, 250)."

        result = self.router.handle("Hey JARVIS, move mouse to 400 250")

        self.computer.move_mouse.assert_called_once_with(400, 250)
        self.assertEqual(result, "Mouse moved to (400, 250).")

    def test_move_mouse_with_spoken_number_words(self):
        self.computer.move_mouse.return_value = "Mouse moved to (500, 300)."

        result = self.router.handle(
            "move mouse to five hundred three hundred"
        )

        self.computer.move_mouse.assert_called_once_with(500, 300)
        self.assertEqual(result, "Mouse moved to (500, 300).")

    def test_move_mouse_with_spoken_numbers_and_wake_word(self):
        self.computer.move_mouse.return_value = "Mouse moved to (500, 300)."

        result = self.router.handle(
            "Hey JARVIS, move mouse to five hundred three hundred"
        )

        self.computer.move_mouse.assert_called_once_with(500, 300)
        self.assertEqual(result, "Mouse moved to (500, 300).")

    def test_move_mouse_with_spoken_numbers_and_and(self):
        self.computer.move_mouse.return_value = "Mouse moved to (500, 300)."

        result = self.router.handle(
            "move mouse to five hundred and three hundred"
        )

        self.computer.move_mouse.assert_called_once_with(500, 300)
        self.assertEqual(result, "Mouse moved to (500, 300).")

    def test_malformed_mouse_command_is_rejected(self):
        result = self.router.handle("move mouse somewhere")

        self.assertIsNone(result)
        self.computer.move_mouse.assert_not_called()

    def test_ambiguous_spoken_coordinates_are_rejected(self):
        result = self.router.handle("move mouse to five three hundred")

        self.assertIsNone(result)
        self.computer.move_mouse.assert_not_called()

    def test_type_text(self):
        self.computer.type_text.return_value = "Typed 5 characters."

        result = self.router.handle("type Hello")

        self.computer.type_text.assert_called_once_with("Hello")
        self.assertEqual(result, "Typed 5 characters.")

    def test_type_text_over_200_characters_is_rejected(self):
        long_text = "A" * 201

        result = self.router.handle(f"type {long_text}")

        self.assertEqual(
            result,
            "Typing command is too long. Maximum 200 characters allowed."
        )
        self.computer.type_text.assert_not_called()

    def test_type_text_exactly_200_characters_is_allowed(self):
        text = "A" * 200
        self.computer.type_text.return_value = "Typed 200 characters."

        result = self.router.handle(f"type {text}")

        self.computer.type_text.assert_called_once_with(text)
        self.assertEqual(result, "Typed 200 characters.")

    def test_press_enter(self):
        self.computer.press_key.return_value = "Pressed enter."

        result = self.router.handle("press enter")

        self.computer.press_key.assert_called_once_with("enter")
        self.assertEqual(result, "Pressed enter.")

    def test_escape_alias(self):
        self.router.handle("press escape")

        self.computer.press_key.assert_called_once_with("esc")

    def test_list_exports_directory(self):
        self.computer.list_directory.return_value = []

        result = self.router.handle("exports folder dikhao")

        self.computer.list_directory.assert_called_once_with("")
        self.assertIsInstance(result, str)

    def test_list_named_directory(self):
        self.computer.list_directory.return_value = []

        result = self.router.handle("reports folder dikhao")

        self.computer.list_directory.assert_called_once_with("reports")
        self.assertIsInstance(result, str)

    def test_get_folder_information(self):
        self.computer.get_file_info.return_value = {
            "name": "reports",
            "type": "directory",
            "size_bytes": None,
            "modified_at": "2026-11-21T20:00:00",
        }

        result = self.router.handle("reports folder ki information do")

        self.computer.get_file_info.assert_called_once_with("reports")
        self.assertIsInstance(result, str)

    def test_open_file(self):
        self.computer.open_path.return_value = {
            "success": True,
            "path": "notes.txt",
            "type": "file",
            "message": "File opened.",
        }

        result = self.router.handle("open file notes.txt")

        self.computer.open_path.assert_called_once_with("notes.txt")
        self.assertIsInstance(result, str)

    def test_open_folder_roman_urdu(self):
        self.computer.open_path.return_value = {
            "success": True,
            "path": "reports",
            "type": "directory",
            "message": "Folder opened.",
        }

        result = self.router.handle("folder kholo reports")

        self.computer.open_path.assert_called_once_with("reports")
        self.assertIsInstance(result, str)

    def test_open_file_not_found(self):
        self.computer.open_path.side_effect = FileNotFoundError

        result = self.router.handle("open file missing.txt")

        self.computer.open_path.assert_called_once_with("missing.txt")
        self.assertIn("not found", result.lower())

    def test_copy_file(self):
        self.computer.copy_path.return_value = {
            "success": True,
            "source": "notes.txt",
            "destination": "notes_copy.txt",
            "type": "file",
            "message": "File copied successfully.",
        }

        result = self.router.handle(
            "copy file notes.txt to notes_copy.txt"
        )

        self.computer.copy_path.assert_called_once_with(
            "notes.txt",
            "notes_copy.txt",
        )
        self.assertIn("copied", result.lower())

    def test_copy_folder(self):
        self.computer.copy_path.return_value = {
            "success": True,
            "source": "reports",
            "destination": "reports_backup",
            "type": "directory",
            "message": "Folder copied successfully.",
        }

        result = self.router.handle(
            "copy folder reports to reports_backup"
        )

        self.computer.copy_path.assert_called_once_with(
            "reports",
            "reports_backup",
        )
        self.assertIn("copied", result.lower())

    def test_copy_file_source_not_found(self):
        self.computer.copy_path.side_effect = FileNotFoundError

        result = self.router.handle(
            "copy file missing.txt to backup.txt"
        )

        self.computer.copy_path.assert_called_once_with(
            "missing.txt",
            "backup.txt",
        )
        self.assertIn("not found", result.lower())

    def test_move_file(self):
        self.computer.move_path.return_value = {
            "success": True,
            "source": "notes.txt",
            "destination": "notes_moved.txt",
            "type": "file",
            "message": "Moved: notes.txt",
        }

        result = self.router.handle(
            "move file notes.txt to notes_moved.txt"
        )

        self.computer.move_path.assert_called_once_with(
            "notes.txt",
            "notes_moved.txt",
        )
        self.assertIn("moved", result.lower())

    def test_move_folder(self):
        self.computer.move_path.return_value = {
            "success": True,
            "source": "reports",
            "destination": "reports_moved",
            "type": "directory",
            "message": "Moved: reports",
        }

        result = self.router.handle(
            "move folder reports to reports_moved"
        )

        self.computer.move_path.assert_called_once_with(
            "reports",
            "reports_moved",
        )
        self.assertIn("moved", result.lower())

    def test_move_file_source_not_found(self):
        self.computer.move_path.side_effect = FileNotFoundError

        result = self.router.handle(
            "move file missing.txt to moved.txt"
        )

        self.computer.move_path.assert_called_once_with(
            "missing.txt",
            "moved.txt",
        )
        self.assertIn("not found", result.lower())

    def test_create_named_folder(self):
        self.computer.create_folder.return_value = {
            "success": True,
            "name": "reports",
            "path": "reports",
        }

        result = self.router.handle("reports naam ka folder banao")

        self.computer.create_folder.assert_called_once_with("reports")
        self.assertIsInstance(result, str)

    def test_create_new_folder_in_exports(self):
        self.computer.create_folder.return_value = {
            "success": True,
            "name": "New Folder",
            "path": "New Folder",
        }

        result = self.router.handle("exports mein new folder banao")

        self.computer.create_folder.assert_called_once_with("New Folder")
        self.assertIsInstance(result, str)

    def test_create_file_command(self):
        self.computer.create_file.return_value = {
            "success": True,
            "path": "notes.txt",
            "message": "File created successfully.",
        }

        result = self.router.handle("create file notes.txt")

        self.computer.create_file.assert_called_once_with("notes.txt")
        self.assertEqual(result, "File created successfully.")

    def test_write_file_command_preserves_content_case(self):
        self.computer.write_file.return_value = {
            "success": True,
            "path": "notes.txt",
            "message": "File updated successfully.",
        }

        result = self.router.handle(
            "write file notes.txt content Hello JARVIS"
        )

        self.computer.write_file.assert_called_once_with(
            "notes.txt",
            "Hello JARVIS",
        )
        self.assertEqual(result, "File updated successfully.")

    def test_create_file_command_handles_existing_file(self):
        self.computer.create_file.side_effect = FileExistsError

        result = self.router.handle("create file notes.txt")

        self.assertEqual(result, "The file already exists.")

    def test_write_file_command_handles_missing_file(self):
        self.computer.write_file.side_effect = FileNotFoundError

        result = self.router.handle(
            "write file notes.txt content Hello"
        )

        self.assertEqual(result, "The file was not found.")

    def test_file_command_intent_detection(self):
        self.assertTrue(
            self.router.is_computer_intent("exports folder dikhao")
        )
        self.assertTrue(
            self.router.is_computer_intent("reports folder ki information do")
        )
        self.assertTrue(
            self.router.is_computer_intent("reports naam ka folder banao")
        )

    def test_search_files(self):
        self.computer.search_files.return_value = [
            {
                "name": "notes.txt",
                "path": "notes.txt",
                "size_bytes": 12,
            }
        ]

        result = self.router.handle("notes file search karo")

        self.computer.search_files.assert_called_once_with("notes")
        self.assertIn("Found 1 matching file(s)", result)
        self.assertIn("notes.txt", result)

    def test_search_files_with_wake_word(self):
        self.computer.search_files.return_value = [
            {
                "name": "report.csv",
                "path": "reports/report.csv",
                "size_bytes": 20,
            }
        ]

        result = self.router.handle(
            "Hey JARVIS, report files dhoondo"
        )

        self.computer.search_files.assert_called_once_with("report")
        self.assertIn("report.csv", result)

    def test_search_files_inside_exports(self):
        self.computer.search_files.return_value = []

        result = self.router.handle(
            "exports mein invoice search karo"
        )

        self.computer.search_files.assert_called_once_with("invoice")
        self.assertIn("No files found", result)

    def test_search_files_multiple_results(self):
        self.computer.search_files.return_value = [
            {"name": "report.txt", "path": "report.txt", "size_bytes": 10},
            {"name": "report.csv", "path": "reports/report.csv", "size_bytes": 20},
        ]

        result = self.router.handle("report files dhoondo")

        self.assertIn("Found 2 matching file(s)", result)
        self.assertIn("reports/report.csv", result)

    def test_search_files_invalid_query(self):
        self.computer.search_files.side_effect = ValueError

        result = self.router.handle("notes file search karo")

        self.assertEqual(result, "Invalid file search query.")

    def test_search_file_computer_intent_detection(self):
        self.assertTrue(
            self.router.is_computer_intent("notes file search karo")
        )

    def test_read_text_file(self):
        self.computer.read_file.return_value = {
            "success": True,
            "name": "notes.txt",
            "path": "notes.txt",
            "content": "Hello JARVIS",
            "size_bytes": 12,
        }

        result = self.router.handle("notes.txt file parho")

        self.computer.read_file.assert_called_once_with("notes.txt")
        self.assertIn("File: notes.txt", result)
        self.assertIn("Hello JARVIS", result)

    def test_read_text_file_with_wake_word(self):
        self.computer.read_file.return_value = {
            "success": True,
            "name": "notes.txt",
            "path": "notes.txt",
            "content": "Wake word test",
            "size_bytes": 14,
        }

        result = self.router.handle(
            "Hey JARVIS, notes.txt file ka content dikhao"
        )

        self.computer.read_file.assert_called_once_with("notes.txt")
        self.assertIn("Wake word test", result)

    def test_read_nested_text_file(self):
        self.computer.read_file.return_value = {
            "success": True,
            "name": "notes.txt",
            "path": "reports/notes.txt",
            "content": "Nested content",
            "size_bytes": 15,
        }

        result = self.router.handle(
            "reports/notes.txt file read karo"
        )

        self.computer.read_file.assert_called_once_with(
            "reports/notes.txt"
        )
        self.assertIn("Nested content", result)

    def test_read_missing_file(self):
        self.computer.read_file.side_effect = FileNotFoundError

        result = self.router.handle("missing.txt file parho")

        self.assertEqual(result, "The requested file was not found.")

    def test_read_unsupported_file(self):
        self.computer.read_file.side_effect = ValueError

        result = self.router.handle("program.py file parho")

        self.assertIn("Invalid or unsupported file", result)

    def test_read_file_computer_intent_detection(self):
        self.assertTrue(
            self.router.is_computer_intent("notes.txt file parho")
        )


    def test_search_project_code(self):
        self.computer.search_project_code.return_value = [
            {
                "name": "file_manager.py",
                "path": "tools\\file_manager.py",
                "matches": [
                    {
                        "line": 6,
                        "text": "class FileManager:",
                    }
                ],
            }
        ]

        result = self.router.handle(
            "project mein class FileManager search karo"
        )

        self.assertIn("Found matches in 1 project file(s)", result)
        self.assertIn("tools\\file_manager.py", result)
        self.assertIn("Line 6: class FileManager:", result)

        self.computer.search_project_code.assert_called_once_with(
            "class FileManager"
        )

    def test_search_project_code_with_wake_word(self):
        self.computer.search_project_code.return_value = []

        result = self.router.handle(
            "JARVIS, project mein Gemini API search karo"
        )

        self.assertEqual(
            result,
            "No project code matches found for: Gemini API",
        )

        self.computer.search_project_code.assert_called_once_with(
            "Gemini API"
        )

    def test_search_project_code_multiple_files(self):
        self.computer.search_project_code.return_value = [
            {
                "name": "agent.py",
                "path": "core\\agent.py",
                "matches": [
                    {"line": 10, "text": "def run_agent():"},
                ],
            },
            {
                "name": "router.py",
                "path": "tools\\router.py",
                "matches": [
                    {"line": 25, "text": "run_agent()"},
                ],
            },
        ]

        result = self.router.handle(
            "project mein run_agent code search karo"
        )

        self.assertIn("Found matches in 2 project file(s)", result)
        self.assertIn("core\\agent.py", result)
        self.assertIn("Line 10: def run_agent():", result)
        self.assertIn("tools\\router.py", result)
        self.assertIn("Line 25: run_agent()", result)

    def test_search_project_code_invalid_query(self):
        self.computer.search_project_code.side_effect = ValueError

        result = self.router.handle(
            "project mein invalid code search karo"
        )

        self.assertEqual(
            result,
            "Invalid project code search query.",
        )

    def test_search_project_code_rejects_generic_query(self):
        result = self.router.handle(
            "project mein code search karo"
        )

        self.assertEqual(
            result,
            "Please provide a project code search term.",
        )

        self.computer.search_project_code.assert_not_called()


    def test_search_file_contents(self):
        self.computer.search_file_contents.return_value = [
            {
                "name": "notes.txt",
                "path": "notes.txt",
                "matches": [
                    {"line": 2, "text": "JARVIS is working"},
                ],
            },
        ]

        result = self.router.handle(
            "exports mein JARVIS content search karo"
        )

        self.computer.search_file_contents.assert_called_once_with(
            "JARVIS"
        )
        self.assertIn("Found matches in 1 file(s)", result)
        self.assertIn("Line 2", result)
        self.assertIn("JARVIS is working", result)

    def test_search_file_contents_with_wake_word(self):
        self.computer.search_file_contents.return_value = [
            {
                "name": "notes.txt",
                "path": "notes.txt",
                "matches": [
                    {"line": 1, "text": "Welcome JARVIS"},
                ],
            },
        ]

        result = self.router.handle(
            "Hey JARVIS, exports mein JARVIS content search karo"
        )

        self.computer.search_file_contents.assert_called_once_with(
            "JARVIS"
        )
        self.assertIn("Welcome JARVIS", result)

    def test_search_file_contents_multiple_files(self):
        self.computer.search_file_contents.return_value = [
            {
                "name": "notes.txt",
                "path": "notes.txt",
                "matches": [
                    {"line": 1, "text": "Revenue report"},
                ],
            },
            {
                "name": "monthly.txt",
                "path": "reports/monthly.txt",
                "matches": [
                    {"line": 3, "text": "Revenue increased"},
                ],
            },
        ]

        result = self.router.handle(
            "exports mein revenue content search karo"
        )

        self.assertIn("Found matches in 2 file(s)", result)
        self.assertIn("notes.txt", result)
        self.assertIn("reports/monthly.txt", result)

    def test_search_file_contents_no_matches(self):
        self.computer.search_file_contents.return_value = []

        result = self.router.handle(
            "exports mein missing content search karo"
        )

        self.assertIn("No file content matches found", result)

    def test_search_file_contents_invalid_query(self):
        self.computer.search_file_contents.side_effect = ValueError

        result = self.router.handle(
            "exports mein invalid content search karo"
        )

        self.assertEqual(
            result,
            "Invalid file content search query.",
        )

    def test_delete_file(self):
        self.computer.delete_path.return_value = {
            "success": True,
            "path": "notes.txt",
            "type": "file",
            "message": "Deleted: notes.txt",
        }

        result = self.router.handle("delete file notes.txt")

        self.computer.delete_path.assert_called_once_with(
            "notes.txt",
        )
        self.assertIn("deleted", result.lower())

    def test_delete_folder(self):
        self.computer.delete_path.return_value = {
            "success": True,
            "path": "old_reports",
            "type": "directory",
            "message": "Deleted: old_reports",
        }

        result = self.router.handle("delete folder old_reports")

        self.computer.delete_path.assert_called_once_with(
            "old_reports",
        )
        self.assertIn("deleted", result.lower())

    def test_delete_path_not_found(self):
        self.computer.delete_path.side_effect = FileNotFoundError

        result = self.router.handle("delete file missing.txt")

        self.computer.delete_path.assert_called_once_with(
            "missing.txt",
        )
        self.assertIn("not found", result.lower())

    def test_delete_invalid_path(self):
        self.computer.delete_path.side_effect = ValueError

        result = self.router.handle("delete folder ../outside")

        self.computer.delete_path.assert_called_once_with(
            "../outside",
        )
        self.assertIn("invalid", result.lower())

    def test_delete_permission_denied(self):
        self.computer.delete_path.return_value = (
            "Permission denied: file or folder deletion."
        )

        result = self.router.handle("delete file notes.txt")

        self.computer.delete_path.assert_called_once_with(
            "notes.txt",
        )
        self.assertIn("permission denied", result.lower())

    def test_unknown_command_is_not_executed(self):
        result = self.router.handle("delete all my files")

        self.assertIsNone(result)
        self.assertEqual(self.computer.method_calls, [])


    def test_unsupported_key_is_not_executed(self):
        result = self.router.handle("press windows")

        self.assertIsNone(result)
        self.assertEqual(self.computer.method_calls, [])

    def test_computer_intent_detection(self):
        self.assertTrue(
            self.router.is_computer_intent("move mouse somewhere")
        )
        self.assertTrue(
            self.router.is_computer_intent("Hey JARVIS, open notepad")
        )
        self.assertTrue(
            self.router.is_computer_intent("press windows")
        )
        self.assertFalse(
            self.router.is_computer_intent("How are you today?")
        )

    def test_empty_command(self):
        self.assertIsNone(self.router.handle(""))

    def test_non_string_command(self):
        self.assertIsNone(self.router.handle(123))

    def test_create_project_workflow_success(self):
        self.computer.create_folder.return_value = {
            "success": True,
            "name": "DemoProject",
        }
        self.computer.create_file.return_value = {
            "success": True,
            "name": "notes.txt",
        }
        self.computer.write_file.return_value = {
            "success": True,
            "message": "File written successfully.",
        }

        result = self.router.handle(
            "Create project folder DemoProject "
            "with file notes.txt and content Hello JARVIS"
        )

        self.computer.create_folder.assert_called_once_with(
            "DemoProject"
        )
        self.computer.create_file.assert_called_once_with(
            "DemoProject/notes.txt"
        )
        self.computer.write_file.assert_called_once_with(
            "DemoProject/notes.txt",
            "Hello JARVIS",
        )
        self.assertIn("successfully", result.lower())

    def test_create_project_stops_if_folder_permission_denied(self):
        self.computer.create_folder.return_value = (
            "Permission denied: folder creation."
        )

        result = self.router.handle(
            "Create project folder DemoProject "
            "with file notes.txt and content Hello JARVIS"
        )

        self.assertIn("permission denied", result.lower())
        self.computer.create_file.assert_not_called()
        self.computer.write_file.assert_not_called()

    def test_create_project_stops_if_file_permission_denied(self):
        self.computer.create_folder.return_value = {
            "success": True,
        }
        self.computer.create_file.return_value = (
            "Permission denied: file creation."
        )

        result = self.router.handle(
            "Create project folder DemoProject "
            "with file notes.txt and content Hello JARVIS"
        )

        self.assertIn("permission denied", result.lower())
        self.computer.write_file.assert_not_called()

    def test_create_project_stops_if_write_permission_denied(self):
        self.computer.create_folder.return_value = {
            "success": True,
        }
        self.computer.create_file.return_value = {
            "success": True,
        }
        self.computer.write_file.return_value = (
            "Permission denied: file writing."
        )

        result = self.router.handle(
            "Create project folder DemoProject "
            "with file notes.txt and content Hello JARVIS"
        )

        self.assertIn("permission denied", result.lower())

    def test_create_project_multiple_files_success(self):
        self.computer.create_folder.return_value = {
            "success": True,
        }
        self.computer.create_file.return_value = {
            "success": True,
        }

        result = self.router.handle(
            "Create project folder MyProject with files "
            "notes.txt, readme.md, tasks.txt"
        )

        self.computer.create_folder.assert_called_once_with(
            "MyProject"
        )
        self.assertEqual(
            self.computer.create_file.call_count,
            3,
        )
        self.assertEqual(
            [
                call.args[0]
                for call in self.computer.create_file.call_args_list
            ],
            [
                "MyProject/notes.txt",
                "MyProject/readme.md",
                "MyProject/tasks.txt",
            ],
        )
        self.assertIn("successfully", result.lower())

    def test_create_project_multiple_files_stops_on_denial(self):
        self.computer.create_folder.return_value = {
            "success": True,
        }
        self.computer.create_file.side_effect = [
            {"success": True},
            "Permission denied: file creation.",
        ]

        result = self.router.handle(
            "Create project folder MyProject with files "
            "notes.txt, readme.md, tasks.txt"
        )

        self.assertIn("permission denied", result.lower())
        self.assertEqual(
            self.computer.create_file.call_count,
            2,
        )

    def test_create_project_multiple_files_folder_denied(self):
        self.computer.create_folder.return_value = (
            "Permission denied: folder creation."
        )

        result = self.router.handle(
            "Create project folder MyProject with files "
            "notes.txt, readme.md"
        )

        self.assertIn("permission denied", result.lower())
        self.computer.create_file.assert_not_called()

    def test_create_project_multiple_file_contents_success(self):
        self.computer.create_folder.return_value = {
            "success": True,
        }
        self.computer.create_file.return_value = {
            "success": True,
        }
        self.computer.write_file.return_value = {
            "success": True,
        }

        result = self.router.handle(
            "Create project folder ContentProject with file contents "
            "notes.txt: Hello JARVIS; "
            "readme.md: Project documentation"
        )

        self.computer.create_folder.assert_called_once_with(
            "ContentProject"
        )
        self.assertEqual(self.computer.create_file.call_count, 2)
        self.assertEqual(self.computer.write_file.call_count, 2)

        self.assertEqual(
            self.computer.write_file.call_args_list[0].args,
            ("ContentProject/notes.txt", "Hello JARVIS"),
        )
        self.assertEqual(
            self.computer.write_file.call_args_list[1].args,
            ("ContentProject/readme.md", "Project documentation"),
        )
        self.assertIn("successfully", result.lower())

    def test_create_project_file_contents_stops_on_write_denial(self):
        self.computer.create_folder.return_value = {
            "success": True,
        }
        self.computer.create_file.return_value = {
            "success": True,
        }
        self.computer.write_file.side_effect = [
            {"success": True},
            "Permission denied: file writing.",
        ]

        result = self.router.handle(
            "Create project folder ContentProject with file contents "
            "notes.txt: Hello JARVIS; "
            "readme.md: Project documentation"
        )

        self.assertIn("permission denied", result.lower())
        self.assertEqual(self.computer.create_file.call_count, 2)
        self.assertEqual(self.computer.write_file.call_count, 2)

    def test_create_project_with_subfolders_and_file_contents_success(self):
        self.computer.create_folder.return_value = {
            "success": True,
        }
        self.computer.create_file.return_value = {
            "success": True,
        }
        self.computer.write_file.return_value = {
            "success": True,
        }

        result = self.router.handle(
            "Create project folder WebProject with folders src, docs "
            "and file contents "
            "src/app.py: print('Hello'); "
            "docs/guide.md: Project guide"
        )

        self.assertEqual(
            [call.args for call in self.computer.create_folder.call_args_list],
            [
                ("WebProject",),
                ("WebProject/src",),
                ("WebProject/docs",),
            ],
        )

        self.assertEqual(
            [call.args for call in self.computer.create_file.call_args_list],
            [
                ("WebProject/src/app.py",),
                ("WebProject/docs/guide.md",),
            ],
        )

        self.assertEqual(
            [call.args for call in self.computer.write_file.call_args_list],
            [
                ("WebProject/src/app.py", "print('Hello')"),
                ("WebProject/docs/guide.md", "Project guide"),
            ],
        )

        self.assertIn("successfully", result.lower())

    def test_create_project_with_subfolders_stops_on_folder_denial(self):
        self.computer.create_folder.side_effect = [
            {"success": True},
            "Permission denied: folder creation.",
        ]

        result = self.router.handle(
            "Create project folder WebProject with folders src, docs "
            "and file contents "
            "src/app.py: print('Hello'); "
            "docs/guide.md: Project guide"
        )

        self.assertIn("permission denied", result.lower())
        self.assertEqual(self.computer.create_folder.call_count, 2)
        self.computer.create_file.assert_not_called()
        self.computer.write_file.assert_not_called()

    def test_create_project_with_subfolders_stops_on_file_denial(self):
        self.computer.create_folder.return_value = {
            "success": True,
        }
        self.computer.create_file.return_value = (
            "Permission denied: file creation."
        )

        result = self.router.handle(
            "Create project folder WebProject with folders src, docs "
            "and file contents "
            "src/app.py: print('Hello'); "
            "docs/guide.md: Project guide"
        )

        self.assertIn("permission denied", result.lower())
        self.computer.write_file.assert_not_called()


    def test_create_project_with_multi_level_subfolders_success(self):
        self.computer.create_folder.return_value = {"success": True}
        self.computer.create_file.return_value = {"success": True}
        self.computer.write_file.return_value = {"success": True}

        result = self.router.handle(
            "Create project folder AdvancedProject "
            "with folders src, src/components, src/utils, docs "
            "and file contents "
            "src/components/button.py: print('Button'); "
            "src/utils/helper.py: print('Helper'); "
            "docs/guide.md: Project guide"
        )

        self.assertEqual(
            [call.args for call in self.computer.create_folder.call_args_list],
            [
                ("AdvancedProject",),
                ("AdvancedProject/src",),
                ("AdvancedProject/docs",),
                ("AdvancedProject/src/components",),
                ("AdvancedProject/src/utils",),
            ],
        )

        self.assertEqual(
            [call.args for call in self.computer.create_file.call_args_list],
            [
                ("AdvancedProject/src/components/button.py",),
                ("AdvancedProject/src/utils/helper.py",),
                ("AdvancedProject/docs/guide.md",),
            ],
        )

        self.assertIn("successfully", result.lower())


    def test_create_project_rejects_parent_traversal_folder_path(self):
        result = self.router.handle(
            "Create project folder SafeProject "
            "with folders src, src/../outside "
            "and file contents "
            "src/app.py: print('Hello')"
        )

        self.assertIn("invalid subfolder path", result.lower())
        self.computer.create_folder.assert_not_called()
        self.computer.create_file.assert_not_called()
        self.computer.write_file.assert_not_called()


    def test_multi_level_project_stops_on_nested_folder_denial(self):
        self.computer.create_folder.side_effect = [
            {"success": True},
            {"success": True},
            {"success": True},
            "Permission denied: folder creation.",
        ]

        result = self.router.handle(
            "Create project folder DeniedProject "
            "with folders src, src/components, src/utils, docs "
            "and file contents "
            "src/components/button.py: print('Button'); "
            "src/utils/helper.py: print('Helper')"
        )

        self.assertIn("permission denied", result.lower())
        self.assertEqual(self.computer.create_folder.call_count, 4)
        self.computer.create_file.assert_not_called()
        self.computer.write_file.assert_not_called()



    def test_multi_level_project_stops_on_file_creation_denial(self):
        self.computer.create_folder.return_value = {"success": True}
        self.computer.create_file.return_value = (
            "Permission denied: file creation."
        )

        result = self.router.handle(
            "Create project folder FileDeniedProject "
            "with folders src, src/components, docs "
            "and file contents "
            "src/components/button.py: print('Button'); "
            "docs/guide.md: Project guide"
        )

        self.assertIn("permission denied", result.lower())
        self.computer.create_file.assert_called_once_with(
            "FileDeniedProject/src/components/button.py"
        )
        self.computer.write_file.assert_not_called()


    def test_multi_level_project_stops_on_file_write_denial(self):
        self.computer.create_folder.return_value = {"success": True}
        self.computer.create_file.return_value = {"success": True}
        self.computer.write_file.return_value = (
            "Permission denied: file writing."
        )

        result = self.router.handle(
            "Create project folder WriteDeniedProject "
            "with folders src, src/components, docs "
            "and file contents "
            "src/components/button.py: print('Button'); "
            "docs/guide.md: Project guide"
        )

        self.assertIn("permission denied", result.lower())
        self.computer.create_file.assert_called_once_with(
            "WriteDeniedProject/src/components/button.py"
        )
        self.computer.write_file.assert_called_once_with(
            "WriteDeniedProject/src/components/button.py",
            "print('Button')",
        )


    def test_project_creation_stops_when_project_folder_exists(self):
        self.computer.create_folder.side_effect = FileExistsError(
            "Folder already exists."
        )

        result = self.router.handle(
            "Create project folder ExistingProject "
            "with folders src, docs "
            "and file contents "
            "src/app.py: print('Hello')"
        )

        self.assertIn("could not complete", result.lower())
        self.computer.create_folder.assert_called_once_with(
            "ExistingProject"
        )
        self.computer.create_file.assert_not_called()
        self.computer.write_file.assert_not_called()

    def test_project_creation_stops_when_file_exists(self):
        self.computer.create_file.side_effect = FileExistsError(
            "File already exists."
        )

        result = self.router.handle(
            "Create project folder FileConflictProject "
            "with folders src, docs "
            "and file contents "
            "src/app.py: print('Hello'); docs/guide.md: Project guide"
        )

        self.assertIn("could not complete", result.lower())
        self.computer.create_folder.assert_has_calls([
            unittest.mock.call("FileConflictProject"),
            unittest.mock.call("FileConflictProject/src"),
            unittest.mock.call("FileConflictProject/docs"),
        ])
        self.computer.create_file.assert_called_once_with(
            "FileConflictProject/src/app.py"
        )
        self.computer.write_file.assert_not_called()

    def test_project_creation_stops_when_nested_folder_exists(self):
        self.computer.create_folder.side_effect = [
            "Folder created.",
            "Folder created.",
            FileExistsError("Folder already exists."),
        ]

        result = self.router.handle(
            "Create project folder NestedConflictProject "
            "with folders src, docs, src/components "
            "and file contents "
            "src/app.py: print('Hello')"
        )

        self.assertIn("could not complete", result.lower())
        self.assertEqual(self.computer.create_folder.call_count, 3)
        self.computer.create_file.assert_not_called()
        self.computer.write_file.assert_not_called()


if __name__ == "__main__":
    unittest.main()
