
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.computer_controller import ComputerController
from tools.file_manager import FileManager
from tools.permission_manager import PermissionManager


class TestComputerFileOperations(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.workspace = Path(self.temp_dir.name) / "exports"
        self.workspace.mkdir()
        self.file_manager = FileManager(self.workspace)

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_controller(self, callback=None):
        permission_manager = PermissionManager(
            confirmation_callback=callback,
        )

        with patch(
            "tools.computer_controller.FileManager",
            return_value=self.file_manager,
        ):
            controller = ComputerController(
                permission_manager=permission_manager,
            )

        return controller

    def test_list_directory_allowed_without_confirmation(self):
        (self.workspace / "notes.txt").write_text("Hello")
        controller = self.create_controller()

        result = controller.list_directory()

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "notes.txt")

    def test_get_file_info_allowed_without_confirmation(self):
        (self.workspace / "notes.txt").write_text("Hello")
        controller = self.create_controller()

        result = controller.get_file_info("notes.txt")

        self.assertEqual(result["name"], "notes.txt")
        self.assertEqual(result["type"], "file")

    def test_create_folder_after_approval(self):
        controller = self.create_controller(
            callback=lambda prompt: True,
        )

        result = controller.create_folder("approved_folder")

        self.assertTrue(result["success"])
        self.assertTrue(
            (self.workspace / "approved_folder").is_dir()
        )

    def test_create_folder_denied_without_approval(self):
        controller = self.create_controller(
            callback=lambda prompt: False,
        )

        result = controller.create_folder("blocked_folder")

        self.assertIn("Permission denied", result)
        self.assertFalse(
            (self.workspace / "blocked_folder").exists()
        )

    def test_create_folder_denied_without_callback(self):
        controller = self.create_controller()

        result = controller.create_folder("blocked_folder")

        self.assertIn("Permission denied", result)
        self.assertFalse(
            (self.workspace / "blocked_folder").exists()
        )


    def test_read_file_allowed_without_confirmation(self):
        (self.workspace / "notes.txt").write_text(
            "Hello JARVIS",
            encoding="utf-8",
        )
        controller = self.create_controller()

        result = controller.read_file("notes.txt")

        self.assertTrue(result["success"])
        self.assertEqual(result["content"], "Hello JARVIS")

    def test_read_file_does_not_modify_original(self):
        file_path = self.workspace / "notes.txt"
        file_path.write_text("Protected content", encoding="utf-8")
        controller = self.create_controller()

        controller.read_file("notes.txt")

        self.assertEqual(
            file_path.read_text(encoding="utf-8"),
            "Protected content",
        )

    def test_read_file_rejects_path_traversal(self):
        controller = self.create_controller()

        with self.assertRaises(ValueError):
            controller.read_file("../outside.txt")

    def test_read_file_requires_no_confirmation_callback(self):
        (self.workspace / "notes.txt").write_text(
            "Offline read",
            encoding="utf-8",
        )
        controller = self.create_controller(callback=None)

        result = controller.read_file("notes.txt")

        self.assertEqual(result["content"], "Offline read")

    def test_search_files_allowed_without_confirmation(self):
        (self.workspace / "notes.txt").write_text(
            "Hello JARVIS",
            encoding="utf-8",
        )
        controller = self.create_controller()

        result = controller.search_files("notes")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "notes.txt")

    def test_search_files_in_nested_directories(self):
        nested = self.workspace / "reports"
        nested.mkdir()
        (nested / "monthly_report.txt").write_text(
            "Monthly report",
            encoding="utf-8",
        )
        controller = self.create_controller()

        result = controller.search_files("monthly")

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["path"],
            str(Path("reports") / "monthly_report.txt"),
        )

    def test_search_files_does_not_modify_original(self):
        file_path = self.workspace / "notes.txt"
        file_path.write_text("Protected content", encoding="utf-8")
        controller = self.create_controller()

        controller.search_files("notes")

        self.assertEqual(
            file_path.read_text(encoding="utf-8"),
            "Protected content",
        )

    def test_search_files_requires_no_confirmation_callback(self):
        (self.workspace / "notes.txt").write_text(
            "Offline search",
            encoding="utf-8",
        )
        controller = self.create_controller(callback=None)

        result = controller.search_files("notes")

        self.assertEqual(len(result), 1)


    def test_search_file_contents_allowed_without_confirmation(self):
        (self.workspace / "notes.txt").write_text(
            "Hello JARVIS",
            encoding="utf-8",
        )
        controller = self.create_controller()

        result = controller.search_file_contents("JARVIS")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "notes.txt")

    def test_search_file_contents_in_nested_directories(self):
        nested = self.workspace / "reports"
        nested.mkdir()
        (nested / "monthly.txt").write_text(
            "Revenue increased",
            encoding="utf-8",
        )
        controller = self.create_controller()

        result = controller.search_file_contents("revenue")

        self.assertEqual(len(result), 1)
        self.assertEqual(
            result[0]["path"],
            str(Path("reports") / "monthly.txt"),
        )

    def test_search_file_contents_does_not_modify_original(self):
        file_path = self.workspace / "notes.txt"
        file_path.write_text("Protected content", encoding="utf-8")
        controller = self.create_controller()

        controller.search_file_contents("Protected")

        self.assertEqual(
            file_path.read_text(encoding="utf-8"),
            "Protected content",
        )

    def test_search_file_contents_requires_no_confirmation_callback(self):
        (self.workspace / "notes.txt").write_text(
            "Offline content search",
            encoding="utf-8",
        )
        controller = self.create_controller(callback=None)

        result = controller.search_file_contents("Offline")

        self.assertEqual(len(result), 1)


    def test_search_project_code_allowed_without_confirmation(self):
        project_root = Path(self.temp_dir.name)
        self.file_manager.project_root = project_root

        tools_dir = project_root / "tools"
        tools_dir.mkdir(exist_ok=True)

        (tools_dir / "sample.py").write_text(
            "class UniqueProjectSearchMarker:\n",
            encoding="utf-8",
        )

        controller = self.create_controller(callback=None)

        result = controller.search_project_code(
            "UniqueProjectSearchMarker"
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "sample.py")
        self.assertEqual(result[0]["matches"][0]["line"], 1)

    def test_search_project_code_ignores_virtual_environment(self):
        project_root = Path(self.temp_dir.name)
        self.file_manager.project_root = project_root

        ignored_dir = project_root / ".venv" / "Lib"
        ignored_dir.mkdir(parents=True)

        (ignored_dir / "hidden.py").write_text(
            "UniqueIgnoredProjectMarker",
            encoding="utf-8",
        )

        controller = self.create_controller(callback=None)

        result = controller.search_project_code(
            "UniqueIgnoredProjectMarker"
        )

        self.assertEqual(result, [])

    def test_search_project_code_does_not_modify_original(self):
        project_root = Path(self.temp_dir.name)
        self.file_manager.project_root = project_root

        source_file = project_root / "sample.py"
        original_content = "UniqueProtectedProjectMarker = True\n"
        source_file.write_text(
            original_content,
            encoding="utf-8",
        )

        controller = self.create_controller(callback=None)

        controller.search_project_code(
            "UniqueProtectedProjectMarker"
        )

        self.assertEqual(
            source_file.read_text(encoding="utf-8"),
            original_content,
        )

    def test_search_project_code_requires_no_confirmation_callback(self):
        project_root = Path(self.temp_dir.name)
        self.file_manager.project_root = project_root

        (project_root / "sample.py").write_text(
            "UniqueOfflineProjectMarker",
            encoding="utf-8",
        )

        controller = self.create_controller(callback=None)

        result = controller.search_project_code(
            "UniqueOfflineProjectMarker"
        )

        self.assertEqual(len(result), 1)

if __name__ == "__main__":
    unittest.main()
