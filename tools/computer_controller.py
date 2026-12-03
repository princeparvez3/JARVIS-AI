import webbrowser
from urllib.parse import urlencode, urlsplit

from core.logger import setup_logger
from tools.app_controller import AppController
from tools.desktop_controller import DesktopController
from tools.permission_manager import PermissionManager
from tools.file_manager import FileManager


class ComputerController:
    """Unified interface for validated, permission-protected operations."""

    ALLOWED_KEYS = frozenset({
        "enter",
        "tab",
        "esc",
        "space",
        "backspace",
        "delete",
        "up",
        "down",
        "left",
        "right",
    })

    def __init__(
        self,
        app_controller: AppController | None = None,
        desktop_controller: DesktopController | None = None,
        permission_manager: PermissionManager | None = None,
    ) -> None:
        self.apps = app_controller or AppController()
        self.desktop = desktop_controller or DesktopController()
        self.permissions = permission_manager or PermissionManager()
        self.files = FileManager()
        self.logger = setup_logger()

    def _authorize(self, action: str, description: str = "") -> bool:
        return self.permissions.request_permission(action, description)

    def _execute(self, action: str, operation):
        """Execute an authorized action and audit its outcome."""
        try:
            result = operation()
            self.logger.info("Computer action completed: %s", action)
            return result
        except Exception:
            self.logger.exception("Computer action failed: %s", action)
            raise

    def _validate_coordinates(self, x: int, y: int) -> None:
        if isinstance(x, bool) or not isinstance(x, int):
            raise TypeError("X coordinate must be an integer.")

        if isinstance(y, bool) or not isinstance(y, int):
            raise TypeError("Y coordinate must be an integer.")

        width, height = self.desktop.get_screen_size()

        if (
            isinstance(width, bool)
            or not isinstance(width, int)
            or isinstance(height, bool)
            or not isinstance(height, int)
            or width <= 0
            or height <= 0
        ):
            raise ValueError("Screen dimensions are invalid.")

        if not (0 <= x < width and 0 <= y < height):
            raise ValueError("Coordinates are outside the screen.")

    def open_app(self, app_name: str) -> str:
        if not isinstance(app_name, str):
            raise TypeError("Application name must be a string.")

        if not app_name.strip():
            raise ValueError("Application name cannot be empty.")

        if not self._authorize("open_app", f"Open application: {app_name}"):
            self.logger.warning("Computer action blocked: open_app")
            return "Permission denied: opening application."

        return self._execute(
            "open_app",
            lambda: self.apps.open_app(app_name),
        )

    def list_installed_apps(self) -> list[dict]:
        """List discovered Windows Start Menu applications."""

        return self._execute(
            "list_installed_apps",
            self.apps.discover_apps,
        )

    def open_website(self, url: str) -> str:
        if not isinstance(url, str):
            raise TypeError("Website URL must be a string.")

        url = url.strip()

        if not url:
            raise ValueError("Website URL cannot be empty.")

        parsed_url = urlsplit(url)

        if (
            parsed_url.scheme.lower() not in {"http", "https"}
            or not parsed_url.hostname
            or parsed_url.username
            or parsed_url.password
        ):
            raise ValueError("Only valid HTTP and HTTPS URLs are allowed.")

        if not self._authorize(
            "open_website",
            f"Open website: {url}",
        ):
            self.logger.warning("Computer action blocked: open_website")
            return "Permission denied: opening website."

        def open_browser_tab():
            opened = webbrowser.open_new_tab(url)

            if not opened:
                return "Could not open the website in the browser."

            return f"Website opened successfully: {url}"

        return self._execute("open_website", open_browser_tab)

    def search_web(self, query: str) -> str:
        if not isinstance(query, str):
            raise TypeError("Search query must be a string.")

        query = query.strip()

        if not query:
            raise ValueError("Search query cannot be empty.")

        if len(query) > 500:
            raise ValueError("Search query is too long.")

        search_url = (
            "https://www.google.com/search?"
            + urlencode({"q": query})
        )

        return self.open_website(search_url)

    def search_bing(self, query: str) -> str:
        if not isinstance(query, str):
            raise TypeError("Search query must be a string.")

        query = query.strip()

        if not query:
            raise ValueError("Search query cannot be empty.")

        if len(query) > 500:
            raise ValueError("Search query is too long.")

        search_url = (
            "https://www.bing.com/search?"
            + urlencode({"q": query})
        )

        return self.open_website(search_url)

    def search_youtube(self, query: str) -> str:
        if not isinstance(query, str):
            raise TypeError("Search query must be a string.")

        query = query.strip()

        if not query:
            raise ValueError("Search query cannot be empty.")

        if len(query) > 500:
            raise ValueError("Search query is too long.")

        search_url = (
            "https://www.youtube.com/results?"
            + urlencode({"search_query": query})
        )

        return self.open_website(search_url)

    def search_github(self, query: str) -> str:
        if not isinstance(query, str):
            raise TypeError("Search query must be a string.")

        query = query.strip()

        if not query:
            raise ValueError("Search query cannot be empty.")

        if len(query) > 500:
            raise ValueError("Search query is too long.")

        search_url = (
            "https://github.com/search?"
            + urlencode({
                "q": query,
                "type": "repositories",
            })
        )

        return self.open_website(search_url)

    def close_app(self, app_name: str) -> str:
        if not isinstance(app_name, str):
            raise TypeError("Application name must be a string.")

        if not app_name.strip():
            raise ValueError("Application name cannot be empty.")

        if not self._authorize(
            "close_app",
            f"Close application: {app_name}",
        ):
            self.logger.warning("Computer action blocked: close_app")
            return "Permission denied: closing application."

        return self._execute(
            "close_app",
            lambda: self.apps.close_app(app_name),
        )

    def get_screen_size(self) -> tuple[int, int]:
        return self._execute(
            "get_screen_size",
            self.desktop.get_screen_size,
        )

    def get_mouse_position(self) -> tuple[int, int]:
        return self._execute(
            "get_mouse_position",
            self.desktop.get_mouse_position,
        )

    def move_mouse(self, x: int, y: int) -> str:
        self._validate_coordinates(x, y)

        if not self._authorize("move_mouse", f"Move mouse to ({x}, {y})"):
            self.logger.warning("Computer action blocked: move_mouse")
            return "Permission denied: moving mouse."

        return self._execute(
            "move_mouse",
            lambda: self.desktop.move_mouse(x, y),
        )

    def click_mouse(
        self,
        x: int,
        y: int,
        button: str = "left",
        clicks: int = 1,
    ) -> str:
        self._validate_coordinates(x, y)

        if not isinstance(button, str) or button not in {"left", "right"}:
            raise ValueError("Button must be 'left' or 'right'.")

        if isinstance(clicks, bool) or not isinstance(clicks, int):
            raise TypeError("Clicks must be an integer.")

        if clicks not in {1, 2}:
            raise ValueError("Only single or double clicks are allowed.")

        description = (
            f"Click at ({x}, {y}), button={button}, clicks={clicks}"
        )

        if not self._authorize("click_mouse", description):
            self.logger.warning("Computer action blocked: click_mouse")
            return "Permission denied: mouse click."

        return self._execute(
            "click_mouse",
            lambda: self.desktop.click_mouse(
                x=x,
                y=y,
                button=button,
                clicks=clicks,
            ),
        )

    def type_text(self, text: str) -> str:
        if not isinstance(text, str):
            raise TypeError("Text must be a string.")

        if not text.strip():
            raise ValueError("Text cannot be empty.")

        if len(text) > 1000:
            raise ValueError("Text cannot exceed 1000 characters.")

        if not self._authorize("type_text", f"Type {len(text)} characters"):
            self.logger.warning(
                "Computer action blocked: type_text (%s characters)",
                len(text),
            )
            return "Permission denied: typing text."

        return self._execute(
            "type_text",
            lambda: self.desktop.type_text(text),
        )

    def press_key(self, key: str) -> str:
        if not isinstance(key, str):
            raise TypeError("Key must be a string.")

        normalized_key = key.strip().lower()

        if normalized_key not in self.ALLOWED_KEYS:
            raise ValueError("This keyboard key is not approved.")

        if not self._authorize(
            "press_key",
            f"Press key: {normalized_key}",
        ):
            self.logger.warning("Computer action blocked: press_key")
            return "Permission denied: pressing key."

        return self._execute(
            "press_key",
            lambda: self.desktop.press_key(normalized_key),
        )

    def list_directory(self, relative_path: str = "") -> list[dict]:
        """List files and folders inside the approved exports workspace."""

        if not isinstance(relative_path, str):
            raise TypeError("Directory path must be a string.")

        if not self._authorize(
            "list_directory",
            f"List directory: {relative_path or 'exports root'}",
        ):
            self.logger.warning("Computer action blocked: list_directory")
            return []

        return self._execute(
            "list_directory",
            lambda: self.files.list_directory(relative_path),
        )

    def get_file_info(self, relative_path: str) -> dict:
        """Get information about a file or folder in exports."""

        if not isinstance(relative_path, str):
            raise TypeError("File path must be a string.")

        if not self._authorize(
            "get_file_info",
            f"Get file information: {relative_path}",
        ):
            self.logger.warning("Computer action blocked: get_file_info")
            return {}

        return self._execute(
            "get_file_info",
            lambda: self.files.get_file_info(relative_path),
        )

    def create_folder(self, relative_path: str) -> dict | str:
        """Create a folder after explicit user approval."""

        if not isinstance(relative_path, str):
            raise TypeError("Folder path must be a string.")

        if not relative_path.strip():
            raise ValueError("Folder path cannot be empty.")

        if not self._authorize(
            "create_folder",
            f"Create folder inside exports: {relative_path}",
        ):
            self.logger.warning("Computer action blocked: create_folder")
            return "Permission denied: folder creation."

        return self._execute(
            "create_folder",
            lambda: self.files.create_folder(relative_path),
        )

    def create_file(self, relative_path: str) -> dict | str:
        """Create a new file after explicit user approval."""

        if not isinstance(relative_path, str):
            raise TypeError("File path must be a string.")

        if not relative_path.strip():
            raise ValueError("File path cannot be empty.")

        if not self._authorize(
            "create_file",
            f"Create file inside exports: {relative_path}",
        ):
            self.logger.warning("Computer action blocked: create_file")
            return "Permission denied: file creation."

        return self._execute(
            "create_file",
            lambda: self.files.create_file(relative_path),
        )

    def write_file(
        self,
        relative_path: str,
        content: str,
    ) -> dict | str:
        """Replace file contents after explicit user approval."""

        if not isinstance(relative_path, str):
            raise TypeError("File path must be a string.")

        if not relative_path.strip():
            raise ValueError("File path cannot be empty.")

        if not isinstance(content, str):
            raise TypeError("File content must be a string.")

        if not self._authorize(
            "write_file",
            f"Replace file contents inside exports: {relative_path}",
        ):
            self.logger.warning("Computer action blocked: write_file")
            return "Permission denied: file writing."

        return self._execute(
            "write_file",
            lambda: self.files.write_file(relative_path, content),
        )

    def open_path(self, relative_path: str) -> dict | str:
        """Open a file or folder after explicit user approval."""

        if not isinstance(relative_path, str):
            raise TypeError("Path must be a string.")

        if not relative_path.strip():
            raise ValueError("Path cannot be empty.")

        if not self._authorize(
            "open_path",
            f"Open file or folder inside exports: {relative_path}",
        ):
            self.logger.warning("Computer action blocked: open_path")
            return "Permission denied: opening file or folder."

        return self._execute(
            "open_path",
            lambda: self.files.open_path(relative_path),
        )

    def copy_path(
        self,
        source_path: str,
        destination_path: str,
    ) -> dict | str:
        """Copy a file or folder after explicit user approval."""

        if not isinstance(source_path, str):
            raise TypeError("Source path must be a string.")

        if not isinstance(destination_path, str):
            raise TypeError("Destination path must be a string.")

        if not source_path.strip():
            raise ValueError("Source path cannot be empty.")

        if not destination_path.strip():
            raise ValueError("Destination path cannot be empty.")

        if not self._authorize(
            "copy_path",
            f"Copy inside exports: {source_path} -> {destination_path}",
        ):
            self.logger.warning("Computer action blocked: copy_path")
            return "Permission denied: file or folder copy."

        return self._execute(
            "copy_path",
            lambda: self.files.copy_path(source_path, destination_path),
        )

    def move_path(
        self,
        source_path: str,
        destination_path: str,
    ) -> dict | str:
        """Move a file or folder after explicit user approval."""

        if not isinstance(source_path, str):
            raise TypeError("Source path must be a string.")

        if not isinstance(destination_path, str):
            raise TypeError("Destination path must be a string.")

        if not source_path.strip():
            raise ValueError("Source path cannot be empty.")

        if not destination_path.strip():
            raise ValueError("Destination path cannot be empty.")

        if not self._authorize(
            "move_path",
            f"Move inside exports: {source_path} -> {destination_path}",
        ):
            self.logger.warning("Computer action blocked: move_path")
            return "Permission denied: file or folder move."

        return self._execute(
            "move_path",
            lambda: self.files.move_path(source_path, destination_path),
        )

    def rename_path(
        self,
        source_path: str,
        new_name: str,
    ) -> dict | str:
        """Rename a file or folder after explicit user approval."""

        if not isinstance(source_path, str):
            raise TypeError("Source path must be a string.")

        if not isinstance(new_name, str):
            raise TypeError("New name must be a string.")

        if not source_path.strip():
            raise ValueError("Source path cannot be empty.")

        if not new_name.strip():
            raise ValueError("New name cannot be empty.")

        if not self._authorize(
            "rename_path",
            f"Rename inside exports: {source_path} -> {new_name}",
        ):
            self.logger.warning("Computer action blocked: rename_path")
            return "Permission denied: file or folder rename."

        return self._execute(
            "rename_path",
            lambda: self.files.rename_path(source_path, new_name),
        )


    def delete_path(
        self,
        relative_path: str,
    ) -> dict | str:
        """Delete a file or folder after explicit user approval."""

        if not isinstance(relative_path, str):
            raise TypeError("Path must be a string.")

        if not relative_path.strip():
            raise ValueError("Path cannot be empty.")

        if not self._authorize(
            "delete_path",
            f"Permanently delete inside exports: {relative_path}",
        ):
            self.logger.warning(
                "Computer action blocked: delete_path"
            )
            return "Permission denied: file or folder deletion."

        return self._execute(
            "delete_path",
            lambda: self.files.delete_path(relative_path),
        )


    def read_file(self, relative_path: str) -> dict:
        """Read a text file from the approved exports workspace."""

        if not isinstance(relative_path, str):
            raise TypeError("File path must be a string.")

        if not relative_path.strip():
            raise ValueError("File path cannot be empty.")

        if not self._authorize(
            "read_file",
            f"Read text file inside exports: {relative_path}",
        ):
            self.logger.warning("Computer action blocked: read_file")
            return {}

        return self._execute(
            "read_file",
            lambda: self.files.read_file(relative_path),
        )

    def search_files(self, query: str) -> list[dict]:
        """Search filenames inside the approved exports workspace."""

        if not isinstance(query, str):
            raise TypeError("Search query must be a string.")

        if not query.strip():
            raise ValueError("Search query cannot be empty.")

        if not self._authorize(
            "search_files",
            f"Search filenames inside exports: {query}",
        ):
            self.logger.warning("Computer action blocked: search_files")
            return []

        return self._execute(
            "search_files",
            lambda: self.files.search_files(query),
        )

    def search_file_contents(self, query: str) -> list[dict]:
        """Search text inside supported files in the exports workspace."""

        if not isinstance(query, str):
            raise TypeError("Search query must be a string.")

        if not query.strip():
            raise ValueError("Search query cannot be empty.")

        if not self._authorize(
            "search_file_contents",
            f"Search file contents inside exports: {query}",
        ):
            self.logger.warning(
                "Computer action blocked: search_file_contents"
            )
            return []

        return self._execute(
            "search_file_contents",
            lambda: self.files.search_file_contents(query),
        )

    def search_project_code(self, query: str) -> list[dict]:
        """Search code throughout the JARVIS project."""

        if not isinstance(query, str):
            raise TypeError("Search query must be a string.")

        if not query.strip():
            raise ValueError("Search query cannot be empty.")

        if not self._authorize(
            "search_project_code",
            f"Search project code: {query}",
        ):
            self.logger.warning(
                "Computer action blocked: search_project_code"
            )
            return []

        return self._execute(
            "search_project_code",
            lambda: self.files.search_project_code(query),
        )
