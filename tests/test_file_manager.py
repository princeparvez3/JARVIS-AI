
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.file_manager import FileManager


class TestFileManager(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name) / "exports"
        self.workspace.mkdir()
        self.manager = FileManager(self.workspace)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_list_empty_directory(self):
        self.assertEqual(self.manager.list_directory(), [])

    def test_list_directory_returns_files_and_folders(self):
        (self.workspace / "notes.txt").write_text("Hello JARVIS")
        (self.workspace / "reports").mkdir()

        result = self.manager.list_directory()

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["name"], "notes.txt")
        self.assertEqual(result[0]["type"], "file")
        self.assertEqual(result[0]["size_bytes"], 12)
        self.assertEqual(result[1]["name"], "reports")
        self.assertEqual(result[1]["type"], "directory")

    def test_list_directory_hides_sensitive_files(self):
        (self.workspace / "notes.txt").write_text("Safe")
        (self.workspace / ".env").write_text("API_KEY=secret")
        (self.workspace / "secrets.json").write_text("{}")
        (self.workspace / "credentials.json").write_text("{}")
        (self.workspace / ".env.local").write_text("SECRET=value")

        result = self.manager.list_directory()

        names = [item["name"] for item in result]
        self.assertEqual(names, ["notes.txt"])

    def test_get_file_info(self):
        file_path = self.workspace / "report.txt"
        file_path.write_text("JARVIS")

        result = self.manager.get_file_info("report.txt")

        self.assertEqual(result["name"], "report.txt")
        self.assertEqual(result["type"], "file")
        self.assertEqual(result["size_bytes"], 6)
        self.assertIn("modified_at", result)

    def test_get_directory_info(self):
        (self.workspace / "reports").mkdir()

        result = self.manager.get_file_info("reports")

        self.assertEqual(result["name"], "reports")
        self.assertEqual(result["type"], "directory")
        self.assertIsNone(result["size_bytes"])

    @patch("tools.file_manager.os.startfile")
    def test_open_file(self, mock_startfile):
        file_path = self.workspace / "notes.txt"
        file_path.write_text("Hello JARVIS")

        result = self.manager.open_path("notes.txt")

        mock_startfile.assert_called_once_with(str(file_path))
        self.assertEqual(result["path"], "notes.txt")
        self.assertEqual(result["type"], "file")
        self.assertIn("Opened:", result["message"])

    @patch("tools.file_manager.os.startfile")
    def test_open_folder(self, mock_startfile):
        folder_path = self.workspace / "reports"
        folder_path.mkdir()

        result = self.manager.open_path("reports")

        mock_startfile.assert_called_once_with(str(folder_path))
        self.assertEqual(result["path"], "reports")
        self.assertEqual(result["type"], "folder")

    @patch("tools.file_manager.os.startfile")
    def test_open_missing_path_rejected(self, mock_startfile):
        with self.assertRaises(FileNotFoundError):
            self.manager.open_path("missing.txt")

        mock_startfile.assert_not_called()

    @patch("tools.file_manager.os.startfile")
    def test_open_path_traversal_rejected(self, mock_startfile):
        with self.assertRaises(ValueError):
            self.manager.open_path("..")

        mock_startfile.assert_not_called()

    @patch("tools.file_manager.os.startfile")
    def test_open_sensitive_files_rejected(self, mock_startfile):
        sensitive_files = [
            ".env",
            ".env.local",
            "secrets.json",
            "credentials.json",
        ]

        for filename in sensitive_files:
            with self.subTest(filename=filename):
                (self.workspace / filename).write_text(
                    "SECRET=value",
                    encoding="utf-8",
                )

                with self.assertRaises(ValueError):
                    self.manager.open_path(filename)

        mock_startfile.assert_not_called()

    def test_open_empty_path_rejected(self):
        with self.assertRaises(ValueError):
            self.manager.open_path("")

    def test_open_non_string_path_rejected(self):
        with self.assertRaises(TypeError):
            self.manager.open_path(None)

    def test_copy_file(self):
        source = self.workspace / "notes.txt"
        source.write_text("Hello JARVIS", encoding="utf-8")

        result = self.manager.copy_path(
            "notes.txt",
            "notes_copy.txt",
        )

        destination = self.workspace / "notes_copy.txt"

        self.assertTrue(result["success"])
        self.assertEqual(result["type"], "file")
        self.assertEqual(
            destination.read_text(encoding="utf-8"),
            "Hello JARVIS",
        )

    def test_copy_sensitive_file_rejected(self):
        source = self.workspace / "secrets.json"
        source.write_text('{"key": "secret"}', encoding="utf-8")

        with self.assertRaises(ValueError):
            self.manager.copy_path(
                "secrets.json",
                "secrets-copy.json",
            )

        self.assertFalse(
            (self.workspace / "secrets-copy.json").exists()
        )

    def test_copy_folder_containing_sensitive_file_rejected(self):
        source = self.workspace / "project"
        source.mkdir()

        (source / ".env").write_text(
            "API_KEY=secret",
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            self.manager.copy_path(
                "project",
                "project-copy",
            )

        self.assertTrue(source.exists())
        self.assertFalse(
            (self.workspace / "project-copy").exists()
        )

    def test_copy_folder(self):
        source = self.workspace / "reports"
        source.mkdir()
        (source / "report.txt").write_text(
            "Monthly report",
            encoding="utf-8",
        )

        result = self.manager.copy_path(
            "reports",
            "reports_backup",
        )

        destination = self.workspace / "reports_backup"

        self.assertTrue(result["success"])
        self.assertEqual(result["type"], "directory")
        self.assertEqual(
            (destination / "report.txt").read_text(
                encoding="utf-8"
            ),
            "Monthly report",
        )

    def test_copy_missing_source_rejected(self):
        with self.assertRaises(FileNotFoundError):
            self.manager.copy_path(
                "missing.txt",
                "copy.txt",
            )

    def test_copy_existing_destination_rejected(self):
        (self.workspace / "source.txt").write_text("Source")
        destination = self.workspace / "copy.txt"
        destination.write_text("Protected")

        with self.assertRaises(FileExistsError):
            self.manager.copy_path(
                "source.txt",
                "copy.txt",
            )

        self.assertEqual(destination.read_text(), "Protected")

    def test_copy_parent_traversal_rejected(self):
        (self.workspace / "source.txt").write_text("Source")

        with self.assertRaises(ValueError):
            self.manager.copy_path(
                "source.txt",
                "../outside.txt",
            )

    def test_copy_folder_inside_itself_rejected(self):
        (self.workspace / "reports").mkdir()

        with self.assertRaises(ValueError):
            self.manager.copy_path(
                "reports",
                "reports/backup",
            )

    def test_copy_missing_destination_parent_rejected(self):
        (self.workspace / "source.txt").write_text("Source")

        with self.assertRaises(FileNotFoundError):
            self.manager.copy_path(
                "source.txt",
                "missing/copy.txt",
            )

    def test_copy_empty_destination_rejected(self):
        (self.workspace / "source.txt").write_text("Source")

        with self.assertRaises(ValueError):
            self.manager.copy_path(
                "source.txt",
                "",
            )
    def test_move_file(self):
        source = self.workspace / "notes.txt"
        source.write_text("Hello JARVIS", encoding="utf-8")

        result = self.manager.move_path(
            "notes.txt",
            "notes_moved.txt",
        )

        destination = self.workspace / "notes_moved.txt"

        self.assertTrue(result["success"])
        self.assertEqual(result["type"], "file")
        self.assertFalse(source.exists())
        self.assertEqual(
            destination.read_text(encoding="utf-8"),
            "Hello JARVIS",
        )

    def test_move_sensitive_file_rejected(self):
        source = self.workspace / ".env"
        source.write_text("API_KEY=secret", encoding="utf-8")

        with self.assertRaises(ValueError):
            self.manager.move_path(
                ".env",
                "renamed.env",
            )

        self.assertTrue(source.exists())
        self.assertFalse(
            (self.workspace / "renamed.env").exists()
        )

    def test_move_folder(self):
        source = self.workspace / "reports"
        source.mkdir()
        (source / "report.txt").write_text(
            "Monthly report",
            encoding="utf-8",
        )

        result = self.manager.move_path(
            "reports",
            "reports_moved",
        )

        destination = self.workspace / "reports_moved"

        self.assertTrue(result["success"])
        self.assertEqual(result["type"], "directory")
        self.assertFalse(source.exists())
        self.assertEqual(
            (destination / "report.txt").read_text(
                encoding="utf-8"
            ),
            "Monthly report",
        )

    def test_move_missing_source_rejected(self):
        with self.assertRaises(FileNotFoundError):
            self.manager.move_path(
                "missing.txt",
                "moved.txt",
            )

    def test_move_existing_destination_rejected(self):
        source = self.workspace / "source.txt"
        source.write_text("Source")

        destination = self.workspace / "destination.txt"
        destination.write_text("Protected")

        with self.assertRaises(FileExistsError):
            self.manager.move_path(
                "source.txt",
                "destination.txt",
            )

        self.assertTrue(source.exists())
        self.assertEqual(destination.read_text(), "Protected")

    def test_move_parent_traversal_rejected(self):
        source = self.workspace / "source.txt"
        source.write_text("Source")

        with self.assertRaises(ValueError):
            self.manager.move_path(
                "source.txt",
                "../outside.txt",
            )

        self.assertTrue(source.exists())

    def test_move_folder_inside_itself_rejected(self):
        source = self.workspace / "reports"
        source.mkdir()

        with self.assertRaises(ValueError):
            self.manager.move_path(
                "reports",
                "reports/backup",
            )

        self.assertTrue(source.exists())

    def test_move_missing_destination_parent_rejected(self):
        source = self.workspace / "source.txt"
        source.write_text("Source")

        with self.assertRaises(FileNotFoundError):
            self.manager.move_path(
                "source.txt",
                "missing/moved.txt",
            )

        self.assertTrue(source.exists())

    def test_move_empty_destination_rejected(self):
        source = self.workspace / "source.txt"
        source.write_text("Source")

        with self.assertRaises(ValueError):
            self.manager.move_path(
                "source.txt",
                "",
            )

        self.assertTrue(source.exists())

    def test_rename_file(self):
        source = self.workspace / "notes.txt"
        source.write_text("Hello JARVIS", encoding="utf-8")

        result = self.manager.rename_path(
            "notes.txt",
            "notes_renamed.txt",
        )

        destination = self.workspace / "notes_renamed.txt"

        self.assertTrue(result["success"])
        self.assertEqual(result["type"], "file")
        self.assertFalse(source.exists())
        self.assertEqual(
            destination.read_text(encoding="utf-8"),
            "Hello JARVIS",
        )

    def test_rename_sensitive_file_rejected(self):
        source = self.workspace / "credentials.json"
        source.write_text('{"password": "secret"}', encoding="utf-8")

        with self.assertRaises(ValueError):
            self.manager.rename_path(
                "credentials.json",
                "credentials-backup.json",
            )

        self.assertTrue(source.exists())
        self.assertFalse(
            (self.workspace / "credentials-backup.json").exists()
        )

    def test_rename_folder(self):
        source = self.workspace / "reports"
        source.mkdir()
        (source / "report.txt").write_text(
            "Monthly report",
            encoding="utf-8",
        )

        result = self.manager.rename_path(
            "reports",
            "reports_renamed",
        )

        destination = self.workspace / "reports_renamed"

        self.assertTrue(result["success"])
        self.assertEqual(result["type"], "directory")
        self.assertFalse(source.exists())
        self.assertEqual(
            (destination / "report.txt").read_text(
                encoding="utf-8"
            ),
            "Monthly report",
        )

    def test_rename_missing_source_rejected(self):
        with self.assertRaises(FileNotFoundError):
            self.manager.rename_path(
                "missing.txt",
                "renamed.txt",
            )

    def test_rename_existing_destination_rejected(self):
        source = self.workspace / "source.txt"
        source.write_text("Source")

        destination = self.workspace / "destination.txt"
        destination.write_text("Protected")

        with self.assertRaises(FileExistsError):
            self.manager.rename_path(
                "source.txt",
                "destination.txt",
            )

        self.assertTrue(source.exists())
        self.assertEqual(destination.read_text(), "Protected")

    def test_rename_parent_traversal_rejected(self):
        source = self.workspace / "source.txt"
        source.write_text("Source")

        with self.assertRaises(ValueError):
            self.manager.rename_path(
                "source.txt",
                "../outside.txt",
            )

        self.assertTrue(source.exists())

    def test_rename_empty_name_rejected(self):
        source = self.workspace / "source.txt"
        source.write_text("Source")

        with self.assertRaises(ValueError):
            self.manager.rename_path(
                "source.txt",
                "",
            )

        self.assertTrue(source.exists())

    def test_rename_same_name_rejected(self):
        source = self.workspace / "source.txt"
        source.write_text("Source")

        with self.assertRaises(ValueError):
            self.manager.rename_path(
                "source.txt",
                "source.txt",
            )

        self.assertTrue(source.exists())

    def test_rename_non_string_name_rejected(self):
        source = self.workspace / "source.txt"
        source.write_text("Source")

        with self.assertRaises(TypeError):
            self.manager.rename_path(
                "source.txt",
                None,
            )

        self.assertTrue(source.exists())


    def test_delete_file(self):
        source = self.workspace / "notes.txt"
        source.write_text("Hello JARVIS", encoding="utf-8")

        result = self.manager.delete_path("notes.txt")

        self.assertTrue(result["success"])
        self.assertEqual(result["type"], "file")
        self.assertFalse(source.exists())

    def test_delete_sensitive_file_rejected(self):
        source = self.workspace / ".env"
        source.write_text("API_KEY=secret", encoding="utf-8")

        with self.assertRaises(ValueError):
            self.manager.delete_path(".env")

        self.assertTrue(source.exists())

    def test_delete_folder_with_contents(self):
        source = self.workspace / "reports"
        source.mkdir()
        (source / "report.txt").write_text(
            "Monthly report",
            encoding="utf-8",
        )

        result = self.manager.delete_path("reports")

        self.assertTrue(result["success"])
        self.assertEqual(result["type"], "directory")
        self.assertFalse(source.exists())

    def test_delete_missing_path_rejected(self):
        with self.assertRaises(FileNotFoundError):
            self.manager.delete_path("missing.txt")

    def test_delete_workspace_root_rejected(self):
        with self.assertRaises(ValueError):
            self.manager.delete_path("")

        self.assertTrue(self.workspace.exists())

    def test_delete_parent_traversal_rejected(self):
        source = self.workspace / "protected.txt"
        source.write_text("Protected")

        with self.assertRaises(ValueError):
            self.manager.delete_path("../protected.txt")

        self.assertTrue(source.exists())

    def test_delete_non_string_path_rejected(self):
        with self.assertRaises(ValueError):
            self.manager.delete_path(None)


    def test_create_folder(self):
        result = self.manager.create_folder("new_folder")

        self.assertTrue(result["success"])
        self.assertTrue((self.workspace / "new_folder").is_dir())

    def test_create_folder_does_not_overwrite_existing_folder(self):
        (self.workspace / "existing").mkdir()

        with self.assertRaises(FileExistsError):
            self.manager.create_folder("existing")

    def test_create_folder_does_not_overwrite_existing_file(self):
        (self.workspace / "existing.txt").write_text("Protected")

        with self.assertRaises(FileExistsError):
            self.manager.create_folder("existing.txt")

        self.assertEqual(
            (self.workspace / "existing.txt").read_text(),
            "Protected",
        )

        # Create file tests

    def test_create_file(self):
        result = self.manager.create_file("new_file.txt")

        self.assertTrue(result["success"])
        self.assertTrue((self.workspace / "new_file.txt").is_file())
        self.assertEqual(
            (self.workspace / "new_file.txt").read_text(),
            "",
        )

    def test_create_file_does_not_overwrite_existing_file(self):
        target = self.workspace / "existing.txt"
        target.write_text("Protected")

        with self.assertRaises(FileExistsError):
            self.manager.create_file("existing.txt")

        self.assertEqual(target.read_text(), "Protected")

    def test_create_file_does_not_overwrite_existing_folder(self):
        (self.workspace / "existing").mkdir()

        with self.assertRaises(FileExistsError):
            self.manager.create_file("existing")

    def test_create_file_rejects_unsupported_extension(self):
        with self.assertRaises(ValueError):
            self.manager.create_file("script.exe")

    def test_create_file_rejects_missing_parent(self):
        with self.assertRaises(FileNotFoundError):
            self.manager.create_file("missing/new.txt")

    def test_create_file_rejects_parent_traversal(self):
        with self.assertRaises(ValueError):
            self.manager.create_file("../outside.txt")

    # Write file tests

    def test_write_file(self):
        target = self.workspace / "write_test.txt"
        target.write_text("Old content")

        result = self.manager.write_file(
            "write_test.txt",
            "New content",
        )

        self.assertTrue(result["success"])
        self.assertEqual(target.read_text(), "New content")

    def test_write_file_rejects_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            self.manager.write_file(
                "missing.txt",
                "Content",
            )

    def test_write_file_rejects_directory(self):
        (self.workspace / "folder").mkdir()

        with self.assertRaises(IsADirectoryError):
            self.manager.write_file(
                "folder",
                "Content",
            )

    def test_write_file_rejects_unsupported_extension(self):
        target = self.workspace / "script.exe"
        target.write_text("Protected")

        with self.assertRaises(ValueError):
            self.manager.write_file(
                "script.exe",
                "New content",
            )

        self.assertEqual(target.read_text(), "Protected")

    def test_write_file_rejects_content_over_100_kb(self):
        target = self.workspace / "large.txt"
        target.write_text("Original")

        with self.assertRaises(ValueError):
            self.manager.write_file(
                "large.txt",
                "A" * (100 * 1024 + 1),
            )

        self.assertEqual(target.read_text(), "Original")

    def test_write_file_rejects_non_string_content(self):
        target = self.workspace / "content.txt"
        target.write_text("Original")

        with self.assertRaises(TypeError):
            self.manager.write_file("content.txt", None)

        self.assertEqual(target.read_text(), "Original")

    def test_write_file_rejects_null_bytes(self):
        target = self.workspace / "content.txt"
        target.write_text("Original")

        with self.assertRaises(ValueError):
            self.manager.write_file(
                "content.txt",
                "Invalid\x00Content",
            )

        self.assertEqual(target.read_text(), "Original")

    def test_parent_directory_traversal_rejected(self):
        with self.assertRaises(ValueError):
            self.manager.list_directory("..")

    def test_symlink_cannot_escape_workspace(self):
        outside = Path(self.temp_dir.name) / "outside"
        outside.mkdir()

        link = self.workspace / "outside_link"

        try:
            link.symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("Windows symlink creation is not permitted.")

        with self.assertRaises(ValueError):
            self.manager.list_directory("outside_link")

    def test_nested_parent_directory_traversal_rejected(self):
        with self.assertRaises(ValueError):
            self.manager.create_folder("reports/../../outside")

    def test_absolute_path_rejected(self):
        with self.assertRaises(ValueError):
            self.manager.list_directory(str(self.workspace.parent))

    def test_empty_folder_path_rejected(self):
        with self.assertRaises(ValueError):
            self.manager.create_folder("")

    def test_non_string_path_rejected(self):
        with self.assertRaises(ValueError):
            self.manager.list_directory(123)

    def test_workspace_root_file_info_rejected(self):
        with self.assertRaises(ValueError):
            self.manager.get_file_info("")

    def test_missing_directory_rejected(self):
        with self.assertRaises(FileNotFoundError):
            self.manager.list_directory("missing")

    def test_file_cannot_be_listed_as_directory(self):
        (self.workspace / "notes.txt").write_text("Hello")

        with self.assertRaises(NotADirectoryError):
            self.manager.list_directory("notes.txt")

    def test_read_text_file(self):
        file_path = self.workspace / "notes.txt"
        file_path.write_text("Hello JARVIS", encoding="utf-8")

        result = self.manager.read_file("notes.txt")

        self.assertTrue(result["success"])
        self.assertEqual(result["name"], "notes.txt")
        self.assertEqual(result["path"], "notes.txt")
        self.assertEqual(result["content"], "Hello JARVIS")
        self.assertEqual(result["size_bytes"], 12)

    def test_read_sensitive_files_rejected(self):
        sensitive_files = {
            ".env": "API_KEY=secret",
            ".env.local": "SECRET=value",
            "secrets.json": '{"key": "secret"}',
            "credentials.json": '{"password": "secret"}',
        }

        for filename, content in sensitive_files.items():
            with self.subTest(filename=filename):
                (self.workspace / filename).write_text(
                    content,
                    encoding="utf-8",
                )

                with self.assertRaises(ValueError):
                    self.manager.read_file(filename)

    def test_read_supported_file_extensions(self):
        for filename in (
            "notes.md",
            "data.json",
            "records.csv",
            "activity.log",
        ):
            with self.subTest(filename=filename):
                (self.workspace / filename).write_text(
                    "JARVIS test",
                    encoding="utf-8",
                )

                result = self.manager.read_file(filename)

                self.assertEqual(result["content"], "JARVIS test")

    def test_read_missing_file_rejected(self):
        with self.assertRaises(FileNotFoundError):
            self.manager.read_file("missing.txt")

    def test_read_directory_rejected(self):
        (self.workspace / "reports").mkdir()

        with self.assertRaises(IsADirectoryError):
            self.manager.read_file("reports")

    def test_unsupported_file_extension_rejected(self):
        (self.workspace / "program.py").write_text(
            "print('Hello')",
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            self.manager.read_file("program.py")

    def test_binary_file_rejected(self):
        (self.workspace / "binary.txt").write_bytes(
            b"JARVIS\x00DATA"
        )

        with self.assertRaises(ValueError):
            self.manager.read_file("binary.txt")

    def test_invalid_utf8_file_rejected(self):
        (self.workspace / "invalid.txt").write_bytes(
            b"\xff\xfe\xfa"
        )

        with self.assertRaises(ValueError):
            self.manager.read_file("invalid.txt")

    def test_file_over_100_kb_rejected(self):
        (self.workspace / "large.txt").write_text(
            "A" * (100 * 1024 + 1),
            encoding="utf-8",
        )

        with self.assertRaises(ValueError):
            self.manager.read_file("large.txt")

    def test_file_path_traversal_rejected(self):
        with self.assertRaises(ValueError):
            self.manager.read_file("../outside.txt")

    def test_search_files_by_filename(self):
        (self.workspace / "notes.txt").write_text(
            "Hello JARVIS",
            encoding="utf-8",
        )
        (self.workspace / "report.csv").write_text(
            "id,name",
            encoding="utf-8",
        )

        result = self.manager.search_files("notes")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "notes.txt")
        self.assertEqual(result[0]["path"], "notes.txt")

    def test_search_files_is_case_insensitive(self):
        (self.workspace / "JARVIS_Report.txt").write_text(
            "Test",
            encoding="utf-8",
        )

        result = self.manager.search_files("jarvis")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "JARVIS_Report.txt")

    def test_search_files_in_nested_directories(self):
        nested = self.workspace / "reports" / "2026"
        nested.mkdir(parents=True)

        (nested / "monthly_report.txt").write_text(
            "Monthly report",
            encoding="utf-8",
        )

        result = self.manager.search_files("monthly")

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["path"],
            str(Path("reports") / "2026" / "monthly_report.txt"),
        )

    def test_search_files_returns_empty_when_no_match(self):
        (self.workspace / "notes.txt").write_text(
            "Hello",
            encoding="utf-8",
        )

        self.assertEqual(self.manager.search_files("missing"), [])

    def test_search_files_rejects_empty_query(self):
        with self.assertRaises(ValueError):
            self.manager.search_files(" ")

    def test_search_files_rejects_long_query(self):
        with self.assertRaises(ValueError):
            self.manager.search_files("A" * 101)

    def test_search_file_contents_ignores_sensitive_files(self):
        sensitive_file = self.workspace / "secrets.json"
        sensitive_file.write_text(
            '{"API_KEY": "JARVIS_SECRET_TOKEN"}',
            encoding="utf-8",
        )

        results = self.manager.search_file_contents(
            "JARVIS_SECRET_TOKEN"
        )

        self.assertEqual(results, [])

    def test_search_file_contents_finds_matching_text(self):
        (self.workspace / "notes.txt").write_text(
            "Hello JARVIS\nWelcome home",
            encoding="utf-8",
        )

        result = self.manager.search_file_contents("JARVIS")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "notes.txt")
        self.assertEqual(result[0]["matches"][0]["line"], 1)
        self.assertIn("Hello JARVIS", result[0]["matches"][0]["text"])

    def test_search_file_contents_is_case_insensitive(self):
        (self.workspace / "notes.txt").write_text(
            "Hello JARVIS",
            encoding="utf-8",
        )

        result = self.manager.search_file_contents("jarvis")

        self.assertEqual(len(result), 1)

    def test_search_file_contents_finds_nested_files(self):
        nested = self.workspace / "reports"
        nested.mkdir()

        (nested / "monthly.txt").write_text(
            "Revenue increased",
            encoding="utf-8",
        )

        result = self.manager.search_file_contents("revenue")

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["path"],
            str(Path("reports") / "monthly.txt"),
        )

    def test_search_file_contents_returns_line_numbers(self):
        (self.workspace / "notes.txt").write_text(
            "First line\nSecond line contains target\nThird line",
            encoding="utf-8",
        )

        result = self.manager.search_file_contents("target")

        self.assertEqual(result[0]["matches"][0]["line"], 2)

    def test_search_file_contents_ignores_unsupported_files(self):
        (self.workspace / "notes.exe").write_text(
            "secret target",
            encoding="utf-8",
        )

        self.assertEqual(
            self.manager.search_file_contents("target"),
            [],
        )

    def test_search_file_contents_ignores_files_over_100_kb(self):
        (self.workspace / "large.txt").write_text(
            "target " + ("A" * (100 * 1024)),
            encoding="utf-8",
        )

        self.assertEqual(
            self.manager.search_file_contents("target"),
            [],
        )

    def test_search_file_contents_returns_empty_when_no_match(self):
        (self.workspace / "notes.txt").write_text(
            "Nothing relevant",
            encoding="utf-8",
        )

        self.assertEqual(
            self.manager.search_file_contents("missing"),
            [],
        )

    def test_search_file_contents_rejects_empty_query(self):
        with self.assertRaises(ValueError):
            self.manager.search_file_contents(" ")

    # Project-wide code search tests

    def test_search_project_code_finds_matching_code(self):
        project_root = Path(self.temp_dir.name)
        self.manager.project_root = project_root

        source = project_root / "sample.py"
        source.write_text(
            "class UniqueProjectMarker:\n",
            encoding="utf-8",
        )

        result = self.manager.search_project_code(
            "UniqueProjectMarker"
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "sample.py")
        self.assertEqual(result[0]["matches"][0]["line"], 1)

    def test_search_project_code_is_case_insensitive(self):
        project_root = Path(self.temp_dir.name)
        self.manager.project_root = project_root

        (project_root / "sample.py").write_text(
            "GeminiUniqueMarker = True\n",
            encoding="utf-8",
        )

        result = self.manager.search_project_code(
            "geminiuniquemarker"
        )

        self.assertEqual(len(result), 1)

    def test_search_project_code_ignores_excluded_directories(self):
        project_root = Path(self.temp_dir.name)
        self.manager.project_root = project_root

        ignored_dir = project_root / ".venv" / "Lib"
        ignored_dir.mkdir(parents=True)

        (ignored_dir / "hidden.py").write_text(
            "UniqueExcludedMarker",
            encoding="utf-8",
        )

        result = self.manager.search_project_code(
            "UniqueExcludedMarker"
        )

        self.assertEqual(result, [])

    def test_search_project_code_ignores_secret_files(self):
        project_root = Path(self.temp_dir.name)
        self.manager.project_root = project_root

        (project_root / ".env").write_text(
            "UniqueSecretMarker",
            encoding="utf-8",
        )

        result = self.manager.search_project_code(
            "UniqueSecretMarker"
        )

        self.assertEqual(result, [])

    def test_search_project_code_ignores_files_over_100_kb(self):
        project_root = Path(self.temp_dir.name)
        self.manager.project_root = project_root

        large_file = project_root / "large.py"
        large_file.write_text(
            "UniqueLargeFileMarker\n" + ("A" * (101 * 1024)),
            encoding="utf-8",
        )

        result = self.manager.search_project_code(
            "UniqueLargeFileMarker"
        )

        self.assertEqual(result, [])

    def test_search_project_code_returns_empty_when_no_match(self):
        project_root = Path(self.temp_dir.name)
        self.manager.project_root = project_root

        (project_root / "sample.py").write_text(
            "ordinary_code = True\n",
            encoding="utf-8",
        )

        result = self.manager.search_project_code(
            "UniqueMissingProjectMarker"
        )

        self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main()
